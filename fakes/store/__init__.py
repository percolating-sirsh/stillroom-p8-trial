"""In-memory reference store: lifetime is one build, unlike durable SQLite."""
from stillroom.store.interface import Batch, Conflict, Missing, Store


class MemoryStore:
    def __init__(self) -> None:
        self.rows: dict[str, Batch] = {}

    def all(self) -> tuple[Batch, ...]:
        return tuple(sorted(self.rows.values(), key=lambda b: (b.started_on, b.id), reverse=True))

    def get(self, batch_id: str) -> Batch:
        if batch_id not in self.rows:
            raise Missing(batch_id)
        return self.rows[batch_id]

    def save(self, batch: Batch, expected: int | None) -> Batch:
        current = self.rows.get(batch.id)
        if expected is None:
            if current is not None or batch.revision != 0:
                raise Conflict(batch.id)
        elif current is None or current.revision != expected or batch.revision != expected + 1:
            raise Conflict(batch.id)
        self.rows[batch.id] = batch
        return batch


def build() -> Store:
    return MemoryStore()
