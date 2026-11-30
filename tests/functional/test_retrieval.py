"""Functional tests for BM25, Dense, and Hybrid RRF Retrieval (Issue #10 / #15)."""

from __future__ import annotations

import pytest

from src.backend.retrieval.hybrid_retriever import HybridRetriever


@pytest.fixture(scope="module")
def retriever() -> HybridRetriever:
    return HybridRetriever()


def test_corpus_loads_curated_syafii_and_fatwa_mui(retriever: HybridRetriever) -> None:
    stats = retriever.stats()
    assert stats["total_documents"] == 358
    assert stats["corpus_source"] == "curated"
    assert stats["by_mazhab"]["Syafi'i"] == 131
    assert stats["by_mazhab"]["Fatwa MUI"] == 227
    assert "Hanafi" not in stats["by_mazhab"]
    assert "Maliki" not in stats["by_mazhab"]
    assert "Hanbali" not in stats["by_mazhab"]


@pytest.mark.parametrize("mode", ["hybrid", "bm25", "dense"])
def test_syafii_wudhu_retrieval_all_modes(retriever: HybridRetriever, mode: str) -> None:
    results = retriever.retrieve(
        query="Apa saja hal yang membatalkan wudhu dalam mazhab Syafi'i?",
        top_k=3,
        mode=mode,  # type: ignore[arg-type]
        mazhab_filter="Syafi'i",
    )
    assert 1 <= len(results) <= 3
    assert all(c.mazhab == "Syafi'i" for c in results)
    top_ids = {c.doc_id for c in results[:2]}
    assert "SAF-002" in top_ids or "SAF-004" in top_ids
    assert results[0].relevance_score >= 0.35


def test_syarat_sah_solat_regression_no_muamalah_pollution(retriever: HybridRetriever) -> None:
    results = retriever.retrieve(
        query="syarat sah solat",
        top_k=3,
        mode="hybrid",
        mazhab_filter="Syafi'i",
    )
    assert len(results) >= 1
    assert results[0].doc_id == "SAF-005"
    assert results[0].relevance_score >= 0.80
    assert all(c.doc_id != "ABSY-001" for c in results)


def test_hukum_air_returns_water_fiqh_high_confidence(retriever: HybridRetriever) -> None:
    results = retriever.retrieve(
        query="hukum air",
        top_k=3,
        mode="hybrid",
        mazhab_filter="Syafi'i",
    )
    assert len(results) >= 1
    assert results[0].doc_id in {"ABSY-007", "SAF-013"}
    assert results[0].relevance_score >= 0.80
    assert all(c.doc_id != "SAF-011" for c in results)


def test_dual_source_fathul_qorib_and_fatwa_mui_retrieval(retriever: HybridRetriever) -> None:
    results = retriever.retrieve(
        query="Bagaimana hukum air untuk bersuci dan air daur ulang untuk berwudhu menurut Fathul Qorib dan Fatwa MUI?",
        top_k=4,
        mode="hybrid",
        mazhab_filter="Semua",
    )
    mazhabs = {c.mazhab for c in results}
    doc_ids = {c.doc_id for c in results}
    assert {"Syafi'i", "Fatwa MUI"}.issubset(mazhabs)
    assert "MUI-02-2010" in doc_ids
    assert bool({"ABSY-007", "SAF-013"} & doc_ids)


def test_new_fathul_qorib_and_fatwa_mui_topics(retriever: HybridRetriever) -> None:
    jenazah = retriever.retrieve(
        query="rukun shalat jenazah",
        top_k=3,
        mode="hybrid",
        mazhab_filter="Syafi'i",
    )
    assert len(jenazah) >= 1
    assert jenazah[0].doc_id == "SAF-032"
    assert jenazah[0].relevance_score >= 0.80

    kurban = retriever.retrieve(
        query="hukum berkurban syarat usia hewan kurban Fathul Qorib",
        top_k=3,
        mode="hybrid",
        mazhab_filter="Syafi'i",
    )
    assert len(kurban) >= 1
    assert kurban[0].doc_id == "FQ2-018"

    olshop = retriever.retrieve(
        query="ketentuan online shop syariah dsn mui",
        top_k=3,
        mode="hybrid",
        mazhab_filter="Fatwa MUI",
    )
    assert len(olshop) >= 1
    assert olshop[0].doc_id == "DSN-146-2021"

    luwak = retriever.retrieve(
        query="hukum kopi luwak fatwa mui",
        top_k=3,
        mode="hybrid",
        mazhab_filter="Fatwa MUI",
    )
    assert len(luwak) >= 1
    assert luwak[0].doc_id == "MUI-07-2010"


def test_out_of_domain_query_scores_low(retriever: HybridRetriever) -> None:
    results = retriever.retrieve(
        query="Bagaimana resep nasi goreng spesial dan rumus fisika kuantum?",
        top_k=3,
        mode="hybrid",
        mazhab_filter="Syafi'i",
    )
    assert len(results) > 0
    assert max(c.relevance_score for c in results) < 0.25
