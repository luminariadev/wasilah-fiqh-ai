"""Hybrid retrieval engine combining BM25 and ChromaDB dense vector search."""

from __future__ import annotations

import re
import uuid
from pathlib import Path
from typing import Dict, List, Literal, Optional, Set

import chromadb
from rank_bm25 import BM25Okapi

from src.backend.retrieval.corpus_loader import load_corpus
from src.backend.retrieval.embeddings import get_embedding_function
from src.ethics_core.models import RetrievedChunk


RetrievalMode = Literal["hybrid", "bm25", "dense"]

INDONESIAN_STOPWORDS: Set[str] = {
    "apa", "apakah", "bagaimana", "siapa", "kapan", "dimana", "mengapa", "kenapa",
    "yang", "dan", "atau", "di", "ke", "dari", "untuk", "dengan", "pada", "dalam",
    "tentang", "saja", "hal", "cara", "menurut", "ada", "tidak", "bila", "jika",
    "apabila", "itu", "ini", "tersebut", "adalah", "yaitu", "yakni", "oleh", "sebagai",
    "bagi", "saat", "ketika", "karena", "sebab", "agar", "supaya", "dapat", "bisa",
    "boleh", "harus", "wajib", "secara", "antara", "satu", "dua", "tiga", "empat",
    "hukum", "penjelasan", "tolong", "jelaskan", "sebutkan", "perbandingan",
}

FRAMING_META_TOKENS: Set[str] = {
    "kitab", "safinatun", "najah", "matan", "ghayah", "taqrib", "fathul", "qarib",
    "minhajut", "thalibin", "abu", "syuja", "mughni", "hidayah", "mudawwanah", "majmu",
    "mazhab", "syafii", "hanafi", "maliki", "hanbali", "fatwa", "mui", "dsn",
    "ijtima", "ulama", "fikih", "fiqih", "bab", "fasal", "ketentuan", "pandangan",
    "pendapat", "islam", "islami", "tahun", "nomor", "no", "2017", "2018", "2021",
    "nawawi", "salim", "imam", "syaikh", "kasyifatus", "saja",
}

