"use client";

import Link from "next/link";
import { FormEvent, KeyboardEvent, useEffect, useRef, useState } from "react";
import {
  ArrowUpRight,
  BookOpen,
  Check,
  ChevronDown,
  ChevronUp,
  Copy,
  GitBranch,
  Scale,
  Send,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import AppShell from "@/components/AppShell";
import MarkdownMessage from "@/components/MarkdownMessage";
import {
  AskResponse,
  CitationItem,
  RetrievalMode,
  streamAskWasilah,
} from "@/lib/api";

interface ChatTurn {
  id: string;
  role: "user" | "assistant";
  content: string;
  response?: AskResponse;
  streaming?: boolean;
  error?: boolean;
  expandedCitations?: boolean;
}

interface SuggestionCard {
  title: string;
  subtitle: string;
  query: string;
  mazhab: string;
  topK: number;
  iconBg: string;
  iconColor: string;
  category: "ibadah" | "mazhab" | "muamalah" | "taharah";
}

const SUGGESTIONS: SuggestionCard[] = [
  {
    title: "Syarat Sah Shalat & Wudhu",
    subtitle: "Telaah rukun, syarat sah shalat, & pembatal wudhu Safinatun Najah",
    query: "Apa saja syarat sah shalat menurut kitab Safinatun Najah?",
    mazhab: "Syafi'i",
    topK: 3,
    iconBg: "bg-[#EFEAFF]",
    iconColor: "text-[#8B5CF6]",
    category: "ibadah",
  },
  {
    title: "Komparasi 4 Mazhab",
    subtitle: "Bandingkan pandangan Syafi'i, Hanafi, Maliki, & Hanbali",
    query: "Bagaimana perbandingan 4 mazhab tentang bersentuhan kulit non-mahram?",
    mazhab: "Semua",
    topK: 4,
    iconBg: "bg-[#E6F9EE]",
    iconColor: "text-[#22C55E]",
    category: "mazhab",
  },
  {
    title: "Muamalah & Fatwa DSN-MUI",
    subtitle: "Khiyar, larangan riba, uang elektronik, & fintech syariah",
    query: "Bagaimana ketentuan akad uang elektronik syariah dan denda ta'zir fintech menurut Fatwa DSN-MUI?",
    mazhab: "Lintas Mazhab / MUI",
    topK: 3,
    iconBg: "bg-[#FEF4E4]",
    iconColor: "text-[#F59E0B]",
    category: "muamalah",
  },
  {
    title: "Tayamum, Najis & Qashar",
    subtitle: "Tata cara bersuci dari najis mughallazhah, tayamum, & safar",
    query: "Bagaimana cara menyucikan najis mughallazhah dan syarat shalat qashar?",
    mazhab: "Syafi'i",
    topK: 3,
    iconBg: "bg-[#E8F3FE]",
    iconColor: "text-[#3B82F6]",
    category: "taharah",
  },
];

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
                  Mazhab {item.mazhab}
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
  const [turns, setTurns] = useState<ChatTurn[]>([]);
  const [input, setInput] = useState("");
  const [mazhabFilter, setMazhabFilter] = useState("Syafi'i");
  const [mode, setMode] = useState<RetrievalMode>("hybrid");
  const [topK, setTopK] = useState(3);
  const [isGenerating, setIsGenerating] = useState(false);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [highlightedDoc, setHighlightedDoc] = useState<{ turnId: string; docId: string } | null>(
    null
  );

  const threadEndRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    threadEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [turns, isGenerating]);

  function handleNewChat() {
    setTurns([]);
    setInput("");
    setHighlightedDoc(null);
  }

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

    if (customMazhab) setMazhabFilter(customMazhab);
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

    try {
      await streamAskWasilah(
        {
          query: q,
          mazhab_filter: effectiveMazhab,
          mode,
          top_k: effectiveTopK,
        },
        (deltaText) => {
          setTurns((prev) =>
            prev.map((t) =>
              t.id === assistantTurnId ? { ...t, content: t.content + deltaText } : t
            )
          );
        },
        (finalPayload) => {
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
        }
      );
    } catch (err) {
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
      setIsGenerating(false);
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
    <AppShell
      onNewChat={handleNewChat}
      mazhabFilter={mazhabFilter}
      onMazhabChange={setMazhabFilter}
    >
      <div className="flex-1 flex flex-col max-w-4xl w-full mx-auto px-4 sm:px-6 pt-4 pb-3 min-h-0 h-full">
        {/* Top Compact Mobile Bar */}
        <header className="flex items-center justify-between gap-2 pb-2 lg:hidden shrink-0">
          <div className="flex items-center gap-2.5">
            <div className="ai-orb-mini w-8 h-8" />
            <div>
              <h2 className="text-sm font-bold text-ink-900 leading-tight">WasilahFiqh</h2>
              <p className="text-[11px] text-emerald-600 font-medium">● Rujukan Fikih Bersanad</p>
            </div>
          </div>
          <select
            value={mazhabFilter}
            onChange={(e) => setMazhabFilter(e.target.value)}
            className="glass-btn rounded-full px-3 py-1.5 text-xs font-semibold text-ink-900 focus:outline-none"
          >
            <option value="Syafi'i">Syafi&apos;i</option>
            <option value="Semua">4 Mazhab</option>
            <option value="Lintas Mazhab / MUI">Fatwa MUI</option>
            <option value="Hanafi">Hanafi</option>
            <option value="Maliki">Maliki</option>
            <option value="Hanbali">Hanbali</option>
          </select>
        </header>

        {/* Scrollable Workspace: Hero Empty State OR Multi-Turn Thread */}
        <div className="flex-1 overflow-y-auto custom-scroll pr-1 py-3 min-h-0">
          {!hasConversation ? (
            <div className="min-h-full flex flex-col justify-between py-2 sm:py-4 view-enter">
              {/* Hero Orb & Greeting */}
              <div className="flex flex-col items-center text-center my-auto py-4">
                <div className="ai-orb ai-orb-float w-36 h-36 sm:w-44 sm:h-44 mb-6" />
                <p className="text-base sm:text-lg font-medium text-ink-500 mb-1">
                  Assalamu&apos;alaikum
                </p>
                <h2 className="text-2xl sm:text-[28px] font-bold text-ink-900 tracking-tight mb-2">
                  Ada pertanyaan fikih apa hari ini?
                </h2>
                <p className="text-xs sm:text-sm text-ink-500 max-w-xl leading-relaxed">
                  Saya membantu menelusuri kitab Mazhab Syafi&apos;i bersanad, perbandingan empat mazhab,
                  dan fatwa DSN-MUI secara terstruktur tanpa mengarang hukum.
                </p>
              </div>

              {/* 4 Glass Suggestion Cards (2x2) */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 mt-4">
                {SUGGESTIONS.map((card) => (
                  <button
                    key={card.title}
                    type="button"
                    onClick={() => void sendMessage(card.query, card.mazhab, card.topK)}
                    className="glass-card rounded-[22px] p-4 text-left hover:shadow-glass-hover hover:-translate-y-0.5 active:scale-[0.99] transition group"
                  >
                    <div className="flex items-center justify-between mb-2.5">
                      <div
                        className={`w-9 h-9 rounded-full ${card.iconBg} ${card.iconColor} flex items-center justify-center`}
                      >
                        <BookOpen className="w-4 h-4" />
                      </div>
                      <ArrowUpRight className="w-4 h-4 text-ink-400 group-hover:text-brand-600 group-hover:translate-x-0.5 group-hover:-translate-y-0.5 transition" />
                    </div>
                    <h3 className="text-[14px] font-bold text-ink-900 mb-0.5">{card.title}</h3>
                    <p className="text-[11.5px] leading-snug text-ink-500">{card.subtitle}</p>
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

        {/* Floating Frosted Glass Composer */}
        <div className="pt-2 shrink-0">
          <div className="rounded-[26px] bg-white/60 backdrop-blur-xl border border-white/85 p-2 shadow-glass">
            {/* Compact Mazhab & Retrieval Bar */}
            <div className="flex flex-wrap items-center justify-between gap-2 px-3 py-1.5 text-[11px]">
              <div className="flex flex-wrap items-center gap-1.5">
                {[
                  { label: "Syafi'i (Utama)", val: "Syafi'i" },
                  { label: "4 Mazhab + MUI", val: "Semua" },
                  { label: "Fatwa MUI", val: "Lintas Mazhab / MUI" },
                ].map((opt) => (
                  <button
                    key={opt.val}
                    type="button"
                    onClick={() => {
                      setMazhabFilter(opt.val);
                      if (opt.val === "Semua") setTopK(4);
                    }}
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
              className="bg-white rounded-[20px] px-4 py-3 shadow-sm flex items-end gap-3"
            >
              <textarea
                rows={1}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Tanyakan masalah fikih (mis. syarat sah shalat, tayamum, atau komparasi 4 mazhab)..."
                className="flex-1 resize-none text-[13.5px] sm:text-sm text-ink-900 placeholder:text-ink-400 focus:outline-none bg-transparent max-h-28 leading-relaxed py-1"
              />
              <button
                type="submit"
                disabled={isGenerating || input.trim().length < 2}
                className="w-10 h-10 rounded-full purple-grad text-white flex items-center justify-center shadow-purple-glow hover:scale-105 active:scale-95 transition disabled:opacity-50 disabled:hover:scale-100 shrink-0"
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
    </AppShell>
  );
}
