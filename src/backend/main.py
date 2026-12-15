"""FastAPI application entrypoint for WAFIQ (Wasilah Fiqh)."""

from __future__ import annotations

import asyncio
import csv
import hmac
import io
import json
import os
import re
import uuid
from pathlib import Path
from typing import Any, AsyncGenerator, Dict, List, Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response, StreamingResponse

from src.backend.generation.llm_service import GroundedLLMService
from src.backend.hitl.store import HITLStore
from src.backend.retrieval.corpus_loader import default_repo_root
from src.backend.retrieval.hybrid_retriever import HybridRetriever
from src.backend.retrieval.query_normalizer import (
    FIQH_DOMAIN_HINTS_RE,
    normalize_fiqh_text,
)

FIQH_TOPIC_CUES = FIQH_DOMAIN_HINTS_RE
from src.backend.schemas import (
    AdminCreateUserRequest,
    AdminUpdateUserRequest,
    AskRequest,
    AskResponse,
    AuditFeedbackRequest,
    AuditLogResponse,
    AuditSummaryResponse,
    AuthResponse,
    ChatSessionDetail,
    ChatSessionSummary,
    ChatSessionUpdateRequest,
    CitationItem,
    CorpusStatsResponse,
    EthicsAuditSummary,
    HealthResponse,
    HITLReviewRequest,
    HITLTicketResponse,
    LoginRequest,
    RegisterRequest,
    UserResponse,
)
from src.ethics_core import (
    AbstentionGate,
    CitationVerifier,
    HITLPolicy,
    WasilahCheckResult,
    WasilahGuardrail,
)


_GREETING_UNIT = (
    r"ass?alam+u?['’\s-]*alaikum(?:\s+warahmatullah(?:i)?(?:\s+wabarakatuh)?|\s+wr\.?\s*wb\.?)?"
    r"|wa['’]?alaikum(?:us)?\s*salam(?:\s+warahmatullah(?:i)?(?:\s+wabarakatuh)?|\s+wr\.?\s*wb\.?)?"
    r"|aslm|askum|assalam|salam(?:\s+sejahtera|\s+kenal)?"
    r"|h+a+l+o+|h+e+l+o+|h+a+i+|h+a+y+|h+e+y+|hi+|p+|ping|tes+|test+|cek+"
    r"|permisi|punten|spada|woy|oi"
    r"|(?:selamat|met)\s+(?:pagi|siang|sore|malam|subuh|datang)"
    r"|pagi|siang|sore|malam|good\s+(?:morning|afternoon|evening|night)"
    r"|apa\s+kabar(?:nya)?|gimana\s+kabar(?:nya)?|bagaimana\s+kabar(?:nya)?|kabar\s+baik|sehat"
    r"|(?:apakah\s+)?(?:boleh|bisa)\s+(?:saya\s+|aku\s+)?(?:ber)?(?:tanya|nanya)"
    r"|(?:saya\s+|aku\s+)?mau\s+(?:ber)?(?:tanya|nanya)"
    r"|(?:bisa|tolong)\s+bantu(?:\s+(?:saya|aku))?|ada\s+yang\s+mau\s+(?:saya\s+|aku\s+)?tanya(?:kan)?"
    r"|terima\s*kasih(?:\s+banyak)?|makasih(?:\s+banyak|\s+banget)?|makasi|trims|thanks?|thank\s+you|thx|tq"
    r"|syukr[oa]n(?:\s+katsir(?:an|on)?)?|jazak(?:a|i|umu)?llah(?:u)?(?:\s+khair(?:an|on)?)?"
    r"|oke+|ok+|baik(?:lah)?|siap|sip+|paham|mengerti|mantap|bagus|keren|alhamdulillah|a+mi+n|sama[\s-]?sama|sampai\s+jumpa|dadah|bye+"
    r"|siapa\s+(?:kamu|anda|nama\s+kamu|namamu)|(?:kamu|anda)\s+siapa"
    r"|apa\s+itu\s+(?:wafiq|wasilahfiqh|wasilah\s+fiqih(?:\s+ai)?)|(?:wafiq|wasilah)\s+itu\s+apa"
    r"|(?:kamu|anda|wafiq)\s+bisa\s+(?:apa|bantu\s+apa)(?:\s+(?:aja|saja))?|bisa\s+bantu\s+apa(?:\s+(?:aja|saja))?"
    r"|perkenalkan\s+diri(?:mu)?|kamu\s+(?:ai|bot)\s+apa"
    r"|wafiq(?:\s+ai)?"
)

_VOCATIVE_UNIT = (
    r"wafiq(?:\s+ai)?|wasilah(?:\s+fiqih(?:\s+ai)?)?|wasilahfiqh|min|admin"
    r"|kak(?:ak)?|bang|mas|mbak?|bro|sis|pak|bu|ibu|bapak|ustad[zh]?|ust|kyai|kiai|ai|bot|semua(?:nya)?"
    r"|ya|yah|dong|nih|deh|kan|dan|juga"
)

GREETING_PATTERN = re.compile(
    rf"^(?:{_GREETING_UNIT})(?:[\s,!?.~-]+(?:{_GREETING_UNIT}|{_VOCATIVE_UNIT}))*[\s!?.~]*$",
    re.IGNORECASE,
)

_NON_TEXT_SYMBOL_RE = re.compile(r"[^\w\s'’.,!?;:~-]", re.UNICODE)

META_CONVERSATION_RE = re.compile(
    r"^(?:apakah\s+)?(?:bisa|boleh|tolong)?\s*(?:di\s*)?(?:persingkat|ringkas|pendekkan|singkat(?:kan)?|ulangi|jelaskan\s+lagi)(?:\s+jawabannya)?[\s!?.]*$",
    re.IGNORECASE,
)

UNSUPPORTED_MAZHAB_RE = re.compile(
    r"\b(?:mazhab|madzhab|madhab|fikih)\s+(hanafi|maliki|hanbali|hambali)\b"
    r"|\b(hanafi|maliki|hanbali|hambali)\b",
    re.IGNORECASE,
)