FIQH_CANONICAL_MAP: Dict[str, str] = {
    "solat": "shalat",
    "sholat": "shalat",
    "salat": "shalat",
    "sembahyang": "shalat",
    "shalah": "shalat",
    "wudu": "wudhu",
    "wudlu": "wudhu",
    "berwudhu": "wudhu",
    "berwudu": "wudhu",
    "tayammum": "tayamum",
    "bertayamum": "tayamum",
    "bertayammum": "tayamum",
    "hadast": "hadas",
    "hadats": "hadas",
    "aurot": "aurat",
    "fardu": "fardhu",
    "fardlu": "fardhu",
    "membatalkan": "batal",
    "pembatal": "batal",
    "dibatalkan": "batal",
    "batalnya": "batal",
    "mubthilat": "batal",
    "bathilatus": "batal",
    "syafiiyah": "syafii",
    "syafiiyyah": "syafii",
    "syafiyah": "syafii",
    "safii": "syafii",
    "safinah": "safinatun",
    "safinatunnajah": "safinatun",
    "hanafiyah": "hanafi",
    "malikiyah": "maliki",
    "hanabilah": "hanbali",
    "hambali": "hanbali",
    "ramadan": "ramadhan",
    "shaum": "puasa",
    "shiyam": "puasa",
    "berpuasa": "puasa",
    "kunut": "qunut",
    "qasar": "qashar",
    "qosor": "qashar",
    "kosor": "qashar",
    "mengqashar": "qashar",
    "jama": "jamak",
    "menjamak": "jamak",
    "khiar": "khiyar",
    "qard": "qardh",
    "utang": "qardh",
    "hutang": "qardh",
    "pinjaman": "qardh",
    "muatah": "muathah",
    "kripto": "cryptocurrency",
    "crypto": "cryptocurrency",
    "bitcoin": "cryptocurrency",
    "hoax": "hoaks",
    "gibah": "ghibah",
    "tabayun": "tabayyun",
    "jakat": "zakat",
    "bersuci": "suci",
    "thaharah": "suci",
    "toharoh": "suci",
    "mensucikan": "suci",
    "menyucikan": "suci",
    "disucikan": "suci",
    "sentuh": "sentuhan",
    "bersentuhan": "sentuhan",
    "menyentuh": "sentuhan",
    "diperjualbelikan": "jual",
    "berjualan": "jual",
    "junub": "mandi",
    "janabah": "mandi",
    "ghusl": "mandi",
    "solatnya": "shalat",
    "shalatnya": "shalat",
    "kulah": "qullah",
    "kullah": "qullah",
    "qulah": "qullah",
    "mustamal": "mustamal",
    "mutanajis": "mutanajjis",
    "musyamas": "musyammas",
    "mutlaq": "mutlak",
    "thohur": "thahur",
    "najisnya": "najis",
    "airnya": "air",
    "jumah": "jumat",
    "jumatan": "jumat",
    "khotbah": "khutbah",
    "kutbah": "khutbah",
    "jenasah": "jenazah",
    "janazah": "jenazah",
    "mayat": "mayit",
    "haidl": "haid",
    "mens": "haid",
    "menstruasi": "haid",
    "cebok": "istinja",
    "balig": "baligh",
    "gadai": "rahn",
    "sewa": "ijarah",
    "menyewa": "ijarah",
    "titipan": "wadiah",
    "menitipkan": "wadiah",
    "pinjam": "ariyah",
    "basmallah": "basmalah",
    "bismillah": "basmalah",
    "jamaah": "berjamaah",
    "berjamaah": "berjamaah",
    "olshop": "online",
    "ecommerce": "online",
    "marketplace": "online",
    "profesi": "penghasilan",
    "gaji": "penghasilan",
    "asuransi": "asuransi",
    "fidiyah": "fidyah",
    "qodho": "qadha",
    "qodo": "qadha",
    "qodlo": "qadha",
    "kafan": "kafan",
    "mengkafani": "kafan",
    "menguburkan": "kubur",
    "kuburan": "kubur",
}


def normalize_fiqh_text(text: str) -> str:
    """Normalize common Indonesian fiqih spelling variants for consistent dense & BM25 matching."""
    cleaned = text.lower().replace("'", "").replace("’", "")
    tokens = re.findall(r"[a-z0-9]+", cleaned)
    mapped = [FIQH_CANONICAL_MAP.get(tok, tok) for tok in tokens]
    return " ".join(mapped)


def tokenize_indonesian(text: str) -> List[str]:
    """Lowercase alphanumeric tokenization with Indonesian fiqih normalization & stopword filtering."""
    normalized = normalize_fiqh_text(text)
    raw_tokens = normalized.split()
    filtered = [tok for tok in raw_tokens if len(tok) > 1 and tok not in INDONESIAN_STOPWORDS]
    return filtered if filtered else raw_tokens


