"""Validated requests delegate to the journal; values serialize at the edge."""
from datetime import date
from typing import Annotated
from fastapi import Depends, FastAPI
from pydantic import BaseModel, ConfigDict, Field
from stillroom.journal.interface import Journal, NewBatch
from stillroom.store.interface import Batch, Kind, Status


class CreateBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=80)
    kind: Kind
    started_on: date
    next_checkin: date
    notes: str = Field(default="", max_length=2000)


class ObservationBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(min_length=1, max_length=64)
    text: str = Field(min_length=1, max_length=2000)


class RevisionBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Status
    next_checkin: date
    expected: int = Field(ge=0, strict=True)


def install_routes(app: FastAPI, journal: Journal) -> None:
    def service() -> Journal:
        return journal

    @app.get("/api/batches", response_model=list[Batch])
    def shelf(s: Annotated[Journal, Depends(service)], q: str = "", status: Status | None = None) -> list[Batch]:
        return list(s.shelf(q, status))

    @app.get("/api/batches/{batch_id}", response_model=Batch)
    def get(batch_id: str, s: Annotated[Journal, Depends(service)]) -> Batch:
        return s.get(batch_id)

    @app.post("/api/batches", response_model=Batch, status_code=201)
    def start(body: CreateBody, s: Annotated[Journal, Depends(service)]) -> Batch:
        return s.start(NewBatch(**body.model_dump()))

    @app.post("/api/batches/{batch_id}/observations", response_model=Batch)
    def observe(batch_id: str, body: ObservationBody, s: Annotated[Journal, Depends(service)]) -> Batch:
        return s.observe(batch_id, body.id, body.text)

    @app.patch("/api/batches/{batch_id}", response_model=Batch)
    def revise(batch_id: str, body: RevisionBody, s: Annotated[Journal, Depends(service)]) -> Batch:
        return s.revise(batch_id, body.status, body.next_checkin, body.expected)

    @app.post("/api/samples", response_model=list[Batch])
    def samples(s: Annotated[Journal, Depends(service)]) -> list[Batch]:
        return [seed_sample(s, draft, index) for index, draft in enumerate(sample_drafts())]


def sample_drafts() -> tuple[NewBatch, ...]:
    return (
        NewBatch("sample-kraut", "Garden kraut", "vegetables", date(2026, 12, 1), date(2026, 12, 12),
                 "Cabbage · caraway", sample=True),
        NewBatch("sample-kimchi", "Winter kimchi", "vegetables", date(2026, 12, 6), date(2026, 12, 12),
                 "Daikon · ginger · chilli", sample=True),
        NewBatch("sample-kombucha", "Sunday kombucha", "tea", date(2026, 12, 9), date(2026, 12, 14),
                 "Black tea · first batch", sample=True),
    )


def seed_sample(journal: Journal, draft: NewBatch, index: int) -> Batch:
    batch = journal.start(draft)
    if batch.status == "finished":
        return batch
    observations = (
        "Sample observation: More bubbles this morning. The caraway is coming through and the colour is a softer green.",
        "Sample observation: A lovely warm colour. Moved the jar to the kitchen shelf so I remember to check on it.",
        "Sample observation: A quiet start. Keeping a note of the tea and the date for next time.",
    )
    operation = "sample-observation-" + str(index)
    if any(entry.id == operation for entry in batch.observations):
        return batch
    return journal.observe(batch.id, operation, observations[index])
