"""Journal workflows over immutable store snapshots and an injected calendar."""
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import date

from stillroom.journal.interface import Invalid, Journal, NewBatch
from stillroom.store.interface import Batch, Conflict, Missing, Observation, Status, Store
from . import validation


def same_creation(previous: Batch, requested: Batch) -> bool:
    # A create retry must not undo later observations, lifecycle changes or scheduling.
    restored = replace(previous, status="active", revision=0, observations=(),
                       next_checkin=requested.next_checkin)
    return restored == requested


def existing_observation(batch: Batch, observation_id: str, text: str) -> bool:
    for observation in batch.observations:
        if observation.id == observation_id:
            if observation.text != text:
                raise Conflict("This observation identifier already belongs to different text")
            return True
    return False


@dataclass(frozen=True)
class BatchJournal:
    store: Store
    today: Callable[[], date]

    def shelf(self, query: str = "", status: Status | None = None) -> tuple[Batch, ...]:
        if status is not None:
            validation.status(status)
        needle = query.strip().casefold()
        return tuple(batch for batch in self.store.all()
                     if (status is None or batch.status == status)
                     and needle in (batch.name + " " + batch.notes).casefold())

    def get(self, batch_id: str) -> Batch:
        return self.store.get(batch_id)

    def start(self, draft: NewBatch) -> Batch:
        requested = validation.creation(draft, self.today())
        try:
            previous = self.store.get(requested.id)
        except Missing:
            return self.store.save(requested, None)
        if not same_creation(previous, requested):
            raise Conflict("This batch identifier already belongs to a different batch")
        return previous

    def observe(self, batch_id: str, observation_id: str, text: str) -> Batch:
        validation.identifier(observation_id)
        cleaned = validation.text(text, "Observation", 2000)
        previous = self.store.get(batch_id)
        if existing_observation(previous, observation_id, cleaned):
            return previous
        if previous.status != "active":
            raise Invalid("Reopen this batch before adding an observation")
        observation = Observation(observation_id, self.today(), cleaned)
        updated = replace(previous, revision=previous.revision + 1,
                          observations=(*previous.observations, observation))
        return self.store.save(updated, previous.revision)

    def revise(self, batch_id: str, status: Status, next_checkin: date, expected: int) -> Batch:
        validation.status(status)
        previous = self.store.get(batch_id)
        validation.dates(previous.started_on, next_checkin, self.today())
        updated = replace(previous, status=status, next_checkin=next_checkin, revision=expected + 1)
        return self.store.save(updated, expected)


def build(store: Store, today: Callable[[], date]) -> Journal:
    return BatchJournal(store, today)
