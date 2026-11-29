"""Grounded LLM service with clean structured Indonesian prose synthesis."""

from __future__ import annotations

import os
import re
from collections import OrderedDict
from dataclasses import dataclass
from typing import List, Sequence, Set

import httpx

from src.backend.retrieval.query_normalizer import FRAMING_META_TOKENS, tokenize_query
from src.ethics_core.models import RetrievedChunk


@dataclass
class GenerationOutput:
    answer: str
    generation_mode: str


def clean_prose(text: str) -> str:
    """Remove robotic dash artifacts (---, --, em-dash) while keeping prose clean."""
    cleaned = re.sub(r"-{2,}", " ", text)
    cleaned = cleaned.replace(" — ", ", ").replace("—", ", ")
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
    return cleaned.strip()


def format_content_naturally(content: str) -> str:
    """
    Convert dense inline numbered items like '(1) A; (2) B; dan (3) C.'
    into clean Markdown numbered lists when there are 3+ numbered points.
    """
    text = clean_prose(content)
    matches = list(re.finditer(r"\((\d+)\)\s+", text))
    if len(matches) < 3:
        return text

    intro = text[: matches[0].start()].strip()
    intro = re.sub(r"[:;,]+$", "", intro).strip()
    items: List[str] = []
    for idx, match in enumerate(matches):
        start = match.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(text)
        chunk = text[start:end].strip()
        chunk = re.sub(r"(?:\s*[;,]\s*(?:dan|serta)\s*|\s*[;,]+\s*)$", "", chunk, flags=re.IGNORECASE).strip()
        chunk = re.sub(r"^(?:dan|serta)\s+", "", chunk, flags=re.IGNORECASE).strip()
        if chunk and not chunk.endswith("."):
            chunk += "."
        if chunk:
            items.append(f"{idx + 1}. {chunk[0].upper() + chunk[1:] if len(chunk) > 1 else chunk.upper()}")

    parts: List[str] = []
    if intro:
        parts.append(f"{intro}:")
    parts.extend(items)
    return "\n".join(parts)


def shorten_book_name(book_or_authority: str) -> str:
    """Keep primary title readable without dash artifacts."""
    return clean_prose(book_or_authority)


def _reference_kind_label(source_type: str) -> str:
    lower = source_type.lower()
    if "fatwa" in lower or "mui" in lower:
        return "Fatwa MUI"
    return "Kitab"


def _select_focused_single_mazhab_items(
    query: str, items: List[RetrievedChunk]
) -> List[RetrievedChunk]:
    """
    Avoid polluting focused answers with tangential secondary documents.
    Include secondary chunks only for broad short queries or multi-concept queries
    where a secondary doc uniquely covers distinct substantive query tokens.
    """
    if len(items) <= 1:
        return items

    primary = items[0]
    q_words = [w for w in query.strip().split() if w]
    q_tokens: Set[str] = {t for t in tokenize_query(query) if t not in FRAMING_META_TOKENS}
    primary_title_tokens: Set[str] = set(tokenize_query(f"{primary.title} {primary.section_or_clause}"))

    selected: List[RetrievedChunk] = [primary]
    is_broad_short = len(q_words) <= 2

    for extra in items[1:]:
        if is_broad_short and extra.relevance_score >= 0.72:
            selected.append(extra)
            continue
        extra_title_tokens: Set[str] = set(tokenize_query(f"{extra.title} {extra.section_or_clause}"))
        uncovered_query_tokens = q_tokens - primary_title_tokens
        if (
            uncovered_query_tokens
            and (uncovered_query_tokens & extra_title_tokens)
            and extra.relevance_score >= 0.65
        ):
            selected.append(extra)

    return selected


def _format_reference_entry(item: RetrievedChunk) -> str:
    label = _reference_kind_label(item.source_type)
    book = shorten_book_name(item.book_or_authority)
    clause = clean_prose(item.section_or_clause)
    title = clean_prose(item.title)
    doc_id = item.doc_id
    lines = [
        f"* **{label}:** *{book}*, {clause} ([{doc_id}]).",
        f"  * **Link Dokumen:** [Buka Rujukan {doc_id} ({title})](/pustaka?doc={doc_id})",
    ]
    if item.source_repository:
        repo = clean_prose(item.source_repository).replace(" , ", ", ")
        lines.append(f"  * **Repositori:** {repo}")
    return "\n".join(lines)


