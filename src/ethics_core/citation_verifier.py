"""Strict Citation Verifier & Anti-Talfiq Mazhab Attribution Checker."""

from __future__ import annotations

import re
from typing import Dict, List, Sequence

from src.ethics_core.models import CitationAuditResult, RetrievedChunk


CITATION_TAG_PATTERN = re.compile(r"\[([A-Z0-9]+(?:-[A-Z0-9]+)+)(?:\s*\|[^\]]*)?\]")


def _normalize_mazhab_token(mazhab: str) -> str:
    return mazhab.lower().replace("'", "").replace("’", "").strip()


class CitationVerifier:
    """
    Verifies that:
    1. Every [DOC_ID] tag in the answer exists in retrieved chunks (zero fabricated citations).
    2. At least one valid citation is present.
    3. Every cited chunk has complete Mazhab + Kitab/Fatwa metadata.
    4. When multiple mazhabs appear in cited sources, each mazhab is explicitly named
       in the answer text (Anti-Talfiq attribution rule).
    """

    @staticmethod
    def extract_doc_ids(answer_text: str) -> List[str]:
        seen = set()
        ordered: List[str] = []
        for match in CITATION_TAG_PATTERN.finditer(answer_text or ""):
            doc_id = match.group(1).strip()
            if doc_id not in seen:
                seen.add(doc_id)
                ordered.append(doc_id)
        return ordered

    def verify(self, answer_text: str, retrieved_chunks: Sequence[RetrievedChunk]) -> CitationAuditResult:
        chunk_map: Dict[str, RetrievedChunk] = {c.doc_id: c for c in retrieved_chunks}
        cited_ids = self.extract_doc_ids(answer_text)
        hallucinated = [cid for cid in cited_ids if cid not in chunk_map]

        valid_cited_chunks = [chunk_map[cid] for cid in cited_ids if cid in chunk_map]
        missing_metadata: List[str] = []
        cited_mazhabs: List[str] = []
        for chunk in valid_cited_chunks:
            if (
                not chunk.mazhab.strip()
                or not chunk.book_or_authority.strip()
                or not chunk.section_or_clause.strip()
            ):
                missing_metadata.append(chunk.doc_id)
            if chunk.mazhab not in cited_mazhabs:
                cited_mazhabs.append(chunk.mazhab)

        is_multi_mazhab = len(cited_mazhabs) > 1
        normalized_answer = _normalize_mazhab_token(answer_text or "")
        missing_mazhab_attributions: List[str] = []

        if valid_cited_chunks:
            for mazhab in cited_mazhabs:
                # Check primary mazhab label or keyword (e.g., "Syafi'i" -> "syafii", "MUI" -> "mui")
                norm_m = _normalize_mazhab_token(mazhab)
                tokens = [tok for tok in re.split(r"[\s/]+", norm_m) if len(tok) >= 3]
                if not any(tok in normalized_answer for tok in tokens):
                    missing_mazhab_attributions.append(mazhab)

        mazhab_attribution_ok = len(missing_mazhab_attributions) == 0

        failure_reasons: List[str] = []
        if not cited_ids:
            failure_reasons.append("no_citations_found")
        if hallucinated:
            failure_reasons.append("hallucinated_citation_id")
        if missing_metadata:
            failure_reasons.append("incomplete_source_metadata")
        if not mazhab_attribution_ok:
            failure_reasons.append("missing_explicit_mazhab_attribution")

        passed = len(failure_reasons) == 0
        return CitationAuditResult(
            passed=passed,
            cited_doc_ids=cited_ids,
            hallucinated_citations=hallucinated,
            cited_mazhabs=cited_mazhabs,
            is_multi_mazhab=is_multi_mazhab,
            mazhab_attribution_ok=mazhab_attribution_ok,
            missing_mazhab_attributions=missing_mazhab_attributions,
            missing_metadata_docs=missing_metadata,
            failure_reasons=failure_reasons,
        )
