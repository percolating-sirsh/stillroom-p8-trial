"""Same-origin writes and predictable error responses for the local application."""
from urllib.parse import urlsplit
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import RequestResponseEndpoint
from starlette.responses import Response
from stillroom.journal.interface import Invalid
from stillroom.store.interface import Conflict, Missing, StorageFailure


def install_security(app: FastAPI) -> None:
    install_errors(app)

    @app.middleware("http")
    async def protect(request: Request, call_next: RequestResponseEndpoint) -> Response:
        if not trusted_host(request.headers.get("host", "")):
            return JSONResponse({"detail": "Host not allowed"}, status_code=403)
        origin = request.headers.get("origin")
        if origin and request.method not in ("GET", "HEAD", "OPTIONS"):
            actual = urlsplit(origin)
            expected = urlsplit(str(request.base_url))
            if (actual.scheme, actual.netloc) != (expected.scheme, expected.netloc):
                return JSONResponse({"detail": "Origin not allowed"}, status_code=403)
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Content-Security-Policy"] = "default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; frame-ancestors 'none'"
        response.headers["Cache-Control"] = "no-store"
        return response


def install_errors(app: FastAPI) -> None:
    @app.exception_handler(Invalid)
    async def invalid(request: Request, exc: Invalid) -> JSONResponse:
        return JSONResponse({"detail": "Please check the name, dates and observation text."}, status_code=422)

    @app.exception_handler(Missing)
    async def missing(request: Request, exc: Missing) -> JSONResponse:
        return JSONResponse({"detail": "This batch could not be found."}, status_code=404)

    @app.exception_handler(Conflict)
    async def conflict(request: Request, exc: Conflict) -> JSONResponse:
        return JSONResponse({"detail": "This batch changed. Reload it before trying again."}, status_code=409)

    @app.exception_handler(StorageFailure)
    async def unavailable(request: Request, exc: StorageFailure) -> JSONResponse:
        return JSONResponse({"detail": "We could not save your change. Please try again."}, status_code=503)


def trusted_host(value: str) -> bool:
    try:
        address = urlsplit("//" + value)
        port = address.port
        return (address.hostname in ("localhost", "127.0.0.1", "::1", "testserver")
                and address.username is None and address.password is None
                and not address.path and not address.query and not address.fragment
                and (port is None or 1 <= port <= 65535))
    except ValueError:
        return False
