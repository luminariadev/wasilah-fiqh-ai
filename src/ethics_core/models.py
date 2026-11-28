"""Typed data models for the explicit Sharia ethics layer."""

from __future__ import annotations

from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class RetrievedChunk(BaseModel):
    doc_id: str
    source_type: str
    mazhab: str
    book_or_authority: str
    section_or_clause: str
    title: str
    content_id: str
    matan_ar: str = ""
    primary_dalil: str = ""
    sanad_chain: str = ""
    source_repository: str = ""
    source_reference: str = ""
    verification_status: str = "unverified"
    relevance_score: float = 0.0
    bm25_score: float = 0.0
    dense_score: float = 0.0
    rrf_score: float = 0.0


class WasilahCheckResult(BaseModel):
    disclaimer: str
    sensitive_istifta: bool = False
    matched_sensitive_topics: List[str] = Field(default_factory=list)


class AbstentionResult(BaseModel):
    should_abstain: bool
    max_score: float
    threshold: float
    reason: Optional[str] = None
    abstention_message: Optional[str] = None


class CitationAuditResult(BaseModel):
    passed: bool
    cited_doc_ids: List[str] = Field(default_factory=list)
    hallucinated_citations: List[str] = Field(default_factory=list)
    cited_mazhabs: List[str] = Field(default_factory=list)
    is_multi_mazhab: bool = False
    mazhab_attribution_ok: bool = True
    missing_mazhab_attributions: List[str] = Field(default_factory=list)
    missing_metadata_docs: List[str] = Field(default_factory=list)
    failure_reasons: List[str] = Field(default_factory=list)


class HITLDecision(BaseModel):
    escalate: bool
    priority: Literal["high", "normal"] = "normal"
    reasons: List[str] = Field(default_factory=list)
