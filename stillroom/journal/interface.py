"""Personal fermentation workflows.

Build: build(store: Store, today: Callable[[], date]) -> Journal.
Only this module validates domain changes. It never infers food safety or readiness.
Names trim to 1..80 chars, notes to <=2000, observations to 1..2000.
IDs are 1..64 ASCII letters, digits, underscore or hyphen. Kinds/statuses are closed.
Dates: started_on <= today(); next_checkin >= started_on. Invalid raises Invalid.
Missing, Conflict and StorageFailure propagate unchanged from storage.
"""
from dataclasses import dataclass
from datetime import date
from typing import Protocol
from stillroom.store.interface import Batch, Kind, Status


class Invalid(ValueError):
    """A requested change violates a field or lifecycle rule."""


@dataclass(frozen=True)
class NewBatch:
    id: str
    name: str
    kind: Kind
    started_on: date
    next_checkin: date
    notes: str = ""
    sample: bool = False


class Journal(Protocol):
    def shelf(self, query: str = "", status: Status | None = None) -> tuple[Batch, ...]:
        """JOU-1: Case-insensitive name/notes search AND status filter, preserving store order."""
        ...

    def get(self, batch_id: str) -> Batch:
        """JOU-2: Return the batch journal, or raise Missing."""
        ...

    def start(self, draft: NewBatch) -> Batch:
        """JOU-3: Validate and persist a batch; identical create retry returns it.

        A reused ID with different name/kind/start/notes/sample fields raises Conflict.
        The first next_checkin wins on a create retry; rescheduling uses revise.
        """
        ...

    def observe(self, batch_id: str, observation_id: str, text: str) -> Batch:
        """JOU-4: Append a dated observation to an active batch, once per ID.

        Retry with identical trimmed text returns the existing snapshot; a reused
        observation ID with different text raises Conflict. Finished batches reject
        new observations. Existing retry remains safe after a batch is finished.
        """
        ...

    def revise(self, batch_id: str, status: Status, next_checkin: date, expected: int) -> Batch:
        """JOU-5: Explicitly finish/reopen or reschedule with optimistic concurrency.

        Never erase observations. A stale expected revision raises Conflict.
        """
        ...
