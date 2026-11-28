"""Functional tests for BM25, Dense, and Hybrid RRF Retrieval (Issue #10 / #15)."""

from __future__ import annotations

import pytest

from src.backend.retrieval.hybrid_retriever import HybridRetriever


@pytest.fixture(scope="module")
def retriever() -> HybridRetriever:
    return HybridRetriever()


def test_corpus_loads_curated_multi_kitab_and_four_mazhabs(retriever: HybridRetriever) -> None:
    stats = retriever.stats()
    assert stats["total_documents"] == 84
    assert stats["corpus_source"] == "curated"
    assert stats["by_mazhab"]["Syafi'i"] == 58
    assert stats["by_mazhab"]["Hanafi"] == 5
    assert stats["by_mazhab"]["Maliki"] == 5
    assert stats["by_mazhab"]["Hanbali"] == 5
    assert stats["by_mazhab"]["Lintas Mazhab / MUI"] == 11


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


def test_four_mazhab_comparative_retrieval(retriever: HybridRetriever) -> None:
    results = retriever.retrieve(
        query="Bagaimana hukum bersentuhan kulit laki-laki dan perempuan non-mahram?",
        top_k=4,
        mode="hybrid",
        mazhab_filter="Semua",
    )
    mazhabs = {c.mazhab for c in results}
    assert {"Syafi'i", "Hanafi", "Maliki", "Hanbali"}.issubset(mazhabs)


def test_new_safinatun_najah_and_dsn_mui_topics(retriever: HybridRetriever) -> None:
    jenazah = retriever.retrieve(
        query="rukun shalat jenazah",
        top_k=3,
        mode="hybrid",
        mazhab_filter="Syafi'i",
    )
    assert len(jenazah) >= 1
    assert jenazah[0].doc_id == "SAF-032"
    assert jenazah[0].relevance_score >= 0.80

    olshop = retriever.retrieve(
        query="ketentuan online shop syariah dsn mui",
        top_k=3,
        mode="hybrid",
        mazhab_filter="Lintas Mazhab / MUI",
    )
    assert len(olshop) >= 1
    assert olshop[0].doc_id == "DSN-146-2021"

    basmalah = retriever.retrieve(
        query="hukum membaca basmalah dalam surat al-fatihah saat shalat",
        top_k=4,
        mode="hybrid",
        mazhab_filter="Semua",
    )
    assert {"Syafi'i", "Hanafi", "Maliki", "Hanbali"}.issubset({c.mazhab for c in basmalah})


def test_out_of_domain_query_scores_low(retriever: HybridRetriever) -> None:
    results = retriever.retrieve(
        query="Bagaimana resep nasi goreng spesial dan rumus fisika kuantum?",
        top_k=3,
        mode="hybrid",
        mazhab_filter="Syafi'i",
    )
    assert len(results) > 0
    assert max(c.relevance_score for c in results) < 0.25
