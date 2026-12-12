"""HTTP boundaries use a journal fake so storage cannot mask routing mistakes."""
from datetime import date
import pytest
from fastapi.testclient import TestClient
from fakes.journal import build as journal
from fakes.store import build as store
from fakes.web import build as fake
from tests.util import KINDS, real


def today() -> date:
    return date(2026, 12, 12)


def client(kind: str) -> TestClient:
    service = journal(store(), today)
    return TestClient((fake if kind == "fake" else real("web"))(service).app)


def payload() -> dict[str, str]:
    return {"id": "kraut", "name": "Garden kraut", "kind": "vegetables",
            "started_on": "2026-12-01", "next_checkin": "2026-12-12"}


@pytest.mark.parametrize("kind", KINDS)
def test_http_journey(kind: str) -> None:
    """WEB-3: HTTP creates a batch, appends once and changes lifecycle through the journal."""
    with client(kind) as browser:
        assert browser.post("/api/batches", json=payload()).status_code == 201
        note = {"id": "o1", "text": "Bubbles"}
        assert browser.post("/api/batches/kraut/observations", json=note).status_code == 200
        saved = browser.post("/api/batches/kraut/observations", json=note).json()
        assert len(saved["observations"]) == 1
        change = {"status": "finished", "next_checkin": "2026-12-14", "expected": saved["revision"]}
        assert browser.patch("/api/batches/kraut", json=change).json()["status"] == "finished"


@pytest.mark.parametrize("kind", KINDS)
def test_http_queries(kind: str) -> None:
    """WEB-2: HTTP filters return JSON values with ISO dates and observations."""
    with client(kind) as browser:
        browser.post("/api/batches", json=payload())
        assert len(browser.get("/api/batches?q=GARDEN&status=active").json()) == 1
        assert browser.get("/api/batches?q=missing").json() == []
        assert browser.get("/api/batches/kraut").json()["started_on"] == "2026-12-01"


@pytest.mark.parametrize("kind", KINDS)
def test_http_errors(kind: str) -> None:
    """WEB-4: Malformed, missing and conflicting requests have distinct HTTP errors."""
    with client(kind) as browser:
        assert browser.get("/api/batches/absent").status_code == 404
        assert browser.post("/api/batches", json={}).status_code == 422
        assert browser.post("/api/batches", json={**payload(), "sample": True}).status_code == 422
        browser.post("/api/batches", json=payload())
        assert browser.post("/api/batches", json={**payload(), "name": "Other"}).status_code == 409


@pytest.mark.parametrize("kind", KINDS)
def test_home(kind: str) -> None:
    """WEB-1: The web surface identifies Stillroom and provides a starting action."""
    with client(kind) as browser:
        response = browser.get("/")
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]
        assert "stillroom" in response.text.lower()
        assert "Start a batch" in response.text


@pytest.mark.parametrize("kind", KINDS)
def test_origin_guard(kind: str) -> None:
    """WEB-7: Untrusted Host is refused independently of Origin; foreign origins cannot mutate (WEB-5)."""
    with client(kind) as browser:
        response = browser.post("/api/batches", json=payload(), headers={"Origin": "https://foreign.test"})
        assert response.status_code == 403
        assert browser.get("/api/batches").json() == []
        for host in ("attacker.example:8742", "127.0.0.1.attacker.example", "user@localhost", "localhost:bad"):
            headers = {"Host": host, "Origin": "http://" + host}
            assert browser.get("/api/batches", headers=headers).status_code == 403
            assert browser.post("/api/batches", json=payload(), headers=headers).status_code == 403
        assert browser.get("/api/batches").json() == []
        assert browser.post("/api/batches", json=payload(), headers={"Origin": "http://testserver"}).status_code == 201


@pytest.mark.parametrize("kind", KINDS)
def test_samples_are_explicit_and_idempotent(kind: str) -> None:
    """WEB-6: Loading fictional samples twice neither duplicates nor overwrites user batches."""
    with client(kind) as browser:
        browser.post("/api/batches", json=payload())
        assert browser.post("/api/samples").status_code == 200
        assert browser.post("/api/samples").status_code == 200
        batches = browser.get("/api/batches").json()
        assert len(batches) == 4
        assert sum(batch["sample"] for batch in batches) == 3
        assert browser.get("/api/batches/kraut").json()["name"] == "Garden kraut"
