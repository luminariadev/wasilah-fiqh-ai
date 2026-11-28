export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "http://localhost:8000";

export type RetrievalMode = "hybrid" | "bm25" | "dense";

export interface AskRequest {
  query: string;
  mazhab_filter: string;
  mode: RetrievalMode;
  top_k: number;
}

export interface CitationItem {
  doc_id: string;
  mazhab: string;
  source_type: string;
  book_or_authority: string;
  section_or_clause: string;
  title: string;
  excerpt: string;
  primary_dalil: string;
  sanad_chain: string;
  source_repository: string;
  relevance_score: number;
  verification_status: string;
}

export interface EthicsAuditSummary {
  abstained: boolean;
  citations_verified: boolean;
  mazhab_attribution_ok: boolean;
  sensitive_istifta: boolean;
  hitl_escalated: boolean;
  hitl_ticket_id: string | null;
  hitl_reasons: string[];
}

export interface AskResponse {
  request_id: string;
  status: "grounded" | "abstained_escalated";
  query: string;
  answer: string;
  wasilah_disclaimer: string;
  mazhab_detected: string[];
  is_multi_mazhab: boolean;
  generation_mode: string;
  retrieval_mode: string;
  confidence_score: number;
  citations: CitationItem[];
  ethics_audit: EthicsAuditSummary;
}

export interface HealthResponse {
  status: string;
  service: string;
  corpus_documents: number;
  llm_provider: string;
  ethics_core: string;
}

export interface CorpusStatsResponse {
  total_documents: number;
  corpus_source: string;
  by_mazhab: Record<string, number>;
  by_verification_status: Record<string, number>;
}

export interface HITLTicket {
  ticket_id: string;
  request_id: string;
  query: string;
  mazhab_filter: string;
  reasons: string[];
  priority: "high" | "normal";
  confidence_score: number;
  draft_answer: string | null;
  cited_doc_ids: string[];
  status: "pending" | "verified" | "corrected" | "rejected";
  reviewer_name: string | null;
  reviewer_notes: string | null;
  approved_mazhab: string | null;
  approved_reference: string | null;
  created_at: string;
  reviewed_at: string | null;
}

export interface HITLReviewPayload {
  reviewer_name: string;
  decision: "verified" | "corrected" | "rejected";
  reviewer_notes: string;
  approved_mazhab?: string;
  approved_reference?: string;
}

async function fetchJson<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
    cache: "no-store",
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`HTTP ${res.status}: ${text}`);
  }
  return res.json() as Promise<T>;
}

export function getHealth(): Promise<HealthResponse> {
  return fetchJson<HealthResponse>("/health");
}

export function getCorpusStats(): Promise<CorpusStatsResponse> {
  return fetchJson<CorpusStatsResponse>("/corpus/stats");
}

export function askWasilah(payload: AskRequest): Promise<AskResponse> {
  return fetchJson<AskResponse>("/ask", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getHitlQueue(status?: string): Promise<HITLTicket[]> {
  const qs = status && status !== "all" ? `?status=${encodeURIComponent(status)}` : "";
  return fetchJson<HITLTicket[]>(`/hitl/queue${qs}`);
}

export function submitHitlReview(
  ticketId: string,
  payload: HITLReviewPayload
): Promise<HITLTicket> {
  return fetchJson<HITLTicket>(`/hitl/review/${encodeURIComponent(ticketId)}`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