class GroundedLLMService:
    """
    Synthesizes natural Indonesian answers strictly from retrieved fiqh passages.
    Supports optional Gemini / OpenAI-compatible providers via environment variables,
    and automatically falls back to deterministic structured prose synthesis.
    """

    def __init__(self) -> None:
        self.provider = os.getenv("LLM_PROVIDER", "grounded_extractive").strip().lower()
        self.gemini_api_key = os.getenv("GEMINI_API_KEY", "").strip()
        self.gemini_model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
        self.openai_api_key = os.getenv("OPENAI_API_KEY", "").strip()
        self.openai_base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").strip().rstrip("/")
        self.openai_model = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()

    def active_provider_name(self) -> str:
        if self.provider == "gemini" and self.gemini_api_key:
            return f"gemini:{self.gemini_model}"
        if self.provider == "openai_compatible" and self.openai_api_key:
            return f"openai_compatible:{self.openai_model}"
        return "grounded_extractive"

    @staticmethod
    def _build_prompt(query: str, chunks: Sequence[RetrievedChunk]) -> str:
        context_lines: List[str] = []
        for chunk in chunks:
            context_lines.append(
                f"* [{chunk.doc_id}] Mazhab: {chunk.mazhab} | Sumber: {chunk.book_or_authority} "
                f"({chunk.section_or_clause}) | Tautan: /pustaka?doc={chunk.doc_id}\n  Isi: {chunk.content_id}"
            )
        context_block = "\n".join(context_lines)
        return (
            "Anda adalah WasilahFiqh, asisten pencarian rujukan fikih yang ramah, jernih, dan ilmiah (bukan mufti independen).\n"
            "Aturan ketat:\n"
            "1. Jawab HANYA berdasarkan kutipan konteks di bawah. Dilarang menambah dalil, angka, atau URL di luar konteks.\n"
            "2. Gunakan struktur tepat dua bagian:\n"
            "   - **1. Jawaban** (prosa jernih, sebutkan Mazhab dan nama Kitab/Fatwa secara alami; bila lebih dari satu mazhab, pisahkan per subbagian **Mazhab ...**).\n"
            "   - **2. Sumber Referensi** (daftar poin Kitab/Fatwa MUI disertai tag tepat `[DOC_ID]` dan link dokumen `/pustaka?doc=DOC_ID`).\n"
            "3. Akhiri dengan kutipan catatan: `> **Catatan WasilahFiqh:** Jawaban ini berfungsi sebagai instrumen bantu pencarian rujukan (*wasilah*) berdasarkan korpus terkurasi, bukan merupakan fatwa hukum independen.`\n"
            "4. Gunakan bahasa Indonesia yang mengalir, bersih, tanpa garis pemisah (---- atau em-dash).\n\n"
            f"Pertanyaan: {query}\n\n"
            f"Konteks Rujukan Terkurasi:\n{context_block}\n\n"
            "Jawaban Terstruktur (Bahasa Indonesia):"
        )

    @staticmethod
    def synthesize_extractive(query: str, chunks: Sequence[RetrievedChunk]) -> str:
        """Deterministic structured Indonesian synthesis matching WasilahFiqh 2-section reference layout."""
        grouped: "OrderedDict[str, List[RetrievedChunk]]" = OrderedDict()
        for chunk in chunks:
            grouped.setdefault(chunk.mazhab, []).append(chunk)

        answer_parts: List[str] = ["**1. Jawaban**"]
        ref_entries: List[str] = []

        if len(grouped) > 1:
            mazhab_list = ", ".join(grouped.keys())
            answer_parts.append(
                f"Berikut penjelasan dari rujukan lintas mazhab ({mazhab_list}) yang disusun terpisah "
                "sesuai kitab dan fatwa sumber masing-masing:"
            )
            for mazhab, items in grouped.items():
                answer_parts.append(f"**Mazhab {mazhab}**")
                for item in items:
                    book = shorten_book_name(item.book_or_authority)
                    clause = clean_prose(item.section_or_clause)
                    body = format_content_naturally(item.content_id)
                    answer_parts.append(f"Berdasarkan *{book}* ({clause}):\n{body}")
                    ref_entries.append(_format_reference_entry(item))
        else:
            only_mazhab = next(iter(grouped.keys()))
            focused_items = _select_focused_single_mazhab_items(query, grouped[only_mazhab])
            primary = focused_items[0]
            book = shorten_book_name(primary.book_or_authority)
            clause = clean_prose(primary.section_or_clause)
            primary_body = format_content_naturally(primary.content_id)

            answer_parts.append(
                f"Menurut rujukan **Mazhab {only_mazhab}** dalam *{book}* ({clause}):\n\n{primary_body}"
            )
            ref_entries.append(_format_reference_entry(primary))

            for extra in focused_items[1:]:
                ex_book = shorten_book_name(extra.book_or_authority)
                ex_clause = clean_prose(extra.section_or_clause)
                ex_body = format_content_naturally(extra.content_id)
                answer_parts.append(
                    f"Melengkapi pembahasan tersebut dalam *{ex_book}* ({ex_clause}):\n\n{ex_body}"
                )
                ref_entries.append(_format_reference_entry(extra))

            if len(query.strip().split()) <= 2 and len(focused_items) > 1:
                answer_parts.append(
                    "Jika ingin mendalami bagian tertentu, Anda dapat menanyakan langsung "
                    "rincian syarat, rukun, atau hal yang membatalkannya."
                )

        sections = [
            "\n\n".join(answer_parts),
            "**2. Sumber Referensi**\n" + "\n".join(ref_entries),
            "> **Catatan WasilahFiqh:** Jawaban ini berfungsi sebagai instrumen bantu pencarian "
            "rujukan (*wasilah*) berdasarkan korpus terkurasi, bukan merupakan fatwa hukum independen.",
        ]
        return "\n\n".join(sections).strip()

    def _call_gemini(self, prompt: str) -> str:
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.gemini_model}:generateContent"
        )
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.1},
        }
        with httpx.Client(timeout=15.0) as client:
            resp = client.post(url, params={"key": self.gemini_api_key}, json=payload)
            resp.raise_for_status()
            data = resp.json()
        candidates = data.get("candidates", [])
        parts = candidates[0]["content"]["parts"]
        text = "".join(p.get("text", "") for p in parts).strip()
        if not text:
            raise ValueError("Empty Gemini response")
        return clean_prose(text)

    def _call_openai_compatible(self, prompt: str) -> str:
        url = f"{self.openai_base_url}/chat/completions"
        headers = {"Authorization": f"Bearer {self.openai_api_key}"}
        payload = {
            "model": self.openai_model,
            "temperature": 0.1,
            "messages": [{"role": "user", "content": prompt}],
        }
        with httpx.Client(timeout=15.0) as client:
            resp = client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
        text = data["choices"][0]["message"]["content"].strip()
        if not text:
            raise ValueError("Empty OpenAI-compatible response")
        return clean_prose(text)

    def generate(self, query: str, chunks: Sequence[RetrievedChunk]) -> GenerationOutput:
        if not chunks:
            return GenerationOutput(answer="", generation_mode="grounded_extractive")

        prompt = self._build_prompt(query, chunks)

        if self.provider == "gemini" and self.gemini_api_key:
            try:
                return GenerationOutput(
                    answer=self._call_gemini(prompt),
                    generation_mode=f"gemini:{self.gemini_model}",
                )
            except Exception:
                pass

        if self.provider == "openai_compatible" and self.openai_api_key:
            try:
                return GenerationOutput(
                    answer=self._call_openai_compatible(prompt),
                    generation_mode=f"openai_compatible:{self.openai_model}",
                )
            except Exception:
                pass

        return GenerationOutput(
            answer=self.synthesize_extractive(query, chunks),
            generation_mode="grounded_extractive",
        )
