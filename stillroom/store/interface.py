"""Immutable values and durable storage.

Build: build(path: pathlib.Path) -> Store. Reopening the path restores committed batches.
No files or connections open at import time. Each save is atomic, including observations.
Missing IDs raise Missing; stale revisions and duplicate creates raise Conflict.
Storage failures raise StorageFailure without changing the previous committed snapshot.
"""
from dataclasses import dataclass
from datetime import date
from typing import Literal, Protocol

Kind = Literal["vegetables", "tea", "starter", "other"]
Status = Literal["active", "finished"]


class Missing(Exception):
    """The requested batch does not exist."""


class Conflict(Exception):
    """The requested change conflicts with a newer value."""


class StorageFailure(Exception):
    """The storage operation failed without committing a partial change."""


@dataclass(frozen=True)
class Observation:
    id: str
    recorded_on: date
    text: str


@dataclass(frozen=True)
class Batch:
    id: str
    name: str
    kind: Kind
    started_on: date
    next_checkin: date
    notes: str = ""
    status: Status = "active"
    sample: bool = False
    revision: int = 0
    observations: tuple[Observation, ...] = ()


class Store(Protocol):
    def all(self) -> tuple[Batch, ...]:
        """STO-1: Return snapshots ordered by (started_on, id), descending."""
        ...

    def get(self, batch_id: str) -> Batch:
        """STO-2: Return one snapshot or raise Missing."""
        ...

    def save(self, batch: Batch, expected: int | None) -> Batch:
        """STO-3: Atomically create revision 0 or replace expected with expected+1.

        expected=None requires absence. Stale, duplicate or invalid revisions raise
        Conflict. Committed state survives rebuilding with the same database path.
        """
        ...
