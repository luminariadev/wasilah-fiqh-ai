"""Robustness tests for informal prompts, typos, short queries, and cross-filter fallback."""

from __future__ import annotations

from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from src.backend.main import create_app
from src.backend.retrieval.hybrid_retriever import HybridRetriever


@pytest.fixture(scope="module")
def retriever() -> HybridRetriever:
    return HybridRetriever()


def _make_client(tmp_path: Path) -> TestClient:
    app = create_app(db_path=tmp_path / "robustness_test.db")
    return TestClient(app)


def test_core_subject_grounding_prevents_mui_false_match(retriever: HybridRetriever) -> None:
    """'syarat sah wudhu' under MUI filter must NOT match Cryptocurrency or other MUI fatwas."""
    res = retriever.retrieve(
        query="syarat sah wudhu",
        top_k=3,
        mode="hybrid",
        mazhab_filter="Fatwa MUI",
    )
    assert len(res) >= 1
    assert res[0].relevance_score < 0.25


def test_short_broad_topic_returns_foundational_wudhu_doc(retriever: HybridRetriever) -> None:
    res = retriever.retrieve(
        query="wudhu",
        top_k=3,
        mode="hybrid",
        mazhab_filter="Syafi'i",
    )
    assert len(res) >= 1
    assert res[0].doc_id in {"SAF-001", "SAF-018", "SAF-002"}
    assert res[0].relevance_score >= 0.80


@pytest.mark.parametrize(
    "query,expected_ids,min_score",
    [
        ("wudhuk", {"SAF-001", "SAF-018", "SAF-002"}, 0.80),
        ("syrat sah wudu", {"SAF-018"}, 0.80),
        ("gmna cra shlat jnzah", {"SAF-032"}, 0.75),
        ("kalo batal wudu knp", {"SAF-002", "SAF-019"}, 0.75),
        ("hukum pke air dikit kena najis", {"SAF-013"}, 0.75),
    ],
)
def test_informal_slang_and_typo_recovery(
    retriever: HybridRetriever,
    query: str,
    expected_ids: set[str],
    min_score: float,
) -> None:
    res = retriever.retrieve(
        query=query,
        top_k=3,
        mode="hybrid",
        mazhab_filter="Syafi'i",
    )
    assert len(res) >= 1
    assert res[0].doc_id in expected_ids
    assert res[0].relevance_score >= min_score


def test_cross_filter_fallback_wudhu_and_syarat_wudhu_from_mui(tmp_path: Path) -> None:
    """Screenshot regression: querying wudhu under MUI filter safely falls back to Syafi'i."""
    client = _make_client(tmp_path)

    resp_short = client.post(
        "/ask",
        json={"query": "wudhu", "mazhab_filter": "Lintas Mazhab / MUI", "mode": "hybrid", "top_k": 3},
    )
    assert resp_short.status_code == 200
    body_short = resp_short.json()
    assert body_short["status"] == "grounded"
    assert body_short["confidence_score"] >= 0.80
    assert body_short["citations"][0]["doc_id"] in {"SAF-001", "SAF-018", "SAF-002"}
    assert "Catatan fokus pencarian:" in body_short["answer"]

    resp_syarat = client.post(
        "/ask",
        json={
            "query": "syarat sah wudhu",
            "mazhab_filter": "Fatwa MUI",
            "mode": "hybrid",
            "top_k": 3,
        },
    )
    assert resp_syarat.status_code == 200
    body_syarat = resp_syarat.json()
    assert body_syarat["status"] == "grounded"
    assert body_syarat["confidence_score"] >= 0.80
    assert body_syarat["citations"][0]["doc_id"] == "SAF-018"
    assert body_syarat["citations"][0]["doc_id"] != "MUI-IJTIMA-2021"


