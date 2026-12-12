"""Executable HTTP reference; real browser assets are deliberately not faked."""
from dataclasses import dataclass
from datetime import date
from typing import Annotated
from fastapi import FastAPI, Depends, Request
from fastapi.responses import HTMLResponse, JSONResponse
from starlette.middleware.base import RequestResponseEndpoint
from starlette.responses import Response
from urllib.parse import urlsplit
from pydantic import BaseModel, ConfigDict
from stillroom.journal.interface import Invalid, Journal, NewBatch
from stillroom.store.interface import Batch, Conflict, Kind, Missing, Status, StorageFailure
from stillroom.web.interface import Web


class CreateBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    name: str
    kind: Kind
    started_on: date
    next_checkin: date
    notes: str = ""


class NoteBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    text: str


class ReviseBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Status
    next_checkin: date
    expected: int


def routes(app: FastAPI, journal: Journal) -> None:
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
    def observe(batch_id: str, body: NoteBody, s: Annotated[Journal, Depends(service)]) -> Batch:
        return s.observe(batch_id, body.id, body.text)

    @app.patch("/api/batches/{batch_id}", response_model=Batch)
    def revise(batch_id: str, body: ReviseBody, s: Annotated[Journal, Depends(service)]) -> Batch:
        return s.revise(batch_id, body.status, body.next_checkin, body.expected)


def errors(app: FastAPI) -> None:
    @app.exception_handler(Invalid)
    async def invalid(request: Request, exc: Invalid) -> JSONResponse:
        return JSONResponse({"detail": "Please check your input"}, status_code=422)

    @app.exception_handler(Missing)
    async def missing(request: Request, exc: Missing) -> JSONResponse:
        return JSONResponse({"detail": "Batch not found"}, status_code=404)

    @app.exception_handler(Conflict)
    async def conflict(request: Request, exc: Conflict) -> JSONResponse:
        return JSONResponse({"detail": "This batch changed; reload and try again"}, status_code=409)

    @app.exception_handler(StorageFailure)
    async def unavailable(request: Request, exc: StorageFailure) -> JSONResponse:
        return JSONResponse({"detail": "Could not save; try again"}, status_code=503)



def local_host(authority: str) -> bool:
    try:
        value = urlsplit("//" + authority)
        valid_port = value.port is None or 0 < value.port <= 65535
        return (valid_port and value.hostname in ("localhost", "127.0.0.1", "::1", "testserver")
                and not (value.username or value.password or value.path or value.query or value.fragment))
    except ValueError:
        return False


def extras(app: FastAPI, journal: Journal) -> None:
    @app.middleware("http")
    async def origin(request: Request, call_next: RequestResponseEndpoint) -> Response:
        if not local_host(request.headers.get("host", "")):
            return JSONResponse({"detail": "Host not allowed"}, status_code=403)
        supplied = request.headers.get("origin")
        if supplied and request.method not in ("GET", "HEAD", "OPTIONS"):
            expected = urlsplit(str(request.base_url))
            actual = urlsplit(supplied)
            if (actual.scheme, actual.netloc) != (expected.scheme, expected.netloc):
                return JSONResponse({"detail": "Origin not allowed"}, status_code=403)
        return await call_next(request)

    @app.post("/api/samples", response_model=list[Batch])
    def samples() -> list[Batch]:
        names = ("Garden kraut", "Winter kimchi", "Sunday kombucha")
        result: list[Batch] = []
        for index, name in enumerate(names):
            draft = NewBatch("sample-" + str(index), name, "tea" if index == 2 else "vegetables",
                             date(2026, 12, 1), date(2026, 12, 12), sample=True)
            result.append(journal.start(draft))
        return result


@dataclass(frozen=True)
class ReferenceWeb:
    app: FastAPI


def build(journal: Journal) -> Web:
    app = FastAPI()
    routes(app, journal)
    errors(app)
    extras(app, journal)

    @app.get("/", response_class=HTMLResponse)
    def home() -> str:
        return "<html lang='en'><title>Stillroom</title><main>The shelf — Start a batch</main></html>"

    return ReferenceWeb(app)
