"""Grounded LLM service synthesizing Kitab Syafi'i and Fatwa MUI answers in structured 2-section format."""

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


def _short_kitab_title(chunk: RetrievedChunk) -> str:
    book = clean_prose(chunk.book_or_authority)
    if "Fathul Qorib" in book or "Fathul Qarib" in book:
        jilid_m = re.search(r"Jilid\s+\d+", book)
        return f"Fathul Qorib Al-Mujib ({jilid_m.group(0)})" if jilid_m else "Fathul Qorib Al-Mujib"
    if "Safinatun Najah" in book and "Kasyifatus Saja" in book:
        return "Matan Safinatun Najah & Kasyifatus Saja"
    if "Safinatun Najah" in book:
        return "Matan Safinatun Najah"
    if "Minhajut Thalibin" in book:
        return "Minhajut Thalibin"
    return re.sub(r"\s*\([^)]*\)", "", book).strip() or book


def _short_link_label(chunk: RetrievedChunk) -> str:
    if "mui" in chunk.mazhab.lower() or "fatwa" in chunk.source_type.lower():
        m_num = re.search(r"Nomor\s+([0-9]+(?:\s+Tahun\s+\d{4}|[^\s,]+))", chunk.book_or_authority, re.IGNORECASE)
        if m_num:
            return f"Buka Fatwa MUI No. {m_num.group(1).strip()}"
        return f"Buka Dokumen {chunk.doc_id}"
    short = _short_kitab_title(chunk)
    m_page = re.search(r"Halaman\s+[\d\-]+", chunk.section_or_clause)
    if m_page:
        return f"Buka {short} ({m_page.group(0)})"
    return f"Buka {short} ({chunk.doc_id})"


def _reference_kind_label(chunk: RetrievedChunk) -> str:
    lower = chunk.source_type.lower()
    if "fatwa" in lower or "mui" in chunk.mazhab.lower():
        return "Fatwa MUI"
    return "Kitab"


def _select_focused_single_source_items(
    query: str, items: List[RetrievedChunk]
) -> List[RetrievedChunk]:
    """Keep focused answers crisp by only adding secondary docs that uniquely cover query aspects."""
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
    label = _reference_kind_label(item)
    book = clean_prose(item.book_or_authority)
    clause = clean_prose(item.section_or_clause)
    doc_id = item.doc_id
    link_label = clean_prose(_short_link_label(item))

    if label == "Fatwa MUI":
        main_line = f"* **Fatwa MUI:** {book} ([{doc_id}])."
    else:
        main_line = f"* **Kitab:** *{book}* (Mazhab {item.mazhab}), {clause} ([{doc_id}])."

    lines = [
        main_line,
        f"  * **Link Dokumen:** [{link_label}](/pustaka?doc={doc_id})",
    ]
    if item.source_repository:
        repo = clean_prose(item.source_repository).replace(" , ", ", ")
        lines.append(f"  * **Repositori:** {repo}")
    return "\n".join(lines)


