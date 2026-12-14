"""End-to-end FastAPI integration tests using isolated temp SQLite DB (Issue #12 / #15)."""

from __future__ import annotations

import json
from pathlib import Path
from fastapi.testclient import TestClient

from src.backend.main import create_app


def _make_client(tmp_path: Path) -> TestClient:
    app = create_app(db_path=tmp_path / "hitl_test.db")
    return TestClient(app)


def _login_headers(client: TestClient, email: str, password: str) -> dict[str, str]:
    res = client.post("/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200
    return {"Authorization": f"Bearer {res.json()['token']}"}


def test_health_and_corpus_stats(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert health.json()["corpus_documents"] == 396

    stats = client.get("/corpus/stats")
    assert stats.status_code == 200
    assert stats.json()["corpus_source"] == "curated"
    assert stats.json()["by_mazhab"]["Syafi'i"] == 169
    assert stats.json()["by_mazhab"]["Fatwa MUI"] == 227

    corpus_list = client.get("/corpus/list")
    assert corpus_list.status_code == 200
    corpus_data = corpus_list.json()
    assert len(corpus_data) == 396
    assert len(corpus_data[0]["matan_ar"].strip()) > 0


def test_ask_syarat_sah_solat_natural_prose_and_streaming(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    resp = client.post(
        "/ask",
        json={"query": "syarat sah solat", "mazhab_filter": "Syafi'i", "mode": "hybrid", "top_k": 3},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "grounded"
    assert body["citations"][0]["doc_id"] == "SAF-005"
    assert "----" not in body["answer"]
    assert "—" not in body["answer"]

    with client.stream(
        "POST",
        "/ask/stream",
        json={"query": "syarat sah solat", "mazhab_filter": "Syafi'i", "mode": "hybrid", "top_k": 3},
    ) as stream_resp:
        assert stream_resp.status_code == 200
        events = [line for line in stream_resp.iter_lines() if line.startswith("data: ")]
    assert len(events) >= 3
    done_ev = json.loads(events[-1][6:])
    assert done_ev["type"] == "done"
    assert done_ev["payload"]["citations"][0]["doc_id"] == "SAF-005"


def test_conversational_greeting_no_hitl_ticket(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    resp = client.post(
        "/ask",
        json={"query": "assalamualaikum", "mazhab_filter": "Syafi'i", "mode": "hybrid", "top_k": 3},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "conversational"
    assert body["ethics_audit"]["hitl_escalated"] is False
    pakar_headers = _login_headers(client, "pakar@wafiq.ai", "pakar123")
    assert client.get("/hitl/queue", headers=pakar_headers).json() == []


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
    assert len(body["citations"][0]["matan_ar"].strip()) > 0

    first_doc_id = body["citations"][0]["doc_id"]
    cit_resp = client.get(f"/citations/{first_doc_id}")
    assert cit_resp.status_code == 200
    assert cit_resp.json()["doc_id"] == first_doc_id


def test_ask_dual_source_syafii_and_fatwa_mui_synthesis(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    resp = client.post(
        "/ask",
        json={
            "query": "Bagaimana hukum air untuk bersuci dan air daur ulang untuk berwudhu menurut Fathul Qorib dan Fatwa MUI?",
            "mazhab_filter": "Semua",
            "mode": "hybrid",
            "top_k": 4,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "grounded"
    assert body["is_multi_mazhab"] is True
    assert {"Syafi'i", "Fatwa MUI"}.issubset(set(body["mazhab_detected"]))
    assert body["ethics_audit"]["mazhab_attribution_ok"] is True
    assert "**1. Jawaban**" in body["answer"]
    assert "**2. Sumber Referensi**" in body["answer"]
    assert "Sejalan dengan kaidah tersebut, menurut **Fatwa MUI**" in body["answer"]
    assert "/pustaka?doc=MUI-02-2010" in body["answer"]
    assert "Catatan WAFIQ:" in body["answer"]


def test_unsupported_mazhab_scope_abstains_cleanly(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    resp = client.post(
        "/ask",
        json={
            "query": "Apa hukum menyentuh kulit non-mahram menurut mazhab Hanafi?",
            "mazhab_filter": "Semua",
            "mode": "hybrid",
            "top_k": 3,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "abstained_escalated"
    assert body["ethics_audit"]["abstained"] is True
    assert body["ethics_audit"]["hitl_escalated"] is True
    assert "unsupported_mazhab_scope" in body["ethics_audit"]["hitl_reasons"]
    assert "Mazhab Hanafi" in body["answer"]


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

    pakar_headers = _login_headers(client, "pakar@wafiq.ai", "pakar123")
    queue_resp = client.get("/hitl/queue", headers=pakar_headers, params={"status": "pending"})
    assert queue_resp.status_code == 200
    tickets = queue_resp.json()
    assert any(t["ticket_id"] == ticket_id for t in tickets)

    review_resp = client.post(
        f"/hitl/review/{ticket_id}",
        headers=pakar_headers,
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


def test_admin_key_protects_hitl_and_audit_while_public_ask_stays_open(tmp_path: Path) -> None:
    app = create_app(db_path=tmp_path / "hitl_locked.db", admin_key="wafiq-secret-key")
    client = TestClient(app)

    # Public routes must work without any login or admin header
    assert client.get("/health").status_code == 200
    ask_resp = client.post(
        "/ask",
        json={"query": "rokok", "mazhab_filter": "Semua", "mode": "hybrid", "top_k": 3},
    )
    assert ask_resp.status_code == 200
    req_id = ask_resp.json()["request_id"]
    assert (
        client.post(
            f"/audit/feedback/{req_id}",
            json={"verdict": "mismatch", "notes": "Belum ada"},
        ).status_code
        == 200
    )

    # Protected admin endpoints must reject unauthenticated callers
    for protected_call in (
        lambda: client.get("/hitl/queue"),
        lambda: client.get("/audit/logs"),
        lambda: client.get("/audit/stats"),
        lambda: client.get("/audit/export"),
        lambda: client.get("/admin/system"),
        lambda: client.post("/admin/verify"),
    ):
        assert protected_call().status_code == 401

    # Valid admin key grants access + top corpus gaps & system stats
    headers = {"X-Admin-Key": "wafiq-secret-key"}
    verify_res = client.post("/admin/verify", headers=headers)
    assert verify_res.status_code == 200
    assert verify_res.json() == {"authenticated": True, "auth_required": True}

    sys_res = client.get("/admin/system", headers=headers)
    assert sys_res.status_code == 200
    sys_body = sys_res.json()
    assert sys_body["corpus"]["total_documents"] == 396
    assert any(g["query"] == "rokok" for g in sys_body["top_gaps"])

    queue_res = client.get("/hitl/queue", headers=headers)
    assert queue_res.status_code == 200
    assert len(queue_res.json()) >= 1
