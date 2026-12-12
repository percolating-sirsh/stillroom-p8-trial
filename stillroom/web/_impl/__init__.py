"""A local HTTP boundary with an explicitly supplied journal."""
from dataclasses import dataclass
from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import FileResponse
from stillroom.journal.interface import Journal
from stillroom.web.interface import Web
from .routes import install_routes
from .security import install_security


@dataclass(frozen=True)
class Website:
    app: FastAPI


def build(journal: Journal) -> Web:
    app = FastAPI(title="Stillroom", docs_url=None, redoc_url=None)
    install_routes(app, journal)
    install_security(app)
    directory = Path(__file__).parent

    @app.get("/", response_class=FileResponse)
    def home() -> FileResponse:
        return FileResponse(directory / "index.html", media_type="text/html")

    @app.get("/assets/{name}", response_class=FileResponse)
    def asset(name: str) -> FileResponse:
        from fastapi import HTTPException
        allowed = ("style.css", "shelf.js", "journal.js", "api.js")
        if name not in allowed or not (directory / name).is_file():
            raise HTTPException(status_code=404, detail="Asset not found")
        return FileResponse(directory / name)

    return Website(app)
