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
export const AUTH_TOKEN_KEY = "wafiq_auth_token_v1";
const PORTAL_TOKEN_KEYS = {
  pakar: "wafiq_pakar_token_v1",
  admin: "wafiq_admin_token_v1",
} as const;

export function getAuthToken(): string | null {
  if (typeof window === "undefined") return null;
  try {
    return window.localStorage.getItem(AUTH_TOKEN_KEY);
  } catch {
    return null;
  }
}

export function setAuthToken(token: string | null): void {
  if (typeof window === "undefined") return;
  try {
    if (token) {
      window.localStorage.setItem(AUTH_TOKEN_KEY, token);
    } else {
      window.localStorage.removeItem(AUTH_TOKEN_KEY);
    }
  } catch {
    // Ignore storage errors gracefully
  }
}

export function getPortalToken(portal: "pakar" | "admin"): string | null {
  if (typeof window === "undefined") return null;
  try {
    return window.localStorage.getItem(PORTAL_TOKEN_KEYS[portal]);
  } catch {
    return null;
  }
}

export function setPortalToken(portal: "pakar" | "admin", token: string | null): void {
  if (typeof window === "undefined") return;
  try {
    if (token) {
      window.localStorage.setItem(PORTAL_TOKEN_KEYS[portal], token);
    } else {
      window.localStorage.removeItem(PORTAL_TOKEN_KEYS[portal]);
    }
  } catch {
    // Ignore storage errors gracefully
  }
}

export type RetrievalMode = "hybrid" | "bm25" | "dense";
export type UserRole = "user" | "pakar" | "admin";

export interface UserProfile {
  user_id: string;
  name: string;
  email: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
}

export interface AuthResponse {
  token: string;
  user: UserProfile;
}

export interface ChatSessionSummary {
  session_id: string;
  title: string;
  mazhab_filter: string;
  is_pinned: boolean;
  created_at: string;
  updated_at: string;
}

export interface ChatMessageItem {
  message_id: string;
  session_id: string;
  role: "user" | "assistant";
  content: string;
  request_id: string | null;
  response: AskResponse | null;
  feedback: "accurate" | "mismatch" | null;
  created_at: string;
}

export interface ChatSessionDetail extends ChatSessionSummary {
  messages: ChatMessageItem[];
}