def _build_conversational_reply(query: str) -> Optional[str]:
    cleaned = query.strip()
    if META_CONVERSATION_RE.match(cleaned):
        return (
            "Tentu. Agar hasil rujukan langsung fokus pada bagian inti yang Anda butuhkan, "
            "Anda dapat menuliskan topik atau bagian hukum spesifik yang ingin diringkas, misalnya:\n"
            "1. `kesimpulan hukum pacaran` atau `khalwat non-mahram`\n"
            "2. `inti hukum laki-laki memakai gelang dan emas`\n"
            "3. `syarat sah penyembelihan hewan` atau `kesimpulan fatwa bedah plastik`."
        )
    greeting_candidate = re.sub(r"\s+", " ", _NON_TEXT_SYMBOL_RE.sub(" ", cleaned)).strip()
    if not greeting_candidate or not GREETING_PATTERN.match(greeting_candidate):
        return None
    lower = greeting_candidate.lower()
    if any(
        w in lower
        for w in (
            "terima kasih",
            "terimakasih",
            "makasih",
            "makasi",
            "trims",
            "syukron",
            "syukran",
            "jazak",
            "thank",
            "thx",
            "tq",
        )
    ):
        return (
            "Sama-sama, *wa iyyakum*. Jika Anda ingin menelusuri rujukan fikih lainnya dari kitab Mazhab Syafi'i "
            "atau fatwa MUI dan DSN-MUI, silakan ketikkan pertanyaan Anda kapan saja."
        )
    if re.match(
        rf"^(?:oke+|ok+|baik(?:lah)?|siap|sip+|paham|mengerti|mantap|bagus|keren|alhamdulillah|a+mi+n|sama[\s-]?sama|sampai\s+jumpa|dadah|bye+)(?:[\s,!?.~-]+(?:oke+|ok+|baik(?:lah)?|siap|sip+|paham|mengerti|mantap|bagus|keren|alhamdulillah|a+mi+n|sama[\s-]?sama|sampai\s+jumpa|dadah|bye+|{_VOCATIVE_UNIT}))*[\s!?.~]*$",
        lower,
    ):
        return (
            "Baik, silakan ketikkan pertanyaan fikih lainnya kapan saja jika Anda membutuhkan rujukan "
            "dari kitab Mazhab Syafi'i atau Fatwa MUI."
        )
    greeting_prefix = (
        "Wa'alaikumussalam warahmatullahi wabarakatuh. Saya"
        if any(w in lower for w in ("assalam", "asalam", "askum", "aslm", "salam"))
        else "Halo! Saya"
    )
    extra_salam_hint = (
        "\n\nJika yang Anda maksud adalah **Akad Salam (jual beli pesanan)** dalam fikih muamalah, "
        "silakan ketik `akad salam` atau `jual beli pesanan`."
        if lower == "salam"
        else ""
    )
    return (
        f"{greeting_prefix} **WAFIQ** (*Wasilah Fiqh*), asisten pencarian rujukan "
        "fikih terbimbing yang berfokus pada kitab Mazhab Syafi'i bersanad (seperti *Matan Safinatun Najah*, "
        "*Kasyifatus Saja*, *Fathul Qorib Al-Mujib Jilid 1 & 2*, dan *Minhajut Thalibin*) serta "
        "himpunan resmi **Fatwa MUI** dan **DSN-MUI**.\n\n"
        "Anda dapat menanyakan seputar thaharah (macam air, air daur ulang, wudhu, tayamum, mandi, khuf), shalat "
        "(rukun, syarat sah, qashar, berjamaah, Jumat, jenazah), puasa, zakat, haji, kurban, aqiqah, pernikahan, "
        "muamalah, hingga fatwa MUI kontemporer."
        f"{extra_salam_hint}"
    )


def _build_hitl_verified_answer(ticket: Dict[str, Any]) -> str:
    """Format a Pakar-verified or Pakar-corrected HITL review into a clear user-facing answer."""
    notes = (ticket.get("reviewer_notes") or "").strip()
    draft = (ticket.get("draft_answer") or "").strip()
    reviewer = (ticket.get("reviewer_name") or "Pakar Fikih WAFIQ").strip()
    mazhab = (ticket.get("approved_mazhab") or "").strip()
    ref = (ticket.get("approved_reference") or "").strip()
    status = ticket.get("status", "verified")

    parts: List[str] = []
    if status == "verified" and draft:
        parts.append(draft)
        if notes:
            parts.append(f"**Catatan Verifikasi Pakar ({reviewer}):**\n{notes}")
    else:
        if notes:
            parts.append(notes)
        elif draft:
            parts.append(draft)

    meta_lines: List[str] = []
    if mazhab and ref:
        meta_lines.append(f"**Rujukan:** {mazhab} — {ref}")
    elif ref:
        meta_lines.append(f"**Rujukan:** {ref}")
    elif mazhab:
        meta_lines.append(f"**Mazhab / Otoritas:** {mazhab}")
    meta_lines.append(f"Ditinjau oleh **{reviewer}**.")
    parts.append("\n".join(meta_lines))

    joined = "\n\n".join(p for p in parts if p)
    if "Catatan WAFIQ:" not in joined:
        joined += (
            "\n\n*Catatan WAFIQ: Jawaban ini bersumber dari hasil telaah pakar WAFIQ sebagai "
            "bahan rujukan (wasilah), bukan fatwa hukum pribadi yang mengikat.*"
        )
    return joined


def _build_clarification_reply(query: str) -> str:
    cleaned = query.strip()
    return (
        f"Permintaan Anda (**{cleaned}**) masih terlalu umum sehingga bisa merujuk ke banyak bab sekaligus.\n\n"
        "Agar rujukan kitab dan fatwanya tepat sasaran, silakan sebutkan topik spesifik yang ingin ditelusuri, misalnya:\n"
        "1. **Thaharah & Shalat:** `hukum air daur ulang`, `rukun wudhu`, `rukun shalat`, `syarat sah shalat`, atau `tayamum`.\n"
        "2. **Puasa, Zakat, Haji & Kurban:** `syarat puasa`, `zakat fitrah`, `syarat wajib haji`, `kurban`, atau `aqiqah`.\n"
        "3. **Muamalah & Pernikahan:** `jual beli khiyar`, `gadai / rahn`, `akad salam`, `syarat wali nikah`, atau `waris faraid`.\n"
        "4. **Fatwa MUI Kontemporer:** `vaksin meningitis`, `transplantasi organ`, `donor asi`, `fintech syariah`, atau `uang elektronik`."
    )


