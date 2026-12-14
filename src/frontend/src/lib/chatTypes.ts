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
