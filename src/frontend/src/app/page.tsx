"use client";

import Link from "next/link";
import { FormEvent, KeyboardEvent, useEffect, useRef, useState } from "react";
import {
  ArrowUp,
  ArrowUpRight,
  BookOpen,
  Check,
  ChevronDown,
  ChevronUp,
  Coins,
  Copy,
  Droplets,
  Flag,
  Scale,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  ThumbsDown,
  ThumbsUp,
} from "lucide-react";
import MarkdownMessage from "@/components/MarkdownMessage";
import { useWasilah } from "@/components/WasilahProvider";
import {
  CitationItem,
  streamAskWasilah,
  submitAuditFeedback,
} from "@/lib/api";
import { ChatTurn } from "@/lib/chatTypes";

interface QuickPrompt {
  label: string;
  query: string;
  mazhab: string;
  topK: number;
  icon: "air" | "ibadah" | "kurban" | "mui";
}

const QUICK_PROMPTS: QuickPrompt[] = [
  {
    label: "Air & Air Daur Ulang",
    query:
      "Bagaimana hukum air untuk bersuci dan air daur ulang untuk berwudhu menurut Fathul Qorib dan Fatwa MUI?",
    mazhab: "Semua",
    topK: 4,
    icon: "air",
  },
  {
    label: "Rukun & Syarat Shalat",
    query: "Apa saja rukun shalat dan syarat sah shalat menurut kitab Safinatun Najah?",
    mazhab: "Syafi'i",
    topK: 3,
    icon: "ibadah",
  },
  {
    label: "Kurban & Aqiqah",
    query:
      "Bagaimana hukum berkurban, syarat usia hewan kurban, dan ketentuan aqiqah menurut Fathul Qorib?",
    mazhab: "Syafi'i",
    topK: 3,
    icon: "kurban",
  },
  {
    label: "Fatwa MUI Kontemporer",
    query: "Bagaimana hukum cryptocurrency dan jual beli online shop menurut Fatwa MUI?",
    mazhab: "Fatwa MUI",
    topK: 3,
    icon: "mui",
  },
];

const MAZHAB_OPTIONS = ["Semua", "Syafi'i", "Fatwa MUI"];

function PromptIcon({ kind }: { kind: QuickPrompt["icon"] }) {
  switch (kind) {
    case "air":
      return <Droplets className="w-3.5 h-3.5 text-brand-600" />;
    case "ibadah":
      return <BookOpen className="w-3.5 h-3.5 text-brand-600" />;
    case "kurban":
      return <Scale className="w-3.5 h-3.5 text-brand-600" />;
    default:
      return <Coins className="w-3.5 h-3.5 text-brand-600" />;
  }
}

