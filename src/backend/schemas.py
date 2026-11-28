"""Pydantic request and response schemas for WasilahFiqh FastAPI endpoints."""

from __future__ import annotations

from typing import Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    query: str = Field(..., min_length=3, max_length=1000)
    mazhab_filter: str = Field(default="Syafi'i")
    mode: Literal["hybrid", "bm25", "dense"] = Field(default="hybrid")
    top_k: int = Field(default=3, ge=1, le=10)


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
