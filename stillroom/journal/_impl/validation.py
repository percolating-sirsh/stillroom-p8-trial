"""Field checks shared by the journal's state-changing operations."""
from datetime import date
import re

from stillroom.journal.interface import Invalid, NewBatch
from stillroom.store.interface import Batch, Status


def identifier(value: str) -> None:
    if re.fullmatch(r"[A-Za-z0-9_-]{1,64}", value) is None:
        raise Invalid("Use 1–64 letters, numbers, underscores or hyphens for the identifier")


def text(value: str, field: str, maximum: int, required: bool = True) -> str:
    cleaned = value.strip()
    if len(cleaned) > maximum or (required and not cleaned):
        raise Invalid(f"{field} must contain {'1' if required else '0'}–{maximum} characters")
    return cleaned


def dates(started_on: date, next_checkin: date, today: date) -> None:
    if started_on > today:
        raise Invalid("The start date cannot be in the future")
    if next_checkin < started_on:
        raise Invalid("The next check-in cannot be before the start date")


def status(value: Status) -> None:
    if value not in ("active", "finished"):
        raise Invalid("Choose Active or Finished")


def creation(draft: NewBatch, today: date) -> Batch:
    identifier(draft.id)
    dates(draft.started_on, draft.next_checkin, today)
    if draft.kind not in ("vegetables", "tea", "starter", "other"):
        raise Invalid("Choose vegetables, tea, starter or other")
    return Batch(
        id=draft.id,
        name=text(draft.name, "Batch name", 80),
        kind=draft.kind,
        started_on=draft.started_on,
        next_checkin=draft.next_checkin,
        notes=text(draft.notes, "Notes", 2000, required=False),
        sample=draft.sample,
    )