def _build_friendly_abstention_message(
    query: str,
    wasilah_check: WasilahCheckResult,
    ticket_id: str,
    unsupported_mazhab: Optional[str] = None,
) -> str:
    if unsupported_mazhab:
        return (
            f"Mohon maaf, cakupan korpus WAFIQ saat ini difokuskan khusus pada **kitab Mazhab Syafi'i** "
            "(*Safinatun Najah*, *Kasyifatus Saja*, *Fathul Qorib*, *Minhajut Thalibin*) serta **Fatwa MUI / DSN-MUI**. "
            f"Rujukan khusus **Mazhab {unsupported_mazhab}** sedang dinonaktifkan sementara agar jawaban tidak tercampur lintas mazhab.\n\n"
            f"Pertanyaan Anda tetap dicatat untuk tinjauan pakar (**HITL**) dengan nomor tiket **{ticket_id}**."
        )

    has_fiqh_cue = (
        bool(FIQH_TOPIC_CUES.search(query))
        or bool(FIQH_TOPIC_CUES.search(normalize_fiqh_text(query)))
        or wasilah_check.sensitive_istifta
    )
    if has_fiqh_cue:
        return (
            "Mohon maaf, saya menerapkan prinsip kehati-hatian (*Tawaqquf*, QS. Al-Isra: 36) karena topik "
            "tersebut belum tersedia di dalam korpus kitab Mazhab Syafi'i maupun Fatwa MUI yang terverifikasi "
            "di sistem kami saat ini, atau menyangkut persoalan *istifta* yang memerlukan pertimbangan langsung ulama.\n\n"
            f"Agar tidak berspekulasi dalam urusan hukum agama, pertanyaan Anda telah diteruskan ke antrean "
            f"peninjauan pakar (*Human-in-the-Loop*) dengan nomor tiket **{ticket_id}**."
        )

    return (
        "Sepertinya pertanyaan ini berada di luar cakupan kajian fikih Islam dan fatwa MUI "
        "yang menjadi spesialisasi saya, atau berupa teks yang belum dapat dikenali sebagai pertanyaan fikih.\n\n"
        "Sebagai **WAFIQ** (*Wasilah Fiqh*), saya difokuskan untuk menelusuri rujukan bersanad dari kitab Mazhab Syafi'i "
        "(*Safinatun Najah*, *Kasyifatus Saja*, *Fathul Qorib*, *Minhajut Thalibin*) serta **Fatwa MUI** dan **DSN-MUI**. "
        "Anda dapat mencoba menanyakan hal seperti:\n"
        "1. Hukum air bersuci & air daur ulang, rukun shalat, pembatal wudhu, tayamum, atau shalat qashar.\n"
        "2. Ketentuan kurban, aqiqah, zakat, puasa, haji, pernikahan, maupun jual beli (khiyar, riba, salam).\n"
        "3. Fatwa resmi MUI tentang vaksinasi, transplantasi organ, donor ASI, fintech syariah, atau kripto.\n\n"
        f"Permintaan ini tetap tercatat pada log tinjauan sistem dengan kode **{ticket_id}**."
    )


