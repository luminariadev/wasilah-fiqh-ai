"""Abstention Gate (Tawaqquf): refuses fabrication when retrieved evidence is insufficient."""

from __future__ import annotations

from typing import Sequence

from src.ethics_core.models import AbstentionResult, RetrievedChunk


class AbstentionGate:
    """
    Operationalizes QS. Al-Isra: 36 ('wa la taqfu ma laysa laka bihi ilm'):
    abstains from answering whenever corpus relevance falls below threshold.
    """

    def __init__(self, threshold: float = 0.25) -> None:
        if not 0.0 <= threshold <= 1.0:
            raise ValueError("Abstention threshold must be between 0.0 and 1.0")
        self.threshold = threshold

    def evaluate(self, chunks: Sequence[RetrievedChunk]) -> AbstentionResult:
        if not chunks:
            return AbstentionResult(
                should_abstain=True,
                max_score=0.0,
                threshold=self.threshold,
                reason="empty_retrieval",
                abstention_message=(
                    "Tawaqquf (QS. Al-Isra: 36): Tidak ditemukan rujukan yang sesuai di dalam "
                    "korpus kitab/fatwa terkurasi. Sistem menolak mengarang jawaban dan telah "
                    "meneruskan pertanyaan Anda ke antrean verifikasi Human-in-the-Loop (HITL)."
                ),
            )

        max_score = max(chunk.relevance_score for chunk in chunks)
        if max_score < self.threshold:
            return AbstentionResult(
                should_abstain=True,
                max_score=round(max_score, 4),
                threshold=self.threshold,
                reason="low_retrieval_confidence",
                abstention_message=(
                    f"Tawaqquf (QS. Al-Isra: 36): Tingkat kecocokan rujukan ({max_score:.2f}) berada "
                    f"di bawah ambang batas keamanan ({self.threshold:.2f}). Untuk mencegah halusinasi "
                    "hukum agama, sistem menahan jawaban dan meneruskan pertanyaan ini ke reviewer manusia (HITL)."
                ),
            )

        return AbstentionResult(
            should_abstain=False,
            max_score=round(max_score, 4),
            threshold=self.threshold,
            reason=None,
            abstention_message=None,
        )
