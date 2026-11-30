function resolveApiBaseUrl(): string {
  const explicit = process.env.NEXT_PUBLIC_API_URL?.trim();
  if (explicit) return explicit.replace(/\/$/, "");
  if (typeof window !== "undefined") {
    const host = window.location.hostname;
    if (host !== "localhost" && host !== "127.0.0.1") {
      return "/api";
    }
  }
  return "http://localhost:8000";
}

export const API_BASE_URL = resolveApiBaseUrl();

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
  matan_ar?: string;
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
  status: "grounded" | "abstained_escalated" | "conversational";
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

export interface CorpusListItem {
  doc_id: string;
  mazhab: string;
  source_type: string;
  book_or_authority: string;
  section_or_clause: string;
  title: string;
  matan_ar?: string;
  primary_dalil: string;
  sanad_chain: string;
  source_repository: string;
  verification_status: string;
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

export interface AuditLogItem {
  log_id: string;
  request_id: string;
  query: string;
  status: "grounded" | "abstained_escalated" | "conversational" | string;
  retrieval_mode: string;
  generation_mode: string;
  mazhab_filter: string;
  effective_mazhab_filter: string | null;
  confidence_score: number;
  cited_doc_ids: string[];
  normalized_tokens: string[];
  answer_text: string | null;
  hitl_escalated: boolean;
  hitl_ticket_id: string | null;
  user_feedback: "accurate" | "mismatch" | null;
  feedback_notes: string | null;
  created_at: string;
  feedback_at: string | null;
}

export interface AuditSummaryStats {
  total_logs: number;
  grounded_count: number;
  abstained_count: number;
  conversational_count: number;
  accurate_count: number;
  mismatch_count: number;
  unreviewed_count: number;
  low_confidence_count: number;
}

export interface AuditFeedbackPayload {
  verdict: "accurate" | "mismatch";
  notes?: string;
  expected_topic?: string;
}

export interface CorpusGapItem {
  query: string;
  hits: number;
  avg_confidence: number;
  latest_status: string;
  has_mismatch: boolean;
  last_seen: string;
}

export interface AdminVerifyResponse {
  authenticated: boolean;
  auth_required: boolean;
}

export interface AdminSystemResponse {
  brand: string;
  auth_required: boolean;
  database_backend: string;
  llm_provider: string;
  corpus: CorpusStatsResponse;
  audit_summary: AuditSummaryStats;
  top_gaps: CorpusGapItem[];
}

function buildAdminHeaders(adminKey?: string): Record<string, string> {
  return adminKey?.trim() ? { "X-Admin-Key": adminKey.trim() } : {};
}

async function fetchJson<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${resolveApiBaseUrl()}${path}`, {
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

export function getCorpusList(): Promise<CorpusListItem[]> {
  return fetchJson<CorpusListItem[]>("/corpus/list");
}

export function askWasilah(payload: AskRequest): Promise<AskResponse> {
  return fetchJson<AskResponse>("/ask", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function streamAskWasilah(
  payload: AskRequest,
  onDelta: (chunk: string) => void,
  onDone: (finalPayload: AskResponse) => void
): Promise<void> {
  const res = await fetch(`${resolveApiBaseUrl()}/ask/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    cache: "no-store",
  });

  if (!res.ok || !res.body) {
    const fallback = await askWasilah(payload);
    onDone(fallback);
    return;
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder("utf-8");
  let buffer = "";
  let gotDone = false;

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    const parts = buffer.split("\n\n");
    buffer = parts.pop() || "";

    for (const block of parts) {
      const lines = block.split("\n");
      for (const line of lines) {
        if (!line.startsWith("data: ")) continue;
        const jsonStr = line.slice(6).trim();
        if (!jsonStr) continue;
        const evt = JSON.parse(jsonStr);
        if (evt.type === "delta" && typeof evt.text === "string") {
          onDelta(evt.text);
        } else if (evt.type === "done" && evt.payload) {
          gotDone = true;
          onDone(evt.payload as AskResponse);
        }
      }
    }
  }

  if (!gotDone) {
    const fallback = await askWasilah(payload);
    onDone(fallback);
  }
}

export function verifyAdminKey(adminKey?: string): Promise<AdminVerifyResponse> {
  return fetchJson<AdminVerifyResponse>("/admin/verify", {
    method: "POST",
    headers: buildAdminHeaders(adminKey),
  });
}

export function getAdminSystem(adminKey?: string): Promise<AdminSystemResponse> {
  return fetchJson<AdminSystemResponse>("/admin/system", {
    headers: buildAdminHeaders(adminKey),
  });
}

export function getHitlQueue(status?: string, adminKey?: string): Promise<HITLTicket[]> {
  const qs = status && status !== "all" ? `?status=${encodeURIComponent(status)}` : "";
  return fetchJson<HITLTicket[]>(`/hitl/queue${qs}`, {
    headers: buildAdminHeaders(adminKey),
  });
}

export function submitHitlReview(
  ticketId: string,
  payload: HITLReviewPayload,
  adminKey?: string
): Promise<HITLTicket> {
  return fetchJson<HITLTicket>(`/hitl/review/${encodeURIComponent(ticketId)}`, {
    method: "POST",
    headers: buildAdminHeaders(adminKey),
    body: JSON.stringify(payload),
  });
}

export function getAuditLogs(
  params?: {
    status?: string;
    feedback?: string;
    low_confidence?: boolean;
    limit?: number;
  },
  adminKey?: string
): Promise<AuditLogItem[]> {
  const sp = new URLSearchParams();
  if (params?.status) sp.set("status", params.status);
  if (params?.feedback) sp.set("feedback", params.feedback);
  if (params?.low_confidence) sp.set("low_confidence", "true");
  if (params?.limit) sp.set("limit", String(params.limit));
  const qs = sp.toString();
  return fetchJson<AuditLogItem[]>(`/audit/logs${qs ? `?${qs}` : ""}`, {
    headers: buildAdminHeaders(adminKey),
  });
}

export function getAuditStats(adminKey?: string): Promise<AuditSummaryStats> {
  return fetchJson<AuditSummaryStats>("/audit/stats", {
    headers: buildAdminHeaders(adminKey),
  });
}

export function submitAuditFeedback(
  requestId: string,
  payload: AuditFeedbackPayload
): Promise<AuditLogItem> {
  return fetchJson<AuditLogItem>(`/audit/feedback/${encodeURIComponent(requestId)}`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getAuditExportUrl(
  format: "jsonl" | "csv",
  onlyMismatch = false
): string {
  const sp = new URLSearchParams({ format });
  if (onlyMismatch) sp.set("only_mismatch", "true");
  return `${resolveApiBaseUrl()}/audit/export?${sp.toString()}`;
}

export async function downloadAuditExport(
  format: "jsonl" | "csv",
  onlyMismatch = false,
  adminKey?: string
): Promise<void> {
  const url = getAuditExportUrl(format, onlyMismatch);
  const res = await fetch(url, {
    headers: buildAdminHeaders(adminKey),
    cache: "no-store",
  });
  if (!res.ok) {
    throw new Error(`HTTP ${res.status}`);
  }
  const blob = await res.blob();
  const objectUrl = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = objectUrl;
  a.download = `wafiq_audit_dataset.${format}`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(objectUrl);
}
