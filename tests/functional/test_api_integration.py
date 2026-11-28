"""End-to-end FastAPI integration tests using isolated temp SQLite DB (Issue #12 / #15)."""

from __future__ import annotations

from pathlib import Path
from fastapi.testclient import TestClient

from src.backend.main import create_app


def _make_client(tmp_path: Path) -> TestClient:
    app = create_app(db_path=tmp_path / "hitl_test.db")
    return TestClient(app)


def test_health_and_corpus_stats(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert health.json()["corpus_documents"] == 28

    stats = client.get("/corpus/stats")
    assert stats.status_code == 200
    assert stats.json()["corpus_source"] == "curated"
    assert stats.json()["by_mazhab"]["Syafi'i"] == 15


def test_ask_syafii_grounded_and_fetch_citation(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    resp = client.post(
        "/ask",
        json={
            "query": "Sebutkan rukun shalat dalam kitab Safinatun Najah mazhab Syafi'i",
            "mazhab_filter": "Syafi'i",
            "mode": "hybrid",
            "top_k": 3,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "grounded"
    assert "Syafi'i" in body["mazhab_detected"]
    assert body["ethics_audit"]["citations_verified"] is True
    assert body["ethics_audit"]["mazhab_attribution_ok"] is True
    assert len(body["citations"]) >= 1
    assert "Rasulullah SAW" in body["citations"][0]["sanad_chain"]
    assert len(body["citations"][0]["primary_dalil"]) > 0

    first_doc_id = body["citations"][0]["doc_id"]
    cit_resp = client.get(f"/citations/{first_doc_id}")
    assert cit_resp.status_code == 200
    assert cit_resp.json()["doc_id"] == first_doc_id


def test_ask_four_mazhabs_comparative_attribution(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    resp = client.post(
        "/ask",
        json={
            "query": "Bagaimana hukum bersentuhan kulit laki-laki dan perempuan non-mahram?",
            "mazhab_filter": "Semua",
            "mode": "hybrid",
            "top_k": 4,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "grounded"
    assert body["is_multi_mazhab"] is True
    assert set(body["mazhab_detected"]) == {"Syafi'i", "Hanafi", "Maliki", "Hanbali"}
    assert body["ethics_audit"]["mazhab_attribution_ok"] is True


def test_out_of_domain_abstains_escalates_and_reviews_hitl(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    resp = client.post(
        "/ask",
        json={
            "query": "Bagaimana resep membuat nasi goreng spesial dan rumus fisika kuantum?",
            "mazhab_filter": "Syafi'i",
            "mode": "hybrid",
            "top_k": 3,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "abstained_escalated"
    assert body["ethics_audit"]["abstained"] is True
    assert body["ethics_audit"]["hitl_escalated"] is True
    ticket_id = body["ethics_audit"]["hitl_ticket_id"]
    assert ticket_id is not None

    queue_resp = client.get("/hitl/queue", params={"status": "pending"})
    assert queue_resp.status_code == 200
    tickets = queue_resp.json()
    assert any(t["ticket_id"] == ticket_id for t in tickets)

    review_resp = client.post(
        f"/hitl/review/{ticket_id}",
        json={
            "reviewer_name": "Rizki Maulana (Role 1)",
            "decision": "rejected",
            "reviewer_notes": "Pertanyaan di luar ranah fikih.",
            "approved_mazhab": "N/A",
            "approved_reference": "Out of scope",
        },
    )
    assert review_resp.status_code == 200
    reviewed = review_resp.json()
    assert reviewed["status"] == "rejected"
    assert reviewed["reviewer_name"] == "Rizki Maulana (Role 1)"
    assert reviewed["reviewed_at"] is not None
