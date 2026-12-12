"""Translate database rows into immutable public snapshots."""
from datetime import date
from sqlite3 import Connection, Row

from stillroom.store.interface import Batch, Kind, Observation, Status, StorageFailure


def kind(value: str) -> Kind:
    if value == "vegetables":
        return "vegetables"
    if value == "tea":
        return "tea"
    if value == "starter":
        return "starter"
    if value == "other":
        return "other"
    raise StorageFailure("Unrecognized stored batch kind")


def status(value: str) -> Status:
    if value == "active":
        return "active"
    if value == "finished":
        return "finished"
    raise StorageFailure("Unrecognized stored batch status")


def snapshot(connection: Connection, row: Row) -> Batch:
    entries = connection.execute(
        "SELECT id, recorded_on, text FROM observations WHERE batch_id = ? ORDER BY position",
        (row["id"],),
    ).fetchall()
    observations = tuple(Observation(entry["id"], date.fromisoformat(entry["recorded_on"]),
                                     entry["text"]) for entry in entries)
    return Batch(row["id"], row["name"], kind(row["kind"]),
                 date.fromisoformat(row["started_on"]), date.fromisoformat(row["next_checkin"]),
                 row["notes"], status(row["status"]), bool(row["sample"]),
                 row["revision"], observations)
