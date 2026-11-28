"""Functional tests for full audit logging, user mismatch feedback, HITL escalation, & dataset export."""

from __future__ import annotations

import csv
import io
import json
import sqlite3
from pathlib import Path
from fastapi.testclient import TestClient

from src.backend.hitl.store import HITLStore
from src.backend.main import create_app


def _make_client(tmp_path: Path) -> TestClient:
    app = create_app(db_path=tmp_path / "audit_loop.db")
    return TestClient(app)


def test_legacy_sqlite_audit_schema_migrates_idempotently(tmp_path: Path) -> None:
    db_file = tmp_path / "legacy.db"
    conn = sqlite3.connect(str(db_file))
    with conn:
        conn.executescript(
            """
            CREATE TABLE hitl_tickets (
                ticket_id TEXT PRIMARY KEY,
                request_id TEXT NOT NULL,
                query TEXT NOT NULL,
                mazhab_filter TEXT NOT NULL,
                reasons_json TEXT NOT NULL,
                priority TEXT NOT NULL,
                confidence_score REAL NOT NULL,
                draft_answer TEXT,
                cited_doc_ids_json TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                reviewer_name TEXT,
                reviewer_notes TEXT,
                approved_mazhab TEXT,
                approved_reference TEXT,
                created_at TEXT NOT NULL,
                reviewed_at TEXT
            );
            CREATE TABLE audit_logs (
                log_id TEXT PRIMARY KEY,
                request_id TEXT NOT NULL,
                query TEXT NOT NULL,
                status TEXT NOT NULL,
                retrieval_mode TEXT NOT NULL,
                generation_mode TEXT NOT NULL,
                mazhab_filter TEXT NOT NULL,
                confidence_score REAL NOT NULL,
                cited_doc_ids_json TEXT NOT NULL,
                hitl_escalated INTEGER NOT NULL,
                hitl_ticket_id TEXT,
                created_at TEXT NOT NULL
            );
            INSERT INTO audit_logs VALUES (
                'log-legacy1', 'req-legacy1', 'wudhu lama', 'grounded', 'hybrid',
                'grounded_extractive', "Syafi'i", 0.85, '["SAF-001"]', 0, NULL,
                '2026-11-28T00:00:00+00:00'
            );
            """
        )
    conn.close()

    store = HITLStore(db_file)
    logs = store.list_audit_logs()
    assert len(logs) == 1
    assert logs[0]["request_id"] == "req-legacy1"
    assert logs[0]["normalized_tokens"] == []
    assert logs[0]["user_feedback"] is None

    # Idempotent re-init + feedback update on migrated row
    store2 = HITLStore(db_file)
    updated = store2.record_feedback("req-legacy1", verdict="accurate", notes="Tetap akurat")
    assert updated is not None
    assert updated["user_feedback"] == "accurate"
    assert "Tetap akurat" in (updated["feedback_notes"] or "")


def test_all_response_paths_are_audited_with_full_context(tmp_path: Path) -> None:
    client = _make_client(tmp_path)

    r_greet = client.post(
        "/ask",
        json={"query": "assalamualaikum", "mazhab_filter": "Syafi'i", "mode": "hybrid", "top_k": 3},
    ).json()
    r_clarify = client.post(
        "/ask",
        json={"query": "hukum", "mazhab_filter": "Syafi'i", "mode": "hybrid", "top_k": 3},
    ).json()
    r_grounded = client.post(
        "/ask",
        json={"query": "syarat sah shalat", "mazhab_filter": "Syafi'i", "mode": "hybrid", "top_k": 3},
    ).json()
    r_abstain = client.post(
        "/ask",
        json={"query": "syarat sah nikah", "mazhab_filter": "Syafi'i", "mode": "hybrid", "top_k": 3},
    ).json()

    stats = client.get("/audit/stats").json()
    assert stats["total_logs"] == 4
    assert stats["conversational_count"] == 2
    assert stats["grounded_count"] == 1
    assert stats["abstained_count"] == 1
    assert stats["unreviewed_count"] == 4

    logs = client.get("/audit/logs").json()
    by_req = {item["request_id"]: item for item in logs}
    assert r_greet["request_id"] in by_req
    assert r_clarify["request_id"] in by_req
    assert r_grounded["request_id"] in by_req
    assert r_abstain["request_id"] in by_req

    grounded_log = by_req[r_grounded["request_id"]]
    assert "SAF-005" in grounded_log["cited_doc_ids"]
    assert "shalat" in grounded_log["normalized_tokens"]
    assert grounded_log["effective_mazhab_filter"] == "Syafi'i"
    assert grounded_log["answer_text"] and "Safinatun Najah" in grounded_log["answer_text"]


