"""Persistent HITL, RBAC user/auth session, audit log, & DB chat history store."""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
import os
import re
import secrets
import sqlite3
import tempfile
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, List, Mapping, Optional, Set

logger = logging.getLogger(__name__)

AUDIT_EXTRA_COLUMNS = (
    ("answer_text", "TEXT"),
    ("normalized_tokens_json", "TEXT NOT NULL DEFAULT '[]'"),
    ("effective_mazhab_filter", "TEXT"),
    ("user_feedback", "TEXT"),
    ("feedback_notes", "TEXT"),
    ("feedback_at", "TEXT"),
    ("user_id", "TEXT"),
)

HITL_EXTRA_COLUMNS = (
    ("reviewer_id", "TEXT"),
)

PBKDF2_ITERATIONS = 180_000
SESSION_TTL_DAYS = 14
_WEAK_DEV_PASSWORDS = {"admin123", "pakar123", "123456", "password"}

_HITL_NON_WORD_RE = re.compile(r"[^\w\s]", re.UNICODE)
_HITL_STOPWORDS: Set[str] = {
    "apa", "apakah", "bagaimana", "gimana", "boleh", "bolehkah", "bisa", "bisakah",
    "yang", "yg", "di", "ke", "dari", "dan", "atau", "dengan", "dgn", "untuk", "utk",
    "pada", "dalam", "dlm", "itu", "ini", "saya", "aku", "kita", "kami", "nya", "ya",
    "kah", "dong", "tolong", "jelaskan", "sebutkan", "menurut", "tentang", "soal",
    "hukum", "hukumnya", "mohon", "tanya", "nanya", "mau", "ingin",
}


def _normalize_hitl_query(text: str) -> str:
    cleaned = _HITL_NON_WORD_RE.sub(" ", (text or "").lower())
    return re.sub(r"\s+", " ", cleaned).strip()


def _hitl_token_set(text: str) -> Set[str]:
    norm = _normalize_hitl_query(text)
    tokens = [t for t in norm.split() if len(t) >= 2 and t not in _HITL_STOPWORDS]
    return set(tokens) if tokens else set(norm.split())


def _mazhab_compatible(requested: Optional[str], ticket: Dict[str, Any]) -> bool:
    req = (requested or "").strip().lower()
    if not req or req in ("semua", "all"):
        return True
    approved = (ticket.get("approved_mazhab") or "").strip().lower()
    orig = (ticket.get("mazhab_filter") or "").strip().lower()
    if not approved and orig in ("", "semua", "all"):
        return True
    if "semua" in approved or ("syafi" in approved and "mui" in approved):
        return True
    if req in approved or req in orig:
        return True
    if "syafi" in req and ("syafi" in approved or "syafi" in orig):
        return True
    if "mui" in req and ("mui" in approved or "mui" in orig):
        return True
    return False


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _utc_expires_iso(days: int = SESSION_TTL_DAYS) -> str:
    return (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()


def _hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), PBKDF2_ITERATIONS
    ).hex()
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt}${digest}"


def _verify_password(password: str, stored_hash: str) -> bool:
    try:
        scheme, iters_s, salt, expected = stored_hash.split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt.encode("utf-8"), int(iters_s)
        ).hex()
        return hmac.compare_digest(digest, expected)
    except Exception:
        return False


