"""Explicit Ethics-in-Code module for WasilahFiqh (Issue #11)."""

from src.ethics_core.abstention_gate import AbstentionGate
from src.ethics_core.citation_verifier import CitationVerifier
from src.ethics_core.hitl_policy import HITLPolicy
from src.ethics_core.models import (
    AbstentionResult,
    CitationAuditResult,
    HITLDecision,
    RetrievedChunk,
    WasilahCheckResult,
)
from src.ethics_core.wasilah_guardrail import WasilahGuardrail

__all__ = [
    "AbstentionGate",
    "AbstentionResult",
    "CitationAuditResult",
    "CitationVerifier",
    "HITLDecision",
    "HITLPolicy",
    "RetrievedChunk",
    "WasilahCheckResult",
    "WasilahGuardrail",
]