class HybridRetriever:
    """
    Hybrid BM25 + ChromaDB retriever with Reciprocal Rank Fusion (RRF)
    and explicit Mazhab filtering/prioritization.
    """

    def __init__(
        self,
        corpus_dir: str | Path | None = None,
        persist_directory: str | Path | None = None,
        collection_name: Optional[str] = None,
    ) -> None:
        self.documents, self.corpus_source = load_corpus(corpus_dir=corpus_dir)
        self.doc_by_id: Dict[str, Dict] = {doc["doc_id"]: doc for doc in self.documents}
        self.embedding_fn = get_embedding_function()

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

        for doc in self.documents:
            doc_id = doc["doc_id"]
            full_text = self._build_searchable_text(doc)
            tokens = tokenize_indonesian(full_text)
            self._doc_tokens[doc_id] = tokens
            self._doc_token_sets[doc_id] = set(tokens)
            self._doc_title_sets[doc_id] = set(tokenize_indonesian(doc["title"]))
            sub_tokens = tokenize_indonesian(f"{doc['title']} {doc['content_id']}")
            self._doc_substantive_sets[doc_id] = {
                tok for tok in sub_tokens if tok not in FRAMING_META_TOKENS
            }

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

        existing = self.collection.get()
        if existing and existing.get("ids"):
            self.collection.delete(ids=existing["ids"])

        self.collection.upsert(ids=ids, documents=docs_text, metadatas=metadatas)

    def _filter_candidates(self, mazhab_filter: Optional[str]) -> List[Dict]:
        if not mazhab_filter or mazhab_filter.strip().lower() in ("semua", "all"):
            return list(self.documents)

        target = mazhab_filter.strip().lower().replace("’", "'")
        matched = [
            doc
            for doc in self.documents
            if doc["mazhab"].lower().replace("’", "'") == target
            or target in doc["mazhab"].lower().replace("’", "'")
        ]
        return matched

    def retrieve(
        self,
        query: str,
        top_k: int = 3,
        mode: RetrievalMode = "hybrid",
        mazhab_filter: str = "Syafi'i",
    ) -> List[RetrievedChunk]:
        candidates = self._filter_candidates(mazhab_filter)
        if not candidates:
            return []

        query_tokens = tokenize_indonesian(query)
        query_token_set = set(query_tokens)
        query_substantive_set = {tok for tok in query_tokens if tok not in FRAMING_META_TOKENS}

        # 1. BM25 scoring across candidate subset
        cand_ids = [doc["doc_id"] for doc in candidates]
        bm25_corpus = [self._doc_tokens[did] for did in cand_ids]
        bm25 = BM25Okapi(bm25_corpus)
        raw_bm25_scores = bm25.get_scores(query_tokens) if query_tokens else [0.0] * len(cand_ids)
        bm25_by_id = {did: float(max(0.0, score)) for did, score in zip(cand_ids, raw_bm25_scores)}

        bm25_ranked = sorted(cand_ids, key=lambda did: bm25_by_id[did], reverse=True)
        bm25_rank_map = {did: idx + 1 for idx, did in enumerate(bm25_ranked)}

        # 2. ChromaDB dense vector query
        dense_sim_by_id: Dict[str, float] = {did: 0.0 for did in cand_ids}
        where_clause = None
        if mazhab_filter and mazhab_filter.strip().lower() not in ("semua", "all"):
            if len({doc["mazhab"] for doc in candidates}) == 1:
                where_clause = {"mazhab": candidates[0]["mazhab"]}

        chroma_res = self.collection.query(
            query_texts=[normalize_fiqh_text(query)],
            n_results=min(len(self.documents), max(len(cand_ids), top_k * 2)),
            where=where_clause,
        )
        res_ids = chroma_res.get("ids", [[]])[0]
        res_dists = chroma_res.get("distances", [[]])[0]
        for did, dist in zip(res_ids, res_dists):
            if did in dense_sim_by_id:
                dense_sim_by_id[did] = max(0.0, min(1.0, 1.0 - float(dist)))

        dense_ranked = sorted(cand_ids, key=lambda did: dense_sim_by_id[did], reverse=True)
        dense_rank_map = {did: idx + 1 for idx, did in enumerate(dense_ranked)}

        # 3. Combine scores according to retrieval mode
        rrf_k = 60.0
        scored_rows = []
        is_all_mazhab = not mazhab_filter or mazhab_filter.strip().lower() in ("semua", "all")

        for did in cand_ids:
            doc = self.doc_by_id[did]
            lex_overlap = len(query_token_set & self._doc_token_sets[did]) / max(len(query_token_set), 1)
            if query_substantive_set:
                sub_lex = len(query_substantive_set & self._doc_substantive_sets[did]) / len(query_substantive_set)
            else:
                sub_lex = lex_overlap

            bm25_val = bm25_by_id[did]
            bm25_raw_sig = (bm25_val / (bm25_val + 2.0)) if bm25_val > 0 else 0.0
            # Gate lexical BM25 confidence by substantive topic overlap to resist kitab/mazhab baiting
            bm25_sig = bm25_raw_sig * min(1.0, sub_lex * 2.5) if query_substantive_set else bm25_raw_sig
            dense_sim = dense_sim_by_id[did]

            if mode == "bm25":
                rank_score = bm25_val
                calibrated = min(1.0, 0.60 * sub_lex + 0.40 * bm25_sig)
            elif mode == "dense":
                rank_score = dense_sim
                calibrated = min(1.0, 0.70 * dense_sim + 0.30 * sub_lex)
            else:
                rrf = (1.0 / (rrf_k + bm25_rank_map[did])) + (1.0 / (rrf_k + dense_rank_map[did]))
                # Mild tie-breaker prioritizing Syafi'i when comparing all mazhabs without overriding RRF rank
                syafii_tie_boost = 0.0002 if (is_all_mazhab and doc["mazhab"] == "Syafi'i") else 0.0
                rank_score = rrf + syafii_tie_boost + (0.001 * sub_lex)
                if sub_lex >= 0.45 and dense_sim >= 0.25 and bm25_val > 0:
                    dense_scaled = min(1.0, dense_sim / 0.50)
                    title_tokens = self._doc_title_sets[did]
                    title_hit = (
                        len(query_substantive_set & title_tokens) / max(len(query_substantive_set), 1)
                        if query_substantive_set
                        else 0.0
                    )
                    calibrated = min(
                        0.98,
                        (0.32 * dense_scaled) + (0.33 * sub_lex) + (0.20 * bm25_sig) + (0.15 * title_hit),
                    )
                else:
                    calibrated = min(1.0, (0.45 * dense_sim) + (0.35 * sub_lex) + (0.20 * bm25_sig))

            scored_rows.append((rank_score, round(calibrated, 4), doc, bm25_val, dense_sim))

        scored_rows.sort(key=lambda item: (item[0], item[1]), reverse=True)

        results: List[RetrievedChunk] = []
        top_calibrated = scored_rows[0][1] if scored_rows else 0.0
        min_secondary = max(0.30, top_calibrated * 0.58) if is_all_mazhab else max(0.40, top_calibrated * 0.72)

        if is_all_mazhab and top_k >= 4 and top_calibrated >= 0.25:
            strong_pool = [
                row
                for idx, row in enumerate(scored_rows[: max(top_k * 3, 12)])
                if idx == 0 or row[1] >= min_secondary
            ]
            selected_rows = []
            seen_mazhabs: Set[str] = set()
            used_doc_ids: Set[str] = set()
            for row in strong_pool:
                m_key = row[2]["mazhab"]
                if m_key not in seen_mazhabs:
                    selected_rows.append(row)
                    seen_mazhabs.add(m_key)
                    used_doc_ids.add(row[2]["doc_id"])
                    if len(selected_rows) >= top_k:
                        break
            if len(selected_rows) < top_k:
                for row in strong_pool:
                    if row[2]["doc_id"] not in used_doc_ids:
                        selected_rows.append(row)
                        used_doc_ids.add(row[2]["doc_id"])
                        if len(selected_rows) >= top_k:
                            break
        else:
            selected_rows = [
                row
                for idx, row in enumerate(scored_rows[:top_k])
                if not (idx > 0 and top_calibrated >= 0.25 and row[1] < min_secondary)
            ]

        for rank_score, calibrated, doc, bm25_val, dense_sim in selected_rows:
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
            s = doc.get("verification_status", "unverified")
            by_mazhab[m] = by_mazhab.get(m, 0) + 1
            by_status[s] = by_status.get(s, 0) + 1
        return {
            "total_documents": len(self.documents),
            "corpus_source": self.corpus_source,
            "by_mazhab": by_mazhab,
            "by_verification_status": by_status,
        }
