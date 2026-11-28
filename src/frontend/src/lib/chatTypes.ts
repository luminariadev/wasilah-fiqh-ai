import { AskResponse } from "@/lib/api";

export interface ChatTurn {
  id: string;
  role: "user" | "assistant";
  content: string;
  response?: AskResponse;
  streaming?: boolean;
  error?: boolean;
  expandedCitations?: boolean;
  feedback?: "accurate" | "mismatch" | null;
  feedbackTicketId?: string | null;
  feedbackOpen?: boolean;
  feedbackNotes?: string;
  feedbackExpected?: string;
  feedbackSubmitting?: boolean;
  feedbackError?: string | null;
}

export interface ChatSession {
  id: string;
  title: string;
  mazhabFilter: string;
  turns: ChatTurn[];
  createdAt: string;
  updatedAt: string;
}

export const CHAT_HISTORY_STORAGE_KEY = "wasilah_chat_sessions_v1";
export const MAX_SAVED_SESSIONS = 30;

export function createSessionId(): string {
  return `sess-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 7)}`;
}

export function deriveSessionTitle(turns: ChatTurn[]): string {
  const firstUser = turns.find((t) => t.role === "user" && t.content.trim().length > 0);
  if (!firstUser) return "Percakapan Fikih";
  const singleLine = firstUser.content.replace(/\s+/g, " ").trim();
  if (singleLine.length <= 44) return singleLine;
  const sliced = singleLine.slice(0, 44);
  const lastSpace = sliced.lastIndexOf(" ");
  return (lastSpace > 24 ? sliced.slice(0, lastSpace) : sliced) + "...";
}

function sanitizeTurnsForStorage(turns: ChatTurn[]): ChatTurn[] {
  return turns
    .filter((t) => t.role === "user" || t.content.trim().length > 0)
    .map((t) => ({
      ...t,
      streaming: false,
      feedbackOpen: false,
      feedbackSubmitting: false,
      feedbackError: null,
    }));
}

export function loadSavedSessions(): ChatSession[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = window.localStorage.getItem(CHAT_HISTORY_STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    if (!Array.isArray(parsed)) return [];
    return parsed
      .filter(
        (item): item is ChatSession =>
          Boolean(item) &&
          typeof item.id === "string" &&
          typeof item.title === "string" &&
          Array.isArray(item.turns) &&
          item.turns.length > 0
      )
      .slice(0, MAX_SAVED_SESSIONS)
      .map((s) => ({
        ...s,
        turns: sanitizeTurnsForStorage(s.turns),
      }));
  } catch {
    return [];
  }
}

export function persistSavedSessions(sessions: ChatSession[]): void {
  if (typeof window === "undefined") return;
  try {
    const compact = sessions.slice(0, MAX_SAVED_SESSIONS).map((s) => ({
      ...s,
      turns: sanitizeTurnsForStorage(s.turns),
    }));
    window.localStorage.setItem(CHAT_HISTORY_STORAGE_KEY, JSON.stringify(compact));
  } catch {
    // Ignore storage quota errors gracefully
  }
}

export function formatRelativeTimeId(iso: string): string {
  const ts = Date.parse(iso);
  if (Number.isNaN(ts)) return "";
  const diffMin = Math.floor((Date.now() - ts) / 60000);
  if (diffMin < 1) return "Baru saja";
  if (diffMin < 60) return `${diffMin} mnt lalu`;
  const diffHr = Math.floor(diffMin / 60);
  if (diffHr < 24) return `${diffHr} jam lalu`;
  const diffDays = Math.floor(diffHr / 24);
  if (diffDays === 1) return "Kemarin";
  if (diffDays < 7) return `${diffDays} hr lalu`;
  return new Date(ts).toLocaleDateString("id-ID", { day: "numeric", month: "short" });
}
