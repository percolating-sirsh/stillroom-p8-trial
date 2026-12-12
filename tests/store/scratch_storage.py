"""Manual durability and competing-writer exercise: python -m tests.store.scratch_storage."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier

from stillroom.store._impl import build
from stillroom.store.interface import Batch, Conflict, Observation, StorageFailure


def attempt(path: Path, barrier: Barrier, name: str) -> str:
    store = build(path)
    current = store.get("garden")
    barrier.wait()
    try:
        store.save(replace(current, name=name, revision=current.revision + 1), current.revision)
        return "saved"
    except Conflict:
        return "conflict"


def exercise(path: Path) -> None:
    store = build(path)
    batch = Batch("garden", "Garden kraut", "vegetables", date(2026, 12, 1), date(2026, 12, 12))
    store.save(batch, None)
    entry = Observation("bubbles", date(2026, 12, 12), "More bubbles today")
    saved = store.save(replace(batch, revision=1, observations=(entry,)), 0)
    assert build(path).get(batch.id) == saved
    try:
        store.save(replace(saved, revision=2, observations=(entry, entry)), 1)
    except StorageFailure:
        pass
    else:
        raise AssertionError("Duplicate observation IDs should roll the whole transaction back")
    assert build(path).get(batch.id) == saved
    barrier = Barrier(2)
    with ThreadPoolExecutor(max_workers=2) as writers:
        results = [writers.submit(attempt, path, barrier, name) for name in ("One", "Two")]
        assert sorted(result.result(timeout=10) for result in results) == ["conflict", "saved"]
    assert build(path).get(batch.id).revision == 2
    assert build(path).get(batch.id).observations == (entry,)


def main() -> None:
    with TemporaryDirectory() as folder:
        exercise(Path(folder) / "journal.db")
    print("Persistence, atomic rollback and competing-writer protection verified")


if __name__ == "__main__":
    main()