def test_cross_filter_fallback_kripto_and_olshop_from_syafii(tmp_path: Path) -> None:
    client = _make_client(tmp_path)

    for query, expected_doc in [
        ("hukum kripto gimana", "MUI-IJTIMA-2021"),
        ("olshop syariah gmn", "DSN-146-2021"),
    ]:
        resp = client.post(
            "/ask",
            json={"query": query, "mazhab_filter": "Syafi'i", "mode": "hybrid", "top_k": 3},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "grounded"
        assert body["citations"][0]["doc_id"] == expected_doc


def test_ood_subject_mismatch_abstains_and_short_greetings_succeed(tmp_path: Path) -> None:
    client = _make_client(tmp_path)

    # Subject-mismatched OOD fiqih query must abstain (never match shalat/jual beli)
    iss_resp = client.post(
        "/ask",
        json={
            "query": "Apa hukum shalat di stasiun luar angkasa ISS saat mengorbit bumi?",
            "mazhab_filter": "Syafi'i",
            "mode": "hybrid",
            "top_k": 3,
        },
    )
    assert iss_resp.status_code == 200
    assert iss_resp.json()["status"] == "abstained_escalated"
    assert iss_resp.json()["citations"] == []

    # 2-char greeting and informal check stay conversational without creating HITL tickets
    for greeting in ("hi", "tes"):
        resp = client.post(
            "/ask",
            json={"query": greeting, "mazhab_filter": "Syafi'i", "mode": "hybrid", "top_k": 3},
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "conversational"
        assert resp.json()["ethics_audit"]["hitl_escalated"] is False


def test_rukun_shalat_does_not_return_jenazah_and_uses_structured_format(tmp_path: Path) -> None:
    """Live log regressions: 'rukun shalat ada apa saja' -> SAF-006 (not SAF-032) + structured format."""
    client = _make_client(tmp_path)

    for q in ("rukun shalat ada apa saja", "rukun solat", "rukun shalat"):
        resp = client.post(
            "/ask",
            json={"query": q, "mazhab_filter": "Syafi'i", "mode": "hybrid", "top_k": 3},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "grounded"
        cited_ids = [c["doc_id"] for c in body["citations"]]
        assert cited_ids[0] == "SAF-006"
        assert "SAF-032" not in cited_ids
        assert "**1. Jawaban**" in body["answer"]
        assert "**2. Sumber Referensi**" in body["answer"]
        assert "/pustaka?doc=SAF-006" in body["answer"]
        assert "Catatan WasilahFiqh:" in body["answer"]

    # Asking explicitly for jenazah still resolves cleanly to SAF-032
    jenazah = client.post(
        "/ask",
        json={"query": "rukun shalat jenazah", "mazhab_filter": "Syafi'i", "mode": "hybrid", "top_k": 3},
    ).json()
    assert jenazah["citations"][0]["doc_id"] == "SAF-032"

    # Qurban is now covered in-domain by Fathul Qorib Jilid 2 (FQ2-018) and Fatwa MUI
    r_qurban = client.post(
        "/ask",
        json={"query": "Qurban", "mazhab_filter": "Syafi'i", "mode": "hybrid", "top_k": 3},
    )
    assert r_qurban.status_code == 200
    assert r_qurban.json()["status"] == "grounded"
    assert r_qurban.json()["citations"][0]["doc_id"] == "FQ2-018"

    # Out-of-scope mazhab filter (Hanbali) triggers polite Tawaqquf & HITL
    r_hanbali = client.post(
        "/ask",
        json={"query": "Hallo hukumnya merokok gimana", "mazhab_filter": "Hanbali", "mode": "hybrid", "top_k": 3},
    )
    assert r_hanbali.status_code == 200
    assert r_hanbali.json()["status"] == "abstained_escalated"
    assert "unsupported_mazhab_scope" in r_hanbali.json()["ethics_audit"]["hitl_reasons"]

    # Truly out-of-corpus modern fiqih query gets fiqih Tawaqquf wording
    r_ood = client.post(
        "/ask",
        json={
            "query": "Apa hukum shalat di stasiun luar angkasa ISS saat mengorbit bumi?",
            "mazhab_filter": "Semua",
            "mode": "hybrid",
            "top_k": 3,
        },
    )
    assert r_ood.status_code == 200
    b_ood = r_ood.json()
    assert b_ood["status"] == "abstained_escalated"
    assert "belum tersedia di dalam korpus" in b_ood["answer"]
