"""Human-in-the-Loop (HITL) Escalation Policy."""

from __future__ import annotations

from typing import List, Optional

from src.ethics_core.models import (
    AbstentionResult,
    CitationAuditResult,
    HITLDecision,
    WasilahCheckResult,
)


class HITLPolicy:
    """Combines ethics guardrail signals into a clear HITL escalation decision."""

    def evaluate(
        self,
        wasilah_check: WasilahCheckResult,
        abstention: AbstentionResult,
        citation_audit: Optional[CitationAuditResult] = None,
    ) -> HITLDecision:
        reasons: List[str] = []
        high_priority = False

        if wasilah_check.sensitive_istifta:
            reasons.append("sensitive_istifta")
            high_priority = True

        if abstention.should_abstain and abstention.reason:
            reasons.append(abstention.reason)

        if citation_audit is not None and not citation_audit.passed:
            reasons.extend(citation_audit.failure_reasons)
            high_priority = True

        deduped_reasons = list(dict.fromkeys(reasons))
        return HITLDecision(
            escalate=len(deduped_reasons) > 0,
            priority="high" if high_priority else "normal",
            reasons=deduped_reasons,
        )