export default function UserChatDashboard() {
  const {
    user,
    setAuthModalMode,
    mazhabFilter,
    setMazhabFilter,
    mode,
    topK,
    chatResetTick,
    turns,
    setTurns,
    activeSessionId,
    setActiveSessionId,
    refreshSessions,
    offline,
  } = useWasilah();

  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [highlightedDoc, setHighlightedDoc] = useState<string | null>(null);

  const bottomRef = useRef<HTMLDivElement | null>(null);
  const textareaRef = useRef<HTMLTextAreaElement | null>(null);

  useEffect(() => {
    setInput("");
    setHighlightedDoc(null);
  }, [chatResetTick]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [turns]);

  async function sendQuery(
    queryText: string,
    overrideMazhab?: string,
    overrideTopK?: number
  ) {
    const cleaned = queryText.trim();
    if (!cleaned || sending) return;

    const effectiveMazhab = overrideMazhab ?? mazhabFilter;
    const effectiveTopK = overrideTopK ?? topK;
    if (overrideMazhab) {
      setMazhabFilter(overrideMazhab);
    }

    const userTurnId = `u-${Date.now()}`;
    const botTurnId = `b-${Date.now() + 1}`;
    const currentSid = user ? activeSessionId : null;

    setSending(true);
    setInput("");
    setTurns((prev) => [
      ...prev,
      { id: userTurnId, role: "user", content: cleaned },
      { id: botTurnId, role: "assistant", content: "", streaming: true },
    ]);

    try {
      await streamAskWasilah(
        {
          query: cleaned,
          mazhab_filter: effectiveMazhab,
          mode,
          top_k: effectiveTopK,
          session_id: currentSid,
        },
        (chunk) => {
          setTurns((prev) =>
            prev.map((t) =>
              t.id === botTurnId ? { ...t, content: t.content + chunk } : t
            )
          );
        },
        (finalPayload) => {
          setTurns((prev) =>
            prev.map((t) =>
              t.id === botTurnId
                ? {
                    ...t,
                    content: finalPayload.answer,
                    response: finalPayload,
                    streaming: false,
                    expandedCitations: false,
                    feedbackTicketId: finalPayload.ethics_audit.hitl_ticket_id,
                  }
                : t
            )
          );
          if (user && finalPayload.session_id) {
            setActiveSessionId(finalPayload.session_id);
            void refreshSessions();
          }
        }
      );
    } catch (err) {
      const msg =
        err instanceof Error
          ? err.message
          : "Tidak dapat terhubung ke server WAFIQ.";
      setTurns((prev) =>
        prev.map((t) =>
          t.id === botTurnId
            ? {
                ...t,
                content: `Maaf, terjadi kendala koneksi ke backend: ${msg}`,
                streaming: false,
                error: true,
              }
            : t
        )
      );
    } finally {
      setSending(false);
    }
  }

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    void sendQuery(input);
  }

  function handleKeyDown(e: KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      void sendQuery(input);
    }
  }

  function handleCopy(turn: ChatTurn) {
    if (typeof navigator === "undefined" || !navigator.clipboard) return;
    void navigator.clipboard.writeText(turn.content);
    setCopiedId(turn.id);
    setTimeout(() => setCopiedId(null), 1800);
  }

  function toggleCitations(turnId: string, focusDocId?: string) {
    setTurns((prev) =>
      prev.map((t) =>
        t.id === turnId
          ? { ...t, expandedCitations: focusDocId ? true : !t.expandedCitations }
          : t
      )
    );
    if (focusDocId) {
      setHighlightedDoc(focusDocId);
      setTimeout(() => setHighlightedDoc(null), 2600);
    }
  }

  async function handleQuickAccurate(turn: ChatTurn) {
    const requestId = turn.response?.request_id;
    if (!requestId || turn.feedbackSubmitting) return;
    setTurns((prev) =>
      prev.map((t) =>
        t.id === turn.id
          ? { ...t, feedbackSubmitting: true, feedbackError: null, feedbackOpen: false }
          : t
      )
    );
    try {
      await submitAuditFeedback(requestId, { verdict: "accurate" });
      setTurns((prev) =>
        prev.map((t) =>
          t.id === turn.id
            ? { ...t, feedback: "accurate", feedbackSubmitting: false }
            : t
        )
      );
    } catch (err) {
      setTurns((prev) =>
        prev.map((t) =>
          t.id === turn.id
            ? {
                ...t,
                feedbackSubmitting: false,
                feedbackError:
                  err instanceof Error ? err.message : "Gagal menyimpan feedback.",
              }
            : t
        )
      );
    }
  }

  async function handleSubmitMismatch(turn: ChatTurn) {
    const requestId = turn.response?.request_id;
    if (!requestId || turn.feedbackSubmitting) return;
    setTurns((prev) =>
      prev.map((t) =>
        t.id === turn.id ? { ...t, feedbackSubmitting: true, feedbackError: null } : t
      )
    );
    try {
      const updated = await submitAuditFeedback(requestId, {
        verdict: "mismatch",
        notes: turn.feedbackNotes?.trim() || undefined,
        expected_topic: turn.feedbackExpected?.trim() || undefined,
      });
      setTurns((prev) =>
        prev.map((t) =>
          t.id === turn.id
            ? {
                ...t,
                feedback: "mismatch",
                feedbackTicketId: updated.hitl_ticket_id || t.feedbackTicketId,
                feedbackOpen: false,
                feedbackSubmitting: false,
              }
            : t
        )
      );
    } catch (err) {
      setTurns((prev) =>
        prev.map((t) =>
          t.id === turn.id
            ? {
                ...t,
                feedbackSubmitting: false,
                feedbackError:
                  err instanceof Error ? err.message : "Gagal mengirim laporan.",
              }
            : t
        )
      );
    }
  }

  const promptComposer = (centered: boolean) => (
    <form
      onSubmit={handleSubmit}
      className={`w-full ${centered ? "max-w-2xl" : "max-w-3xl"} mx-auto`}
    >
      <div className="rounded-[28px] bg-white border border-slate-200/95 shadow-[0_8px_28px_-12px_rgba(29,78,216,0.14)] focus-within:border-brand-400 focus-within:ring-4 focus-within:ring-brand-50 transition px-4 pt-3 pb-2.5">
        <textarea
          ref={textareaRef}
          rows={centered ? 2 : 1}
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Tanya rujukan fikih kepada WAFIQ..."
          disabled={sending}
          className="w-full resize-none bg-transparent text-[14.5px] text-ink-900 placeholder:text-ink-400 outline-none max-h-40 custom-scroll leading-relaxed"
        />

        <div className="flex items-center justify-between gap-2 pt-2 border-t border-slate-100 mt-1">
          <div className="flex items-center gap-1.5 flex-wrap">
            {MAZHAB_OPTIONS.map((opt) => {
              const active = mazhabFilter === opt;
              return (
                <button
                  key={opt}
                  type="button"
                  onClick={() => setMazhabFilter(opt)}
                  className={`px-2.5 py-1 rounded-full text-[11.5px] font-semibold transition ${
                    active
                      ? "bg-brand-600 text-white shadow-xs"
                      : "bg-slate-100 text-ink-600 hover:bg-brand-50 hover:text-brand-700"
                  }`}
                >
                  {opt}
                </button>
              );
            })}
          </div>

          <button
            type="submit"
            disabled={sending || input.trim().length < 2}
            className="w-9 h-9 rounded-full bg-brand-600 hover:bg-brand-700 disabled:bg-slate-200 disabled:text-slate-400 text-white flex items-center justify-center transition shrink-0 shadow-sm"
            title="Kirim pertanyaan"
          >
            <ArrowUp className="w-4 h-4" />
          </button>
        </div>
      </div>
    </form>
  );

  // Empty State: Gemini-inspired clean centered start screen
  if (turns.length === 0) {
    return (
      <div className="flex-1 overflow-y-auto custom-scroll [scrollbar-gutter:stable] flex flex-col items-center justify-center px-4 sm:px-6 py-10">
        <div className="w-full max-w-2xl flex flex-col items-center text-center">
          <img
            src="/images/Biru No BG.png"
            alt="Logo WAFIQ"
            className="w-20 h-20 object-contain mb-4"
          />

          <p className="text-sm font-semibold text-brand-600 mb-1.5">
            {user
              ? `Assalamu'alaikum, ${user.name}`
              : "Assalamu'alaikum warahmatullahi wabarakatuh"}
          </p>
          <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-brand-900 mb-7">
            Rujukan fikih apa yang ingin Anda telusuri?
          </h1>

          {promptComposer(true)}

          {/* Quick Topic Chips underneath prompt box (Gemini style) */}
          <div className="flex flex-wrap items-center justify-center gap-2 mt-5">
            {QUICK_PROMPTS.map((item) => (
              <button
                key={item.label}
                type="button"
                onClick={() => void sendQuery(item.query, item.mazhab, item.topK)}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-full bg-white hover:bg-brand-50 border border-slate-200 hover:border-brand-200 text-xs font-medium text-ink-700 hover:text-brand-700 shadow-xs transition"
              >
                <PromptIcon kind={item.icon} />
                <span>{item.label}</span>
              </button>
            ))}
          </div>

          <div className="mt-6 flex items-center justify-center gap-2 text-[11.5px] text-ink-400">
            {offline ? (
              <span className="text-rose-600 font-medium">
                Backend sedang tidak terjangkau — pastikan server FastAPI aktif.
              </span>
            ) : user ? (
              <span className="inline-flex items-center gap-1.5">
                <Sparkles className="w-3.5 h-3.5 text-brand-500" />
                Riwayat percakapan otomatis tersimpan ke akun Anda ({user.email}).
              </span>
            ) : (
              <span>
                Mode Tamu: riwayat tidak disimpan saat refresh.{" "}
                <button
                  type="button"
                  onClick={() => setAuthModalMode("login")}
                  className="font-semibold text-brand-600 hover:underline"
                >
                  Masuk untuk menyimpan riwayat
                </button>
              </span>
            )}
          </div>
        </div>
      </div>
    );
  }

  // Active Chat View
  return (
    <div className="flex-1 flex flex-col min-h-0 overflow-hidden">
      <div className="flex-1 overflow-y-auto custom-scroll [scrollbar-gutter:stable] px-4 sm:px-6 pt-5 pb-10">
        <div className="max-w-3xl mx-auto space-y-6">
          {turns.map((turn) => {
            if (turn.role === "user") {
              return (
                <div key={turn.id} className="flex justify-end">
                  <div className="max-w-[85%] sm:max-w-[78%] rounded-3xl rounded-tr-lg px-4 py-3 bg-brand-600 text-white text-[14px] leading-relaxed shadow-sm">
                    {turn.content}
                  </div>
                </div>
              );
            }

            const resp = turn.response;
            const audit = resp?.ethics_audit;
            const citations: CitationItem[] = resp?.citations || [];

            return (
              <div key={turn.id} className="w-full">
                <div className="min-w-0 space-y-3">
                  {/* Status badges */}
                  {resp && !turn.streaming && (
                    <div className="flex flex-wrap items-center gap-1.5">
                      {resp.status === "abstained_escalated" ? (
                        <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-amber-50 text-amber-700 border border-amber-200">
                          <ShieldAlert className="w-3 h-3" />
                          Tawaqquf &bull; Eskalasi Pakar
                        </span>
                      ) : resp.status === "grounded" ? (
                        resp.generation_mode === "hitl_expert_verified" ? (
                          <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
                            <ShieldCheck className="w-3 h-3" />
                            Terverifikasi Pakar
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-brand-50 text-brand-700 border border-brand-200">
                            <ShieldCheck className="w-3 h-3" />
                            Terverifikasi Korpus ({Math.round(resp.confidence_score * 100)}%)
                          </span>
                        )
                      ) : null}

                      {audit?.sensitive_istifta && (
                        <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-rose-50 text-rose-700 border border-rose-200">
                          Istifta Sensitif &bull; Antrean Pakar
                        </span>
                      )}

                      {turn.feedbackTicketId && (
                        <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-slate-100 text-ink-700 border border-slate-200">
                          Tiket {turn.feedbackTicketId}
                        </span>
                      )}
                    </div>
                  )}

                  {/* Message body */}
                  <div
                    className={
                      turn.error
                        ? "rounded-2xl px-4 py-3 bg-rose-50 border border-rose-200 text-rose-800"
                        : "py-1"
                    }
                  >
                    {turn.streaming && !turn.content ? (
                      <div className="flex items-center gap-1.5 py-1">
                        <span className="w-2 h-2 rounded-full bg-brand-500 typing-dot" />
                        <span className="w-2 h-2 rounded-full bg-brand-500 typing-dot" />
                        <span className="w-2 h-2 rounded-full bg-brand-500 typing-dot" />
                      </div>
                    ) : (
                      <MarkdownMessage
                        content={turn.content}
                        onCitationClick={(docId) => toggleCitations(turn.id, docId)}
                      />
                    )}
                  </div>

                  {/* Action bar */}
                  {!turn.streaming && !turn.error && (
                    <div className="flex flex-wrap items-center gap-2 text-xs text-ink-500">
                      <button
                        type="button"
                        onClick={() => handleCopy(turn)}
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg hover:bg-slate-100 text-ink-600 transition"
                      >
                        {copiedId === turn.id ? (
                          <>
                            <Check className="w-3.5 h-3.5 text-emerald-600" />
                            <span className="text-emerald-700 font-medium">Tersalin</span>
                          </>
                        ) : (
                          <>
                            <Copy className="w-3.5 h-3.5" />
                            <span>Salin</span>
                          </>
                        )}
                      </button>

                      {citations.length > 0 && (
                        <button
                          type="button"
                          onClick={() => toggleCitations(turn.id)}
                          className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-brand-50 hover:bg-brand-100 text-brand-700 font-semibold transition"
                        >
                          <BookOpen className="w-3.5 h-3.5" />
                          <span>Sumber Rujukan ({citations.length})</span>
                          {turn.expandedCitations ? (
                            <ChevronUp className="w-3.5 h-3.5" />
                          ) : (
                            <ChevronDown className="w-3.5 h-3.5" />
                          )}
                        </button>
                      )}

                      {resp && resp.status !== "conversational" && (
                        <div className="flex items-center gap-1 ml-auto">
                          <button
                            type="button"
                            disabled={turn.feedbackSubmitting}
                            onClick={() => void handleQuickAccurate(turn)}
                            className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-lg border text-[11.5px] font-medium transition ${
                              turn.feedback === "accurate"
                                ? "bg-emerald-50 border-emerald-300 text-emerald-700"
                                : "bg-white border-slate-200 hover:bg-emerald-50 hover:text-emerald-700 text-ink-600"
                            }`}
                          >
                            <ThumbsUp className="w-3 h-3" />
                            <span>Sesuai</span>
                          </button>
                          <button
                            type="button"
                            disabled={turn.feedbackSubmitting}
                            onClick={() =>
                              setTurns((prev) =>
                                prev.map((t) =>
                                  t.id === turn.id
                                    ? { ...t, feedbackOpen: !t.feedbackOpen }
                                    : t
                                )
                              )
                            }
                            className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-lg border text-[11.5px] font-medium transition ${
                              turn.feedback === "mismatch"
                                ? "bg-rose-50 border-rose-300 text-rose-700"
                                : "bg-white border-slate-200 hover:bg-rose-50 hover:text-rose-700 text-ink-600"
                            }`}
                          >
                            <ThumbsDown className="w-3 h-3" />
                            <span>Tidak Sesuai</span>
                          </button>
                        </div>
                      )}
                    </div>
                  )}

                  {/* Mismatch Feedback Form */}
                  {turn.feedbackOpen && (
                    <div className="rounded-2xl bg-slate-50 border border-slate-200 p-3.5 space-y-2.5">
                      <div className="flex items-center gap-1.5 text-xs font-semibold text-ink-800">
                        <Flag className="w-3.5 h-3.5 text-rose-500" />
                        <span>Laporkan ke Antrean Pakar (HITL)</span>
                      </div>
                      <input
                        type="text"
                        value={turn.feedbackExpected || ""}
                        onChange={(e) =>
                          setTurns((prev) =>
                            prev.map((t) =>
                              t.id === turn.id
                                ? { ...t, feedbackExpected: e.target.value }
                                : t
                            )
                          )
                        }
                        placeholder="Topik/kitab yang diharapkan (opsional)"
                        className="w-full px-3 py-2 rounded-xl bg-white border border-slate-200 text-xs outline-none focus:border-brand-500"
                      />
                      <textarea
                        rows={2}
                        value={turn.feedbackNotes || ""}
                        onChange={(e) =>
                          setTurns((prev) =>
                            prev.map((t) =>
                              t.id === turn.id
                                ? { ...t, feedbackNotes: e.target.value }
                                : t
                            )
                          )
                        }
                        placeholder="Catatan koreksi untuk pakar..."
                        className="w-full px-3 py-2 rounded-xl bg-white border border-slate-200 text-xs outline-none focus:border-brand-500"
                      />
                      {turn.feedbackError && (
                        <p className="text-xs text-rose-600">{turn.feedbackError}</p>
                      )}
                      <div className="flex justify-end gap-2">
                        <button
                          type="button"
                          onClick={() =>
                            setTurns((prev) =>
                              prev.map((t) =>
                                t.id === turn.id ? { ...t, feedbackOpen: false } : t
                              )
                            )
                          }
                          className="px-3 py-1.5 rounded-lg text-xs font-medium text-ink-600 hover:bg-slate-200/70"
                        >
                          Batal
                        </button>
                        <button
                          type="button"
                          disabled={turn.feedbackSubmitting}
                          onClick={() => void handleSubmitMismatch(turn)}
                          className="px-3.5 py-1.5 rounded-lg bg-rose-600 hover:bg-rose-700 text-white text-xs font-semibold transition"
                        >
                          {turn.feedbackSubmitting ? "Mengirim..." : "Kirim Laporan"}
                        </button>
                      </div>
                    </div>
                  )}

                  {/* Expandable Citations & Sanad Drawer */}
                  {turn.expandedCitations && citations.length > 0 && (
                    <div className="space-y-2.5 pt-1">
                      {citations.map((cit) => (
                        <div
                          key={cit.doc_id}
                          className={`rounded-2xl p-3.5 border transition ${
                            highlightedDoc === cit.doc_id
                              ? "bg-brand-50 border-brand-400 ring-2 ring-brand-100"
                              : "bg-slate-50/90 border-slate-200"
                          }`}
                        >
                          <div className="flex flex-wrap items-center justify-between gap-2 mb-1.5">
                            <div className="flex items-center gap-1.5 flex-wrap">
                              <span className="px-2 py-0.5 rounded-md text-[11px] font-bold bg-brand-600 text-white">
                                {cit.doc_id}
                              </span>
                              <span className="px-2 py-0.5 rounded-md text-[11px] font-semibold bg-brand-50 text-brand-700 border border-brand-200">
                                {cit.mazhab}
                              </span>
                              <span className="text-[11px] text-ink-500">
                                Skor {Math.round(cit.relevance_score * 100)}%
                              </span>
                            </div>
                            <Link
                              href={`/pustaka?doc=${encodeURIComponent(cit.doc_id)}`}
                              className="inline-flex items-center gap-1 text-[11.5px] font-semibold text-brand-600 hover:text-brand-700"
                            >
                              Buka di Pustaka
                              <ArrowUpRight className="w-3 h-3" />
                            </Link>
                          </div>

                          <p className="text-xs font-bold text-ink-900">{cit.title}</p>
                          <p className="text-[11.5px] text-ink-600 mt-0.5">
                            {cit.book_or_authority} &bull; {cit.section_or_clause}
                          </p>

                          {cit.matan_ar && (
                            <p
                              dir="rtl"
                              lang="ar"
                              className="font-arabic mt-2 p-3 rounded-xl bg-white border border-slate-200/80 text-right text-[17px] text-ink-900"
                            >
                              {cit.matan_ar}
                            </p>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            );
          })}
          <div ref={bottomRef} />
        </div>
      </div>

      {/* Bottom Fixed Gemini Composer */}
      <div className="shrink-0 z-10 bg-gradient-to-t from-white via-white/95 to-transparent pt-3 pb-4 px-4 sm:px-6">
        {promptComposer(false)}
        <p className="text-center text-[11px] text-ink-400 mt-2">
          WAFIQ adalah alat bantu pencarian rujukan fikih (*wasilah*), bukan mufti independen.
        </p>
      </div>
    </div>
  );
}
