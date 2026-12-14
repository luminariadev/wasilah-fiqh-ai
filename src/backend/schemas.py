"""Pydantic request and response schemas for WasilahFiqh FastAPI endpoints."""

from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=1000)
    mazhab_filter: str = Field(default="Semua")
    mode: Literal["hybrid", "bm25", "dense"] = Field(default="hybrid")
    top_k: int = Field(default=3, ge=1, le=10)
    session_id: Optional[str] = Field(default=None, max_length=80)


class CitationItem(BaseModel):
    doc_id: str
    mazhab: str
    source_type: str
    book_or_authority: str
    section_or_clause: str
    title: str
    excerpt: str
    matan_ar: str = ""
    primary_dalil: str = ""
    sanad_chain: str = ""
    source_repository: str = ""
    relevance_score: float
    verification_status: str


class EthicsAuditSummary(BaseModel):
    abstained: bool
    citations_verified: bool
    mazhab_attribution_ok: bool
    sensitive_istifta: bool
    hitl_escalated: bool
    hitl_ticket_id: Optional[str] = None
    hitl_reasons: List[str] = Field(default_factory=list)


class AskResponse(BaseModel):
    request_id: str
    status: Literal["grounded", "abstained_escalated", "conversational"]
    query: str
    answer: str
    wasilah_disclaimer: str
    mazhab_detected: List[str]
    is_multi_mazhab: bool
    generation_mode: str
    retrieval_mode: str
    confidence_score: float
    citations: List[CitationItem]
    ethics_audit: EthicsAuditSummary
    session_id: Optional[str] = None


class HITLReviewRequest(BaseModel):
    reviewer_name: str = Field(..., min_length=2, max_length=120)
    decision: Literal["verified", "corrected", "rejected"]
    reviewer_notes: str = Field(..., min_length=2, max_length=2000)
    approved_mazhab: Optional[str] = None
    approved_reference: Optional[str] = None


class HITLTicketResponse(BaseModel):
    ticket_id: str
    request_id: str
    query: str
    mazhab_filter: str
    reasons: List[str]
    priority: str
    confidence_score: float
    draft_answer: Optional[str] = None
    cited_doc_ids: List[str]
    status: str
    reviewer_name: Optional[str] = None
    reviewer_notes: Optional[str] = None
    approved_mazhab: Optional[str] = None
    approved_reference: Optional[str] = None
    created_at: str
    reviewed_at: Optional[str] = None


class HealthResponse(BaseModel):
    status: str
    service: str
    corpus_documents: int
    llm_provider: str
    ethics_core: str


class CorpusStatsResponse(BaseModel):
    total_documents: int
    corpus_source: str
    by_mazhab: Dict[str, int]
    by_verification_status: Dict[str, int]


class AuditFeedbackRequest(BaseModel):
    verdict: Literal["accurate", "mismatch"]
    notes: Optional[str] = Field(default=None, max_length=1500)
    expected_topic: Optional[str] = Field(default=None, max_length=300)


class AuditLogResponse(BaseModel):
    log_id: str
    request_id: str
    query: str
    status: str
    retrieval_mode: str
    generation_mode: str
    mazhab_filter: str
    effective_mazhab_filter: Optional[str] = None
    confidence_score: float
    cited_doc_ids: List[str]
    normalized_tokens: List[str]
    answer_text: Optional[str] = None
    hitl_escalated: bool
    hitl_ticket_id: Optional[str] = None
    user_feedback: Optional[str] = None
    feedback_notes: Optional[str] = None
    created_at: str
    feedback_at: Optional[str] = None


class AuditSummaryResponse(BaseModel):
    total_logs: int
    grounded_count: int
    abstained_count: int
    conversational_count: int
    accurate_count: int
    mismatch_count: int
    unreviewed_count: int
    low_confidence_count: int


UserRole = Literal["user", "pakar", "admin"]


class RegisterRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: str = Field(..., min_length=5, max_length=160)
    password: str = Field(..., min_length=6, max_length=128)


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=160)
    password: str = Field(..., min_length=1, max_length=128)


class UserResponse(BaseModel):
    user_id: str
    name: str
    email: str
    role: UserRole
    is_active: bool
    created_at: str


class AuthResponse(BaseModel):
    token: str
    user: UserResponse


class AdminCreateUserRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: str = Field(..., min_length=5, max_length=160)
    password: str = Field(..., min_length=6, max_length=128)
    role: UserRole = "pakar"


class AdminUpdateUserRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    email: Optional[str] = Field(default=None, min_length=5, max_length=160)
    role: Optional[UserRole] = None
    is_active: Optional[bool] = None
    password: Optional[str] = Field(default=None, min_length=6, max_length=128)


class ChatMessageItem(BaseModel):
    message_id: str
    session_id: str
    role: Literal["user", "assistant"]
    content: str
    request_id: Optional[str] = None
    response: Optional[Dict[str, Any]] = None
    feedback: Optional[str] = None
    created_at: str


class ChatSessionSummary(BaseModel):
    session_id: str
    title: str
    mazhab_filter: str
    is_pinned: bool
    created_at: str
    updated_at: str


class ChatSessionDetail(ChatSessionSummary):
    messages: List[ChatMessageItem] = Field(default_factory=list)


class ChatSessionUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=160)
    is_pinned: Optional[bool] = None
