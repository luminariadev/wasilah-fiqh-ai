"""FastAPI application entrypoint for WasilahFiqh."""

from __future__ import annotations

import os
import uuid
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from src.backend.generation.llm_service import GroundedLLMService
from src.backend.hitl.store import HITLStore
from src.backend.retrieval.corpus_loader import default_repo_root
from src.backend.retrieval.hybrid_retriever import HybridRetriever
from src.backend.schemas import (
    AskRequest,
    AskResponse,
    CitationItem,
    CorpusStatsResponse,
    EthicsAuditSummary,
    HealthResponse,
    HITLReviewRequest,
    HITLTicketResponse,
)
from src.ethics_core import (
    AbstentionGate,
    CitationVerifier,
    HITLPolicy,
    WasilahGuardrail,
)


def create_app(
    db_path: str | Path | None = None,
    corpus_dir: str | Path | None = None,
    persist_directory: str | Path | None = None,
    abstention_threshold: float = 0.25,
) -> FastAPI:
    app = FastAPI(
        title="WasilahFiqh API",
        description=(
            "Asisten AI Pencarian Rujukan Fikih Terbimbing (Hybrid RAG + "
            "Mazhab Attribution + Ethics-in-Code + Human-in-the-Loop)"
        ),
        version="0.2.0",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    root = default_repo_root()
    resolved_db = Path(db_path) if db_path is not None else Path(
        os.getenv("HITL_DB_PATH", str(root / "data" / "wasilah_hitl.db"))
    )

    retriever = HybridRetriever(corpus_dir=corpus_dir, persist_directory=persist_directory)
    llm_service = GroundedLLMService()
    hitl_store = HITLStore(db_path=resolved_db)

    wasilah_guardrail = WasilahGuardrail()
    abstention_gate = AbstentionGate(threshold=abstention_threshold)
    citation_verifier = CitationVerifier()
    hitl_policy = HITLPolicy()

    app.state.retriever = retriever
    app.state.hitl_store = hitl_store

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

    @app.post("/ask", response_model=AskResponse)
    def ask(payload: AskRequest) -> AskResponse:
        request_id = f"req-{uuid.uuid4().hex[:10]}"
        wasilah_check = wasilah_guardrail.inspect_query(payload.query)
        chunks = retriever.retrieve(
            query=payload.query,
            top_k=payload.top_k,
            mode=payload.mode,
            mazhab_filter=payload.mazhab_filter,
        )
        abstention = abstention_gate.evaluate(chunks)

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
            )
            return AskResponse(
                request_id=request_id,
                status="abstained_escalated",
                query=payload.query,
                answer=abstention.abstention_message or "",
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
            )
            return AskResponse(
                request_id=request_id,
                status="abstained_escalated",
                query=payload.query,
                answer=(
                    "Tawaqquf (QS. Al-Isra: 36): Draf jawaban tidak lolos verifikasi sitasi/atribusi "
                    "mazhab sehingga ditahan otomatis dan diteruskan ke antrean Human-in-the-Loop (HITL)."
                ),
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
                    primary_dalil=c.primary_dalil,
                    sanad_chain=c.sanad_chain,
                    source_repository=c.source_repository,
                    relevance_score=c.relevance_score,
                    verification_status=c.verification_status,
                )
            )

        hitl_ticket_id: Optional[str] = None
        if decision.escalate:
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
        )

        return AskResponse(
            request_id=request_id,
            status="grounded",
            query=payload.query,
            answer=gen_output.answer,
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

    @app.get("/citations/{doc_id}")
    def get_citation(doc_id: str) -> dict:
        doc = retriever.get_document(doc_id)
        if not doc:
            raise HTTPException(status_code=404, detail=f"Document '{doc_id}' not found")
        return doc

    @app.get("/hitl/queue", response_model=List[HITLTicketResponse])
    def list_hitl_queue(
        status: Optional[str] = Query(default=None, pattern="^(pending|verified|corrected|rejected)$")
    ) -> List[HITLTicketResponse]:
        tickets = hitl_store.list_tickets(status=status)
        return [HITLTicketResponse(**t) for t in tickets]

    @app.post("/hitl/review/{ticket_id}", response_model=HITLTicketResponse)
    def review_hitl_ticket(ticket_id: str, payload: HITLReviewRequest) -> HITLTicketResponse:
        updated = hitl_store.review_ticket(
            ticket_id=ticket_id,
            reviewer_name=payload.reviewer_name,
            decision=payload.decision,
            reviewer_notes=payload.reviewer_notes,
            approved_mazhab=payload.approved_mazhab,
            approved_reference=payload.approved_reference,
        )
        if not updated:
            raise HTTPException(status_code=404, detail=f"HITL ticket '{ticket_id}' not found")
        return HITLTicketResponse(**updated)

    return app


app = create_app()
