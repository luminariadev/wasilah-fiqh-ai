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
        mazhab_filter="Lintas Mazhab / MUI",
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
            "mazhab_filter": "Lintas Mazhab / MUI",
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
    nikah_resp = client.post(
        "/ask",
        json={"query": "syarat sah nikah", "mazhab_filter": "Syafi'i", "mode": "hybrid", "top_k": 3},
    )
    assert nikah_resp.status_code == 200
    assert nikah_resp.json()["status"] == "abstained_escalated"
    assert nikah_resp.json()["citations"] == []

    # 2-char greeting and informal check stay conversational without creating HITL tickets
    for greeting in ("hi", "tes"):
        resp = client.post(
            "/ask",
            json={"query": greeting, "mazhab_filter": "Syafi'i", "mode": "hybrid", "top_k": 3},
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "conversational"
        assert resp.json()["ethics_audit"]["hitl_escalated"] is False
