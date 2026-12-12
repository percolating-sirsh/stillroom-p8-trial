"""The same contract exercises the fake and the durable implementation."""
from dataclasses import replace
from datetime import date
from pathlib import Path
import pytest
from fakes.store import build as fake
from stillroom.store.interface import Batch, Conflict, Missing, Observation, Store
from tests.util import KINDS, real


def opened(kind: str, path: Path) -> Store:
    return fake() if kind == "fake" else real("store")(path)


def batch() -> Batch:
    return Batch("kraut", "Garden kraut", "vegetables", date(2026, 12, 1), date(2026, 12, 12))


@pytest.mark.parametrize("kind", KINDS)
def test_order_and_missing(kind: str, tmp_path: Path) -> None:
    """STO-1: Snapshots have deterministic order; absent IDs raise Missing (STO-2)."""
    store = opened(kind, tmp_path / "batches.db")
    with pytest.raises(Missing):
        store.get("absent")
    first = batch()
    second = replace(first, id="tea", started_on=date(2026, 12, 2))
    store.save(first, None)
    store.save(second, None)
    assert store.all() == (second, first)
    assert store.get("kraut") == first


@pytest.mark.parametrize("kind", KINDS)
def test_atomic_revision(kind: str, tmp_path: Path) -> None:
    """STO-3: Stale or duplicate writes never replace a committed snapshot."""
    store = opened(kind, tmp_path / "batches.db")
    original = store.save(batch(), None)
    entry = Observation("o1", date(2026, 12, 12), "Bubbles")
    updated = replace(original, revision=1, observations=(entry,))
    store.save(updated, 0)
    with pytest.raises(Conflict):
        store.save(original, None)
    with pytest.raises(Conflict):
        store.save(replace(updated, name="Lost update"), 0)
    assert store.get(original.id) == updated


def test_reopen_database(tmp_path: Path) -> None:
    """STO-3: A new store instance restores the committed journal from disk."""
    path = tmp_path / "persistent.db"
    factory = real("store")
    first = factory(path)
    first.save(batch(), None)
    assert factory(path).get("kraut") == batch()
