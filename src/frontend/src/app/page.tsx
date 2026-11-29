"use client";

import Link from "next/link";
import { FormEvent, KeyboardEvent, useEffect, useRef, useState } from "react";
import {
  ArrowUpRight,
  BookOpen,
  Check,
  ChevronDown,
  ChevronUp,
  Coins,
  Copy,
  Droplets,
  Flag,
  GitBranch,
  History,
  Scale,
  Send,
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
  RetrievalMode,
  streamAskWasilah,
  submitAuditFeedback,
} from "@/lib/api";
import { ChatTurn } from "@/lib/chatTypes";

interface SuggestionCard {
  title: string;
  subtitle: string;
  query: string;
  mazhab: string;
  topK: number;
  iconBg: string;
  iconColor: string;
  category: "ibadah" | "mazhab" | "muamalah" | "air";
}

const SUGGESTIONS: SuggestionCard[] = [
  {
    title: "Air & Air Daur Ulang",
    subtitle: "Fathul Qorib Jilid 1 & Fatwa MUI No. 02/2010",
    query:
      "Bagaimana hukum air untuk bersuci dan air daur ulang untuk berwudhu menurut Fathul Qorib dan Fatwa MUI?",
    mazhab: "Semua",
    topK: 4,
    iconBg: "bg-[#E8F3FE]",
    iconColor: "text-[#3B82F6]",
    category: "air",
  },
  {
    title: "Rukun & Syarat Shalat",
    subtitle: "Telaah rukun, syarat shalat, & pembatal wudhu",
    query: "Apa saja rukun shalat dan syarat sah shalat menurut kitab Safinatun Najah?",
    mazhab: "Syafi'i",
    topK: 3,
    iconBg: "bg-[#EFEAFF]",
    iconColor: "text-[#8B5CF6]",
    category: "ibadah",
  },
  {
    title: "Kurban & Aqiqah",
    subtitle: "Fathul Qorib Jilid 2: usia hewan & ketentuannya",
    query:
      "Bagaimana hukum berkurban, syarat usia hewan kurban, dan ketentuan aqiqah menurut Fathul Qorib?",
    mazhab: "Syafi'i",
    topK: 3,
    iconBg: "bg-[#E6F9EE]",
    iconColor: "text-[#22C55E]",
    category: "mazhab",
  },
  {
    title: "Fatwa MUI Kontemporer",
    subtitle: "Muamalah, DSN-MUI, & 200+ fatwa resmi MUI",
    query:
      "Bagaimana ketentuan akad uang elektronik syariah dan denda ta'zir fintech menurut Fatwa DSN-MUI?",
    mazhab: "Fatwa MUI",
    topK: 3,
    iconBg: "bg-[#FEF4E4]",
    iconColor: "text-[#F59E0B]",
    category: "muamalah",
  },
];

function SuggestionIcon({ category }: { category: SuggestionCard["category"] }) {
  switch (category) {
    case "ibadah":
      return <BookOpen className="w-4 h-4" />;
    case "mazhab":
      return <Scale className="w-4 h-4" />;
    case "muamalah":
      return <Coins className="w-4 h-4" />;
    case "air":
      return <Droplets className="w-4 h-4" />;
  }
}