class GroundedLLMService:
    """
    Synthesizes natural Indonesian answers strictly from retrieved Kitab Syafi'i and Fatwa MUI passages.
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
                f"* [{chunk.doc_id}] Sumber: {chunk.mazhab} | {chunk.book_or_authority} "
                f"({chunk.section_or_clause}) | Tautan: /pustaka?doc={chunk.doc_id}\n  Isi: {chunk.content_id}"
            )
        context_block = "\n".join(context_lines)
        return (
            "Anda adalah WAFIQ (Wasilah Fiqh), asisten pencarian rujukan fikih Mazhab Syafi'i (Safinatun Najah, "
            "Kasyifatus Saja, Fathul Qorib) dan Fatwa MUI yang jernih dan ilmiah (bukan mufti independen).\n"
            "Aturan ketat:\n"
            "1. Jawab HANYA berdasarkan kutipan konteks di bawah. Dilarang menambah dalil, halaman, atau URL di luar konteks.\n"
            "2. Gunakan format tepat dua bagian seperti di bawah:\n"
            "   **1. Jawaban**\n"
            "   Jelaskan hukum dari Kitab Mazhab Syafi'i terlebih dahulu, lalu bila terdapat Fatwa MUI yang relevan "
            "lanjutkan dengan paragraf baru ('Sejalan dengan kaidah tersebut, menurut Fatwa MUI...').\n"
            "   **2. Sumber Referensi**\n"
            "   Daftar poin * **Kitab:** ... ([DOC_ID]) dan * **Fatwa MUI:** ... ([DOC_ID]) beserta "
            "sub-poin * **Link Dokumen:** [Buka ...](/pustaka?doc=DOC_ID).\n"
            "3. Akhiri dengan kutipan: `> **Catatan WAFIQ:** Jawaban ini berfungsi sebagai instrumen bantu pencarian rujukan (*wasilah*) berdasarkan korpus terkurasi, bukan merupakan fatwa hukum independen.`\n"
            "4. Tanpa garis pemisah (---- atau em-dash).\n\n"
            f"Pertanyaan: {query}\n\n"
            f"Konteks Rujukan Terkurasi:\n{context_block}\n\n"
            "Jawaban Terstruktur (Bahasa Indonesia):"
        )

    @staticmethod
    def synthesize_extractive(query: str, chunks: Sequence[RetrievedChunk]) -> str:
        """Deterministic synthesis matching dual-section Kitab Syafi'i + Fatwa MUI reference layout."""
        grouped: "OrderedDict[str, List[RetrievedChunk]]" = OrderedDict()
        for chunk in chunks:
            grouped.setdefault(chunk.mazhab, []).append(chunk)

        answer_parts: List[str] = ["**1. Jawaban**"]
        ref_entries: List[str] = []

        kitab_items = grouped.get("Syafi'i", [])
        mui_items = grouped.get("Fatwa MUI", []) or grouped.get("Lintas Mazhab / MUI", [])

        if kitab_items and mui_items:
            primary_kitab = kitab_items[0]
            primary_mui = mui_items[0]
            # Present Fatwa MUI first when a high-confidence MUI ruling outscores a weaker tangential Kitab hit
            if primary_kitab.relevance_score < 0.52 and primary_mui.relevance_score >= primary_kitab.relevance_score + 0.18:
                m_book = clean_prose(primary_mui.book_or_authority)
                m_body = format_content_naturally(primary_mui.content_id)
                answer_parts.append(f"Menurut **Fatwa MUI** ({m_book}):\n\n{m_body}")
                ref_entries.append(_format_reference_entry(primary_mui))

                if primary_kitab.relevance_score >= 0.45:
                    k_short = _short_kitab_title(primary_kitab)
                    k_clause = clean_prose(primary_kitab.section_or_clause)
                    k_body = format_content_naturally(primary_kitab.content_id)
                    answer_parts.append(
                        f"Sebagai landasan klasik dalam kitab *{k_short}* (Mazhab Syafi'i, {k_clause}):\n\n{k_body}"
                    )
                    ref_entries.append(_format_reference_entry(primary_kitab))
            else:
                focused_kitabs = _select_focused_single_source_items(query, kitab_items)[:2]
                primary_kitab = focused_kitabs[0]
                k_short = _short_kitab_title(primary_kitab)
                k_clause = clean_prose(primary_kitab.section_or_clause)
                k_body = format_content_naturally(primary_kitab.content_id)
                answer_parts.append(
                    f"Menurut kitab *{k_short}* (Mazhab Syafi'i, {k_clause}):\n\n{k_body}"
                )
                ref_entries.append(_format_reference_entry(primary_kitab))

                for extra_kitab in focused_kitabs[1:]:
                    ek_short = _short_kitab_title(extra_kitab)
                    ek_clause = clean_prose(extra_kitab.section_or_clause)
                    ek_body = format_content_naturally(extra_kitab.content_id)
                    answer_parts.append(
                        f"Melengkapi ketentuan tersebut dalam *{ek_short}* ({ek_clause}):\n\n{ek_body}"
                    )
                    ref_entries.append(_format_reference_entry(extra_kitab))

                m_book = clean_prose(primary_mui.book_or_authority)
                m_body = format_content_naturally(primary_mui.content_id)
                answer_parts.append(
                    f"Sejalan dengan kaidah tersebut, menurut **Fatwa MUI** ({m_book}):\n\n{m_body}"
                )
                ref_entries.append(_format_reference_entry(primary_mui))
        else:
            only_key = next(iter(grouped.keys()))
            focused_items = _select_focused_single_source_items(query, grouped[only_key])
            primary = focused_items[0]
            body = format_content_naturally(primary.content_id)

            if "mui" in only_key.lower():
                m_book = clean_prose(primary.book_or_authority)
                answer_parts.append(f"Berdasarkan **Fatwa MUI** ({m_book}):\n\n{body}")
            else:
                k_short = _short_kitab_title(primary)
                k_clause = clean_prose(primary.section_or_clause)
                answer_parts.append(
                    f"Menurut kitab *{k_short}* (Mazhab {primary.mazhab}, {k_clause}):\n\n{body}"
                )
            ref_entries.append(_format_reference_entry(primary))

            for extra in focused_items[1:]:
                ex_body = format_content_naturally(extra.content_id)
                if "mui" in extra.mazhab.lower():
                    answer_parts.append(
                        f"Melengkapi ketentuan tersebut dalam **Fatwa MUI** ({clean_prose(extra.book_or_authority)}):\n\n{ex_body}"
                    )
                else:
                    ex_short = _short_kitab_title(extra)
                    ex_clause = clean_prose(extra.section_or_clause)
                    answer_parts.append(
                        f"Melengkapi pembahasan tersebut dalam *{ex_short}* ({ex_clause}):\n\n{ex_body}"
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
            "> **Catatan WAFIQ:** Jawaban ini berfungsi sebagai instrumen bantu pencarian "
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
