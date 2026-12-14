"""Hybrid retrieval engine combining BM25 and ChromaDB / NumPy dense vector search."""

from __future__ import annotations

import hashlib
import math
import os
import re
import uuid
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional, Set, Tuple

import numpy as np
from rank_bm25 import BM25Okapi

try:
    import chromadb
except Exception:  # pragma: no cover - optional fallback for constrained serverless runtimes
    chromadb = None  # type: ignore[assignment]

from src.backend.retrieval.corpus_loader import default_repo_root, load_corpus
from src.backend.retrieval.embeddings import get_embedding_function
from src.backend.retrieval.query_normalizer import (
    FIQH_CANONICAL_MAP,
    FIQH_DOMAIN_HINTS_RE,
    FRAMING_META_TOKENS,
    GENERIC_LEGAL_MODIFIERS,
    INDONESIAN_STOPWORDS,
    QUERY_ABBREVIATION_MAP,
    QUERY_PHRASE_RULES,
    QueryCorrector,
    expand_query_colloquialisms,
    normalize_fiqh_text,
    tokenize_indonesian,
    tokenize_query,
)
from src.ethics_core.models import RetrievedChunk


RetrievalMode = Literal["hybrid", "bm25", "dense"]

FOUNDATIONAL_TITLE_MARKERS: Set[str] = {
    "fardhu", "syarat", "macam", "pembagian", "tingkatan", "batal",
    "enam", "tujuh", "lima", "empat", "delapan", "sepuluh",
}

SHALAT_SUBTYPES: Set[str] = {
    "jenazah", "mayit", "jumat", "qashar", "jamak", "sahwi", "berjamaah",
    "gerhana", "istisqa", "khauf", "apd",
}

KITAB_INTENT_RE = re.compile(
    r"\b(?:safinatun|safinah|kasyifatus|fathul\s+q[ao]rib|abu\s+syuja|minhajut|kitab|syafi['’]?i)\b",
    re.IGNORECASE,
)
MUI_INTENT_RE = re.compile(
    r"\b(?:fatwa\s+mui|dsn\s*-?\s*mui|fatwa\s+dsn|mui)\b",
    re.IGNORECASE,
)

__all__ = [
    "FIQH_CANONICAL_MAP",
    "FRAMING_META_TOKENS",
    "GENERIC_LEGAL_MODIFIERS",
    "HybridRetriever",
    "INDONESIAN_STOPWORDS",
    "QUERY_ABBREVIATION_MAP",
    "QUERY_PHRASE_RULES",
    "QueryCorrector",
    "RetrievalMode",
    "expand_query_colloquialisms",
    "normalize_fiqh_text",
    "tokenize_indonesian",
    "tokenize_query",
]


