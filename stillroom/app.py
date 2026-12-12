"""Compose Stillroom's public contracts and serve the local personal journal."""
import argparse
from collections.abc import Callable
from datetime import date
from pathlib import Path

from fastapi import FastAPI
import uvicorn

from stillroom.store._impl import build as build_store
from stillroom.journal._impl import build as build_journal
from stillroom.web._impl import build as build_web


def create_app(database: Path, today: Callable[[], date] = date.today) -> FastAPI:
    """Build a new application over an explicitly chosen durable database."""
    database.parent.mkdir(parents=True, exist_ok=True)
    store = build_store(database)
    journal = build_journal(store, today)
    return build_web(journal).app


def main() -> None:
    """Run only on loopback: this personal edition has no public authentication."""
    parser = argparse.ArgumentParser(description="Stillroom — a personal fermentation journal")
    parser.add_argument("--database", type=Path, default=Path(".local/stillroom.sqlite3"))
    parser.add_argument("--port", type=int, default=8742)
    args = parser.parse_args()
    uvicorn.run(create_app(args.database), host="127.0.0.1", port=args.port)


if __name__ == "__main__":
    main()