def test_feedback_accurate_and_mismatch_auto_escalates_hitl_and_exports(tmp_path: Path) -> None:
    client = _make_client(tmp_path)

    resp_ok = client.post(
        "/ask",
        json={"query": "wudhu", "mazhab_filter": "Syafi'i", "mode": "hybrid", "top_k": 3},
    ).json()
    resp_bad = client.post(
        "/ask",
        json={"query": "kripto", "mazhab_filter": "Syafi'i", "mode": "hybrid", "top_k": 3},
    ).json()

    # Mark first response accurate
    fb_ok = client.post(
        f"/audit/feedback/{resp_ok['request_id']}",
        json={"verdict": "accurate"},
    )
    assert fb_ok.status_code == 200
    fb_ok_body = fb_ok.json()
    assert fb_ok_body["user_feedback"] == "accurate"
    assert fb_ok_body["hitl_escalated"] is False
    assert fb_ok_body["hitl_ticket_id"] is None

    # Mark second response mismatch -> auto-creates HITL ticket
    fb_bad = client.post(
        f"/audit/feedback/{resp_bad['request_id']}",
        json={
            "verdict": "mismatch",
            "expected_topic": "Pembahasan rujukan tambahan",
            "notes": "Kurang rinci pada definisi komoditas",
        },
    )
    assert fb_bad.status_code == 200
    fb_bad_body = fb_bad.json()
    assert fb_bad_body["user_feedback"] == "mismatch"
    assert fb_bad_body["hitl_escalated"] is True
    ticket_id = fb_bad_body["hitl_ticket_id"]
    assert ticket_id and ticket_id.startswith("hitl-")
    assert "Pembahasan rujukan tambahan" in (fb_bad_body["feedback_notes"] or "")

    # Verify auto-created ticket in HITL queue
    queue = client.get("/hitl/queue", params={"status": "pending"}).json()
    matched = [t for t in queue if t["ticket_id"] == ticket_id]
    assert len(matched) == 1
    assert matched[0]["priority"] == "high"
    assert matched[0]["reasons"] == ["user_reported_mismatch"]
    assert matched[0]["draft_answer"]

    # Stats & filtered queries reflect verdicts accurately
    stats = client.get("/audit/stats").json()
    assert stats["accurate_count"] == 1
    assert stats["mismatch_count"] == 1
    assert stats["unreviewed_count"] == 0

    mismatch_logs = client.get("/audit/logs", params={"feedback": "mismatch"}).json()
    assert [l["request_id"] for l in mismatch_logs] == [resp_bad["request_id"]]

    # Verify JSONL & CSV exports
    jsonl_resp = client.get("/audit/export", params={"format": "jsonl"})
    assert jsonl_resp.status_code == 200
    jsonl_rows = [json.loads(line) for line in jsonl_resp.text.strip().splitlines()]
    assert len(jsonl_rows) == 2

    csv_resp = client.get(
        "/audit/export",
        params={"format": "csv", "only_mismatch": "true"},
    )
    assert csv_resp.status_code == 200
    csv_rows = list(csv.DictReader(io.StringIO(csv_resp.text)))
    assert len(csv_rows) == 1
    assert csv_rows[0]["request_id"] == resp_bad["request_id"]
    assert csv_rows[0]["user_feedback"] == "mismatch"

    # Unknown request_id returns 404 cleanly
    not_found = client.post(
        "/audit/feedback/req-doesnotexist",
        json={"verdict": "accurate"},
    )
    assert not_found.status_code == 404
