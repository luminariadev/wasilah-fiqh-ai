"""Integration tests for 3-role RBAC, DB-backed chat history, strict auth, and .npz cache."""

from __future__ import annotations

from pathlib import Path
from fastapi.testclient import TestClient

from src.backend.hitl.store import HITLStore
from src.backend.main import create_app
from src.backend.retrieval.hybrid_retriever import HybridRetriever


def _make_client(tmp_path: Path) -> TestClient:
    app = create_app(db_path=tmp_path / "wafiq_auth.db")
    return TestClient(app)


def test_user_register_login_and_db_chat_history_vs_guest(tmp_path: Path) -> None:
    client = _make_client(tmp_path)

    # Guest asks a question -> no session_id persisted (Amanah Privasi)
    guest_res = client.post(
        "/ask",
        json={"query": "apa saja rukun wudhu", "mazhab_filter": "Syafi'i", "mode": "hybrid", "top_k": 3},
    )
    assert guest_res.status_code == 200
    assert guest_res.json()["session_id"] is None
    assert client.get("/chats").status_code == 401

    # Register user
    reg = client.post(
        "/auth/register",
        json={"name": "Ahmad User", "email": "ahmad@example.com", "password": "secret123"},
    )
    assert reg.status_code == 200
    reg_body = reg.json()
    assert reg_body["user"]["role"] == "user"
    user_headers = {"Authorization": f"Bearer {reg_body['token']}"}

    # Duplicate email rejected
    dup = client.post(
        "/auth/register",
        json={"name": "Ahmad 2", "email": "ahmad@example.com", "password": "secret123"},
    )
    assert dup.status_code == 409

    # Logged-in user asks -> saved to DB chat_sessions & chat_messages
    ask1 = client.post(
        "/ask",
        headers=user_headers,
        json={"query": "syarat sah wudhu", "mazhab_filter": "Syafi'i", "mode": "hybrid", "top_k": 3},
    )
    assert ask1.status_code == 200
    sid = ask1.json()["session_id"]
    assert sid and sid.startswith("chat-")

    # Follow-up in same session appends messages
    ask2 = client.post(
        "/ask",
        headers=user_headers,
        json={
            "query": "pembatal wudhu",
            "mazhab_filter": "Syafi'i",
            "mode": "hybrid",
            "top_k": 3,
            "session_id": sid,
        },
    )
    assert ask2.status_code == 200
    assert ask2.json()["session_id"] == sid

    sessions = client.get("/chats", headers=user_headers)
    assert sessions.status_code == 200
    assert len(sessions.json()) == 1

    detail = client.get(f"/chats/{sid}", headers=user_headers)
    assert detail.status_code == 200
    assert len(detail.json()["messages"]) == 4

    # Pin & delete session
    pinned = client.patch(f"/chats/{sid}", headers=user_headers, json={"is_pinned": True})
    assert pinned.status_code == 200
    assert pinned.json()["is_pinned"] is True

    deleted = client.delete(f"/chats/{sid}", headers=user_headers)
    assert deleted.status_code == 200
    assert client.get("/chats", headers=user_headers).json() == []

    # Logout invalidates token
    assert client.post("/auth/logout", headers=user_headers).status_code == 200
    assert client.get("/auth/me", headers=user_headers).status_code == 401


