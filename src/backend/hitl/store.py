"""Persistent HITL & audit log storage supporting SQLite (local/tmp) and Neon Postgres."""

from __future__ import annotations

import json
import os
import sqlite3
import tempfile
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, List, Mapping, Optional

AUDIT_EXTRA_COLUMNS = (
    ("answer_text", "TEXT"),
    ("normalized_tokens_json", "TEXT NOT NULL DEFAULT '[]'"),
    ("effective_mazhab_filter", "TEXT"),
    ("user_feedback", "TEXT"),
    ("feedback_notes", "TEXT"),
    ("feedback_at", "TEXT"),
)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class HITLStore:
    """Thread-safe store for HITL review queue, full query audit logs, and user feedback."""

    def __init__(
        self,
        db_path: str | Path | None = None,
        database_url: Optional[str] = None,
    ) -> None:
        pg_candidate = (
            database_url
            or (os.getenv("POSTGRES_URL") if db_path is None else None)
            or (os.getenv("DATABASE_URL") if db_path is None else None)
        )
        self.database_url: Optional[str] = (
            pg_candidate.strip()
            if pg_candidate and pg_candidate.strip().startswith(("postgres://", "postgresql://"))
            else None
        )
        self._use_postgres = bool(self.database_url)
        if db_path is not None:
            self.db_path = Path(db_path)
        else:
            self.db_path = Path(tempfile.gettempdir()) / "wasilah_hitl.db"

        if not self._use_postgres:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _q(self, sql: str) -> str:
        return sql.replace("?", "%s") if self._use_postgres else sql

    @contextmanager
    def _connect(self) -> Iterator[Any]:
        if self._use_postgres:
            import psycopg
            from psycopg.rows import dict_row

            conn = psycopg.connect(self.database_url, row_factory=dict_row)
            try:
                with conn:
                    yield conn
            finally:
                conn.close()
        else:
            conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
            conn.row_factory = sqlite3.Row
            try:
                with conn:
                    yield conn
            finally:
                conn.close()

    def _init_schema(self) -> None:
        ddl_statements = (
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
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS audit_logs (
                log_id TEXT PRIMARY KEY,
                request_id TEXT NOT NULL,
                query TEXT NOT NULL,
                status TEXT NOT NULL,
                retrieval_mode TEXT NOT NULL,
                generation_mode TEXT NOT NULL,
                mazhab_filter TEXT NOT NULL,
                effective_mazhab_filter TEXT,
                confidence_score REAL NOT NULL,
                cited_doc_ids_json TEXT NOT NULL,
                normalized_tokens_json TEXT NOT NULL DEFAULT '[]',
                answer_text TEXT,
                hitl_escalated INTEGER NOT NULL,
                hitl_ticket_id TEXT,
                user_feedback TEXT,
                feedback_notes TEXT,
                created_at TEXT NOT NULL,
                feedback_at TEXT
            )
            """,
        )
        with self._connect() as conn:
            for stmt in ddl_statements:
                conn.execute(stmt)

            if self._use_postgres:
                for col_name, col_ddl in AUDIT_EXTRA_COLUMNS:
                    conn.execute(
                        f"ALTER TABLE audit_logs ADD COLUMN IF NOT EXISTS {col_name} {col_ddl}"
                    )
            else:
                existing_cols = {
                    row["name"]
                    for row in conn.execute("PRAGMA table_info(audit_logs)").fetchall()
                }
                for col_name, col_ddl in AUDIT_EXTRA_COLUMNS:
                    if col_name not in existing_cols:
                        conn.execute(f"ALTER TABLE audit_logs ADD COLUMN {col_name} {col_ddl}")

    @staticmethod
    def _row_to_ticket(row: Mapping[str, Any]) -> Dict[str, Any]:
        return {
            "ticket_id": row["ticket_id"],
            "request_id": row["request_id"],
            "query": row["query"],
            "mazhab_filter": row["mazhab_filter"],
            "reasons": json.loads(row["reasons_json"]),
            "priority": row["priority"],
            "confidence_score": float(row["confidence_score"]),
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

    @staticmethod
    def _row_to_audit_log(row: Mapping[str, Any]) -> Dict[str, Any]:
        return {
            "log_id": row["log_id"],
            "request_id": row["request_id"],
            "query": row["query"],
            "status": row["status"],
            "retrieval_mode": row["retrieval_mode"],
            "generation_mode": row["generation_mode"],
            "mazhab_filter": row["mazhab_filter"],
            "effective_mazhab_filter": row["effective_mazhab_filter"],
            "confidence_score": float(row["confidence_score"]),
            "cited_doc_ids": json.loads(row["cited_doc_ids_json"] or "[]"),
            "normalized_tokens": json.loads(row["normalized_tokens_json"] or "[]"),
            "answer_text": row["answer_text"],
            "hitl_escalated": bool(row["hitl_escalated"]),
            "hitl_ticket_id": row["hitl_ticket_id"],
            "user_feedback": row["user_feedback"],
            "feedback_notes": row["feedback_notes"],
            "created_at": row["created_at"],
            "feedback_at": row["feedback_at"],
        }

    def _insert_ticket_row(
        self,
        conn: Any,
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
        conn.execute(
            self._q(
                """
                INSERT INTO hitl_tickets (
                    ticket_id, request_id, query, mazhab_filter, reasons_json,
                    priority, confidence_score, draft_answer, cited_doc_ids_json,
                    status, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?)
                """
            ),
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
            self._q("SELECT * FROM hitl_tickets WHERE ticket_id = ?"),
            (ticket_id,),
        ).fetchone()
        return self._row_to_ticket(row)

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
        with self._connect() as conn:
            return self._insert_ticket_row(
                conn=conn,
                request_id=request_id,
                query=query,
                mazhab_filter=mazhab_filter,
                reasons=reasons,
                priority=priority,
                confidence_score=confidence_score,
                draft_answer=draft_answer,
                cited_doc_ids=cited_doc_ids,
            )

    def list_tickets(self, status: Optional[str] = None) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            if status:
                rows = conn.execute(
                    self._q(
                        "SELECT * FROM hitl_tickets WHERE status = ? ORDER BY created_at DESC"
                    ),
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
                self._q("SELECT * FROM hitl_tickets WHERE ticket_id = ?"),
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
                self._q(
                    """
                    UPDATE hitl_tickets
                    SET status = ?,
                        reviewer_name = ?,
                        reviewer_notes = ?,
                        approved_mazhab = ?,
                        approved_reference = ?,
                        reviewed_at = ?
                    WHERE ticket_id = ?
                    """
                ),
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
                self._q("SELECT * FROM hitl_tickets WHERE ticket_id = ?"),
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
        answer_text: Optional[str] = None,
        normalized_tokens: Optional[List[str]] = None,
        effective_mazhab_filter: Optional[str] = None,
    ) -> str:
        log_id = f"log-{uuid.uuid4().hex[:10]}"
        with self._connect() as conn:
            conn.execute(
                self._q(
                    """
                    INSERT INTO audit_logs (
                        log_id, request_id, query, status, retrieval_mode, generation_mode,
                        mazhab_filter, effective_mazhab_filter, confidence_score,
                        cited_doc_ids_json, normalized_tokens_json, answer_text,
                        hitl_escalated, hitl_ticket_id, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """
                ),
                (
                    log_id,
                    request_id,
                    query,
                    status,
                    retrieval_mode,
                    generation_mode,
                    mazhab_filter,
                    effective_mazhab_filter or mazhab_filter,
                    float(confidence_score),
                    json.dumps(cited_doc_ids, ensure_ascii=False),
                    json.dumps(normalized_tokens or [], ensure_ascii=False),
                    answer_text,
                    1 if hitl_escalated else 0,
                    hitl_ticket_id,
                    _utc_now_iso(),
                ),
            )
        return log_id

    def get_audit_log_by_request_id(self, request_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                self._q("SELECT * FROM audit_logs WHERE request_id = ?"),
                (request_id,),
            ).fetchone()
        return self._row_to_audit_log(row) if row else None

    def list_audit_logs(
        self,
        status: Optional[str] = None,
        feedback: Optional[str] = None,
        max_confidence: Optional[float] = None,
        limit: int = 200,
    ) -> List[Dict[str, Any]]:
        conditions: List[str] = []
        params: List[Any] = []

        if status:
            conditions.append("status = ?")
            params.append(status)
        if feedback == "unreviewed":
            conditions.append("user_feedback IS NULL")
        elif feedback in ("accurate", "mismatch"):
            conditions.append("user_feedback = ?")
            params.append(feedback)
        if max_confidence is not None:
            conditions.append("confidence_score <= ? AND status != 'conversational'")
            params.append(float(max_confidence))

        where_sql = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        sql = f"SELECT * FROM audit_logs {where_sql} ORDER BY created_at DESC LIMIT ?"
        params.append(int(limit))

        with self._connect() as conn:
            rows = conn.execute(self._q(sql), tuple(params)).fetchall()
        return [self._row_to_audit_log(r) for r in rows]

    def record_feedback(
        self,
        request_id: str,
        verdict: str,
        notes: Optional[str] = None,
        expected_topic: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        feedback_at = _utc_now_iso()
        parts: List[str] = []
        if expected_topic and expected_topic.strip():
            parts.append(f"Topik diharapkan: {expected_topic.strip()}")
        if notes and notes.strip():
            parts.append(f"Catatan: {notes.strip()}")
        combined_notes = " | ".join(parts) if parts else None

        with self._connect() as conn:
            row = conn.execute(
                self._q("SELECT * FROM audit_logs WHERE request_id = ?"),
                (request_id,),
            ).fetchone()
            if not row:
                return None

            ticket_id = row["hitl_ticket_id"]
            escalated = bool(row["hitl_escalated"])
            if verdict == "mismatch" and not ticket_id:
                cited_ids = json.loads(row["cited_doc_ids_json"] or "[]")
                ticket = self._insert_ticket_row(
                    conn=conn,
                    request_id=request_id,
                    query=row["query"],
                    mazhab_filter=row["effective_mazhab_filter"] or row["mazhab_filter"],
                    reasons=["user_reported_mismatch"],
                    priority="high",
                    confidence_score=float(row["confidence_score"]),
                    draft_answer=row["answer_text"],
                    cited_doc_ids=cited_ids,
                )
                ticket_id = ticket["ticket_id"]
                escalated = True

            conn.execute(
                self._q(
                    """
                    UPDATE audit_logs
                    SET user_feedback = ?,
                        feedback_notes = ?,
                        feedback_at = ?,
                        hitl_escalated = ?,
                        hitl_ticket_id = ?
                    WHERE request_id = ?
                    """
                ),
                (
                    verdict,
                    combined_notes,
                    feedback_at,
                    1 if escalated else 0,
                    ticket_id,
                    request_id,
                ),
            )
            updated = conn.execute(
                self._q("SELECT * FROM audit_logs WHERE request_id = ?"),
                (request_id,),
            ).fetchone()
        return self._row_to_audit_log(updated)

    def audit_summary_stats(self) -> Dict[str, int]:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT
                    COUNT(*) AS total_logs,
                    COALESCE(SUM(CASE WHEN status = 'grounded' THEN 1 ELSE 0 END), 0) AS grounded_count,
                    COALESCE(SUM(CASE WHEN status = 'abstained_escalated' THEN 1 ELSE 0 END), 0) AS abstained_count,
                    COALESCE(SUM(CASE WHEN status = 'conversational' THEN 1 ELSE 0 END), 0) AS conversational_count,
                    COALESCE(SUM(CASE WHEN user_feedback = 'accurate' THEN 1 ELSE 0 END), 0) AS accurate_count,
                    COALESCE(SUM(CASE WHEN user_feedback = 'mismatch' THEN 1 ELSE 0 END), 0) AS mismatch_count,
                    COALESCE(SUM(CASE WHEN user_feedback IS NULL THEN 1 ELSE 0 END), 0) AS unreviewed_count,
                    COALESCE(SUM(CASE WHEN status != 'conversational' AND confidence_score < 0.65 THEN 1 ELSE 0 END), 0) AS low_confidence_count
                FROM audit_logs
                """
            ).fetchone()
        return {
            "total_logs": int(row["total_logs"]),
            "grounded_count": int(row["grounded_count"]),
            "abstained_count": int(row["abstained_count"]),
            "conversational_count": int(row["conversational_count"]),
            "accurate_count": int(row["accurate_count"]),
            "mismatch_count": int(row["mismatch_count"]),
            "unreviewed_count": int(row["unreviewed_count"]),
            "low_confidence_count": int(row["low_confidence_count"]),
        }

    def top_corpus_gaps(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Aggregate recurring Tawaqquf, mismatch, or <65% queries to guide corpus updates."""
        with self._connect() as conn:
            rows = conn.execute(
                self._q(
                    """
                    SELECT query, status, confidence_score, user_feedback, created_at
                    FROM audit_logs
                    WHERE status != 'conversational'
                      AND (
                        status = 'abstained_escalated'
                        OR confidence_score < 0.65
                        OR user_feedback = 'mismatch'
                      )
                    ORDER BY created_at DESC
                    LIMIT 500
                    """
                )
            ).fetchall()

        buckets: Dict[str, Dict[str, Any]] = {}
        for row in rows:
            raw_q = str(row["query"] or "").strip()
            key = " ".join(raw_q.lower().split())
            if not key:
                continue
            entry = buckets.get(key)
            score = float(row["confidence_score"] or 0.0)
            if entry is None:
                buckets[key] = {
                    "query": raw_q,
                    "hits": 1,
                    "confidence_sum": score,
                    "latest_status": row["status"],
                    "has_mismatch": row["user_feedback"] == "mismatch",
                    "last_seen": row["created_at"],
                }
            else:
                entry["hits"] += 1
                entry["confidence_sum"] += score
                if row["user_feedback"] == "mismatch":
                    entry["has_mismatch"] = True

        ranked = sorted(
            buckets.values(),
            key=lambda item: (item["hits"], 1 if item["has_mismatch"] else 0, item["last_seen"]),
            reverse=True,
        )[:limit]
        return [
            {
                "query": item["query"],
                "hits": item["hits"],
                "avg_confidence": round(item["confidence_sum"] / item["hits"], 4),
                "latest_status": item["latest_status"],
                "has_mismatch": item["has_mismatch"],
                "last_seen": item["last_seen"],
            }
            for item in ranked
        ]
