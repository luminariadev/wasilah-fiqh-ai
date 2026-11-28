"""Grounded LLM service with deterministic crash-proof fallback synthesis."""

from __future__ import annotations

import os
from collections import OrderedDict
from dataclasses import dataclass
from typing import List, Sequence

import httpx

from src.ethics_core.models import RetrievedChunk


@dataclass
class GenerationOutput:
    answer: str
    generation_mode: str


class GroundedLLMService:
    """
    Synthesizes answers strictly from retrieved fiqh passages.
    Supports optional Gemini / OpenAI-compatible providers via environment variables,
    and automatically falls back to deterministic grounded synthesis on failure or
    when running offline.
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
                f"- [{chunk.doc_id}] Mazhab: {chunk.mazhab} | Sumber: {chunk.book_or_authority} "
                f"({chunk.section_or_clause})\n  Isi: {chunk.content_id}"
            )
        context_block = "\n".join(context_lines)
        return (
            "Anda adalah WasilahFiqh, asisten pencarian rujukan fikih (bukan mufti independen).\n"
            "Aturan ketat:\n"
            "1. Jawab HANYA berdasarkan kutipan konteks di bawah. Dilarang menambah dalil atau hukum di luar konteks.\n"
            "2. Sertakan tag sitasi tepat seperti [DOC_ID] di setiap poin.\n"
            "3. Sebutkan secara eksplisit nama Mazhab dan Kitab/Fatwa sumbernya. "
            "Jika terdapat lebih dari satu mazhab, pisahkan uraian per mazhab (dilarang talfiq/mencampur).\n\n"
            f"Pertanyaan: {query}\n\n"
            f"Konteks Rujukan Terkurasi:\n{context_block}\n\n"
            "Jawaban Terstruktur (Bahasa Indonesia):"
        )

    @staticmethod
    def synthesize_extractive(query: str, chunks: Sequence[RetrievedChunk]) -> str:
        """Deterministic grounded synthesis grouped by Mazhab with full attribution."""
        grouped: "OrderedDict[str, List[RetrievedChunk]]" = OrderedDict()
        for chunk in chunks:
            grouped.setdefault(chunk.mazhab, []).append(chunk)

        lines: List[str] = []
        if len(grouped) > 1:
            mazhab_list = ", ".join(grouped.keys())
            lines.append(
                f"Berikut rujukan perbandingan lintas mazhab ({mazhab_list}) terkait pertanyaan Anda, "
                "disajikan terpisah sesuai sumber kitab/fatwa masing-masing:"
            )
        else:
            only_mazhab = next(iter(grouped.keys()))
            lines.append(
                f"Berdasarkan rujukan terkurasi dalam Mazhab {only_mazhab} terkait pertanyaan Anda:"
            )

        for mazhab, items in grouped.items():
            lines.append("")
            lines.append(f"Mazhab {mazhab}:")
            for idx, item in enumerate(items, start=1):
                lines.append(
                    f"{idx}. [{item.doc_id}] ({item.book_or_authority} — {item.section_or_clause}): "
                    f"{item.content_id}"
                )

        return "\n".join(lines).strip()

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
        return text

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
        return text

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
