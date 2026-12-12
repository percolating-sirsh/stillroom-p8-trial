"""User journeys across every declared module boundary."""
from datetime import date
from pathlib import Path

from fastapi.testclient import TestClient
from fakes.journal import build as fake_journal
from fakes.store import build as fake_store
from fakes.web import build as fake_web
from stillroom.app import create_app


def today() -> date:
    return date(2026, 12, 12)


def new_batch() -> dict[str, str]:
    return {"id": "acceptance-kraut", "name": "Saturday kraut", "kind": "vegetables",
            "started_on": "2026-12-10", "next_checkin": "2026-12-14", "notes": "Caraway"}


def test_reference_graph() -> None:
    """ARC-1: Reference contracts compose across store, journal and HTTP boundaries."""
    reference = fake_web(fake_journal(fake_store(), today))
    with TestClient(reference.app) as client:
        assert client.post("/api/batches", json=new_batch()).status_code == 201
        assert client.get("/api/batches?q=caraway").json()[0]["name"] == "Saturday kraut"


def test_persistent_journey(tmp_path: Path) -> None:
    """PRJ-1: A complete journal workflow survives reconstruction from the same database."""
    database = tmp_path / "stillroom.db"
    with TestClient(create_app(database, today)) as client:
        created = client.post("/api/batches", json=new_batch())
        assert created.status_code == 201
        url = "/api/batches/acceptance-kraut"
        note = {"id": "first-note", "text": "Bubbles at the surface"}
        first = client.post(url + "/observations", json=note)
        assert first.status_code == 200
        assert client.post(url + "/observations", json=note).json() == first.json()
        change = {"status": "finished", "next_checkin": "2026-12-16", "expected": 1}
        assert client.patch(url, json=change).status_code == 200
        assert client.patch(url, json=change).status_code == 409
    with TestClient(create_app(database, today)) as reopened:
        batch = reopened.get(url).json()
        assert batch["status"] == "finished"
        assert batch["next_checkin"] == "2026-12-16"
        assert [o["text"] for o in batch["observations"]] == ["Bubbles at the surface"]
        change = {"status": "active", "next_checkin": "2026-12-17", "expected": batch["revision"]}
        assert reopened.patch(url, json=change).json()["status"] == "active"
        assert len(reopened.get("/api/batches?q=CARAWAY&status=active").json()) == 1


def test_samples_preserve_personal_work(tmp_path: Path) -> None:
    """WEB-6: Repeated sample loading preserves real work across application instances."""
    database = tmp_path / "samples.db"
    with TestClient(create_app(database, today)) as client:
        client.post("/api/batches", json=new_batch())
        assert client.post("/api/samples").status_code == 200
    with TestClient(create_app(database, today)) as client:
        assert client.post("/api/samples").status_code == 200
        shelf = client.get("/api/batches").json()
        assert len(shelf) == 4
        assert sum(batch["sample"] for batch in shelf) == 3
        assert client.get("/api/batches/acceptance-kraut").json()["notes"] == "Caraway"


def test_bad_requests_do_not_change_persistent_shelf(tmp_path: Path) -> None:
    """WEB-7: Forged Host/Origin pairs cannot read or mutate the composed journal (WEB-4, WEB-5)."""
    database = tmp_path / "validation.db"
    with TestClient(create_app(database, today)) as client:
        assert client.post("/api/batches", json={**new_batch(), "name": " "}).status_code == 422
        response = client.post("/api/batches", json=new_batch(), headers={"Origin": "https://foreign.test"})
        assert response.status_code == 403
        forged = {"Host": "foreign.test", "Origin": "http://foreign.test"}
        assert client.get("/api/batches", headers=forged).status_code == 403
        assert client.post("/api/batches", json=new_batch(), headers=forged).status_code == 403
        assert client.get("/api/batches").json() == []
    with TestClient(create_app(database, today)) as reopened:
        assert reopened.get("/api/batches").json() == []
