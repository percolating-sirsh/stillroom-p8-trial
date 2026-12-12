"""SQLite snapshots with atomic compare-and-swap and no long-lived connections."""
from collections.abc import Iterator
from contextlib import closing, contextmanager
from dataclasses import dataclass
from pathlib import Path
import sqlite3

from stillroom.store.interface import Batch, Conflict, Missing, StorageFailure, Store
from .codec import snapshot


@contextmanager
def transaction(path: Path, write: bool = False) -> Iterator[sqlite3.Connection]:
    try:
        with closing(sqlite3.connect(path, timeout=5)) as connection:
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys = ON")
            connection.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            with connection:
                yield connection
    except (sqlite3.Error, OSError, ValueError) as error:
        raise StorageFailure("Could not access the batch journal") from error


def prepare(path: Path) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        raise StorageFailure("Could not create the journal directory") from error
    with transaction(path, write=True) as connection:
        connection.execute("""CREATE TABLE IF NOT EXISTS batches (
            id TEXT PRIMARY KEY, name TEXT NOT NULL, kind TEXT NOT NULL,
            started_on TEXT NOT NULL, next_checkin TEXT NOT NULL, notes TEXT NOT NULL,
            status TEXT NOT NULL, sample INTEGER NOT NULL, revision INTEGER NOT NULL
        )""")
        connection.execute("""CREATE TABLE IF NOT EXISTS observations (
            batch_id TEXT NOT NULL REFERENCES batches(id) ON DELETE CASCADE,
            position INTEGER NOT NULL, id TEXT NOT NULL, recorded_on TEXT NOT NULL,
            text TEXT NOT NULL, PRIMARY KEY (batch_id, id), UNIQUE (batch_id, position)
        )""")


@dataclass(frozen=True)
class SQLiteStore:
    path: Path

    def all(self) -> tuple[Batch, ...]:
        with transaction(self.path) as connection:
            rows = connection.execute("SELECT * FROM batches ORDER BY started_on DESC, id DESC").fetchall()
            return tuple(snapshot(connection, row) for row in rows)

    def get(self, batch_id: str) -> Batch:
        with transaction(self.path) as connection:
            row = connection.execute("SELECT * FROM batches WHERE id = ?", (batch_id,)).fetchone()
            if row is None:
                raise Missing(batch_id)
            return snapshot(connection, row)

    def save(self, batch: Batch, expected: int | None) -> Batch:
        with transaction(self.path, write=True) as connection:
            current = connection.execute("SELECT revision FROM batches WHERE id = ?", (batch.id,)).fetchone()
            if expected is None:
                if current is not None or batch.revision != 0:
                    raise Conflict(batch.id)
            elif current is None or current["revision"] != expected or batch.revision != expected + 1:
                raise Conflict(batch.id)
            connection.execute("""INSERT INTO batches VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET name=excluded.name, kind=excluded.kind,
                started_on=excluded.started_on, next_checkin=excluded.next_checkin,
                notes=excluded.notes, status=excluded.status, sample=excluded.sample,
                revision=excluded.revision""",
                (batch.id, batch.name, batch.kind, batch.started_on.isoformat(),
                 batch.next_checkin.isoformat(), batch.notes, batch.status, batch.sample, batch.revision))
            connection.execute("DELETE FROM observations WHERE batch_id = ?", (batch.id,))
            connection.executemany("INSERT INTO observations VALUES (?, ?, ?, ?, ?)",
                                   ((batch.id, position, entry.id, entry.recorded_on.isoformat(), entry.text)
                                    for position, entry in enumerate(batch.observations)))
        return batch


def build(path: Path) -> Store:
    prepare(path)
    return SQLiteStore(path)
