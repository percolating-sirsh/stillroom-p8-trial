"""Workflow promises are checked through the public journal protocol."""
from dataclasses import replace
from datetime import date
import pytest
from fakes.journal import build as fake
from fakes.store import build as store
from stillroom.journal.interface import Invalid, Journal, NewBatch
from stillroom.store.interface import Conflict, Missing
from tests.util import KINDS, real


def today() -> date:
    return date(2026, 12, 12)


def journal(kind: str) -> Journal:
    return (fake if kind == "fake" else real("journal"))(store(), today)


def draft() -> NewBatch:
    return NewBatch("kraut", " Garden kraut ", "vegetables", date(2026, 12, 1), today(), "caraway")


@pytest.mark.parametrize("kind", KINDS)
def test_start_and_filter(kind: str) -> None:
    """JOU-3: Creation trims and retries safely; shelf search composes with status (JOU-1)."""
    service = journal(kind)
    batch = service.start(draft())
    assert service.start(draft()) == batch
    assert batch.name == "Garden kraut"
    assert service.shelf("CARAWAY", "active") == (batch,)
    assert service.shelf("missing") == ()
    assert service.shelf("", "finished") == ()
    with pytest.raises(Conflict):
        service.start(replace(draft(), name="Something else"))


@pytest.mark.parametrize("kind", KINDS)
def test_validation(kind: str) -> None:
    """JOU-3: Invalid creation leaves the shelf unchanged."""
    service = journal(kind)
    invalid = (replace(draft(), name=" "), replace(draft(), id="../bad"),
               replace(draft(), next_checkin=date(2026, 11, 30)),
               replace(draft(), started_on=date(2027, 1, 1)),
               replace(draft(), notes="x" * 2001))
    for value in invalid:
        with pytest.raises(Invalid):
            service.start(value)
    assert service.shelf() == ()


@pytest.mark.parametrize("kind", KINDS)
def test_observation_retry(kind: str) -> None:
    """JOU-4: A retried observation appears exactly once; reused IDs cannot change it."""
    service = journal(kind)
    service.start(draft())
    saved = service.observe("kraut", "obs1", " Bubbles ")
    assert service.observe("kraut", "obs1", "Bubbles") == saved
    assert saved.observations[0].recorded_on == today()
    assert len(saved.observations) == 1
    with pytest.raises(Conflict):
        service.observe("kraut", "obs1", "different")
    with pytest.raises(Invalid):
        service.observe("kraut", "obs2", " ")
    assert service.get("kraut") == saved


@pytest.mark.parametrize("kind", KINDS)
def test_lifecycle(kind: str) -> None:
    """JOU-5: Finish/reopen preserves entries and rejects stale writes; get raises Missing (JOU-2)."""
    service = journal(kind)
    service.start(draft())
    noted = service.observe("kraut", "obs1", "Bubbles")
    finished = service.revise("kraut", "finished", today(), noted.revision)
    with pytest.raises(Invalid):
        service.observe("kraut", "obs2", "Still bubbling")
    with pytest.raises(Conflict):
        service.revise("kraut", "active", today(), 0)
    reopened = service.revise("kraut", "active", date(2026, 12, 14), finished.revision)
    assert reopened.observations == noted.observations
    assert reopened.next_checkin == date(2026, 12, 14)
    with pytest.raises(Missing):
        service.get("absent")