def _hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def _derive_chat_title(text: str) -> str:
    cleaned = " ".join((text or "").split()).strip()
    if not cleaned:
        return "Percakapan Fikih"
    if len(cleaned) <= 48:
        return cleaned
    sliced = cleaned[:48]
    last_space = sliced.rfind(" ")
    return (sliced[:last_space] if last_space > 24 else sliced) + "..."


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
        self.seed_default_accounts()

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
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'user',
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS auth_sessions (
                token_hash TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS chat_sessions (
                session_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                title TEXT NOT NULL,
                mazhab_filter TEXT NOT NULL DEFAULT 'Semua',
                is_pinned INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS chat_messages (
                message_id TEXT PRIMARY KEY,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                request_id TEXT,
                response_json TEXT,
                feedback TEXT,
                created_at TEXT NOT NULL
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
                for col_name, col_ddl in HITL_EXTRA_COLUMNS:
                    conn.execute(
                        f"ALTER TABLE hitl_tickets ADD COLUMN IF NOT EXISTS {col_name} {col_ddl}"
                    )
            else:
                existing_cols = {
                    row["name"]
                    for row in conn.execute("PRAGMA table_info(audit_logs)").fetchall()
                }
                for col_name, col_ddl in AUDIT_EXTRA_COLUMNS:
                    if col_name not in existing_cols:
                        conn.execute(f"ALTER TABLE audit_logs ADD COLUMN {col_name} {col_ddl}")
                existing_hitl = {
                    row["name"]
                    for row in conn.execute("PRAGMA table_info(hitl_tickets)").fetchall()
                }
                for col_name, col_ddl in HITL_EXTRA_COLUMNS:
                    if col_name not in existing_hitl:
                        conn.execute(f"ALTER TABLE hitl_tickets ADD COLUMN {col_name} {col_ddl}")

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
        target_norm = _normalize_hitl_query(query)
        with self._connect() as conn:
            if target_norm:
                pending_rows = conn.execute(
                    "SELECT * FROM hitl_tickets WHERE status = 'pending' ORDER BY created_at DESC"
                ).fetchall()
                for prow in pending_rows:
                    existing = self._row_to_ticket(prow)
                    if _normalize_hitl_query(existing["query"]) == target_norm:
                        return existing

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

    def find_reviewed_match(
        self,
        query: str,
        mazhab_filter: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """Return the most recent verified/corrected HITL ticket matching this query."""
        target_norm = _normalize_hitl_query(query)
        if not target_norm:
            return None
        target_tokens = _hitl_token_set(query)

        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM hitl_tickets
                WHERE status IN ('verified', 'corrected')
                ORDER BY COALESCE(reviewed_at, created_at) DESC
                """
            ).fetchall()

        best_ticket: Optional[Dict[str, Any]] = None
        best_score = 0.0
        for row in rows:
            ticket = self._row_to_ticket(row)
            has_answer = bool(
                (ticket.get("reviewer_notes") or "").strip()
                or (ticket.get("draft_answer") or "").strip()
            )
            if not has_answer:
                continue
            if not _mazhab_compatible(mazhab_filter, ticket):
                continue

            cand_norm = _normalize_hitl_query(ticket["query"])
            if cand_norm == target_norm:
                return ticket

            cand_tokens = _hitl_token_set(ticket["query"])
            if not target_tokens or not cand_tokens:
                continue
            if target_tokens == cand_tokens and len(target_tokens) >= 1:
                return ticket
            overlap = target_tokens & cand_tokens
            union = target_tokens | cand_tokens
            jaccard = len(overlap) / max(len(union), 1)
            if len(overlap) >= 2 and jaccard >= 0.78 and jaccard > best_score:
                best_score = jaccard
                best_ticket = ticket

        return best_ticket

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
        reviewer_id: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        reviewed_at = _utc_now_iso()
        with self._connect() as conn:
            cur = conn.execute(
                self._q(
                    """
                    UPDATE hitl_tickets
                    SET status = ?,
                        reviewer_name = ?,
                        reviewer_id = COALESCE(?, reviewer_id),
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
                    reviewer_id,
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
        user_id: Optional[str] = None,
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
                        hitl_escalated, hitl_ticket_id, user_id, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
                    user_id,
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

    # Users, RBAC, & Auth Sessions

    @staticmethod
    def _row_to_user(row: Mapping[str, Any]) -> Dict[str, Any]:
        return {
            "user_id": row["user_id"],
            "name": row["name"],
            "email": row["email"],
            "role": row["role"],
            "is_active": bool(row["is_active"]),
            "created_at": row["created_at"],
        }

    def seed_default_accounts(self) -> None:
        is_vercel = os.getenv("VERCEL") == "1"
        admin_pw = os.getenv("DEFAULT_ADMIN_PASSWORD", "" if is_vercel else "admin123")
        pakar_pw = os.getenv("DEFAULT_PAKAR_PASSWORD", "" if is_vercel else "pakar123")
        defaults = [
            (
                os.getenv("DEFAULT_ADMIN_NAME", "Admin WAFIQ").strip() or "Admin WAFIQ",
                os.getenv("DEFAULT_ADMIN_EMAIL", "admin@wafiq.ai").strip().lower(),
                admin_pw,
                "admin",
            ),
            (
                os.getenv("DEFAULT_PAKAR_NAME", "Pakar Fikih WAFIQ").strip() or "Pakar Fikih WAFIQ",
                os.getenv("DEFAULT_PAKAR_EMAIL", "pakar@wafiq.ai").strip().lower(),
                pakar_pw,
                "pakar",
            ),
        ]
        with self._connect() as conn:
            for name, email, password, role in defaults:
                if not email or not password:
                    continue
                if is_vercel and password in _WEAK_DEV_PASSWORDS:
                    logger.warning(
                        "Skipping auto-seed for %s on Vercel because weak default password is set.",
                        role,
                    )
                    continue
                exists = conn.execute(
                    self._q("SELECT user_id FROM users WHERE email = ?"),
                    (email,),
                ).fetchone()
                if not exists:
                    conn.execute(
                        self._q(
                            """
                            INSERT INTO users (user_id, name, email, password_hash, role, is_active, created_at)
                            VALUES (?, ?, ?, ?, ?, 1, ?)
                            """
                        ),
                        (
                            f"usr-{uuid.uuid4().hex[:8]}",
                            name,
                            email,
                            _hash_password(password),
                            role,
                            _utc_now_iso(),
                        ),
                    )

    def create_user(
        self, name: str, email: str, password: str, role: str = "user"
    ) -> Dict[str, Any]:
        norm_email = email.strip().lower()
        clean_name = name.strip()
        if role not in ("user", "pakar", "admin"):
            raise ValueError("Role tidak valid.")
        user_id = f"usr-{uuid.uuid4().hex[:8]}"
        created_at = _utc_now_iso()
        with self._connect() as conn:
            existing = conn.execute(
                self._q("SELECT user_id FROM users WHERE email = ?"),
                (norm_email,),
            ).fetchone()
            if existing:
                raise ValueError("Email sudah terdaftar.")
            conn.execute(
                self._q(
                    """
                    INSERT INTO users (user_id, name, email, password_hash, role, is_active, created_at)
                    VALUES (?, ?, ?, ?, ?, 1, ?)
                    """
                ),
                (user_id, clean_name, norm_email, _hash_password(password), role, created_at),
            )
            row = conn.execute(
                self._q("SELECT * FROM users WHERE user_id = ?"),
                (user_id,),
            ).fetchone()
        return self._row_to_user(row)

    def authenticate_user(self, email: str, password: str) -> Optional[Dict[str, Any]]:
        norm_email = email.strip().lower()
        with self._connect() as conn:
            row = conn.execute(
                self._q("SELECT * FROM users WHERE email = ?"),
                (norm_email,),
            ).fetchone()
        if not row or not bool(row["is_active"]):
            return None
        if not _verify_password(password, row["password_hash"]):
            return None
        return self._row_to_user(row)

    def create_auth_session(self, user_id: str) -> str:
        raw_token = secrets.token_urlsafe(32)
        token_hash = _hash_token(raw_token)
        with self._connect() as conn:
            conn.execute(
                self._q(
                    """
                    INSERT INTO auth_sessions (token_hash, user_id, created_at, expires_at)
                    VALUES (?, ?, ?, ?)
                    """
                ),
                (token_hash, user_id, _utc_now_iso(), _utc_expires_iso()),
            )
        return raw_token

    def get_user_by_token(self, raw_token: str) -> Optional[Dict[str, Any]]:
        if not raw_token:
            return None
        token_hash = _hash_token(raw_token)
        now_iso = _utc_now_iso()
        with self._connect() as conn:
            row = conn.execute(
                self._q(
                    """
                    SELECT u.*
                    FROM auth_sessions s
                    JOIN users u ON u.user_id = s.user_id
                    WHERE s.token_hash = ? AND s.expires_at > ? AND u.is_active = 1
                    """
                ),
                (token_hash, now_iso),
            ).fetchone()
        return self._row_to_user(row) if row else None

    def revoke_auth_session(self, raw_token: str) -> None:
        if not raw_token:
            return
        token_hash = _hash_token(raw_token)
        with self._connect() as conn:
            conn.execute(
                self._q("DELETE FROM auth_sessions WHERE token_hash = ?"),
                (token_hash,),
            )

    def list_users(self, role: Optional[str] = None) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            if role:
                rows = conn.execute(
                    self._q("SELECT * FROM users WHERE role = ? ORDER BY created_at DESC"),
                    (role,),
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM users ORDER BY created_at DESC").fetchall()
        return [self._row_to_user(r) for r in rows]

    def update_user(
        self,
        user_id: str,
        name: Optional[str] = None,
        email: Optional[str] = None,
        role: Optional[str] = None,
        is_active: Optional[bool] = None,
        password: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        updates: List[str] = []
        params: List[Any] = []
        norm_email: Optional[str] = None
        if name is not None:
            updates.append("name = ?")
            params.append(name.strip())
        if email is not None:
            norm_email = email.strip().lower()
            updates.append("email = ?")
            params.append(norm_email)
        if role is not None:
            if role not in ("user", "pakar", "admin"):
                raise ValueError("Role tidak valid.")
            updates.append("role = ?")
            params.append(role)
        if is_active is not None:
            updates.append("is_active = ?")
            params.append(1 if is_active else 0)
        if password is not None:
            updates.append("password_hash = ?")
            params.append(_hash_password(password))

        if not updates:
            with self._connect() as conn:
                row = conn.execute(
                    self._q("SELECT * FROM users WHERE user_id = ?"), (user_id,)
                ).fetchone()
            return self._row_to_user(row) if row else None

        params.append(user_id)
        with self._connect() as conn:
            if norm_email is not None:
                dup = conn.execute(
                    self._q("SELECT user_id FROM users WHERE email = ? AND user_id != ?"),
                    (norm_email, user_id),
                ).fetchone()
                if dup:
                    raise ValueError("Email sudah digunakan akun lain.")
            cur = conn.execute(
                self._q(f"UPDATE users SET {', '.join(updates)} WHERE user_id = ?"),
                tuple(params),
            )
            if cur.rowcount == 0:
                return None
            if is_active is False or role is not None or password is not None:
                conn.execute(
                    self._q("DELETE FROM auth_sessions WHERE user_id = ?"),
                    (user_id,),
                )
            row = conn.execute(
                self._q("SELECT * FROM users WHERE user_id = ?"), (user_id,)
            ).fetchone()
        return self._row_to_user(row) if row else None

    def delete_user(self, user_id: str) -> bool:
        with self._connect() as conn:
            conn.execute(self._q("DELETE FROM auth_sessions WHERE user_id = ?"), (user_id,))
            sessions = conn.execute(
                self._q("SELECT session_id FROM chat_sessions WHERE user_id = ?"),
                (user_id,),
            ).fetchall()
            for s in sessions:
                conn.execute(
                    self._q("DELETE FROM chat_messages WHERE session_id = ?"),
                    (s["session_id"],),
                )
            conn.execute(self._q("DELETE FROM chat_sessions WHERE user_id = ?"), (user_id,))
            cur = conn.execute(self._q("DELETE FROM users WHERE user_id = ?"), (user_id,))
        return cur.rowcount > 0

    def user_counts_by_role(self) -> Dict[str, int]:
        counts = {"user": 0, "pakar": 0, "admin": 0}
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT role, COUNT(*) AS cnt FROM users GROUP BY role"
            ).fetchall()
        for r in rows:
            counts[str(r["role"])] = int(r["cnt"])
        return counts

    # Persistent Chat History (Logged-in Users Only; Guests stay zero-profiling)

    @staticmethod
    def _row_to_chat_session(row: Mapping[str, Any]) -> Dict[str, Any]:
        return {
            "session_id": row["session_id"],
            "title": row["title"],
            "mazhab_filter": row["mazhab_filter"],
            "is_pinned": bool(row["is_pinned"]),
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    @staticmethod
    def _row_to_chat_message(row: Mapping[str, Any]) -> Dict[str, Any]:
        return {
            "message_id": row["message_id"],
            "session_id": row["session_id"],
            "role": row["role"],
            "content": row["content"],
            "request_id": row["request_id"],
            "response": json.loads(row["response_json"]) if row["response_json"] else None,
            "feedback": row["feedback"],
            "created_at": row["created_at"],
        }

    def list_chat_sessions(self, user_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                self._q(
                    """
                    SELECT * FROM chat_sessions
                    WHERE user_id = ?
                    ORDER BY is_pinned DESC, updated_at DESC
                    LIMIT ?
                    """
                ),
                (user_id, int(limit)),
            ).fetchall()
        return [self._row_to_chat_session(r) for r in rows]

    def get_chat_session_detail(
        self, user_id: str, session_id: str
    ) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            sess = conn.execute(
                self._q(
                    "SELECT * FROM chat_sessions WHERE session_id = ? AND user_id = ?"
                ),
                (session_id, user_id),
            ).fetchone()
            if not sess:
                return None
            msgs = conn.execute(
                self._q(
                    "SELECT * FROM chat_messages WHERE session_id = ? ORDER BY created_at ASC"
                ),
                (session_id,),
            ).fetchall()
        out = self._row_to_chat_session(sess)
        out["messages"] = [self._row_to_chat_message(m) for m in msgs]
        return out

    def append_chat_exchange(
        self,
        user_id: str,
        user_query: str,
        assistant_answer: str,
        mazhab_filter: str,
        request_id: str,
        response_payload: Dict[str, Any],
        session_id: Optional[str] = None,
    ) -> str:
        now_iso = _utc_now_iso()
        target_sid = (session_id or "").strip() or f"chat-{uuid.uuid4().hex[:10]}"
        with self._connect() as conn:
            existing = conn.execute(
                self._q(
                    "SELECT session_id FROM chat_sessions WHERE session_id = ? AND user_id = ?"
                ),
                (target_sid, user_id),
            ).fetchone()
            if existing:
                conn.execute(
                    self._q(
                        "UPDATE chat_sessions SET mazhab_filter = ?, updated_at = ? WHERE session_id = ?"
                    ),
                    (mazhab_filter, now_iso, target_sid),
                )
            else:
                if session_id:
                    target_sid = f"chat-{uuid.uuid4().hex[:10]}"
                conn.execute(
                    self._q(
                        """
                        INSERT INTO chat_sessions (
                            session_id, user_id, title, mazhab_filter, is_pinned, created_at, updated_at
                        ) VALUES (?, ?, ?, ?, 0, ?, ?)
                        """
                    ),
                    (
                        target_sid,
                        user_id,
                        _derive_chat_title(user_query),
                        mazhab_filter,
                        now_iso,
                        now_iso,
                    ),
                )

            t_user = _utc_now_iso()
            conn.execute(
                self._q(
                    """
                    INSERT INTO chat_messages (
                        message_id, session_id, role, content, request_id, response_json, created_at
                    ) VALUES (?, ?, 'user', ?, ?, NULL, ?)
                    """
                ),
                (f"msg-{uuid.uuid4().hex[:10]}", target_sid, user_query, request_id, t_user),
            )
            t_bot = (datetime.now(timezone.utc) + timedelta(milliseconds=1)).isoformat()
            stored_payload = dict(response_payload)
            stored_payload["session_id"] = target_sid
            conn.execute(
                self._q(
                    """
                    INSERT INTO chat_messages (
                        message_id, session_id, role, content, request_id, response_json, created_at
                    ) VALUES (?, ?, 'assistant', ?, ?, ?, ?)
                    """
                ),
                (
                    f"msg-{uuid.uuid4().hex[:10]}",
                    target_sid,
                    assistant_answer,
                    request_id,
                    json.dumps(stored_payload, ensure_ascii=False),
                    t_bot,
                ),
            )
        return target_sid

    def update_chat_session(
        self,
        user_id: str,
        session_id: str,
        title: Optional[str] = None,
        is_pinned: Optional[bool] = None,
    ) -> Optional[Dict[str, Any]]:
        updates: List[str] = []
        params: List[Any] = []
        if title is not None:
            updates.append("title = ?")
            params.append(title.strip())
        if is_pinned is not None:
            updates.append("is_pinned = ?")
            params.append(1 if is_pinned else 0)
        if not updates:
            with self._connect() as conn:
                row = conn.execute(
                    self._q("SELECT * FROM chat_sessions WHERE session_id = ? AND user_id = ?"),
                    (session_id, user_id),
                ).fetchone()
            return self._row_to_chat_session(row) if row else None

        params.extend([session_id, user_id])
        with self._connect() as conn:
            cur = conn.execute(
                self._q(
                    f"UPDATE chat_sessions SET {', '.join(updates)} WHERE session_id = ? AND user_id = ?"
                ),
                tuple(params),
            )
            if cur.rowcount == 0:
                return None
            row = conn.execute(
                self._q("SELECT * FROM chat_sessions WHERE session_id = ? AND user_id = ?"),
                (session_id, user_id),
            ).fetchone()
        return self._row_to_chat_session(row) if row else None

    def delete_chat_session(self, user_id: str, session_id: str) -> bool:
        with self._connect() as conn:
            existing = conn.execute(
                self._q("SELECT session_id FROM chat_sessions WHERE session_id = ? AND user_id = ?"),
                (session_id, user_id),
            ).fetchone()
            if not existing:
                return False
            conn.execute(
                self._q("DELETE FROM chat_messages WHERE session_id = ?"),
                (session_id,),
            )
            conn.execute(
                self._q("DELETE FROM chat_sessions WHERE session_id = ? AND user_id = ?"),
                (session_id, user_id),
            )
        return True

    def clear_user_chat_sessions(self, user_id: str) -> int:
        with self._connect() as conn:
            rows = conn.execute(
                self._q("SELECT session_id FROM chat_sessions WHERE user_id = ?"),
                (user_id,),
            ).fetchall()
            for r in rows:
                conn.execute(
                    self._q("DELETE FROM chat_messages WHERE session_id = ?"),
                    (r["session_id"],),
                )
            conn.execute(
                self._q("DELETE FROM chat_sessions WHERE user_id = ?"),
                (user_id,),
            )
        return len(rows)

    def update_message_feedback_by_request(self, request_id: str, verdict: str) -> None:
        with self._connect() as conn:
            conn.execute(
                self._q(
                    "UPDATE chat_messages SET feedback = ? WHERE request_id = ? AND role = 'assistant'"
                ),
                (verdict, request_id),
            )
