"""Corpus loading and metadata validation utilities."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Tuple


REQUIRED_FIELDS = (
    "doc_id",
    "source_type",
    "mazhab",
    "book_or_authority",
    "section_or_clause",
    "title",
    "content_id",
)


def default_repo_root() -> Path:
    """Resolve repository root from src/backend/retrieval/corpus_loader.py."""
    return Path(__file__).resolve().parents[3]


def validate_document(doc: Dict) -> Dict:
    """Validate required fields for a single fiqh/fatwa corpus entry."""
    missing = [field for field in REQUIRED_FIELDS if not str(doc.get(field, "")).strip()]
    if missing:
        doc_id = doc.get("doc_id", "<unknown>")
        raise ValueError(f"Document {doc_id} missing required fields: {missing}")

    normalized = dict(doc)
    normalized.setdefault("arabic_keywords", [])
    normalized.setdefault("primary_dalil", "")
    normalized.setdefault("sanad_chain", "")
    normalized.setdefault("source_repository", "")
    normalized.setdefault("source_reference", normalized["book_or_authority"])
    normalized.setdefault("verification_status", "unverified")
    return normalized


def _load_json_files(directory: Path) -> List[Dict]:
    records: List[Dict] = []
    if not directory.exists():
        return records

    for json_path in sorted(directory.glob("*.json")):
        with json_path.open("r", encoding="utf-8") as fh:
            payload = json.load(fh)
        if isinstance(payload, list):
            for entry in payload:
                records.append(validate_document(entry))
        elif isinstance(payload, dict):
            records.append(validate_document(payload))
        else:
            raise ValueError(f"Unsupported JSON structure in {json_path}")
    return records


def load_corpus(corpus_dir: str | Path | None = None) -> Tuple[List[Dict], str]:
    """
    Load fiqh corpus documents.

    Priority:
    1. Explicit `corpus_dir` if provided and contains JSON files.
    2. Production curated directory `data/corpus/*.json` if non-empty.
    3. Verified fallback seed corpus `data/corpus_seed/fiqh_seed_corpus.json`.
    """
    root = default_repo_root()

    if corpus_dir is not None:
        custom_dir = Path(corpus_dir)
        docs = _load_json_files(custom_dir)
        if docs:
            return docs, f"custom:{custom_dir}"
        raise FileNotFoundError(f"No valid corpus JSON files found in {custom_dir}")

    prod_dir = root / "data" / "corpus"
    prod_docs = _load_json_files(prod_dir)
    if prod_docs:
        return prod_docs, "curated"

    seed_dir = root / "data" / "corpus_seed"
    seed_docs = _load_json_files(seed_dir)
    if not seed_docs:
        raise FileNotFoundError(f"Neither {prod_dir} nor {seed_dir} contains valid corpus JSON files.")
    return seed_docs, "seed"
