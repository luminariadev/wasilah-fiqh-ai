"""Wasilah Guardrail: positions AI strictly as search wasilah, not an independent mufti."""

from __future__ import annotations

import re
from typing import Dict, List

from src.ethics_core.models import WasilahCheckResult


DEFAULT_WASILAH_DISCLAIMER = (
    "Catatan Wasilah (QS. An-Nahl: 43; Kaidah Al-Wasail laha Ahkamul Maqashid): "
    "Sistem ini hanya berfungsi sebagai alat bantu pencarian rujukan kitab dan fatwa "
    "(wasilah), bukan mufti independen. Untuk kasus pribadi yang spesifik atau kompleks, "
    "silakan berkonsultasi langsung kepada ulama/pakar fikih yang berwenang."
)

SENSITIVE_ISTIFTA_PATTERNS: Dict[str, str] = {
    "talak_perceraian": r"\b(talak|cerai|rujuk|khuluk|fasakh)\b",
    "waris_faraid": r"\b(waris|faraid|ahli\s+waris|harta\s+warisan|wasiat)\b",
    "takfir_akidah": r"\b(kafir|murtad|takfir|sesat|kufur)\b",
    "jinayah_pidana": r"\b(hudud|qishash|qisas|rajam|jinayah|hukum\s+mati)\b",
}


class WasilahGuardrail:
    """Enforces AI role boundaries and flags sensitive personal istifta queries."""

    def __init__(self, disclaimer: str = DEFAULT_WASILAH_DISCLAIMER) -> None:
        self.disclaimer = disclaimer

    def inspect_query(self, query: str) -> WasilahCheckResult:
        lowered = query.lower()
        matched: List[str] = []
        for topic, pattern in SENSITIVE_ISTIFTA_PATTERNS.items():
            if re.search(pattern, lowered):
                matched.append(topic)

        return WasilahCheckResult(
            disclaimer=self.disclaimer,
            sensitive_istifta=len(matched) > 0,
            matched_sensitive_topics=matched,
        )