def test_rbac_strict_protection_and_role_isolation(tmp_path: Path) -> None:
    client = _make_client(tmp_path)

    # Unauthenticated calls MUST be rejected with 401 even when WAFIQ_ADMIN_KEY is empty
    for call in (
        lambda: client.get("/hitl/queue"),
        lambda: client.get("/audit/logs"),
        lambda: client.get("/audit/stats"),
        lambda: client.get("/audit/export"),
        lambda: client.get("/admin/system"),
        lambda: client.post("/admin/verify"),
        lambda: client.get("/admin/users"),
    ):
        assert call().status_code == 401

    # Seeded Admin & Pakar login
    admin_login = client.post(
        "/auth/login",
        json={"email": "admin@wafiq.ai", "password": "admin123"},
    )
    assert admin_login.status_code == 200
    assert admin_login.json()["user"]["role"] == "admin"
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['token']}"}

    pakar_login = client.post(
        "/auth/login",
        json={"email": "pakar@wafiq.ai", "password": "pakar123"},
    )
    assert pakar_login.status_code == 200
    assert pakar_login.json()["user"]["role"] == "pakar"
    pakar_headers = {"Authorization": f"Bearer {pakar_login.json()['token']}"}

    # Regular user cannot access Pakar or Admin routes
    reg = client.post(
        "/auth/register",
        json={"name": "User Biasa", "email": "biasa@example.com", "password": "password123"},
    )
    user_headers = {"Authorization": f"Bearer {reg.json()['token']}"}
    assert client.get("/hitl/queue", headers=user_headers).status_code == 403
    assert client.get("/admin/users", headers=user_headers).status_code == 403
    assert client.get("/audit/logs", headers=user_headers).status_code == 403

    # Trigger an OOD question to create a HITL ticket
    ood = client.post(
        "/ask",
        json={"query": "resep nasi goreng spesial pedas", "mazhab_filter": "Semua", "mode": "hybrid", "top_k": 3},
    )
    ticket_id = ood.json()["ethics_audit"]["hitl_ticket_id"]
    assert ticket_id

    # Pakar CAN read HITL queue & review ticket, CANNOT manage users or read admin audit logs
    assert client.get("/hitl/queue", headers=pakar_headers).status_code == 200
    rev = client.post(
        f"/hitl/review/{ticket_id}",
        headers=pakar_headers,
        json={
            "reviewer_name": "Pakar Fikih WAFIQ",
            "decision": "rejected",
            "reviewer_notes": "Di luar ruang lingkup kajian fikih.",
        },
    )
    assert rev.status_code == 200
    assert rev.json()["status"] == "rejected"
    assert client.get("/admin/users", headers=pakar_headers).status_code == 403
    assert client.get("/audit/logs", headers=pakar_headers).status_code == 403

    # Admin CAN create, update, demote/revoke sessions, deactivate, and delete accounts
    created = client.post(
        "/admin/users",
        headers=admin_headers,
        json={
            "name": "Ustadz Baru",
            "email": "ustadz.baru@wafiq.ai",
            "password": "pakarpassword",
            "role": "pakar",
        },
    )
    assert created.status_code == 200
    new_uid = created.json()["user_id"]

    new_login = client.post(
        "/auth/login",
        json={"email": "ustadz.baru@wafiq.ai", "password": "pakarpassword"},
    )
    assert new_login.status_code == 200
    new_headers = {"Authorization": f"Bearer {new_login.json()['token']}"}
    assert client.get("/hitl/queue", headers=new_headers).status_code == 200

    # Changing role immediately invalidates existing token so demoted user must re-login
    demoted = client.patch(
        f"/admin/users/{new_uid}",
        headers=admin_headers,
        json={"role": "user"},
    )
    assert demoted.status_code == 200
    assert client.get("/hitl/queue", headers=new_headers).status_code == 401

    updated = client.patch(
        f"/admin/users/{new_uid}",
        headers=admin_headers,
        json={"name": "Ustadz Baru Updated", "email": "ustadz.updated@wafiq.ai", "is_active": False},
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Ustadz Baru Updated"
    assert updated.json()["is_active"] is False

    # Updating to an existing email is rejected
    dup_update = client.patch(
        f"/admin/users/{new_uid}",
        headers=admin_headers,
        json={"email": "pakar@wafiq.ai"},
    )
    assert dup_update.status_code == 400

    # Deactivated account cannot login
    fail_login = client.post(
        "/auth/login",
        json={"email": "ustadz.updated@wafiq.ai", "password": "pakarpassword"},
    )
    assert fail_login.status_code == 401

    assert client.delete(f"/admin/users/{new_uid}", headers=admin_headers).status_code == 200
    assert client.delete(
        f"/admin/users/{admin_login.json()['user']['user_id']}", headers=admin_headers
    ).status_code == 400


def test_vercel_production_skips_weak_default_seeds_and_npz_cache(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.delenv("DEFAULT_ADMIN_PASSWORD", raising=False)
    monkeypatch.delenv("DEFAULT_PAKAR_PASSWORD", raising=False)
    store = HITLStore(db_path=tmp_path / "prod_no_weak.db")
    assert store.list_users() == []

    # Verify .npz vector cache saves & reloads identically via SHA-256 corpus_hash
    art_path = tmp_path / "wafiq_dense_vectors.npz"
    r1 = HybridRetriever(artifact_path=art_path, auto_save_artifact=True)
    # Remove VERCEL=1 briefly for save test
    monkeypatch.delenv("VERCEL", raising=False)
    r1 = HybridRetriever(artifact_path=art_path, auto_save_artifact=True)
    assert art_path.exists()
    r2 = HybridRetriever(artifact_path=art_path, auto_save_artifact=True)
    assert r2.vector_source == "artifact_npz"
    assert r2.corpus_hash == r1.corpus_hash
    hits = r2.retrieve("syarat sah wudhu", top_k=3, mode="hybrid", mazhab_filter="Syafi'i")
    assert hits and hits[0].doc_id == "SAF-018"


def test_hitl_reviewed_answer_reused_without_re_escalation(tmp_path: Path) -> None:
    client = _make_client(tmp_path)

    # 1. User asks out-of-corpus question -> abstains and creates 1 pending HITL ticket
    q1 = "Apa hukum shalat di stasiun luar angkasa ISS saat mengorbit bumi?"
    first = client.post(
        "/ask",
        json={"query": q1, "mazhab_filter": "Semua", "mode": "hybrid", "top_k": 3},
    )
    assert first.status_code == 200
    first_body = first.json()
    assert first_body["status"] == "abstained_escalated"
    ticket_id = first_body["ethics_audit"]["hitl_ticket_id"]
    assert ticket_id

    # Asking exact same question while still pending reuses existing pending ticket (no spam)
    retry = client.post(
        "/ask",
        json={"query": q1, "mazhab_filter": "Semua", "mode": "hybrid", "top_k": 3},
    )
    assert retry.json()["ethics_audit"]["hitl_ticket_id"] == ticket_id

    # 2. Pakar logs in and answers the ticket
    pakar_login = client.post(
        "/auth/login",
        json={"email": "pakar@wafiq.ai", "password": "pakar123"},
    )
    pakar_headers = {"Authorization": f"Bearer {pakar_login.json()['token']}"}
    review = client.post(
        f"/hitl/review/{ticket_id}",
        headers=pakar_headers,
        json={
            "reviewer_name": "Pakar Fikih WAFIQ",
            "decision": "corrected",
            "approved_mazhab": "Syafi'i & Fatwa MUI",
            "approved_reference": "Pedoman Ibadah di Luar Angkasa (JAKIM / Kajian Fikih Kontemporer)",
            "reviewer_notes": "Astronot Muslim tetap wajib melaksanakan shalat lima waktu dengan mengikuti waktu tempat peluncuran dan menghadap arah bumi semampunya.",
        },
    )
    assert review.status_code == 200
    assert review.json()["status"] == "corrected"

    # 3. User asks the same question again (different casing/punctuation) -> answered directly, NO new HITL ticket
    second = client.post(
        "/ask",
        json={
            "query": "apa hukum shalat di stasiun luar angkasa iss saat mengorbit bumi",
            "mazhab_filter": "Semua",
            "mode": "hybrid",
            "top_k": 3,
        },
    )
    assert second.status_code == 200
    second_body = second.json()
    assert second_body["status"] == "grounded"
    assert second_body["generation_mode"] == "hitl_expert_verified"
    assert second_body["ethics_audit"]["hitl_escalated"] is False
    assert second_body["ethics_audit"]["hitl_ticket_id"] is None
    assert "Astronot Muslim tetap wajib melaksanakan shalat lima waktu" in second_body["answer"]
    assert "Pakar Fikih WAFIQ" in second_body["answer"]

    # Queue still contains ONLY the original reviewed ticket (zero new pending tickets)
    queue = client.get("/hitl/queue", headers=pakar_headers).json()
    assert len(queue) == 1
    assert queue[0]["ticket_id"] == ticket_id
