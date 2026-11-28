"""SQLite persistence for HITL escalation tickets and transparency audit logs."""

from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class HITLStore:
    """Thread-safe SQLite store for HITL review queue and query audit logs."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS hitl_tickets (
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

                CREATE TABLE IF NOT EXISTS audit_logs (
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
                """
            )

    @staticmethod
    def _row_to_ticket(row: sqlite3.Row) -> Dict[str, Any]:
        return {
            "ticket_id": row["ticket_id"],
            "request_id": row["request_id"],
            "query": row["query"],
            "mazhab_filter": row["mazhab_filter"],
            "reasons": json.loads(row["reasons_json"]),
            "priority": row["priority"],
            "confidence_score": row["confidence_score"],
            "draft_answer": row["draft_answer"],
            "cited_doc_ids": json.loads(row["cited_doc_ids_json"]),
            "status": row["status"],
            "reviewer_name": row["reviewer_name"],
            "reviewer_notes": row["reviewer_notes"],
            "approved_mazhab": row["approved_mazhab"],
            "approved_reference": row["approved_reference"],
            "created_at": row["created_at"],
            "reviewed_at": row["reviewed_at"],
        }

    def create_ticket(
        self,
        request_id: str,
        query: str,
        mazhab_filter: str,
        reasons: List[str],
        priority: str,
        confidence_score: float,
        draft_answer: Optional[str] = None,
        cited_doc_ids: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        ticket_id = f"hitl-{uuid.uuid4().hex[:8]}"
        created_at = _utc_now_iso()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO hitl_tickets (
                    ticket_id, request_id, query, mazhab_filter, reasons_json,
                    priority, confidence_score, draft_answer, cited_doc_ids_json,
                    status, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?)
                """,
                (
                    ticket_id,
                    request_id,
                    query,
                    mazhab_filter,
                    json.dumps(reasons),
                    priority,
                    float(confidence_score),
                    draft_answer,
                    json.dumps(cited_doc_ids or []),
                    created_at,
                ),
            )
            row = conn.execute(
                "SELECT * FROM hitl_tickets WHERE ticket_id = ?",
                (ticket_id,),
            ).fetchone()
        return self._row_to_ticket(row)

    def list_tickets(self, status: Optional[str] = None) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            if status:
                rows = conn.execute(
                    "SELECT * FROM hitl_tickets WHERE status = ? ORDER BY created_at DESC",
                    (status,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM hitl_tickets ORDER BY created_at DESC"
                ).fetchall()
        return [self._row_to_ticket(r) for r in rows]

    def get_ticket(self, ticket_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM hitl_tickets WHERE ticket_id = ?",
                (ticket_id,),
            ).fetchone()
        return self._row_to_ticket(row) if row else None

    def review_ticket(
        self,
        ticket_id: str,
        reviewer_name: str,
        decision: str,
        reviewer_notes: str,
        approved_mazhab: Optional[str] = None,
        approved_reference: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        reviewed_at = _utc_now_iso()
        with self._connect() as conn:
            cur = conn.execute(
                """
                UPDATE hitl_tickets
                SET status = ?,
                    reviewer_name = ?,
                    reviewer_notes = ?,
                    approved_mazhab = ?,
                    approved_reference = ?,
                    reviewed_at = ?
                WHERE ticket_id = ?
                """,
                (
                    decision,
                    reviewer_name,
                    reviewer_notes,
                    approved_mazhab,
                    approved_reference,
                    reviewed_at,
                    ticket_id,
                ),
            )
            if cur.rowcount == 0:
                return None
            row = conn.execute(
                "SELECT * FROM hitl_tickets WHERE ticket_id = ?",
                (ticket_id,),
            ).fetchone()
        return self._row_to_ticket(row)

    def log_audit(
        self,
        request_id: str,
        query: str,
        status: str,
        retrieval_mode: str,
        generation_mode: str,
        mazhab_filter: str,
        confidence_score: float,
        cited_doc_ids: List[str],
        hitl_escalated: bool,
        hitl_ticket_id: Optional[str] = None,
    ) -> str:
        log_id = f"log-{uuid.uuid4().hex[:10]}"
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO audit_logs (
                    log_id, request_id, query, status, retrieval_mode, generation_mode,
                    mazhab_filter, confidence_score, cited_doc_ids_json,
                    hitl_escalated, hitl_ticket_id, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    log_id,
                    request_id,
                    query,
                    status,
                    retrieval_mode,
                    generation_mode,
                    mazhab_filter,
                    float(confidence_score),
                    json.dumps(cited_doc_ids),
                    1 if hitl_escalated else 0,
                    hitl_ticket_id,
                    _utc_now_iso(),
                ),
            )
        return log_id
