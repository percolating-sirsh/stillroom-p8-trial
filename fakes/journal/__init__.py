"""Reference journal, built only against the store interface."""
from collections.abc import Callable
from dataclasses import replace
from datetime import date
import re
from stillroom.journal.interface import Invalid, Journal, NewBatch
from stillroom.store.interface import Batch, Conflict, Missing, Observation, Status, Store


def valid_id(value: str) -> None:
    if re.fullmatch(r"[A-Za-z0-9_-]{1,64}", value) is None:
        raise Invalid("Invalid identifier")


def valid_dates(started: date, checkin: date, today: date) -> None:
    if started > today or checkin < started:
        raise Invalid("Invalid dates")


class MemoryJournal:
    def __init__(self, store: Store, today: Callable[[], date]) -> None:
        self.store = store
        self.today = today

    def shelf(self, query: str = "", status: Status | None = None) -> tuple[Batch, ...]:
        if status not in (None, "active", "finished"):
            raise Invalid("Invalid status")
        query = query.strip().casefold()
        return tuple(b for b in self.store.all()
                     if (status is None or b.status == status)
                     and query in (b.name + " " + b.notes).casefold())

    def get(self, batch_id: str) -> Batch:
        return self.store.get(batch_id)

    def start(self, draft: NewBatch) -> Batch:
        valid_id(draft.id)
        valid_dates(draft.started_on, draft.next_checkin, self.today())
        if not 1 <= len(draft.name.strip()) <= 80 or len(draft.notes.strip()) > 2000:
            raise Invalid("Invalid name or notes")
        if draft.kind not in ("vegetables", "tea", "starter", "other"):
            raise Invalid("Invalid kind")
        batch = Batch(draft.id, draft.name.strip(), draft.kind, draft.started_on,
                      draft.next_checkin, draft.notes.strip(), sample=draft.sample)
        try:
            previous = self.store.get(batch.id)
        except Missing:
            return self.store.save(batch, None)
        original = replace(previous, status="active", revision=0, observations=(),
                           next_checkin=draft.next_checkin)
        if original != batch:
            raise Conflict(batch.id)
        return previous

    def observe(self, batch_id: str, observation_id: str, text: str) -> Batch:
        valid_id(observation_id)
        text = text.strip()
        if not 1 <= len(text) <= 2000:
            raise Invalid("Invalid observation")
        batch = self.store.get(batch_id)
        for entry in batch.observations:
            if entry.id == observation_id:
                if entry.text != text:
                    raise Conflict(observation_id)
                return batch
        if batch.status != "active":
            raise Invalid("Reopen the batch first")
        entry = Observation(observation_id, self.today(), text)
        updated = replace(batch, observations=(*batch.observations, entry), revision=batch.revision + 1)
        return self.store.save(updated, batch.revision)

    def revise(self, batch_id: str, status: Status, next_checkin: date, expected: int) -> Batch:
        batch = self.store.get(batch_id)
        valid_dates(batch.started_on, next_checkin, self.today())
        if status not in ("active", "finished"):
            raise Invalid("Invalid status")
        return self.store.save(replace(batch, status=status, next_checkin=next_checkin,
                                       revision=expected + 1), expected)


def build(store: Store, today: Callable[[], date]) -> Journal:
    return MemoryJournal(store, today)