export interface AskRequest {
  query: string;
  mazhab_filter: string;
  mode: RetrievalMode;
  top_k: number;
  session_id?: string | null;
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
  session_id?: string | null;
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
  content_id?: string;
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

export interface AdminSystemResponse {
  brand: string;
  auth_required: boolean;
  database_backend: string;
  llm_provider: string;
  vector_source?: string;
  user_counts?: Record<string, number>;
  corpus: CorpusStatsResponse;
  audit_summary: AuditSummaryStats;
  top_gaps: CorpusGapItem[];
}

function buildAuthHeaders(tokenOverride?: string | null): Record<string, string> {
  const token = tokenOverride !== undefined ? tokenOverride : getAuthToken();
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function extractErrorMessage(res: Response): Promise<string> {
  const text = await res.text();
  try {
    const parsed = JSON.parse(text);
    if (typeof parsed?.detail === "string") return parsed.detail;
  } catch {
    // Plain text fallback
  }
  return text || `HTTP ${res.status}`;
}

async function fetchJson<T>(
  path: string,
  init?: RequestInit,
  tokenOverride?: string | null
): Promise<T> {
  const res = await fetch(`${resolveApiBaseUrl()}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...buildAuthHeaders(tokenOverride),
      ...(init?.headers || {}),
    },
    cache: "no-store",
  });
  if (!res.ok) {
    throw new Error(await extractErrorMessage(res));
  }
  return res.json() as Promise<T>;
}

// Health & Corpus

export function getHealth(): Promise<HealthResponse> {
  return fetchJson<HealthResponse>("/health", undefined, null);
}

export function getCorpusStats(): Promise<CorpusStatsResponse> {
  return fetchJson<CorpusStatsResponse>("/corpus/stats", undefined, null);
}

export function getCorpusList(): Promise<CorpusListItem[]> {
  return fetchJson<CorpusListItem[]>("/corpus/list", undefined, null);
}

// Auth

export function registerUser(payload: {
  name: string;
  email: string;
  password: string;
}): Promise<AuthResponse> {
  return fetchJson<AuthResponse>(
    "/auth/register",
    { method: "POST", body: JSON.stringify(payload) },
    null
  );
}

export function loginUser(payload: {
  email: string;
  password: string;
}): Promise<AuthResponse> {
  return fetchJson<AuthResponse>(
    "/auth/login",
    { method: "POST", body: JSON.stringify(payload) },
    null
  );
}

export function logoutUser(token?: string | null): Promise<{ ok: boolean }> {
  return fetchJson<{ ok: boolean }>("/auth/logout", { method: "POST" }, token);
}

export function getCurrentUser(token?: string | null): Promise<UserProfile> {
  return fetchJson<UserProfile>("/auth/me", undefined, token);
}

// Chat History (Database - Logged-in Users)

export function getChatSessions(): Promise<ChatSessionSummary[]> {
  return fetchJson<ChatSessionSummary[]>("/chats");
}

export function getChatSessionDetail(sessionId: string): Promise<ChatSessionDetail> {
  return fetchJson<ChatSessionDetail>(`/chats/${encodeURIComponent(sessionId)}`);
}

export function updateChatSession(
  sessionId: string,
  payload: { title?: string; is_pinned?: boolean }
): Promise<ChatSessionSummary> {
  return fetchJson<ChatSessionSummary>(`/chats/${encodeURIComponent(sessionId)}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function deleteChatSession(sessionId: string): Promise<{ deleted: boolean }> {
  return fetchJson<{ deleted: boolean }>(`/chats/${encodeURIComponent(sessionId)}`, {
    method: "DELETE",
  });
}

export function clearAllChatSessions(): Promise<{ deleted_count: number }> {
  return fetchJson<{ deleted_count: number }>("/chats", { method: "DELETE" });
}

// Ask & Streaming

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
    headers: {
      "Content-Type": "application/json",
      ...buildAuthHeaders(),
    },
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

// HITL (Pakar & Admin)

export function getHitlQueue(
  status?: string,
  tokenOverride?: string | null
): Promise<HITLTicket[]> {
  const qs = status && status !== "all" ? `?status=${encodeURIComponent(status)}` : "";
  return fetchJson<HITLTicket[]>(`/hitl/queue${qs}`, undefined, tokenOverride);
}

export function submitHitlReview(
  ticketId: string,
  payload: HITLReviewPayload,
  tokenOverride?: string | null
): Promise<HITLTicket> {
  return fetchJson<HITLTicket>(
    `/hitl/review/${encodeURIComponent(ticketId)}`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
    tokenOverride
  );
}

// Admin: Users, Audit, System

export function getAdminUsers(
  role?: string,
  tokenOverride?: string | null
): Promise<UserProfile[]> {
  const qs = role && role !== "all" ? `?role=${encodeURIComponent(role)}` : "";
  return fetchJson<UserProfile[]>(`/admin/users${qs}`, undefined, tokenOverride);
}

export function createAdminUser(
  payload: {
    name: string;
    email: string;
    password: string;
    role: UserRole;
  },
  tokenOverride?: string | null
): Promise<UserProfile> {
  return fetchJson<UserProfile>(
    "/admin/users",
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
    tokenOverride
  );
}

export function updateAdminUser(
  userId: string,
  payload: {
    name?: string;
    email?: string;
    role?: UserRole;
    is_active?: boolean;
    password?: string;
  },
  tokenOverride?: string | null
): Promise<UserProfile> {
  return fetchJson<UserProfile>(
    `/admin/users/${encodeURIComponent(userId)}`,
    {
      method: "PATCH",
      body: JSON.stringify(payload),
    },
    tokenOverride
  );
}

export function deleteAdminUser(
  userId: string,
  tokenOverride?: string | null
): Promise<{ deleted: boolean }> {
  return fetchJson<{ deleted: boolean }>(
    `/admin/users/${encodeURIComponent(userId)}`,
    { method: "DELETE" },
    tokenOverride
  );
}

export function getAdminSystem(
  tokenOverride?: string | null
): Promise<AdminSystemResponse> {
  return fetchJson<AdminSystemResponse>("/admin/system", undefined, tokenOverride);
}

export function getAuditLogs(
  params?: {
    status?: string;
    feedback?: string;
    low_confidence?: boolean;
    limit?: number;
  },
  tokenOverride?: string | null
): Promise<AuditLogItem[]> {
  const sp = new URLSearchParams();
  if (params?.status) sp.set("status", params.status);
  if (params?.feedback) sp.set("feedback", params.feedback);
  if (params?.low_confidence) sp.set("low_confidence", "true");
  if (params?.limit) sp.set("limit", String(params.limit));
  const qs = sp.toString();
  return fetchJson<AuditLogItem[]>(
    `/audit/logs${qs ? `?${qs}` : ""}`,
    undefined,
    tokenOverride
  );
}

export function getAuditStats(
  tokenOverride?: string | null
): Promise<AuditSummaryStats> {
  return fetchJson<AuditSummaryStats>("/audit/stats", undefined, tokenOverride);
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

export async function downloadAuditExport(
  format: "jsonl" | "csv",
  onlyMismatch = false,
  tokenOverride?: string | null
): Promise<void> {
  const sp = new URLSearchParams({ format });
  if (onlyMismatch) sp.set("only_mismatch", "true");
  const res = await fetch(`${resolveApiBaseUrl()}/audit/export?${sp.toString()}`, {
    headers: buildAuthHeaders(tokenOverride),
    cache: "no-store",
  });
  if (!res.ok) {
    throw new Error(await extractErrorMessage(res));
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
