"""Grounded LLM service with clean natural Indonesian prose synthesis."""

from __future__ import annotations

import os
import re
from collections import OrderedDict
from dataclasses import dataclass
from typing import List, Sequence

import httpx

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
    """Keep primary title readable without overly dense parenthetical clutter."""
    return clean_prose(book_or_authority)


class GroundedLLMService:
    """
    Synthesizes natural Indonesian answers strictly from retrieved fiqh passages.
    Supports optional Gemini / OpenAI-compatible providers via environment variables,
    and automatically falls back to deterministic natural prose synthesis.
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
                f"({chunk.section_or_clause})\n  Isi: {chunk.content_id}"
            )
        context_block = "\n".join(context_lines)
        return (
            "Anda adalah WasilahFiqh, asisten pencarian rujukan fikih yang ramah, jernih, dan ilmiah (bukan mufti independen).\n"
            "Aturan ketat:\n"
            "1. Jawab HANYA berdasarkan kutipan konteks di bawah. Dilarang menambah dalil atau hukum di luar konteks.\n"
            "2. Sertakan tag sitasi tepat seperti [DOC_ID] secara alami di dalam kalimat.\n"
            "3. Sebutkan secara eksplisit nama Mazhab dan Kitab atau Fatwa sumbernya. "
            "Jika terdapat lebih dari satu mazhab, pisahkan uraian per mazhab (dilarang talfiq/mencampur).\n"
            "4. Tulis dengan bahasa Indonesia yang mengalir, bersih, tanpa garis pemisah (---- atau em-dash).\n\n"
            f"Pertanyaan: {query}\n\n"
            f"Konteks Rujukan Terkurasi:\n{context_block}\n\n"
            "Jawaban Terstruktur (Bahasa Indonesia):"
        )

    @staticmethod
    def synthesize_extractive(query: str, chunks: Sequence[RetrievedChunk]) -> str:
        """Deterministic natural Indonesian synthesis grouped by Mazhab with clean Markdown."""
        grouped: "OrderedDict[str, List[RetrievedChunk]]" = OrderedDict()
        for chunk in chunks:
            grouped.setdefault(chunk.mazhab, []).append(chunk)

        paragraphs: List[str] = []

        if len(grouped) > 1:
            mazhab_list = ", ".join(grouped.keys())
            paragraphs.append(
                f"Berikut penjelasan dari rujukan lintas mazhab ({mazhab_list}) yang disusun terpisah "
                "sesuai kitab dan fatwa sumber masing-masing:"
            )
            for mazhab, items in grouped.items():
                paragraphs.append(f"**Mazhab {mazhab}**")
                for item in items:
                    book = shorten_book_name(item.book_or_authority)
                    clause = clean_prose(item.section_or_clause)
                    body = format_content_naturally(item.content_id)
                    paragraphs.append(
                        f"Berdasarkan **{book}** ({clause}) [{item.doc_id}]:\n{body}"
                    )
        else:
            only_mazhab = next(iter(grouped.keys()))
            items = grouped[only_mazhab]
            primary = items[0]
            book = shorten_book_name(primary.book_or_authority)
            clause = clean_prose(primary.section_or_clause)
            primary_body = format_content_naturally(primary.content_id)

            paragraphs.append(
                f"Merujuk pada **Mazhab {only_mazhab}** dalam **{book}** ({clause}) [{primary.doc_id}]:\n\n"
                f"{primary_body}"
            )

            if len(items) > 1:
                paragraphs.append("**Rujukan Terkait Lainnya**")
                for extra in items[1:]:
                    ex_book = shorten_book_name(extra.book_or_authority)
                    ex_clause = clean_prose(extra.section_or_clause)
                    first_sentence = clean_prose(extra.content_id).split(".")[0].strip()
                    if first_sentence and not first_sentence.endswith("."):
                        first_sentence += "."
                    paragraphs.append(
                        f"* **{extra.title}** dalam {ex_book} ({ex_clause}) [{extra.doc_id}]: {first_sentence}"
                    )

            if len(query.strip().split()) <= 2 and len(items) > 1:
                paragraphs.append(
                    "Jika ingin mendalami bagian tertentu, Anda dapat menanyakan langsung "
                    "rincian syarat, rukun, atau hal yang membatalkannya."
                )

        return "\n\n".join(paragraphs).strip()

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
