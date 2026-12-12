"""Non-gating probes for retries after lifecycle changes and invalid boundaries."""
from dataclasses import replace
from datetime import date

import pytest

from fakes.store import build as store
from stillroom.journal.interface import Invalid, NewBatch
from stillroom.store.interface import Conflict
from tests.util import real


def today() -> date:
    return date(2026, 12, 12)


def test_retry_after_finish() -> None:
    journal = real("journal")(store(), today)
    draft = NewBatch("kraut", "Garden kraut", "vegetables", today(), today())
    journal.start(draft)
    noted = journal.observe("kraut", "morning", "Bubbles")
    finished = journal.revise("kraut", "finished", date(2026, 12, 14), noted.revision)
    assert journal.observe("kraut", "morning", " Bubbles ") == finished
    assert journal.start(draft) == finished
    assert journal.start(replace(draft, next_checkin=date(2026, 12, 20))) == finished
    with pytest.raises(Conflict):
        journal.observe("kraut", "morning", "No bubbles")
    with pytest.raises(Invalid):
        journal.observe("kraut", "evening", "Bubbles")
    reopened = journal.revise("kraut", "active", date(2026, 12, 15), finished.revision)
    assert reopened.observations == noted.observations
    assert journal.shelf("garden", "active") == (reopened,)


def test_invalid_inputs_leave_state_unchanged() -> None:
    journal = real("journal")(store(), today)
    draft = NewBatch("kraut", "Garden kraut", "vegetables", today(), today())
    original = journal.start(draft)
    for identifier in ("", "é", "x" * 65, "bad/id"):
        with pytest.raises(Invalid):
            journal.observe("kraut", identifier, "Bubbles")
    with pytest.raises(Invalid):
        journal.observe("kraut", "large", "x" * 2001)
    with pytest.raises(Invalid):
        journal.revise("kraut", "active", date(2026, 12, 1), original.revision)
    with pytest.raises(Conflict):
        journal.revise("kraut", "finished", today(), 8)
    assert journal.get("kraut") == original
