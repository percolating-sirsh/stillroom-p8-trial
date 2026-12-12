"""HTTP and browser contract. Build: build(journal: Journal) -> Web.

WEB-1: GET / serves the responsive Stillroom interface; assets are local and the
shelf has accessible empty, filtered, sample, loading and error states.
WEB-2: GET /api/batches?q=&status= returns a JSON list of Batch values;
GET /api/batches/{id} returns one, dates ISO and observations an ordered list.
WEB-3: POST /api/batches accepts NewBatch fields except sample and returns 201;
POST /api/batches/{id}/observations accepts {id,text} and returns the updated Batch;
PATCH /api/batches/{id} accepts {status,next_checkin,expected} and returns Batch.
WEB-4: Invalid requests return 422, Missing 404, Conflict 409, StorageFailure 503;
no traceback or internals in public error messages. Errors never imply a saved change.
WEB-5: The composition root binds to loopback; web rejects foreign Origin mutations.
No permissive CORS. User content renders as text, never executable markup.
WEB-7: Reject an untrusted Host with 403 before both reads and mutations, even
when its Origin matches. Allowed hostnames: localhost, 127.0.0.1, ::1, and
testserver for the in-process HTTP adapter. Reject malformed authority values.
WEB-6: POST /api/samples creates three explicitly sample-marked batches once via
stable IDs. It does not overwrite user data. Repeating it never duplicates a batch.
UI saves retain input on failure and reuse operation IDs on retry. Finished batches
have a reopen action; all changes are made through the same JSON API.
Dependencies justified here: FastAPI and Pydantic validate the HTTP boundary;
Uvicorn serves ASGI; HTTPX exercises the HTTP contract; pytest runs contract tests.
"""
from typing import Protocol
from fastapi import FastAPI


class Web(Protocol):
    @property
    def app(self) -> FastAPI:
        """The configured ASGI application, with its journal injected."""
        ...