class HybridRetriever:
    """
    Hybrid BM25 + dense vector retriever tuned for Mazhab Syafi'i classical
    kitabs (Safinatun Najah, Kasyifatus Saja, Fathul Qorib) and Fatwa MUI / DSN-MUI.
    """

    def __init__(
        self,
        corpus_dir: str | Path | None = None,
        persist_directory: str | Path | None = None,
        collection_name: Optional[str] = None,
        artifact_path: str | Path | None = None,
        auto_save_artifact: bool = True,
    ) -> None:
        self.documents, self.corpus_source = load_corpus(corpus_dir=corpus_dir)
        self.doc_by_id: Dict[str, Dict] = {doc["doc_id"]: doc for doc in self.documents}
        self.embedding_fn = get_embedding_function()
        self.client = None
        self.collection = None
        self._doc_dense_vecs: Dict[str, np.ndarray] = {}
        self.auto_save_artifact = auto_save_artifact
        self.artifact_path: Optional[Path] = (
            Path(artifact_path)
            if artifact_path is not None
            else (
                default_repo_root() / "data" / "models" / "wafiq_dense_vectors.npz"
                if corpus_dir is None
                else None
            )
        )
        self.corpus_hash: str = ""
        self.vector_source: str = "computed_fallback"

        if chromadb is not None:
            try:
                if persist_directory is not None:
                    self.client = chromadb.PersistentClient(path=str(persist_directory))
                    col_name = collection_name or "wasilah_fiqh_corpus"
                else:
                    self.client = chromadb.EphemeralClient()
                    col_name = collection_name or f"wasilah_fiqh_{uuid.uuid4().hex[:8]}"

                self.collection = self.client.get_or_create_collection(
                    name=col_name,
                    embedding_function=self.embedding_fn,
                    metadata={"hnsw:space": "cosine"},
                )
            except Exception:  # pragma: no cover
                self.client = None
                self.collection = None

        self._index_documents()

    def _build_searchable_text(self, doc: Dict) -> str:
        keywords = " ".join(doc.get("arabic_keywords", []))
        raw = (
            f"{doc['title']} | {doc['mazhab']} | {doc['book_or_authority']} | "
            f"{doc['section_or_clause']} | {doc['content_id']} | {keywords}"
        )
        return normalize_fiqh_text(raw)

    def _index_documents(self) -> None:
        ids: List[str] = []
        docs_text: List[str] = []
        metadatas: List[Dict[str, str]] = []
        self._doc_tokens: Dict[str, List[str]] = {}
        self._doc_token_sets: Dict[str, Set[str]] = {}
        self._doc_substantive_sets: Dict[str, Set[str]] = {}
        self._doc_title_sets: Dict[str, Set[str]] = {}
        self._doc_is_foundational: Dict[str, bool] = {}
        self._vocab_freq: Counter[str] = Counter()
        self._doc_freq: Counter[str] = Counter()

        for doc in self.documents:
            doc_id = doc["doc_id"]
            full_text = self._build_searchable_text(doc)
            tokens = tokenize_indonesian(full_text)
            self._doc_tokens[doc_id] = tokens
            self._doc_token_sets[doc_id] = set(tokens)
            title_tokens = set(tokenize_indonesian(doc["title"]))
            self._doc_title_sets[doc_id] = title_tokens
            self._doc_is_foundational[doc_id] = bool(title_tokens & FOUNDATIONAL_TITLE_MARKERS)

            sub_tokens = tokenize_indonesian(f"{doc['title']} {doc['content_id']}")
            sub_set = {tok for tok in sub_tokens if tok not in FRAMING_META_TOKENS}
            self._doc_substantive_sets[doc_id] = sub_set

            self._vocab_freq.update(sub_tokens)
            self._doc_freq.update(set(tokens))

            ids.append(doc_id)
            docs_text.append(full_text)
            metadatas.append(
                {
                    "doc_id": doc_id,
                    "mazhab": doc["mazhab"],
                    "source_type": doc["source_type"],
                    "book_or_authority": doc["book_or_authority"],
                    "section_or_clause": doc["section_or_clause"],
                    "verification_status": doc.get("verification_status", "unverified"),
                }
            )

        num_docs = max(len(self.documents), 1)
        self._oov_idf: float = math.log(num_docs + 1.0) + 1.0
        self._idf: Dict[str, float] = {
            tok: math.log((num_docs + 1.0) / (df + 1.0)) + 1.0
            for tok, df in self._doc_freq.items()
        }
        self._query_corrector = QueryCorrector(self._vocab_freq)

        self.corpus_hash = self._compute_corpus_hash(ids, docs_text, self.embedding_fn.name())
        loaded_vecs = self._load_vector_artifact(ids, self.corpus_hash)
        if loaded_vecs is not None:
            self._doc_dense_vecs = loaded_vecs
            self.vector_source = "artifact_npz"
        else:
            doc_embeddings = self.embedding_fn(docs_text)
            self._doc_dense_vecs = {
                did: np.asarray(vec, dtype=np.float32) for did, vec in zip(ids, doc_embeddings)
            }
            self.vector_source = "computed_fallback"
            if (
                self.auto_save_artifact
                and self.artifact_path is not None
                and os.getenv("VERCEL") != "1"
            ):
                try:
                    self.save_vector_artifact(self.artifact_path)
                except OSError:
                    pass

        if self.collection is not None:
            existing = self.collection.get()
            if existing and existing.get("ids"):
                self.collection.delete(ids=existing["ids"])

            self.collection.upsert(
                ids=ids,
                documents=docs_text,
                embeddings=[self._doc_dense_vecs[did].tolist() for did in ids],
                metadatas=metadatas,
            )

    @staticmethod
    def _compute_corpus_hash(ids: List[str], docs_text: List[str], embedding_name: str) -> str:
        hasher = hashlib.sha256()
        hasher.update(embedding_name.encode("utf-8"))
        for did, text in zip(ids, docs_text):
            hasher.update(b"\x00")
            hasher.update(did.encode("utf-8"))
            hasher.update(b"\x01")
            hasher.update(text.encode("utf-8"))
        return hasher.hexdigest()

    def _load_vector_artifact(
        self, ids: List[str], expected_hash: str
    ) -> Optional[Dict[str, np.ndarray]]:
        if self.artifact_path is None or not self.artifact_path.exists():
            return None
        try:
            with np.load(self.artifact_path, allow_pickle=False) as archive:
                required_keys = {"doc_ids", "vectors", "corpus_hash", "embedding_name"}
                if not required_keys.issubset(set(archive.files)):
                    return None
                if str(archive["corpus_hash"].item()) != expected_hash:
                    return None
                if str(archive["embedding_name"].item()) != self.embedding_fn.name():
                    return None
                saved_ids = [str(x) for x in archive["doc_ids"].tolist()]
                vectors = np.asarray(archive["vectors"], dtype=np.float32)
                if saved_ids != ids or vectors.ndim != 2 or vectors.shape[0] != len(ids):
                    return None
                return {did: vectors[idx] for idx, did in enumerate(ids)}
        except Exception:
            return None

    def save_vector_artifact(self, target_path: str | Path | None = None) -> Path:
        out_path = Path(target_path) if target_path is not None else self.artifact_path
        if out_path is None:
            out_path = default_repo_root() / "data" / "models" / "wafiq_dense_vectors.npz"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        doc_ids = [doc["doc_id"] for doc in self.documents]
        matrix = np.vstack([self._doc_dense_vecs[did] for did in doc_ids]).astype(np.float32)
        np.savez_compressed(
            out_path,
            doc_ids=np.array(doc_ids),
            vectors=matrix,
            corpus_hash=np.array(self.corpus_hash),
            embedding_name=np.array(self.embedding_fn.name()),
        )
        return out_path

    def analyze_query(self, query: str) -> Tuple[List[str], Dict[str, str]]:
        """Tokenize, expand colloquialisms, and apply bounded typo recovery against corpus vocabulary."""
        raw_tokens = tokenize_query(query)
        return self._query_corrector.correct_tokens(raw_tokens)

    def inspect_query_intent(self, query: str) -> Dict[str, Any]:
        """Extract structured query intent: tokens, core subjects, ambiguity, & explicit source scope."""
        tokens, typo_corrections = self.analyze_query(query)
        dedup_tokens = list(dict.fromkeys(tokens))
        substantive_tokens = {tok for tok in dedup_tokens if tok not in FRAMING_META_TOKENS}
        core_subject_tokens = {
            tok for tok in substantive_tokens if tok not in GENERIC_LEGAL_MODIFIERS
        }

        has_kitab = bool(KITAB_INTENT_RE.search(query))
        has_mui = bool(MUI_INTENT_RE.search(query))
        explicit_mazhab: Optional[str] = None
        if has_kitab and has_mui:
            explicit_mazhab = "Semua"
        elif has_mui:
            explicit_mazhab = "Fatwa MUI"
        elif has_kitab:
            explicit_mazhab = "Syafi'i"

        return {
            "tokens": dedup_tokens,
            "typo_corrections": typo_corrections,
            "substantive_tokens": substantive_tokens,
            "core_subject_tokens": core_subject_tokens,
            "is_ambiguous_generic": bool(dedup_tokens) and len(core_subject_tokens) == 0,
            "explicit_mazhab": explicit_mazhab,
            "dual_source_requested": has_kitab and has_mui,
        }

    def _filter_candidates(self, mazhab_filter: Optional[str]) -> List[Dict]:
        if not mazhab_filter or mazhab_filter.strip().lower() in ("semua", "all"):
            return list(self.documents)

        target = mazhab_filter.strip().lower().replace("’", "'")
        if target in ("syafi'i", "syafii"):
            return [doc for doc in self.documents if doc["mazhab"] == "Syafi'i"]
        if "mui" in target:
            return [doc for doc in self.documents if "mui" in doc["mazhab"].lower()]

        return [
            doc
            for doc in self.documents
            if doc["mazhab"].lower().replace("’", "'") == target
        ]

    def retrieve(
        self,
        query: str,
        top_k: int = 3,
        mode: RetrievalMode = "hybrid",
        mazhab_filter: str = "Semua",
    ) -> List[RetrievedChunk]:
        candidates = self._filter_candidates(mazhab_filter)
        if not candidates:
            return []

        query_tokens, typo_changes = self.analyze_query(query)
        raw_user_tokens = set(tokenize_indonesian(query))
        query_token_set = set(query_tokens)
        query_substantive_set = {tok for tok in query_tokens if tok not in FRAMING_META_TOKENS}
        core_subject_tokens = {
            tok for tok in query_substantive_set if tok not in GENERIC_LEGAL_MODIFIERS
        }
        is_broad_single_topic = (
            len(core_subject_tokens) == 1 and len(query_substantive_set) <= 2
        )
        dual_source_explicit = bool(KITAB_INTENT_RE.search(query) and MUI_INTENT_RE.search(query))

        # Strip conversational fillers while preserving legal modifiers so dense vectors focus cleanly
        normalized_words = [
            tok
            for tok in expand_query_colloquialisms(query).split()
            if (tok not in INDONESIAN_STOPWORDS or tok in GENERIC_LEGAL_MODIFIERS)
        ]
        dense_query_text = " ".join(typo_changes.get(tok, tok) for tok in normalized_words)

        # 1. BM25 scoring across candidate subset
        cand_ids = [doc["doc_id"] for doc in candidates]
        bm25_corpus = [self._doc_tokens[did] for did in cand_ids]
        bm25 = BM25Okapi(bm25_corpus)
        raw_bm25_scores = bm25.get_scores(query_tokens) if query_tokens else [0.0] * len(cand_ids)
        bm25_by_id = {did: float(max(0.0, score)) for did, score in zip(cand_ids, raw_bm25_scores)}

        bm25_ranked = sorted(cand_ids, key=lambda did: bm25_by_id[did], reverse=True)
        worst_rank = len(cand_ids) + 1
        bm25_rank_map = {
            did: (idx + 1 if bm25_by_id[did] > 0.0 else worst_rank)
            for idx, did in enumerate(bm25_ranked)
        }

        # 2. Dense vector similarity (ChromaDB primary, exact NumPy cosine fallback)
        dense_sim_by_id: Dict[str, float] = {did: 0.0 for did in cand_ids}
        if self.collection is not None:
            where_clause = None
            if mazhab_filter and mazhab_filter.strip().lower() not in ("semua", "all"):
                if len({doc["mazhab"] for doc in candidates}) == 1:
                    where_clause = {"mazhab": candidates[0]["mazhab"]}

            chroma_res = self.collection.query(
                query_texts=[dense_query_text or query],
                n_results=min(len(self.documents), max(len(cand_ids), top_k * 2)),
                where=where_clause,
            )
            res_ids = chroma_res.get("ids", [[]])[0]
            res_dists = chroma_res.get("distances", [[]])[0]
            for did, dist in zip(res_ids, res_dists):
                if did in dense_sim_by_id:
                    dense_sim_by_id[did] = max(0.0, min(1.0, 1.0 - float(dist)))
        else:
            q_vec = np.asarray(
                self.embedding_fn([dense_query_text or query])[0], dtype=np.float32
            )
            for did in cand_ids:
                d_vec = self._doc_dense_vecs.get(did)
                if d_vec is not None:
                    dense_sim_by_id[did] = max(0.0, min(1.0, float(np.dot(q_vec, d_vec))))

        dense_ranked = sorted(cand_ids, key=lambda did: dense_sim_by_id[did], reverse=True)
        dense_rank_map = {did: idx + 1 for idx, did in enumerate(dense_ranked)}

        # 3. Combine scores with core-subject grounding, IDF weighting, & sub-topic guards
        rrf_k = 60.0
        scored_rows = []
        is_all_sources = not mazhab_filter or mazhab_filter.strip().lower() in ("semua", "all")
        total_idf = (
            sum(self._idf.get(tok, self._oov_idf) for tok in query_substantive_set)
            if query_substantive_set
            else 0.0
        )

        doc_tokens_map: Dict[str, float] = {}
        core_total_idf = (
            sum(self._idf.get(tok, self._oov_idf) for tok in core_subject_tokens)
            if core_subject_tokens
            else 0.0
        )
        oov_core_count = (
            sum(
                1
                for tok in core_subject_tokens
                if tok not in self._idf and tok in raw_user_tokens
            )
            if core_subject_tokens
            else 0
        )
        oov_core_ratio = (
            oov_core_count / len(core_subject_tokens)
            if core_subject_tokens
            else 0.0
        )

        for did in cand_ids:
            doc = self.doc_by_id[did]
            doc_sub_set = self._doc_substantive_sets[did]
            lex_overlap = len(query_token_set & self._doc_token_sets[did]) / max(len(query_token_set), 1)
            subject_mismatch = bool(core_subject_tokens) and len(core_subject_tokens & doc_sub_set) == 0
            core_coverage = (
                len(core_subject_tokens & doc_sub_set) / len(core_subject_tokens)
                if core_subject_tokens
                else 1.0
            )
            core_sub_lex = (
                sum(
                    self._idf.get(tok, self._oov_idf)
                    for tok in (core_subject_tokens & doc_sub_set)
                ) / core_total_idf
                if core_total_idf > 0
                else core_coverage
            )

            dense_sim = dense_sim_by_id[did]
            bm25_val = bm25_by_id[did]
            title_tokens = self._doc_title_sets[did]
            title_hit = (
                sum(
                    self._idf.get(tok, self._oov_idf)
                    for tok in (query_substantive_set & title_tokens)
                ) / total_idf
                if total_idf > 0
                else (
                    len(query_substantive_set & title_tokens) / max(len(query_substantive_set), 1)
                    if query_substantive_set
                    else 0.0
                )
            )
            core_title_hit = (
                sum(
                    self._idf.get(tok, self._oov_idf)
                    for tok in (core_subject_tokens & title_tokens)
                ) / core_total_idf
                if core_total_idf > 0
                else (
                    len(core_subject_tokens & title_tokens) / len(core_subject_tokens)
                    if core_subject_tokens
                    else 0.0
                )
            )
            unrequested_shalat = (
                (title_tokens & SHALAT_SUBTYPES) - query_token_set
                if "shalat" in core_subject_tokens
                else set()
            )

            if subject_mismatch:
                sub_lex = 0.0
                eff_sub_lex = 0.0
                eff_title_hit = 0.0
                bm25_sig = 0.0
            else:
                if query_substantive_set and total_idf > 0:
                    hit_idf = sum(
                        self._idf.get(tok, self._oov_idf) for tok in (query_substantive_set & doc_sub_set)
                    )
                    sub_lex = hit_idf / total_idf
                else:
                    sub_lex = lex_overlap
                # Promote core overlap only when core tokens hit the title or single-token query,
                # avoiding incidental body mentions ("syarat sah wudhu" -> APD fatwa) inflating sub_lex.
                if core_coverage >= 0.85 and (core_title_hit > 0.0 or len(query_substantive_set) == 1):
                    eff_sub_lex = max(sub_lex, 0.85 * core_sub_lex)
                elif core_title_hit >= 0.45 and core_coverage >= 0.45 and oov_core_count == 0:
                    eff_sub_lex = max(sub_lex, 0.72 * core_sub_lex)
                else:
                    eff_sub_lex = sub_lex
                eff_title_hit = max(title_hit, 0.80 * core_title_hit)
                bm25_raw_sig = (bm25_val / (bm25_val + 1.8)) if bm25_val > 0 else 0.0
                bm25_sig = (
                    bm25_raw_sig * min(1.0, eff_sub_lex * 2.5) if query_substantive_set else bm25_raw_sig
                )

            if mode == "bm25":
                rank_score = bm25_val
                calibrated = min(0.14, 0.30 * dense_sim) if subject_mismatch else min(
                    1.0, 0.60 * eff_sub_lex + 0.40 * bm25_sig
                )
            elif mode == "dense":
                rank_score = dense_sim
                calibrated = min(0.14, 0.30 * dense_sim) if subject_mismatch else min(
                    1.0, 0.70 * dense_sim + 0.30 * eff_sub_lex
                )
            else:
                rrf = (1.0 / (rrf_k + bm25_rank_map[did])) + (1.0 / (rrf_k + dense_rank_map[did]))
                syafii_tie_boost = (
                    0.0006
                    if (is_all_sources and not subject_mismatch and doc["mazhab"] == "Syafi'i")
                    else 0.0
                )
                overview_boost = (
                    0.0018
                    if (
                        is_broad_single_topic
                        and not subject_mismatch
                        and not unrequested_shalat
                        and bool(core_subject_tokens & title_tokens)
                        and self._doc_is_foundational[did]
                    )
                    else 0.0
                )
                title_rank_boost = (
                    (0.0035 * title_hit)
                    + (0.0008 * core_title_hit)
                    + (0.0030 if (title_hit >= 0.85 and not unrequested_shalat) else 0.0)
                )
                spec_penalty = (
                    0.0055 * len(unrequested_shalat)
                    if (not subject_mismatch and unrequested_shalat)
                    else 0.0
                )
                rank_score = (
                    rrf
                    + syafii_tie_boost
                    + overview_boost
                    + title_rank_boost
                    + (0.0040 * eff_sub_lex)
                    + (0.0020 * bm25_sig)
                    + (0.0020 * dense_sim)
                    - spec_penalty
                )
                if subject_mismatch:
                    rank_score *= 0.15

                if subject_mismatch:
                    calibrated = min(0.14, 0.30 * dense_sim)
                else:
                    min_dense_gate = 0.08 if len(core_subject_tokens) <= 1 else 0.20
                    lex_corroborated = (
                        (eff_sub_lex >= 0.45 and dense_sim >= min_dense_gate and bm25_val > 0)
                        or (core_title_hit >= 0.50 and core_coverage >= 0.85 and bm25_val >= 2.0)
                        or (
                            core_title_hit >= 0.45
                            and dense_sim >= min_dense_gate
                            and bm25_val >= 4.0
                            and oov_core_count == 0
                        )
                    )
                    if lex_corroborated:
                        dense_scaled = min(1.0, dense_sim / 0.45)
                        calibrated = min(
                            0.98,
                            (0.28 * dense_scaled) + (0.35 * eff_sub_lex) + (0.22 * bm25_sig) + (0.15 * eff_title_hit),
                        )
                    else:
                        calibrated = min(1.0, (0.42 * dense_sim) + (0.38 * eff_sub_lex) + (0.20 * bm25_sig))
                        if core_coverage < 0.40 and dense_sim < 0.22:
                            calibrated = min(0.22, calibrated)

                    # Incidental body-only mentions without title match or semantic alignment
                    raw_sub_count = len(raw_user_tokens & query_substantive_set)
                    if core_title_hit == 0.0 and dense_sim < min_dense_gate:
                        if raw_sub_count >= 2 or dense_sim <= 0.02:
                            calibrated = min(0.22, calibrated)
                        else:
                            calibrated = min(0.42, calibrated)

                    # Out-of-vocabulary heavy OOD queries (e.g. "pajak karbon blockchain NFT")
                    if (
                        (oov_core_count >= 2 and (oov_core_ratio >= 0.45 or core_coverage < 0.65))
                        or (oov_core_count >= 1 and core_title_hit == 0.0 and oov_core_ratio >= 0.45)
                    ):
                        calibrated = min(0.20, calibrated)

                    # Guard against trivia/news OOD prompts (e.g. "siapa presiden indonesia sekarang")
                    # whose single non-domain word happens to appear incidentally in a historical backdrop.
                    has_domain_hint = bool(FIQH_DOMAIN_HINTS_RE.search(query)) or bool(
                        FIQH_DOMAIN_HINTS_RE.search(dense_query_text or "")
                    )
                    if (
                        not has_domain_hint
                        and core_title_hit == 0.0
                        and dense_sim < 0.35
                    ):
                        calibrated = min(0.20, calibrated)

            scored_rows.append(
                (rank_score, round(calibrated, 4), doc, bm25_val, dense_sim, bool(unrequested_shalat), core_coverage)
            )

        scored_rows.sort(key=lambda item: (item[0], item[1]), reverse=True)

        results: List[RetrievedChunk] = []
        top_calibrated = scored_rows[0][1] if scored_rows else 0.0
        min_secondary = max(0.38, top_calibrated * 0.65)

        if is_all_sources and top_calibrated >= 0.25 and dual_source_explicit:
            # Explicit dual-source query ("Fathul Qorib dan Fatwa MUI"): pair best Kitab Syafi'i + best Fatwa MUI
            best_kitab = next(
                (r for r in scored_rows if r[2]["mazhab"] == "Syafi'i" and not r[5] and r[1] >= 0.28 and r[6] > 0),
                None,
            )
            best_mui = next(
                (r for r in scored_rows if "mui" in r[2]["mazhab"].lower() and not r[5] and r[1] >= 0.28 and r[6] > 0),
                None,
            )
            selected_rows = []
            used_ids: Set[str] = set()
            if best_kitab:
                selected_rows.append(best_kitab)
                used_ids.add(best_kitab[2]["doc_id"])
            if best_mui and best_mui[2]["doc_id"] not in used_ids:
                selected_rows.append(best_mui)
                used_ids.add(best_mui[2]["doc_id"])
            for row in scored_rows[:top_k]:
                if len(selected_rows) >= top_k:
                    break
                if row[2]["doc_id"] not in used_ids and not row[5] and row[1] >= min_secondary:
                    selected_rows.append(row)
                    used_ids.add(row[2]["doc_id"])
            if not selected_rows:
                selected_rows = scored_rows[:top_k]
        elif is_all_sources and top_calibrated >= 0.25:
            # Normal "Semua" query: include complementary other source if genuinely relevant
            selected_rows = []
            used_ids: Set[str] = set()
            for idx, row in enumerate(scored_rows[:top_k]):
                if idx == 0 or (row[1] >= min_secondary and not row[5] and row[6] > 0):
                    selected_rows.append(row)
                    used_ids.add(row[2]["doc_id"])

            represented = {r[2]["mazhab"] for r in selected_rows}
            companion_threshold = max(0.30, top_calibrated * 0.38)
            for row in scored_rows[1:]:
                m_name = row[2]["mazhab"]
                if (
                    m_name not in represented
                    and not row[5]
                    and row[1] >= companion_threshold
                    and row[6] >= 0.35
                    and row[3] >= 3.0
                ):
                    if len(selected_rows) >= top_k:
                        selected_rows = selected_rows[: top_k - 1] + [row]
                    else:
                        selected_rows.append(row)
                    represented.add(m_name)
                    used_ids.add(row[2]["doc_id"])
                    break
            # Order genuinely comparable Kitab Syafi'i first when paired with Fatwa MUI
            # without ever promoting a weak (<0.50) tangential companion over a strong MUI hit.
            if len(represented) > 1 and any(
                r[2]["mazhab"] == "Syafi'i" and r[1] >= max(0.50, top_calibrated * 0.65)
                for r in selected_rows
            ):
                selected_rows.sort(key=lambda r: (0 if r[2]["mazhab"] == "Syafi'i" else 1, -r[0]))
            selected_rows = selected_rows[:top_k]
        else:
            selected_rows = [
                row
                for idx, row in enumerate(scored_rows[:top_k])
                if not (
                    idx > 0
                    and top_calibrated >= 0.25
                    and (row[1] < min_secondary or row[5])
                )
            ]

        for rank_score, calibrated, doc, bm25_val, dense_sim, _unreq, _cov in selected_rows:
            results.append(
                RetrievedChunk(
                    doc_id=doc["doc_id"],
                    source_type=doc["source_type"],
                    mazhab=doc["mazhab"],
                    book_or_authority=doc["book_or_authority"],
                    section_or_clause=doc["section_or_clause"],
                    title=doc["title"],
                    content_id=doc["content_id"],
                    matan_ar=doc.get("matan_ar", ""),
                    primary_dalil=doc.get("primary_dalil", ""),
                    sanad_chain=doc.get("sanad_chain", ""),
                    source_repository=doc.get("source_repository", ""),
                    source_reference=doc.get("source_reference", doc["book_or_authority"]),
                    verification_status=doc.get("verification_status", "unverified"),
                    relevance_score=calibrated,
                    bm25_score=round(bm25_val, 4),
                    dense_score=round(dense_sim, 4),
                    rrf_score=round(rank_score, 6),
                )
            )
        return results

    def get_document(self, doc_id: str) -> Optional[Dict]:
        return self.doc_by_id.get(doc_id)

    def stats(self) -> Dict:
        by_mazhab: Dict[str, int] = {}
        by_status: Dict[str, int] = {}
        for doc in self.documents:
            m = doc["mazhab"]
            by_mazhab[m] = by_mazhab.get(m, 0) + 1
            s = doc.get("verification_status", "unverified")
            by_status[s] = by_status.get(s, 0) + 1
        return {
            "total_documents": len(self.documents),
            "corpus_source": self.corpus_source,
            "by_mazhab": by_mazhab,
            "by_verification_status": by_status,
        }