def create_app(
    db_path: str | Path | None = None,
    corpus_dir: str | Path | None = None,
    persist_directory: str | Path | None = None,
    abstention_threshold: float = 0.25,
    admin_key: Optional[str] = None,
) -> FastAPI:
    app = FastAPI(
        title="WAFIQ API",
        description=(
            "WAFIQ (Wasilah Fiqh): Asisten AI Pencarian Rujukan Fikih Terbimbing "
            "(Hybrid RAG + Mazhab Attribution + Ethics-in-Code + Human-in-the-Loop)"
        ),
        version="0.3.0",
    )

    resolved_admin_key = (
        os.getenv("WAFIQ_ADMIN_KEY", "") if admin_key is None else admin_key
    ).strip()

    extra_origins = [
        o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()
    ]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:3000",
            "http://127.0.0.1:3000",
            "http://localhost:3001",
            "http://127.0.0.1:3001",
            *extra_origins,
        ],
        allow_origin_regex=r"https://(?:wasilah-fiqh-ai|wafiq-ai)(?:-[a-z0-9-]+)?\.vercel\.app",
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    root = default_repo_root()
    if db_path is not None:
        hitl_store = HITLStore(db_path=Path(db_path))
    elif os.getenv("POSTGRES_URL") or os.getenv("DATABASE_URL"):
        hitl_store = HITLStore(db_path=None)
    elif os.getenv("VERCEL") == "1" and not os.getenv("HITL_DB_PATH"):
        hitl_store = HITLStore(db_path=None)
    else:
        resolved_db = Path(os.getenv("HITL_DB_PATH", str(root / "data" / "wasilah_hitl.db")))
        hitl_store = HITLStore(db_path=resolved_db)

    def _extract_bearer(authorization: Optional[str]) -> Optional[str]:
        if not authorization:
            return None
        parts = authorization.strip().split(" ", 1)
        if len(parts) == 2 and parts[0].lower() == "bearer" and parts[1].strip():
            return parts[1].strip()
        return None

    def get_optional_user(
        authorization: Optional[str] = Header(default=None),
    ) -> Optional[Dict[str, Any]]:
        token = _extract_bearer(authorization)
        if not token:
            return None
        return hitl_store.get_user_by_token(token)

    def require_auth_user(
        authorization: Optional[str] = Header(default=None),
    ) -> Dict[str, Any]:
        token = _extract_bearer(authorization)
        if not token:
            raise HTTPException(status_code=401, detail="Silakan login terlebih dahulu.")
        user = hitl_store.get_user_by_token(token)
        if not user:
            raise HTTPException(status_code=401, detail="Sesi login tidak valid atau telah berakhir.")
        return user

    def _verify_legacy_admin_key(
        x_admin_key: Optional[str], admin_key_q: Optional[str]
    ) -> bool:
        if not resolved_admin_key:
            return False
        candidate = (x_admin_key or admin_key_q or "").strip()
        return bool(candidate and hmac.compare_digest(candidate, resolved_admin_key))

    def require_pakar_or_admin(
        authorization: Optional[str] = Header(default=None),
        x_admin_key: Optional[str] = Header(default=None),
        admin_key_q: Optional[str] = Query(default=None, alias="admin_key"),
    ) -> Optional[Dict[str, Any]]:
        token = _extract_bearer(authorization)
        if token:
            user = hitl_store.get_user_by_token(token)
            if not user:
                raise HTTPException(status_code=401, detail="Sesi login tidak valid atau telah berakhir.")
            if user["role"] not in ("pakar", "admin"):
                raise HTTPException(status_code=403, detail="Akses khusus Pakar atau Admin.")
            return user
        if _verify_legacy_admin_key(x_admin_key, admin_key_q):
            return None
        raise HTTPException(
            status_code=401,
            detail="Akses Pakar/Admin WAFIQ memerlukan login atau kata sandi yang valid.",
        )

    def require_admin(
        authorization: Optional[str] = Header(default=None),
        x_admin_key: Optional[str] = Header(default=None),
        admin_key_q: Optional[str] = Query(default=None, alias="admin_key"),
    ) -> Optional[Dict[str, Any]]:
        token = _extract_bearer(authorization)
        if token:
            user = hitl_store.get_user_by_token(token)
            if not user:
                raise HTTPException(status_code=401, detail="Sesi login tidak valid atau telah berakhir.")
            if user["role"] != "admin":
                raise HTTPException(status_code=403, detail="Akses khusus Admin.")
            return user
        if _verify_legacy_admin_key(x_admin_key, admin_key_q):
            return None
        raise HTTPException(
            status_code=401,
            detail="Akses Admin WAFIQ memerlukan login Admin atau kata sandi yang valid.",
        )

    def require_strict_admin(
        authorization: Optional[str] = Header(default=None),
    ) -> Dict[str, Any]:
        user = require_auth_user(authorization)
        if user["role"] != "admin":
            raise HTTPException(status_code=403, detail="Akses khusus Admin.")
        return user

    retriever = HybridRetriever(corpus_dir=corpus_dir, persist_directory=persist_directory)
    llm_service = GroundedLLMService()

    wasilah_guardrail = WasilahGuardrail()
    abstention_gate = AbstentionGate(threshold=abstention_threshold)
    citation_verifier = CitationVerifier()
    hitl_policy = HITLPolicy()

    app.state.retriever = retriever
    app.state.hitl_store = hitl_store

    def _process_ask(payload: AskRequest, user_id: Optional[str] = None) -> AskResponse:
        request_id = f"req-{uuid.uuid4().hex[:10]}"
        wasilah_check = wasilah_guardrail.inspect_query(payload.query)

        conversational_reply = _build_conversational_reply(payload.query)
        if conversational_reply is not None:
            hitl_store.log_audit(
                request_id=request_id,
                query=payload.query,
                status="conversational",
                retrieval_mode=payload.mode,
                generation_mode="conversational_router",
                mazhab_filter=payload.mazhab_filter,
                confidence_score=1.0,
                cited_doc_ids=[],
                hitl_escalated=False,
                hitl_ticket_id=None,
                answer_text=conversational_reply,
                normalized_tokens=[],
                effective_mazhab_filter=payload.mazhab_filter,
                user_id=user_id,
            )
            return AskResponse(
                request_id=request_id,
                status="conversational",
                query=payload.query,
                answer=conversational_reply,
                wasilah_disclaimer=wasilah_check.disclaimer,
                mazhab_detected=[],
                is_multi_mazhab=False,
                generation_mode="conversational_router",
                retrieval_mode=payload.mode,
                confidence_score=1.0,
                citations=[],
                ethics_audit=EthicsAuditSummary(
                    abstained=False,
                    citations_verified=True,
                    mazhab_attribution_ok=True,
                    sensitive_istifta=False,
                    hitl_escalated=False,
                    hitl_ticket_id=None,
                    hitl_reasons=[],
                ),
            )

        reviewed_ticket = hitl_store.find_reviewed_match(
            query=payload.query,
            mazhab_filter=payload.mazhab_filter,
        )
        if reviewed_ticket is not None:
            expert_answer = _build_hitl_verified_answer(reviewed_ticket)
            cited_items: List[CitationItem] = []
            resolved_ids: List[str] = []
            for cid in reviewed_ticket.get("cited_doc_ids") or []:
                doc = retriever.get_document(cid)
                if doc:
                    resolved_ids.append(cid)
                    cited_items.append(
                        CitationItem(
                            doc_id=doc["doc_id"],
                            mazhab=doc["mazhab"],
                            source_type=doc["source_type"],
                            book_or_authority=doc["book_or_authority"],
                            section_or_clause=doc["section_or_clause"],
                            title=doc["title"],
                            excerpt=doc["content_id"],
                            matan_ar=doc.get("matan_ar", ""),
                            primary_dalil=doc.get("primary_dalil", ""),
                            sanad_chain=doc.get("sanad_chain", ""),
                            source_repository=doc.get("source_repository", ""),
                            relevance_score=1.0,
                            verification_status="pakar-verified",
                        )
                    )

            approved_mazhab = (reviewed_ticket.get("approved_mazhab") or "").strip()
            if approved_mazhab:
                mazhab_detected = [m.strip() for m in approved_mazhab.split("&") if m.strip()]
            else:
                mazhab_detected = list(dict.fromkeys(c.mazhab for c in cited_items))

            hitl_store.log_audit(
                request_id=request_id,
                query=payload.query,
                status="grounded",
                retrieval_mode=payload.mode,
                generation_mode="hitl_expert_verified",
                mazhab_filter=payload.mazhab_filter,
                confidence_score=1.0,
                cited_doc_ids=resolved_ids,
                hitl_escalated=False,
                hitl_ticket_id=reviewed_ticket["ticket_id"],
                answer_text=expert_answer,
                normalized_tokens=[],
                effective_mazhab_filter=approved_mazhab or payload.mazhab_filter,
                user_id=user_id,
            )
            return AskResponse(
                request_id=request_id,
                status="grounded",
                query=payload.query,
                answer=expert_answer,
                wasilah_disclaimer=wasilah_check.disclaimer,
                mazhab_detected=mazhab_detected,
                is_multi_mazhab=len(mazhab_detected) > 1,
                generation_mode="hitl_expert_verified",
                retrieval_mode=payload.mode,
                confidence_score=1.0,
                citations=cited_items,
                ethics_audit=EthicsAuditSummary(
                    abstained=False,
                    citations_verified=True,
                    mazhab_attribution_ok=True,
                    sensitive_istifta=False,
                    hitl_escalated=False,
                    hitl_ticket_id=None,
                    hitl_reasons=[],
                ),
            )

        intent = retriever.inspect_query_intent(payload.query)
        analyzed_tokens = intent["tokens"]
        typo_corrections = intent["typo_corrections"]

        if intent["is_ambiguous_generic"] and not wasilah_check.sensitive_istifta:
            clarification_reply = _build_clarification_reply(payload.query)
            hitl_store.log_audit(
                request_id=request_id,
                query=payload.query,
                status="conversational",
                retrieval_mode=payload.mode,
                generation_mode="clarification_router",
                mazhab_filter=payload.mazhab_filter,
                confidence_score=1.0,
                cited_doc_ids=[],
                hitl_escalated=False,
                hitl_ticket_id=None,
                answer_text=clarification_reply,
                normalized_tokens=analyzed_tokens,
                effective_mazhab_filter=payload.mazhab_filter,
                user_id=user_id,
            )
            return AskResponse(
                request_id=request_id,
                status="conversational",
                query=payload.query,
                answer=clarification_reply,
                wasilah_disclaimer=wasilah_check.disclaimer,
                mazhab_detected=[],
                is_multi_mazhab=False,
                generation_mode="clarification_router",
                retrieval_mode=payload.mode,
                confidence_score=1.0,
                citations=[],
                ethics_audit=EthicsAuditSummary(
                    abstained=False,
                    citations_verified=True,
                    mazhab_attribution_ok=True,
                    sensitive_istifta=False,
                    hitl_escalated=False,
                    hitl_ticket_id=None,
                    hitl_reasons=[],
                ),
            )

        unsup_match = UNSUPPORTED_MAZHAB_RE.search(payload.query) or UNSUPPORTED_MAZHAB_RE.search(
            payload.mazhab_filter
        )
        if unsup_match:
            unsup_name = (unsup_match.group(1) or unsup_match.group(2) or "selain Syafi'i").capitalize()
            ticket = hitl_store.create_ticket(
                request_id=request_id,
                query=payload.query,
                mazhab_filter=payload.mazhab_filter,
                reasons=["unsupported_mazhab_scope"],
                priority="normal",
                confidence_score=0.0,
                draft_answer=None,
                cited_doc_ids=[],
            )
            msg = _build_friendly_abstention_message(
                payload.query,
                wasilah_check,
                ticket["ticket_id"],
                unsupported_mazhab=unsup_name,
            )
            hitl_store.log_audit(
                request_id=request_id,
                query=payload.query,
                status="abstained_escalated",
                retrieval_mode=payload.mode,
                generation_mode="none",
                mazhab_filter=payload.mazhab_filter,
                confidence_score=0.0,
                cited_doc_ids=[],
                hitl_escalated=True,
                hitl_ticket_id=ticket["ticket_id"],
                answer_text=msg,
                normalized_tokens=analyzed_tokens,
                effective_mazhab_filter=payload.mazhab_filter,
                user_id=user_id,
            )
            return AskResponse(
                request_id=request_id,
                status="abstained_escalated",
                query=payload.query,
                answer=msg,
                wasilah_disclaimer=wasilah_check.disclaimer,
                mazhab_detected=[],
                is_multi_mazhab=False,
                generation_mode="none",
                retrieval_mode=payload.mode,
                confidence_score=0.0,
                citations=[],
                ethics_audit=EthicsAuditSummary(
                    abstained=True,
                    citations_verified=True,
                    mazhab_attribution_ok=True,
                    sensitive_istifta=wasilah_check.sensitive_istifta,
                    hitl_escalated=True,
                    hitl_ticket_id=ticket["ticket_id"],
                    hitl_reasons=["unsupported_mazhab_scope"],
                ),
            )

        effective_filter = payload.mazhab_filter
        effective_top_k = payload.top_k
        fallback_notice: Optional[str] = None
        explicit_mazhab = intent["explicit_mazhab"]
        if explicit_mazhab and explicit_mazhab.lower() != payload.mazhab_filter.strip().lower():
            effective_filter = explicit_mazhab
            if effective_filter == "Semua":
                effective_top_k = max(payload.top_k, 3)
            if payload.mazhab_filter.strip().lower() not in ("semua", "all", ""):
                filter_label = (
                    "Kitab Mazhab Syafi'i & Fatwa MUI"
                    if effective_filter == "Semua"
                    else ("Fatwa MUI" if "mui" in effective_filter.lower() else f"Mazhab {effective_filter}")
                )
                fallback_notice = (
                    f"Catatan fokus pencarian: Pertanyaan Anda menyebut **{filter_label}**, "
                    f"sehingga sistem otomatis menyesuaikan fokus rujukan dari pilihan filter **{payload.mazhab_filter}**."
                )

        chunks = retriever.retrieve(
            query=payload.query,
            top_k=effective_top_k,
            mode=payload.mode,
            mazhab_filter=effective_filter,
        )
        abstention = abstention_gate.evaluate(chunks)

        requested_filter_norm = effective_filter.strip().lower()
        if (
            (abstention.should_abstain or abstention.max_score < 0.50)
            and requested_filter_norm not in ("semua", "all", "")
            and not wasilah_check.sensitive_istifta
        ):
            fallback_chunks = retriever.retrieve(
                query=payload.query,
                top_k=effective_top_k,
                mode=payload.mode,
                mazhab_filter="Semua",
            )
            should_switch = False
            if fallback_chunks:
                best_fb = fallback_chunks[0].relevance_score
                if abstention.should_abstain and best_fb >= 0.50:
                    should_switch = True
                elif (
                    not abstention.should_abstain
                    and best_fb >= 0.65
                    and best_fb >= abstention.max_score + 0.18
                    and fallback_chunks[0].doc_id != chunks[0].doc_id
                ):
                    should_switch = True

            if should_switch:
                chunks = fallback_chunks
                abstention = abstention_gate.evaluate(chunks)
                matched_mazhabs = list(dict.fromkeys(c.mazhab for c in chunks))
                if matched_mazhabs == ["Fatwa MUI"] or matched_mazhabs == ["Lintas Mazhab / MUI"]:
                    matched_label = "**Fatwa MUI dan DSN-MUI**"
                elif matched_mazhabs == ["Syafi'i"]:
                    matched_label = "**Kitab Mazhab Syafi'i**"
                else:
                    matched_label = "**Kitab Mazhab Syafi'i & Fatwa MUI**"
                fallback_notice = (
                    f"Catatan fokus pencarian: Topik ini lebih sesuai pada kategori "
                    f"{matched_label} dibandingkan filter **{effective_filter}**, "
                    "sehingga sistem otomatis menelusuri rujukan terverifikasi tersebut."
                )

        if abstention.should_abstain:
            decision = hitl_policy.evaluate(wasilah_check, abstention, citation_audit=None)
            ticket = hitl_store.create_ticket(
                request_id=request_id,
                query=payload.query,
                mazhab_filter=payload.mazhab_filter,
                reasons=decision.reasons,
                priority=decision.priority,
                confidence_score=abstention.max_score,
                draft_answer=None,
                cited_doc_ids=[],
            )
            friendly_msg = _build_friendly_abstention_message(
                payload.query, wasilah_check, ticket["ticket_id"]
            )
            hitl_store.log_audit(
                request_id=request_id,
                query=payload.query,
                status="abstained_escalated",
                retrieval_mode=payload.mode,
                generation_mode="none",
                mazhab_filter=payload.mazhab_filter,
                confidence_score=abstention.max_score,
                cited_doc_ids=[],
                hitl_escalated=True,
                hitl_ticket_id=ticket["ticket_id"],
                answer_text=friendly_msg,
                normalized_tokens=analyzed_tokens,
                effective_mazhab_filter=effective_filter,
                user_id=user_id,
            )
            return AskResponse(
                request_id=request_id,
                status="abstained_escalated",
                query=payload.query,
                answer=friendly_msg,
                wasilah_disclaimer=wasilah_check.disclaimer,
                mazhab_detected=[],
                is_multi_mazhab=False,
                generation_mode="none",
                retrieval_mode=payload.mode,
                confidence_score=abstention.max_score,
                citations=[],
                ethics_audit=EthicsAuditSummary(
                    abstained=True,
                    citations_verified=True,
                    mazhab_attribution_ok=True,
                    sensitive_istifta=wasilah_check.sensitive_istifta,
                    hitl_escalated=True,
                    hitl_ticket_id=ticket["ticket_id"],
                    hitl_reasons=decision.reasons,
                ),
            )

        gen_output = llm_service.generate(payload.query, chunks)
        citation_audit = citation_verifier.verify(gen_output.answer, chunks)
        decision = hitl_policy.evaluate(wasilah_check, abstention, citation_audit=citation_audit)

        if not citation_audit.passed:
            ticket = hitl_store.create_ticket(
                request_id=request_id,
                query=payload.query,
                mazhab_filter=payload.mazhab_filter,
                reasons=decision.reasons,
                priority=decision.priority,
                confidence_score=abstention.max_score,
                draft_answer=gen_output.answer,
                cited_doc_ids=citation_audit.cited_doc_ids,
            )
            blocked_msg = (
                "Draf jawaban tidak lolos pemeriksaan kesesuaian sitasi atau pemisahan mazhab "
                "sehingga ditahan otomatis demi menjaga keaslian rujukan (*Tawaqquf*, QS. Al-Isra: 36). "
                f"Pertanyaan ini telah diteruskan ke antrean reviewer dengan kode **{ticket['ticket_id']}**."
            )
            hitl_store.log_audit(
                request_id=request_id,
                query=payload.query,
                status="abstained_escalated",
                retrieval_mode=payload.mode,
                generation_mode=gen_output.generation_mode,
                mazhab_filter=payload.mazhab_filter,
                confidence_score=abstention.max_score,
                cited_doc_ids=[],
                hitl_escalated=True,
                hitl_ticket_id=ticket["ticket_id"],
                answer_text=blocked_msg,
                normalized_tokens=analyzed_tokens,
                effective_mazhab_filter=effective_filter,
                user_id=user_id,
            )
            return AskResponse(
                request_id=request_id,
                status="abstained_escalated",
                query=payload.query,
                answer=blocked_msg,
                wasilah_disclaimer=wasilah_check.disclaimer,
                mazhab_detected=[],
                is_multi_mazhab=False,
                generation_mode=gen_output.generation_mode,
                retrieval_mode=payload.mode,
                confidence_score=abstention.max_score,
                citations=[],
                ethics_audit=EthicsAuditSummary(
                    abstained=True,
                    citations_verified=False,
                    mazhab_attribution_ok=citation_audit.mazhab_attribution_ok,
                    sensitive_istifta=wasilah_check.sensitive_istifta,
                    hitl_escalated=True,
                    hitl_ticket_id=ticket["ticket_id"],
                    hitl_reasons=decision.reasons,
                ),
            )

        chunk_map = {c.doc_id: c for c in chunks}
        cited_items: List[CitationItem] = []
        for cid in citation_audit.cited_doc_ids:
            c = chunk_map[cid]
            cited_items.append(
                CitationItem(
                    doc_id=c.doc_id,
                    mazhab=c.mazhab,
                    source_type=c.source_type,
                    book_or_authority=c.book_or_authority,
                    section_or_clause=c.section_or_clause,
                    title=c.title,
                    excerpt=c.content_id,
                    matan_ar=c.matan_ar,
                    primary_dalil=c.primary_dalil,
                    sanad_chain=c.sanad_chain,
                    source_repository=c.source_repository,
                    relevance_score=c.relevance_score,
                    verification_status=c.verification_status,
                )
            )

        notices: List[str] = []
        if typo_corrections and analyzed_tokens:
            notices.append(
                f"Memahami maksud pertanyaan Anda sebagai: **{' '.join(analyzed_tokens)}**."
            )
        if fallback_notice:
            notices.append(fallback_notice)
        final_answer = ("\n\n".join(notices) + "\n\n" + gen_output.answer) if notices else gen_output.answer

        hitl_ticket_id: Optional[str] = None
        if decision.escalate:
            ticket = hitl_store.create_ticket(
                request_id=request_id,
                query=payload.query,
                mazhab_filter=payload.mazhab_filter,
                reasons=decision.reasons,
                priority=decision.priority,
                confidence_score=abstention.max_score,
                draft_answer=final_answer,
                cited_doc_ids=citation_audit.cited_doc_ids,
            )
            hitl_ticket_id = ticket["ticket_id"]

        hitl_store.log_audit(
            request_id=request_id,
            query=payload.query,
            status="grounded",
            retrieval_mode=payload.mode,
            generation_mode=gen_output.generation_mode,
            mazhab_filter=payload.mazhab_filter,
            confidence_score=abstention.max_score,
            cited_doc_ids=citation_audit.cited_doc_ids,
            hitl_escalated=decision.escalate,
            hitl_ticket_id=hitl_ticket_id,
            answer_text=final_answer,
            normalized_tokens=analyzed_tokens,
            effective_mazhab_filter=effective_filter,
            user_id=user_id,
        )

        return AskResponse(
            request_id=request_id,
            status="grounded",
            query=payload.query,
            answer=final_answer,
            wasilah_disclaimer=wasilah_check.disclaimer,
            mazhab_detected=citation_audit.cited_mazhabs,
            is_multi_mazhab=citation_audit.is_multi_mazhab,
            generation_mode=gen_output.generation_mode,
            retrieval_mode=payload.mode,
            confidence_score=abstention.max_score,
            citations=cited_items,
            ethics_audit=EthicsAuditSummary(
                abstained=False,
                citations_verified=True,
                mazhab_attribution_ok=citation_audit.mazhab_attribution_ok,
                sensitive_istifta=wasilah_check.sensitive_istifta,
                hitl_escalated=decision.escalate,
                hitl_ticket_id=hitl_ticket_id,
                hitl_reasons=decision.reasons,
            ),
        )

    @app.get("/health", response_model=HealthResponse)
    def health() -> HealthResponse:
        return HealthResponse(
            status="ok",
            service="wasilah-fiqh-ai",
            corpus_documents=len(retriever.documents),
            llm_provider=llm_service.active_provider_name(),
            ethics_core="active",
        )

    @app.get("/corpus/stats", response_model=CorpusStatsResponse)
    def corpus_stats() -> CorpusStatsResponse:
        return CorpusStatsResponse(**retriever.stats())

    @app.get("/corpus/list")
    def corpus_list() -> List[dict]:
        return [
            {
                "doc_id": doc["doc_id"],
                "mazhab": doc["mazhab"],
                "source_type": doc["source_type"],
                "book_or_authority": doc["book_or_authority"],
                "section_or_clause": doc["section_or_clause"],
                "title": doc["title"],
                "content_id": doc["content_id"],
                "matan_ar": doc.get("matan_ar", ""),
                "primary_dalil": doc.get("primary_dalil", ""),
                "sanad_chain": doc.get("sanad_chain", ""),
                "source_repository": doc.get("source_repository", ""),
                "verification_status": doc.get("verification_status", "unverified"),
            }
            for doc in retriever.documents
        ]

    def _persist_if_logged_in(
        resp: AskResponse,
        payload: AskRequest,
        current_user: Optional[Dict[str, Any]],
    ) -> AskResponse:
        if current_user is None:
            return resp
        saved_sid = hitl_store.append_chat_exchange(
            user_id=current_user["user_id"],
            user_query=payload.query,
            assistant_answer=resp.answer,
            mazhab_filter=payload.mazhab_filter,
            request_id=resp.request_id,
            response_payload=resp.model_dump(),
            session_id=payload.session_id,
        )
        resp.session_id = saved_sid
        return resp

    @app.post("/ask", response_model=AskResponse)
    def ask(
        payload: AskRequest,
        current_user: Optional[Dict[str, Any]] = Depends(get_optional_user),
    ) -> AskResponse:
        uid = current_user["user_id"] if current_user else None
        result = _process_ask(payload, user_id=uid)
        return _persist_if_logged_in(result, payload, current_user)

    @app.post("/ask/stream")
    async def ask_stream(
        payload: AskRequest,
        current_user: Optional[Dict[str, Any]] = Depends(get_optional_user),
    ) -> StreamingResponse:
        uid = current_user["user_id"] if current_user else None
        result = _persist_if_logged_in(_process_ask(payload, user_id=uid), payload, current_user)

        async def event_generator() -> AsyncGenerator[str, None]:
            meta_evt = {
                "type": "meta",
                "status": result.status,
                "confidence_score": result.confidence_score,
                "session_id": result.session_id,
            }
            yield f"data: {json.dumps(meta_evt, ensure_ascii=False)}\n\n"

            # Stream natural token groups progressively after ethics_core verification
            tokens = re.findall(r"\S+\s*", result.answer)
            step = 3
            for i in range(0, len(tokens), step):
                chunk_text = "".join(tokens[i : i + step])
                yield f"data: {json.dumps({'type': 'delta', 'text': chunk_text}, ensure_ascii=False)}\n\n"
                await asyncio.sleep(0.015)

            done_evt = {"type": "done", "payload": result.model_dump()}
            yield f"data: {json.dumps(done_evt, ensure_ascii=False)}\n\n"

        return StreamingResponse(
            event_generator(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    @app.post("/auth/register", response_model=AuthResponse)
    def auth_register(payload: RegisterRequest) -> AuthResponse:
        if "@" not in payload.email or "." not in payload.email.split("@")[-1]:
            raise HTTPException(status_code=400, detail="Format email tidak valid.")
        try:
            user = hitl_store.create_user(
                name=payload.name,
                email=payload.email,
                password=payload.password,
                role="user",
            )
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        token = hitl_store.create_auth_session(user["user_id"])
        return AuthResponse(token=token, user=UserResponse(**user))

    @app.post("/auth/login", response_model=AuthResponse)
    def auth_login(payload: LoginRequest) -> AuthResponse:
        user = hitl_store.authenticate_user(payload.email, payload.password)
        if not user:
            raise HTTPException(status_code=401, detail="Email atau kata sandi salah.")
        token = hitl_store.create_auth_session(user["user_id"])
        return AuthResponse(token=token, user=UserResponse(**user))

    @app.post("/auth/logout")
    def auth_logout(authorization: Optional[str] = Header(default=None)) -> Dict[str, bool]:
        token = _extract_bearer(authorization)
        if token:
            hitl_store.revoke_auth_session(token)
        return {"ok": True}

    @app.get("/auth/me", response_model=UserResponse)
    def auth_me(current_user: Dict[str, Any] = Depends(require_auth_user)) -> UserResponse:
        return UserResponse(**current_user)

    @app.get("/chats", response_model=List[ChatSessionSummary])
    def list_user_chats(
        current_user: Dict[str, Any] = Depends(require_auth_user),
    ) -> List[ChatSessionSummary]:
        rows = hitl_store.list_chat_sessions(current_user["user_id"])
        return [ChatSessionSummary(**r) for r in rows]

    @app.get("/chats/{session_id}", response_model=ChatSessionDetail)
    def get_user_chat(
        session_id: str,
        current_user: Dict[str, Any] = Depends(require_auth_user),
    ) -> ChatSessionDetail:
        detail = hitl_store.get_chat_session_detail(current_user["user_id"], session_id)
        if not detail:
            raise HTTPException(status_code=404, detail="Riwayat percakapan tidak ditemukan.")
        return ChatSessionDetail(**detail)

    @app.patch("/chats/{session_id}", response_model=ChatSessionSummary)
    def update_user_chat(
        session_id: str,
        payload: ChatSessionUpdateRequest,
        current_user: Dict[str, Any] = Depends(require_auth_user),
    ) -> ChatSessionSummary:
        updated = hitl_store.update_chat_session(
            user_id=current_user["user_id"],
            session_id=session_id,
            title=payload.title,
            is_pinned=payload.is_pinned,
        )
        if not updated:
            raise HTTPException(status_code=404, detail="Riwayat percakapan tidak ditemukan.")
        return ChatSessionSummary(**updated)

    @app.delete("/chats/{session_id}")
    def delete_user_chat(
        session_id: str,
        current_user: Dict[str, Any] = Depends(require_auth_user),
    ) -> Dict[str, bool]:
        deleted = hitl_store.delete_chat_session(current_user["user_id"], session_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Riwayat percakapan tidak ditemukan.")
        return {"deleted": True}

    @app.delete("/chats")
    def clear_user_chats(
        current_user: Dict[str, Any] = Depends(require_auth_user),
    ) -> Dict[str, int]:
        count = hitl_store.clear_user_chat_sessions(current_user["user_id"])
        return {"deleted_count": count}

    @app.get("/admin/users", response_model=List[UserResponse])
    def admin_list_users(
        role: Optional[str] = Query(default=None, pattern="^(user|pakar|admin)$"),
        _admin: Dict[str, Any] = Depends(require_strict_admin),
    ) -> List[UserResponse]:
        return [UserResponse(**u) for u in hitl_store.list_users(role=role)]

    @app.post("/admin/users", response_model=UserResponse)
    def admin_create_user(
        payload: AdminCreateUserRequest,
        _admin: Dict[str, Any] = Depends(require_strict_admin),
    ) -> UserResponse:
        if "@" not in payload.email or "." not in payload.email.split("@")[-1]:
            raise HTTPException(status_code=400, detail="Format email tidak valid.")
        try:
            user = hitl_store.create_user(
                name=payload.name,
                email=payload.email,
                password=payload.password,
                role=payload.role,
            )
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        return UserResponse(**user)

    @app.patch("/admin/users/{user_id}", response_model=UserResponse)
    def admin_update_user(
        user_id: str,
        payload: AdminUpdateUserRequest,
        admin_user: Dict[str, Any] = Depends(require_strict_admin),
    ) -> UserResponse:
        if user_id == admin_user["user_id"] and payload.is_active is False:
            raise HTTPException(status_code=400, detail="Tidak dapat menonaktifkan akun admin sendiri.")
        if payload.email is not None:
            if "@" not in payload.email or "." not in payload.email.split("@")[-1]:
                raise HTTPException(status_code=400, detail="Format email tidak valid.")
        try:
            updated = hitl_store.update_user(
                user_id=user_id,
                name=payload.name,
                email=payload.email,
                role=payload.role,
                is_active=payload.is_active,
                password=payload.password,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        if not updated:
            raise HTTPException(status_code=404, detail="Akun tidak ditemukan.")
        return UserResponse(**updated)

    @app.delete("/admin/users/{user_id}")
    def admin_delete_user(
        user_id: str,
        admin_user: Dict[str, Any] = Depends(require_strict_admin),
    ) -> Dict[str, bool]:
        if user_id == admin_user["user_id"]:
            raise HTTPException(status_code=400, detail="Tidak dapat menghapus akun admin sendiri.")
        deleted = hitl_store.delete_user(user_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Akun tidak ditemukan.")
        return {"deleted": True}

    @app.get("/citations/{doc_id}")
    def get_citation(doc_id: str) -> dict:
        doc = retriever.get_document(doc_id)
        if not doc:
            raise HTTPException(status_code=404, detail=f"Document '{doc_id}' not found")
        return doc

    @app.post("/admin/verify")
    def verify_admin(_auth: Optional[Dict[str, Any]] = Depends(require_admin)) -> Dict[str, bool]:
        return {
            "authenticated": True,
            "auth_required": True,
        }

    @app.get("/admin/system", dependencies=[Depends(require_admin)])
    def admin_system_status() -> Dict[str, Any]:
        return {
            "brand": "WAFIQ (Wasilah Fiqh)",
            "auth_required": True,
            "database_backend": (
                "PostgreSQL (Neon)"
                if hitl_store._use_postgres
                else f"SQLite ({hitl_store.db_path.name})"
            ),
            "llm_provider": llm_service.active_provider_name(),
            "vector_source": retriever.vector_source,
            "user_counts": hitl_store.user_counts_by_role(),
            "corpus": retriever.stats(),
            "audit_summary": hitl_store.audit_summary_stats(),
            "top_gaps": hitl_store.top_corpus_gaps(limit=10),
        }

    @app.get("/hitl/queue", response_model=List[HITLTicketResponse], dependencies=[Depends(require_pakar_or_admin)])
    def list_hitl_queue(
        status: Optional[str] = Query(default=None, pattern="^(pending|verified|corrected|rejected)$")
    ) -> List[HITLTicketResponse]:
        tickets = hitl_store.list_tickets(status=status)
        return [HITLTicketResponse(**t) for t in tickets]

    @app.post("/hitl/review/{ticket_id}", response_model=HITLTicketResponse)
    def review_hitl_ticket(
        ticket_id: str,
        payload: HITLReviewRequest,
        reviewer: Optional[Dict[str, Any]] = Depends(require_pakar_or_admin),
    ) -> HITLTicketResponse:
        updated = hitl_store.review_ticket(
            ticket_id=ticket_id,
            reviewer_name=payload.reviewer_name,
            decision=payload.decision,
            reviewer_notes=payload.reviewer_notes,
            approved_mazhab=payload.approved_mazhab,
            approved_reference=payload.approved_reference,
            reviewer_id=reviewer["user_id"] if reviewer else None,
        )
        if not updated:
            raise HTTPException(status_code=404, detail=f"HITL ticket '{ticket_id}' not found")
        return HITLTicketResponse(**updated)

    @app.get("/audit/logs", response_model=List[AuditLogResponse], dependencies=[Depends(require_admin)])
    def list_audit_logs(
        status: Optional[str] = Query(
            default=None, pattern="^(grounded|abstained_escalated|conversational)$"
        ),
        feedback: Optional[str] = Query(
            default=None, pattern="^(accurate|mismatch|unreviewed)$"
        ),
        low_confidence: bool = False,
        limit: int = Query(default=200, ge=1, le=1000),
    ) -> List[AuditLogResponse]:
        logs = hitl_store.list_audit_logs(
            status=status,
            feedback=feedback,
            max_confidence=0.65 if low_confidence else None,
            limit=limit,
        )
        return [AuditLogResponse(**row) for row in logs]

    @app.get("/audit/stats", response_model=AuditSummaryResponse, dependencies=[Depends(require_admin)])
    def audit_stats() -> AuditSummaryResponse:
        return AuditSummaryResponse(**hitl_store.audit_summary_stats())

    @app.post("/audit/feedback/{request_id}", response_model=AuditLogResponse)
    def submit_audit_feedback(
        request_id: str, payload: AuditFeedbackRequest
    ) -> AuditLogResponse:
        updated = hitl_store.record_feedback(
            request_id=request_id,
            verdict=payload.verdict,
            notes=payload.notes,
            expected_topic=payload.expected_topic,
        )
        if not updated:
            raise HTTPException(status_code=404, detail=f"Audit log '{request_id}' not found")
        hitl_store.update_message_feedback_by_request(request_id, payload.verdict)
        return AuditLogResponse(**updated)

    @app.get("/audit/export", dependencies=[Depends(require_admin)])
    def export_audit_dataset(
        format: str = Query(default="jsonl", pattern="^(jsonl|csv)$"),
        only_mismatch: bool = False,
        status: Optional[str] = Query(
            default=None, pattern="^(grounded|abstained_escalated|conversational)$"
        ),
    ) -> Response:
        rows = hitl_store.list_audit_logs(
            status=status,
            feedback="mismatch" if only_mismatch else None,
            limit=1000,
        )
        filename = f"wafiq_audit_dataset.{format}"
        headers = {"Content-Disposition": f'attachment; filename="{filename}"'}

        if format == "csv":
            buf = io.StringIO()
            fieldnames = [
                "log_id",
                "request_id",
                "created_at",
                "query",
                "status",
                "confidence_score",
                "mazhab_filter",
                "effective_mazhab_filter",
                "normalized_tokens",
                "cited_doc_ids",
                "hitl_escalated",
                "hitl_ticket_id",
                "user_feedback",
                "feedback_notes",
                "answer_text",
            ]
            writer = csv.DictWriter(buf, fieldnames=fieldnames)
            writer.writeheader()
            for r in rows:
                writer.writerow(
                    {
                        **{k: r.get(k) for k in fieldnames},
                        "normalized_tokens": " ".join(r.get("normalized_tokens") or []),
                        "cited_doc_ids": ";".join(r.get("cited_doc_ids") or []),
                    }
                )
            return Response(
                content=buf.getvalue(),
                media_type="text/csv; charset=utf-8",
                headers=headers,
            )

        jsonl_body = "\n".join(json.dumps(r, ensure_ascii=False) for r in rows)
        if jsonl_body:
            jsonl_body += "\n"
        return Response(
            content=jsonl_body,
            media_type="application/x-ndjson; charset=utf-8",
            headers=headers,
        )

    return app


app = create_app()