function CitationDrawer({
  citations,
  highlightedDocId,
}: {
  citations: CitationItem[];
  highlightedDocId?: string | null;
}) {
  return (
    <div className="mt-3 space-y-2.5 view-enter">
      {citations.map((item) => {
        const isHighlighted = highlightedDocId === item.doc_id;
        return (
          <div
            key={item.doc_id}
            className={`rounded-2xl p-4 border transition ${
              isHighlighted
                ? "bg-brand-50/90 border-brand-400 shadow-sm"
                : "bg-white/85 border-white shadow-sm"
            }`}
          >
            <div className="flex flex-wrap items-center justify-between gap-2 mb-1.5">
              <div className="flex flex-wrap items-center gap-1.5">
                <span className="font-mono text-[11px] font-bold px-2 py-0.5 rounded-md bg-brand-50 text-brand-600 border border-brand-100">
                  {item.doc_id}
                </span>
                <span className="text-[11px] font-semibold px-2.5 py-0.5 rounded-full bg-emerald-50 text-emerald-700">
                  {item.mazhab === "Fatwa MUI" || item.mazhab.includes("MUI")
                    ? item.mazhab
                    : `Mazhab ${item.mazhab}`}
                </span>
                <span className="text-[11px] px-2 py-0.5 rounded-full bg-amber-50 text-amber-800">
                  {item.source_type}
                </span>
              </div>
              <span className="text-[11px] font-medium text-ink-500">
                Relevansi:{" "}
                <strong className="text-ink-900">
                  {(item.relevance_score * 100).toFixed(0)}%
                </strong>
              </span>
            </div>

            <h4 className="text-xs sm:text-[13px] font-bold text-ink-900 mb-1">
              {item.title}
            </h4>
            <p className="text-[11.5px] text-ink-500 mb-2">
              <strong>Sumber Kitab/Fatwa:</strong> {item.book_or_authority} (
              {item.section_or_clause})
            </p>
            {item.matan_ar && (
              <div className="mb-2.5 rounded-xl bg-brand-50/55 border border-brand-100/80 px-3.5 py-2.5">
                <p className="text-[10px] font-bold uppercase tracking-wider text-brand-600 mb-1">
                  Teks Matan / Nash Asli
                </p>
                <p
                  dir="rtl"
                  lang="ar"
                  className="text-right text-[15px] leading-loose font-medium text-ink-900"
                >
                  {item.matan_ar}
                </p>
              </div>
            )}
            <p className="text-xs text-ink-700 leading-relaxed bg-slate-50/90 rounded-xl p-3 border border-slate-100">
              {item.excerpt}
            </p>

            <div className="mt-2.5 pt-2 border-t border-slate-100 space-y-1 text-[11px] text-ink-500">
              {item.primary_dalil && (
                <p>
                  <strong className="text-ink-700">Dalil Utama:</strong> {item.primary_dalil}
                </p>
              )}
              {item.sanad_chain && (
                <p className="flex items-start gap-1">
                  <GitBranch className="w-3.5 h-3.5 text-brand-500 shrink-0 mt-0.5" />
                  <span>
                    <strong className="text-ink-700">Rantai Sanad:</strong> {item.sanad_chain}
                  </span>
                </p>
              )}
              {item.source_repository && (
                <p>
                  <strong className="text-ink-700">Repositori:</strong> {item.source_repository}
                </p>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}

export default function ChatPage() {
  const {
    mazhabFilter,
    setMazhabFilter,
    mode,
    setMode,
    topK,
    chatResetTick,
    turns,
    setTurns,
    activeSessionId,
    sessions,
    setMobileHistoryOpen,
    refreshPendingHitl,
  } = useWasilah();

  const [input, setInput] = useState("");
  const [isGenerating, setIsGenerating] = useState(false);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [highlightedDoc, setHighlightedDoc] = useState<{ turnId: string; docId: string } | null>(
    null
  );

  const threadEndRef = useRef<HTMLDivElement | null>(null);
  const scrollAreaRef = useRef<HTMLDivElement | null>(null);
  const textareaRef = useRef<HTMLTextAreaElement | null>(null);
  const activeGenIdRef = useRef(0);

  useEffect(() => {
    activeGenIdRef.current += 1;
    setIsGenerating(false);
    setHighlightedDoc(null);
  }, [activeSessionId]);

  useEffect(() => {
    if (chatResetTick > 0) {
      activeGenIdRef.current += 1;
      setIsGenerating(false);
      setInput("");
      setHighlightedDoc(null);
      scrollAreaRef.current?.scrollTo({ top: 0, behavior: "smooth" });
      window.scrollTo({ top: 0, behavior: "smooth" });
      const timer = setTimeout(() => {
        textareaRef.current?.focus();
      }, 60);
      return () => clearTimeout(timer);
    }
  }, [chatResetTick]);

  useEffect(() => {
    if (turns.length > 0) {
      threadEndRef.current?.scrollIntoView({ behavior: "smooth" });
    }
  }, [turns, isGenerating]);

  function toggleCitations(turnId: string) {
    setTurns((prev) =>
      prev.map((t) =>
        t.id === turnId ? { ...t, expandedCitations: !t.expandedCitations } : t
      )
    );
  }

  function handleCitationChipClick(turnId: string, docId: string) {
    setTurns((prev) =>
      prev.map((t) => (t.id === turnId ? { ...t, expandedCitations: true } : t))
    );
    setHighlightedDoc({ turnId, docId });
  }

  async function copyAnswer(turnId: string, text: string) {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedId(turnId);
      setTimeout(() => setCopiedId(null), 1800);
    } catch {
      // Clipboard fallback ignored cleanly
    }
  }

  async function handleMarkAccurate(turnId: string, requestId: string) {
    setTurns((prev) =>
      prev.map((t) =>
        t.id === turnId
          ? { ...t, feedbackSubmitting: true, feedbackError: null }
          : t
      )
    );
    try {
      await submitAuditFeedback(requestId, { verdict: "accurate" });
      setTurns((prev) =>
        prev.map((t) =>
          t.id === turnId
            ? {
                ...t,
                feedback: "accurate",
                feedbackOpen: false,
                feedbackSubmitting: false,
                feedbackError: null,
              }
            : t
        )
      );
    } catch (err) {
      setTurns((prev) =>
        prev.map((t) =>
          t.id === turnId
            ? {
                ...t,
                feedbackSubmitting: false,
                feedbackError:
                  err instanceof Error ? err.message : "Gagal mencatat penilaian.",
              }
            : t
        )
      );
    }
  }

  function toggleMismatchForm(turnId: string) {
    setTurns((prev) =>
      prev.map((t) =>
        t.id === turnId
          ? { ...t, feedbackOpen: !t.feedbackOpen, feedbackError: null }
          : t
      )
    );
  }

  async function handleSubmitMismatch(turnId: string, requestId: string) {
    const target = turns.find((t) => t.id === turnId);
    const expectedTopic = target?.feedbackExpected?.trim() || undefined;
    const notes = target?.feedbackNotes?.trim() || undefined;

    setTurns((prev) =>
      prev.map((t) =>
        t.id === turnId
          ? { ...t, feedbackSubmitting: true, feedbackError: null }
          : t
      )
    );
    try {
      const updated = await submitAuditFeedback(requestId, {
        verdict: "mismatch",
        expected_topic: expectedTopic,
        notes,
      });
      setTurns((prev) =>
        prev.map((t) =>
          t.id === turnId
            ? {
                ...t,
                feedback: "mismatch",
                feedbackTicketId: updated.hitl_ticket_id,
                feedbackOpen: false,
                feedbackSubmitting: false,
                feedbackError: null,
              }
            : t
        )
      );
      if (updated.hitl_escalated) {
        void refreshPendingHitl();
      }
    } catch (err) {
      setTurns((prev) =>
        prev.map((t) =>
          t.id === turnId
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

  async function sendMessage(
    customQuery?: string,
    customMazhab?: string,
    customTopK?: number
  ) {
    const q = (customQuery ?? input).trim();
    if (q.length < 2 || isGenerating) return;

    const effectiveMazhab = customMazhab ?? mazhabFilter;
    const effectiveTopK =
      customTopK ?? (effectiveMazhab === "Semua" ? Math.max(topK, 4) : topK);

    if (!customQuery) setInput("");

    const userTurn: ChatTurn = {
      id: `u-${Date.now()}`,
      role: "user",
      content: q,
    };
    const assistantTurnId = `a-${Date.now() + 1}`;
    const placeholderTurn: ChatTurn = {
      id: assistantTurnId,
      role: "assistant",
      content: "",
      streaming: true,
      expandedCitations: false,
    };

    setTurns((prev) => [...prev, userTurn, placeholderTurn]);
    setIsGenerating(true);
    const genId = ++activeGenIdRef.current;

    try {
      await streamAskWasilah(
        {
          query: q,
          mazhab_filter: effectiveMazhab,
          mode,
          top_k: effectiveTopK,
        },
        (deltaText) => {
          if (activeGenIdRef.current !== genId) return;
          setTurns((prev) =>
            prev.map((t) =>
              t.id === assistantTurnId ? { ...t, content: t.content + deltaText } : t
            )
          );
        },
        (finalPayload) => {
          if (activeGenIdRef.current !== genId) return;
          setTurns((prev) =>
            prev.map((t) =>
              t.id === assistantTurnId
                ? {
                    ...t,
                    content: finalPayload.answer,
                    response: finalPayload,
                    streaming: false,
                    expandedCitations: false,
                  }
                : t
            )
          );
          if (finalPayload.status === "abstained_escalated") {
            void refreshPendingHitl();
          }
        }
      );
    } catch (err) {
      if (activeGenIdRef.current !== genId) return;
      const msg =
        err instanceof Error
          ? `Maaf, backend FastAPI belum merespons (${err.message}). Pastikan server berjalan di port 8000.`
          : "Maaf, terjadi kendala saat menghubungi server backend.";
      setTurns((prev) =>
        prev.map((t) =>
          t.id === assistantTurnId
            ? { ...t, content: msg, streaming: false, error: true }
            : t
        )
      );
    } finally {
      if (activeGenIdRef.current === genId) {
        setIsGenerating(false);
      }
    }
  }

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    void sendMessage();
  }

  function handleKeyDown(e: KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      void sendMessage();
    }
  }

  const hasConversation = turns.length > 0;

  return (
    <div className="flex-1 flex flex-col max-w-4xl w-full mx-auto px-4 sm:px-6 pt-3 pb-3 min-h-0 h-full">
      {/* Top Compact Mobile Bar */}
      <header className="flex items-center justify-between gap-2 pb-2 lg:hidden shrink-0">
        <div className="flex items-center gap-2 min-w-0">
          <div className="ai-orb-mini w-8 h-8 shrink-0" />
          <div className="min-w-0">
            <h2 className="text-sm font-bold text-ink-900 leading-tight truncate">WasilahFiqh</h2>
            <p className="text-[11px] text-emerald-600 font-medium truncate">
              ● Rujukan Fikih Bersanad
            </p>
          </div>
        </div>
        <div className="flex items-center gap-1.5 shrink-0">
          <button
            type="button"
            onClick={() => setMobileHistoryOpen(true)}
            aria-label="Buka riwayat percakapan"
            className="glass-btn inline-flex items-center gap-1 rounded-full px-2.5 py-1.5 text-xs font-semibold text-ink-800"
          >
            <History className="w-3.5 h-3.5 text-brand-600" />
            <span>Riwayat</span>
            {sessions.length > 0 && (
              <span className="text-[10px] font-bold px-1.5 py-0.2 rounded-full bg-brand-100 text-brand-600">
                {sessions.length}
              </span>
            )}
          </button>
          <select
            value={mazhabFilter}
            onChange={(e) => setMazhabFilter(e.target.value)}
            className="glass-btn rounded-full px-2.5 py-1.5 text-xs font-semibold text-ink-900 focus:outline-none max-w-[120px]"
          >
            <option value="Semua">Syafi&apos;i &amp; MUI</option>
            <option value="Syafi'i">Syafi&apos;i</option>
            <option value="Fatwa MUI">Fatwa MUI</option>
          </select>
        </div>
      </header>

      {/* Workspace: Non-scrolling Hero Empty State on Desktop OR Scrollable Thread */}
      <div
        ref={scrollAreaRef}
        className={`flex-1 min-h-0 ${
          hasConversation
            ? "overflow-y-auto custom-scroll pr-1 py-3"
            : "overflow-y-auto lg:overflow-hidden py-1 sm:py-2"
        }`}
      >
        {!hasConversation ? (
          <div className="min-h-full flex flex-col justify-between py-1 sm:py-2 view-enter">
            {/* Hero Orb & Greeting */}
            <div className="flex flex-col items-center text-center my-auto py-2">
              <div className="ai-orb ai-orb-float w-24 h-24 sm:w-28 sm:h-28 lg:w-32 lg:h-32 mb-4" />
              <p className="text-sm sm:text-base font-medium text-ink-500 mb-1">
                Assalamu&apos;alaikum
              </p>
              <h2 className="text-xl sm:text-[26px] font-bold text-ink-900 tracking-tight mb-1.5">
                Ada pertanyaan fikih apa hari ini?
              </h2>
              <p className="text-xs sm:text-[13.5px] text-ink-500 max-w-lg leading-relaxed">
                Saya membantu menelusuri kitab Mazhab Syafi&apos;i (Safinatun Najah, Kasyifatus Saja,
                Fathul Qorib) dan Fatwa MUI / DSN-MUI secara terstruktur tanpa mengarang hukum.
              </p>
            </div>

            {/* 4 Glass Suggestion Cards (2x2 on BOTH Mobile & Desktop) */}
            <div className="grid grid-cols-2 gap-2.5 sm:gap-3 mt-3">
              {SUGGESTIONS.map((card) => (
                <button
                  key={card.title}
                  type="button"
                  onClick={() => void sendMessage(card.query, card.mazhab, card.topK)}
                  className="glass-card rounded-[20px] sm:rounded-[22px] p-3 sm:p-4 text-left hover:shadow-glass-hover hover:-translate-y-0.5 active:scale-[0.99] transition group"
                >
                  <div className="flex items-center justify-between mb-2">
                    <div
                      className={`w-8 h-8 sm:w-9 sm:h-9 rounded-full ${card.iconBg} ${card.iconColor} flex items-center justify-center`}
                    >
                      <SuggestionIcon category={card.category} />
                    </div>
                    <ArrowUpRight className="w-4 h-4 text-ink-400 group-hover:text-brand-600 group-hover:translate-x-0.5 group-hover:-translate-y-0.5 transition" />
                  </div>
                  <h3 className="text-[13px] sm:text-[14px] font-bold text-ink-900 mb-0.5 line-clamp-2">
                    {card.title}
                  </h3>
                  <p className="text-[11px] sm:text-[11.5px] leading-snug text-ink-500 line-clamp-2">
                    {card.subtitle}
                  </p>
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div className="space-y-5 pb-4">
            {turns.map((turn) => {
              if (turn.role === "user") {
                return (
                  <div key={turn.id} className="flex justify-end view-enter">
                    <div className="max-w-[85%] sm:max-w-[75%] purple-grad text-white rounded-2xl rounded-br-sm px-4 py-3 text-[13.5px] sm:text-[14px] leading-relaxed shadow-glass">
                      {turn.content}
                    </div>
                  </div>
                );
              }

              const resp = turn.response;
              const citationCount = resp?.citations.length || 0;
              const isAbstained = resp?.status === "abstained_escalated";

              return (
                <div key={turn.id} className="flex items-end gap-2.5 view-enter">
                  <div className="ai-orb-mini w-7 h-7 shrink-0 mb-7" />
                  <div className="flex-1 min-w-0 max-w-[92%] sm:max-w-[85%]">
                    <div
                      className={`rounded-2xl rounded-bl-sm px-4 py-3.5 shadow-glass border ${
                        turn.error
                          ? "bg-rose-50/90 border-rose-200 text-rose-900"
                          : "bg-white/92 border-white"
                      }`}
                    >
                      {turn.streaming && !turn.content ? (
                        <div className="flex items-center gap-1.5 py-1.5 px-1">
                          <span className="w-2 h-2 rounded-full bg-brand-400 typing-dot" />
                          <span className="w-2 h-2 rounded-full bg-brand-500 typing-dot" />
                          <span className="w-2 h-2 rounded-full bg-brand-600 typing-dot" />
                        </div>
                      ) : (
                        <MarkdownMessage
                          content={turn.content}
                          onCitationClick={(docId) => handleCitationChipClick(turn.id, docId)}
                        />
                      )}
                    </div>

                    {/* Clean Action & Verification Bar */}
                    {!turn.streaming && !turn.error && (
                      <div className="mt-2 flex flex-wrap items-center gap-2 px-1">
                        <button
                          type="button"
                          onClick={() => void copyAnswer(turn.id, turn.content)}
                          className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[11px] font-medium text-ink-500 hover:text-ink-900 hover:bg-white/75 transition"
                        >
                          {copiedId === turn.id ? (
                            <>
                              <Check className="w-3.5 h-3.5 text-emerald-600" />
                              Disalin
                            </>
                          ) : (
                            <>
                              <Copy className="w-3.5 h-3.5" />
                              Salin
                            </>
                          )}
                        </button>

                        {citationCount > 0 && (
                          <button
                            type="button"
                            onClick={() => toggleCitations(turn.id)}
                            className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-[11px] font-semibold bg-white/85 border border-white text-brand-600 shadow-sm hover:bg-brand-50 transition"
                          >
                            <BookOpen className="w-3.5 h-3.5" />
                            Rujukan &amp; Sanad ({citationCount})
                            {turn.expandedCitations ? (
                              <ChevronUp className="w-3.5 h-3.5" />
                            ) : (
                              <ChevronDown className="w-3.5 h-3.5" />
                            )}
                          </button>
                        )}

                        {resp?.status === "grounded" && (
                          <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[11px] font-semibold bg-emerald-50 text-emerald-700 border border-emerald-100">
                            <ShieldCheck className="w-3.5 h-3.5" />
                            Sitasi Terverifikasi ({(resp.confidence_score * 100).toFixed(0)}%)
                          </span>
                        )}

                        {isAbstained && resp?.ethics_audit.hitl_ticket_id && (
                          <Link
                            href="/reviewer"
                            className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[11px] font-semibold bg-amber-50 text-amber-800 border border-amber-200 hover:bg-amber-100 transition"
                          >
                            <ShieldAlert className="w-3.5 h-3.5" />
                            Tawaqquf &rarr; Tiket {resp.ethics_audit.hitl_ticket_id}
                          </Link>
                        )}

                        {resp?.request_id && (
                          <>
                            {turn.feedback === "accurate" ? (
                              <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[11px] font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
                                <ThumbsUp className="w-3 h-3" />
                                Tercatat Sesuai
                              </span>
                            ) : turn.feedback === "mismatch" ? (
                              <Link
                                href="/reviewer"
                                className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[11px] font-semibold bg-rose-50 text-rose-700 border border-rose-200 hover:bg-rose-100 transition"
                              >
                                <Flag className="w-3 h-3" />
                                {turn.feedbackTicketId
                                  ? `Dilaporkan \u2192 Tiket ${turn.feedbackTicketId}`
                                  : "Tercatat Tidak Sesuai"}
                              </Link>
                            ) : (
                              <>
                                <button
                                  type="button"
                                  disabled={turn.feedbackSubmitting}
                                  onClick={() => void handleMarkAccurate(turn.id, resp.request_id)}
                                  className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[11px] font-medium text-ink-500 hover:text-emerald-700 hover:bg-emerald-50/80 transition disabled:opacity-50"
                                >
                                  <ThumbsUp className="w-3 h-3" />
                                  Sesuai
                                </button>
                                <button
                                  type="button"
                                  disabled={turn.feedbackSubmitting}
                                  onClick={() => toggleMismatchForm(turn.id)}
                                  className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[11px] font-medium text-ink-500 hover:text-rose-700 hover:bg-rose-50/80 transition disabled:opacity-50"
                                >
                                  <ThumbsDown className="w-3 h-3" />
                                  Tidak Sesuai
                                </button>
                              </>
                            )}
                          </>
                        )}
                      </div>
                    )}

                    {/* Inline Mismatch Report Form */}
                    {turn.feedbackOpen && resp?.request_id && (
                      <div className="mt-2.5 rounded-2xl bg-white/90 border border-rose-200/90 p-3.5 shadow-sm space-y-2.5 view-enter">
                        <p className="text-[11.5px] font-bold text-ink-900">
                          Laporkan Ketidaksesuaian Jawaban (Masuk Log Audit &amp; Antrean HITL)
                        </p>
                        <input
                          type="text"
                          value={turn.feedbackExpected ?? ""}
                          onChange={(e) =>
                            setTurns((prev) =>
                              prev.map((t) =>
                                t.id === turn.id ? { ...t, feedbackExpected: e.target.value } : t
                              )
                            )
                          }
                          placeholder="Topik / rujukan yang diharapkan (opsional, mis. SAF-002 Pembatal Wudhu)"
                          className="w-full rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs text-ink-900 placeholder:text-ink-400 focus:outline-none focus:border-brand-400"
                        />
                        <textarea
                          rows={2}
                          value={turn.feedbackNotes ?? ""}
                          onChange={(e) =>
                            setTurns((prev) =>
                              prev.map((t) =>
                                t.id === turn.id ? { ...t, feedbackNotes: e.target.value } : t
                              )
                            )
                          }
                          placeholder="Jelaskan singkat mengapa jawaban belum sesuai maksud pertanyaan (opsional)..."
                          className="w-full rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs text-ink-900 placeholder:text-ink-400 focus:outline-none focus:border-brand-400"
                        />
                        {turn.feedbackError && (
                          <p className="text-[11px] text-rose-700">{turn.feedbackError}</p>
                        )}
                        <div className="flex items-center gap-2">
                          <button
                            type="button"
                            disabled={turn.feedbackSubmitting}
                            onClick={() => void handleSubmitMismatch(turn.id, resp.request_id)}
                            className="purple-grad text-white px-3.5 py-1.5 rounded-full text-[11px] font-semibold shadow-sm hover:opacity-95 disabled:opacity-50"
                          >
                            {turn.feedbackSubmitting ? "Mengirim..." : "Kirim Laporan"}
                          </button>
                          <button
                            type="button"
                            onClick={() => toggleMismatchForm(turn.id)}
                            className="px-3 py-1.5 rounded-full border border-slate-200 bg-white text-[11px] font-medium text-ink-700"
                          >
                            Batal
                          </button>
                        </div>
                      </div>
                    )}

                    {/* Expandable Citations & Sanad Drawer */}
                    {turn.expandedCitations && resp && resp.citations.length > 0 && (
                      <CitationDrawer
                        citations={resp.citations}
                        highlightedDocId={
                          highlightedDoc?.turnId === turn.id ? highlightedDoc.docId : null
                        }
                      />
                    )}
                  </div>
                </div>
              );
            })}
            <div ref={threadEndRef} />
          </div>
        )}
      </div>

      {/* Compact Floating Frosted Glass Composer */}
      <div className="pt-2 shrink-0">
        <div className="rounded-[24px] bg-white/65 backdrop-blur-xl border border-white/85 p-1.5 shadow-glass">
          {/* Compact Mazhab & Retrieval Bar */}
          <div className="flex flex-wrap items-center justify-between gap-2 px-3 py-1 text-[11px]">
            <div className="flex flex-wrap items-center gap-1.5">
              {[
                { label: "Syafi'i & MUI", val: "Semua" },
                { label: "Kitab Syafi'i", val: "Syafi'i" },
                { label: "Fatwa MUI", val: "Fatwa MUI" },
              ].map((opt) => (
                <button
                  key={opt.val}
                  type="button"
                  onClick={() => setMazhabFilter(opt.val)}
                  className={`px-2.5 py-0.5 rounded-full font-semibold transition ${
                    mazhabFilter === opt.val
                      ? "bg-brand-100 text-brand-600"
                      : "text-ink-500 hover:bg-white/80 hover:text-ink-900"
                  }`}
                >
                  {opt.label}
                </button>
              ))}
            </div>

            <div className="flex items-center gap-2 text-ink-500">
              <span className="hidden sm:inline-flex items-center gap-1">
                <Scale className="w-3 h-3 text-brand-500" />
                Wasilah Mode
              </span>
              <select
                value={mode}
                onChange={(e) => setMode(e.target.value as RetrievalMode)}
                className="bg-white/80 rounded-full px-2 py-0.5 text-[11px] font-semibold text-ink-700 border border-white focus:outline-none"
                title="Mode Pencarian"
              >
                <option value="hybrid">Hybrid RRF</option>
                <option value="bm25">BM25</option>
                <option value="dense">Dense</option>
              </select>
            </div>
          </div>

          <form
            onSubmit={handleSubmit}
            className="bg-white rounded-[18px] px-3.5 py-2 shadow-sm flex items-end gap-3"
          >
            <textarea
              ref={textareaRef}
              rows={1}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Tanyakan masalah fikih (mis. hukum air daur ulang, rukun shalat, atau fatwa MUI)..."
              className="flex-1 resize-none text-[13.5px] sm:text-sm text-ink-900 placeholder:text-ink-400 focus:outline-none bg-transparent max-h-24 leading-relaxed py-1"
            />
            <button
              type="submit"
              disabled={isGenerating || input.trim().length < 2}
              className="w-9 h-9 rounded-full purple-grad text-white flex items-center justify-center shadow-purple-glow hover:scale-105 active:scale-95 transition disabled:opacity-50 disabled:hover:scale-100 shrink-0"
              aria-label="Kirim pertanyaan"
            >
              {isGenerating ? (
                <Sparkles className="w-4 h-4 animate-spin" />
              ) : (
                <Send className="w-4 h-4 translate-x-[0.5px]" />
              )}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
