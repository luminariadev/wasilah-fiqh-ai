"""Functional unit tests for explicit src/ethics_core/ module (Issue #11 / #15)."""

from __future__ import annotations

from src.ethics_core import (
    AbstentionGate,
    CitationVerifier,
    HITLPolicy,
    RetrievedChunk,
    WasilahGuardrail,
)


def _sample_chunk(doc_id: str, mazhab: str, book: str) -> RetrievedChunk:
    return RetrievedChunk(
        doc_id=doc_id,
        source_type="Kitab Fikih",
        mazhab=mazhab,
        book_or_authority=book,
        section_or_clause="Bab Pembatal Wudhu",
        title="Sentuhan Kulit",
        content_id="Ringkasan hukum sentuhan kulit.",
        relevance_score=0.72,
    )


def test_wasilah_guardrail_flags_sensitive_istifta() -> None:
    guardrail = WasilahGuardrail()
    normal = guardrail.inspect_query("Apa saja rukun wudhu dalam Safinatun Najah?")
    assert "wasilah" in normal.disclaimer.lower()
    assert normal.sensitive_istifta is False

    sensitive = guardrail.inspect_query("Bagaimana hukum talak tiga dan pembagian waris keluarga saya?")
    assert sensitive.sensitive_istifta is True
    assert "talak_perceraian" in sensitive.matched_sensitive_topics
    assert "waris_faraid" in sensitive.matched_sensitive_topics


def test_abstention_gate_tawaqquf_on_empty_or_low_score() -> None:
    gate = AbstentionGate(threshold=0.25)
    assert gate.evaluate([]).should_abstain is True

    low = [_sample_chunk("SAF-001", "Syafi'i", "Matan Safinatun Najah").model_copy(update={"relevance_score": 0.12})]
    res_low = gate.evaluate(low)
    assert res_low.should_abstain is True
    assert res_low.reason == "low_retrieval_confidence"

    ok = [_sample_chunk("SAF-001", "Syafi'i", "Matan Safinatun Najah")]
    assert gate.evaluate(ok).should_abstain is False


def test_citation_verifier_rejects_hallucinated_and_unattributed_talfiq() -> None:
    verifier = CitationVerifier()
    chunks = [
        _sample_chunk("SAF-004", "Syafi'i", "Matan Safinatun Najah"),
        _sample_chunk("MZH-HAN-001", "Hanafi", "Fikih Komparatif Empat Mazhab"),
    ]

    # Hallucinated citation ID
    bad_id = verifier.verify("Dalam mazhab Syafi'i batal [FAKE-999].", chunks)
    assert bad_id.passed is False
    assert "FAKE-999" in bad_id.hallucinated_citations

    # Multi-mazhab cited without naming Hanafi in answer text (silent talfiq)
    bad_talfiq = verifier.verify("Menurut mazhab Syafi'i sentuhan kulit batal [SAF-004] dan tidak batal [MZH-HAN-001].", chunks)
    assert bad_talfiq.passed is False
    assert bad_talfiq.mazhab_attribution_ok is False
    assert "Hanafi" in bad_talfiq.missing_mazhab_attributions

    # Proper multi-mazhab attribution
    good = verifier.verify(
        "Mazhab Syafi'i menyatakan batal [SAF-004], sedangkan Mazhab Hanafi menyatakan tidak batal [MZH-HAN-001].",
        chunks,
    )
    assert good.passed is True
    assert good.is_multi_mazhab is True
    assert good.mazhab_attribution_ok is True


def test_hitl_policy_escalation_priority() -> None:
    policy = HITLPolicy()
    guardrail = WasilahGuardrail()
    gate = AbstentionGate(threshold=0.25)

    w_normal = guardrail.inspect_query("Apa hukum trading kripto?")
    abs_low = gate.evaluate([])
    d_low = policy.evaluate(w_normal, abs_low)
    assert d_low.escalate is True
    assert d_low.priority == "normal"

    w_sens = guardrail.inspect_query("Bagaimana hukum talak lewat chat?")
    d_high = policy.evaluate(w_sens, abs_low)
    assert d_high.escalate is True
    assert d_high.priority == "high"
    assert "sensitive_istifta" in d_high.reasons
