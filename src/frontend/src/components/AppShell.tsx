"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import React, { useEffect, useRef, useState } from "react";
import {
  BookOpen,
  Check,
  ChevronDown,
  ClipboardCheck,
  History,
  MessageSquareText,
  Plus,
  Scale,
  Sparkles,
  Trash2,
  X,
} from "lucide-react";
import { useWasilah } from "@/components/WasilahProvider";
import PwaInstallControl from "@/components/PwaManager";
import { ChatSession, formatRelativeTimeId } from "@/lib/chatTypes";

function ChatHistoryList({
  sessions,
  activeSessionId,
  hasActiveTurns,
  onSelect,
  onDelete,
  onClearAll,
}: {
  sessions: ChatSession[];
  activeSessionId: string;
  hasActiveTurns: boolean;
  onSelect: (id: string) => void;
  onDelete: (id: string) => void;
  onClearAll: () => void;
}) {
  const [confirmClear, setConfirmClear] = useState(false);

  useEffect(() => {
    if (!confirmClear) return;
    const t = setTimeout(() => setConfirmClear(false), 3500);
    return () => clearTimeout(t);
  }, [confirmClear]);

  return (
    <div className="flex flex-col flex-1 min-h-0">
      <div className="flex items-center justify-between gap-2 px-1 mb-1.5 shrink-0">
        <span className="inline-flex items-center gap-1.5 text-[10.5px] font-bold uppercase tracking-wider text-ink-500">
          <History className="w-3 h-3 text-brand-500" />
          Riwayat ({sessions.length})
        </span>
        {sessions.length > 0 && (
          confirmClear ? (
            <button
              type="button"
              onClick={() => {
                onClearAll();
                setConfirmClear(false);
              }}
              className="text-[10.5px] font-bold text-rose-600 hover:text-rose-700 transition"
            >
              Yakin Hapus?
            </button>
          ) : (
            <button
              type="button"
              onClick={() => setConfirmClear(true)}
              className="text-[10.5px] font-semibold text-ink-400 hover:text-rose-600 transition"
            >
              Hapus Semua
            </button>
          )
        )}
      </div>

      {sessions.length === 0 ? (
        <p className="px-2 py-2 text-[11px] text-ink-400 leading-relaxed">
          Belum ada riwayat tersimpan di perangkat ini.
        </p>
      ) : (
        <div className="flex-1 min-h-0 overflow-y-auto custom-scroll pr-0.5 space-y-1">
          {sessions.map((sess) => {
            const isActive = sess.id === activeSessionId && hasActiveTurns;
            const timeLabel = formatRelativeTimeId(sess.updatedAt);
            return (
              <div
                key={sess.id}
                className={`group flex items-center gap-1.5 rounded-xl px-2.5 py-2 border transition ${
                  isActive
                    ? "bg-white text-brand-600 border-white shadow-[0_4px_12px_rgba(124,83,248,0.08)]"
                    : "hover:bg-white/65 text-ink-700 border-transparent"
                }`}
              >
                <button
                  type="button"
                  onClick={() => onSelect(sess.id)}
                  className="flex-1 min-w-0 text-left"
                >
                  <p className="text-[12px] font-semibold truncate leading-snug">
                    {sess.title}
                  </p>
                  <p className="text-[10px] text-ink-400 truncate mt-0.5">
                    {sess.mazhabFilter}
                    {timeLabel ? ` \u00B7 ${timeLabel}` : ""}
                  </p>
                </button>
                <button
                  type="button"
                  onClick={(e) => {
                    e.stopPropagation();
                    onDelete(sess.id);
                  }}
                  aria-label={`Hapus percakapan ${sess.title}`}
                  title="Hapus percakapan"
                  className="p-1 rounded-lg text-ink-400 opacity-75 lg:opacity-0 lg:group-hover:opacity-100 hover:text-rose-600 hover:bg-rose-50 transition shrink-0"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

export default function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const {
    mazhabFilter,
    setMazhabFilter,
    requestNewChat,
    turns,
    activeSessionId,
    sessions,
    selectSession,
    deleteSession,
    clearAllSessions,
    mobileHistoryOpen,
    setMobileHistoryOpen,
    pendingHitl,
    health,
    offline,
  } = useWasilah();

  const [toastMsg, setToastMsg] = useState<string | null>(null);
  const toastTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    return () => {
      if (toastTimerRef.current) clearTimeout(toastTimerRef.current);
    };
  }, []);

  function handleNewChat() {
    requestNewChat();
    setToastMsg("Percakapan baru dimulai");
    if (toastTimerRef.current) clearTimeout(toastTimerRef.current);
    toastTimerRef.current = setTimeout(() => setToastMsg(null), 1800);
    if (pathname !== "/") {
      router.push("/");
    }
  }

  function handleSelectSession(sessionId: string) {
    selectSession(sessionId);
    if (pathname !== "/") {
      router.push("/");
    }
  }

  const navLinkClass = (active: boolean) =>
    `w-full flex items-center gap-3 px-3.5 py-2.5 rounded-2xl text-[13.5px] leading-none text-left transition-all duration-150 border ${
      active
        ? "bg-white text-brand-600 font-semibold shadow-[0_4px_14px_rgba(124,83,248,0.10)] border-white"
        : "text-ink-500 font-medium hover:bg-white/65 hover:text-ink-900 border-transparent"
    }`;

  return (
    <div className="min-h-screen lg:h-screen lg:flex lg:overflow-hidden relative">
      {/* Transient Feedback Toast */}
      {toastMsg && (
        <div className="fixed top-4 left-1/2 -translate-x-1/2 z-50 pointer-events-none view-enter">
          <div className="bg-ink-900/90 text-white text-xs font-medium px-4 py-2 rounded-full shadow-lg backdrop-blur-md flex items-center gap-2 whitespace-nowrap">
            <Check className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
            <span>{toastMsg}</span>
          </div>
        </div>
      )}

      {/* Persistent Desktop Left Frosted Glass Sidebar */}
      <aside className="hidden lg:flex lg:flex-col lg:w-[280px] xl:w-[288px] shrink-0 p-4 z-20">
        <div className="glass-panel rounded-[28px] h-full flex flex-col p-4 shadow-glass min-h-0">
          <div className="space-y-3.5 shrink-0">
            {/* Brand Header */}
            <div className="flex items-center gap-3 px-1 pt-0.5">
              <div className="ai-orb-mini w-9 h-9 shrink-0" />
              <div className="min-w-0">
                <h1 className="font-bold text-[16px] tracking-tight text-ink-900 leading-tight truncate">
                  WasilahFiqh
                </h1>
                <p className="text-[11px] font-medium text-ink-500 truncate">
                  Asisten Fikih Bersanad
                </p>
              </div>
            </div>

            {/* Primary Action Button */}
            <button
              type="button"
              onClick={handleNewChat}
              className="w-full purple-grad text-white rounded-2xl py-2.5 px-4 font-semibold text-[13.5px] shadow-purple-glow hover:opacity-95 active:scale-[0.99] transition flex items-center justify-center gap-2 whitespace-nowrap"
            >
              <Sparkles className="w-4 h-4 shrink-0" />
              <span>Percakapan Baru</span>
            </button>

            {/* Clean Single-Line Navigation */}
            <nav className="space-y-1" aria-label="Navigasi Utama">
              <Link href="/" className={navLinkClass(pathname === "/")}>
                <MessageSquareText className="w-[18px] h-[18px] shrink-0" strokeWidth={2} />
                <span className="truncate whitespace-nowrap flex-1">Smart Chat</span>
                <span className="shrink-0 whitespace-nowrap text-[10px] font-bold bg-brand-100 text-brand-600 px-2 py-0.5 rounded-full">
                  Live
                </span>
              </Link>

              <Link href="/reviewer" className={navLinkClass(pathname === "/reviewer")}>
                <ClipboardCheck className="w-[18px] h-[18px] shrink-0" strokeWidth={2} />
                <span className="truncate whitespace-nowrap flex-1">Dashboard HITL</span>
                {pendingHitl > 0 && (
                  <span className="shrink-0 whitespace-nowrap text-[10px] font-bold bg-amber-100 text-amber-800 px-2 py-0.5 rounded-full">
                    {pendingHitl}
                  </span>
                )}
              </Link>

              <Link href="/pustaka" className={navLinkClass(pathname === "/pustaka")}>
                <BookOpen className="w-[18px] h-[18px] shrink-0" strokeWidth={2} />
                <span className="truncate whitespace-nowrap flex-1">Pustaka Kitab</span>
                {health && (
                  <span className="shrink-0 whitespace-nowrap text-[10px] font-bold bg-slate-100 text-ink-500 px-2 py-0.5 rounded-full">
                    {health.corpus_documents}
                  </span>
                )}
              </Link>
            </nav>

            {/* Persistent Fokus Rujukan Mazhab Selector */}
            <div className="rounded-2xl bg-white/70 border border-white p-3 space-y-1.5 shadow-[0_4px_16px_-6px_rgba(96,82,168,0.08)]">
              <label
                htmlFor="sidebar-mazhab-select"
                className="block text-[10.5px] font-bold uppercase tracking-wider text-ink-500"
              >
                Fokus Rujukan Mazhab
              </label>
              <div className="relative">
                <select
                  id="sidebar-mazhab-select"
                  value={mazhabFilter}
                  onChange={(e) => setMazhabFilter(e.target.value)}
                  className="appearance-none w-full rounded-xl border border-brand-100/90 bg-white pl-3 pr-8 py-2 text-[12.5px] font-semibold text-ink-900 focus:outline-none focus:ring-2 focus:ring-brand-400 cursor-pointer"
                >
                  <option value="Syafi'i">Mazhab Syafi&apos;i (Utama)</option>
                  <option value="Semua">Komparasi 4 Mazhab + MUI</option>
                  <option value="Hanafi">Mazhab Hanafi</option>
                  <option value="Maliki">Mazhab Maliki</option>
                  <option value="Hanbali">Mazhab Hanbali</option>
                  <option value="Lintas Mazhab / MUI">Fatwa MUI &amp; DSN-MUI</option>
                </select>
                <ChevronDown className="w-4 h-4 text-ink-500 pointer-events-none absolute right-2.5 top-1/2 -translate-y-1/2" />
              </div>
            </div>
          </div>

          {/* Scrollable Local Chat History */}
          <div className="flex-1 min-h-0 flex flex-col my-3 pt-2 border-t border-white/70">
            <ChatHistoryList
              sessions={sessions}
              activeSessionId={activeSessionId}
              hasActiveTurns={turns.length > 0}
              onSelect={handleSelectSession}
              onDelete={deleteSession}
              onClearAll={clearAllSessions}
            />
          </div>

          {/* Polished Sidebar Footer Card */}
          <div className="shrink-0">
            <div className="rounded-[20px] bg-gradient-to-br from-white/95 via-brand-50/70 to-white/90 border border-white px-3 py-3 shadow-[0_6px_20px_-6px_rgba(124,83,248,0.12)] space-y-2">
              <div className="flex items-center justify-between gap-2">
                <span className="inline-flex items-center gap-1.5">
                  <span className="w-5 h-5 rounded-md bg-brand-100/90 text-brand-600 flex items-center justify-center shrink-0">
                    <Scale className="w-3 h-3" />
                  </span>
                  <span className="text-[12px] font-bold text-ink-900 whitespace-nowrap">
                    Prinsip Wasilah
                  </span>
                </span>
                <span
                  className={`shrink-0 whitespace-nowrap inline-flex items-center gap-1 text-[10px] font-bold px-2 py-0.5 rounded-full ${
                    offline
                      ? "bg-rose-50 text-rose-700 border border-rose-200/80"
                      : "bg-emerald-50 text-emerald-700 border border-emerald-200/80"
                  }`}
                >
                  <span
                    className={`w-1.5 h-1.5 rounded-full ${
                      offline ? "bg-rose-500" : "bg-emerald-500"
                    }`}
                  />
                  {offline
                    ? "Offline"
                    : health
                    ? `${health.corpus_documents} Fasal`
                    : "Memuat"}
                </span>
              </div>

              <div className="w-full h-1.5 bg-brand-100/80 rounded-full overflow-hidden">
                <div className="h-full purple-grad-horiz rounded-full w-full" />
              </div>

              <p className="text-[11px] leading-[1.4] text-ink-500">
                Alat pencari rujukan bersanad (QS. An-Nahl: 43), bukan mufti independen.
              </p>

              <PwaInstallControl />
            </div>
          </div>
        </div>
      </aside>

      {/* Mobile History Drawer Overlay */}
      {mobileHistoryOpen && (
        <div
          className="fixed inset-0 z-50 lg:hidden flex items-end sm:items-center justify-center bg-ink-900/30 backdrop-blur-sm p-3 view-enter"
          onClick={() => setMobileHistoryOpen(false)}
        >
          <div
            className="glass-panel bg-white/95 rounded-[26px] w-full max-w-md max-h-[78vh] flex flex-col p-4 shadow-glass border border-white"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between gap-2 pb-2.5 mb-2 border-b border-slate-100 shrink-0">
              <div>
                <h3 className="text-sm font-bold text-ink-900">Riwayat Percakapan</h3>
                <p className="text-[11px] text-ink-500">
                  Tersimpan lokal di perangkat Anda (Amanah Privasi)
                </p>
              </div>
              <button
                type="button"
                onClick={() => setMobileHistoryOpen(false)}
                aria-label="Tutup riwayat"
                className="w-8 h-8 rounded-full bg-slate-100 text-ink-700 flex items-center justify-center hover:bg-slate-200 transition"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="flex-1 min-h-0 flex flex-col">
              <ChatHistoryList
                sessions={sessions}
                activeSessionId={activeSessionId}
                hasActiveTurns={turns.length > 0}
                onSelect={handleSelectSession}
                onDelete={deleteSession}
                onClearAll={clearAllSessions}
              />
            </div>

            <button
              type="button"
              onClick={handleNewChat}
              className="mt-3 w-full purple-grad text-white rounded-2xl py-2.5 px-4 font-semibold text-xs shadow-purple-glow flex items-center justify-center gap-1.5 shrink-0"
            >
              <Sparkles className="w-3.5 h-3.5" />
              <span>Mulai Percakapan Baru</span>
            </button>
          </div>
        </div>
      )}

      {/* Main Content Area */}
      <main className="flex-1 flex flex-col min-w-0 min-h-screen lg:min-h-0 lg:h-full relative pb-24 lg:pb-0">
        {children}
      </main>

      {/* Mobile Floating Bottom Navigation Pill */}
      <div className="fixed bottom-4 left-0 right-0 z-40 px-4 lg:hidden pointer-events-none">
        <div className="max-w-md mx-auto flex items-center justify-between gap-3">
          <nav
            className="pointer-events-auto flex-1 bg-white/95 backdrop-blur-xl rounded-full shadow-nav border border-white px-3 py-2 flex items-center justify-around"
            aria-label="Navigasi Mobile"
          >
            <Link
              href="/"
              className={`px-3 py-2 rounded-full flex items-center gap-1.5 text-xs font-semibold transition whitespace-nowrap ${
                pathname === "/"
                  ? "bg-brand-50 text-brand-600"
                  : "text-ink-500 hover:text-brand-600"
              }`}
            >
              <MessageSquareText className="w-4 h-4 shrink-0" />
              <span>Chat</span>
            </Link>

            <Link
              href="/pustaka"
              className={`px-3 py-2 rounded-full flex items-center gap-1.5 text-xs font-semibold transition whitespace-nowrap ${
                pathname === "/pustaka"
                  ? "bg-brand-50 text-brand-600"
                  : "text-ink-500 hover:text-brand-600"
              }`}
            >
              <BookOpen className="w-4 h-4 shrink-0" />
              <span>Kitab</span>
            </Link>

            <Link
              href="/reviewer"
              className={`px-3 py-2 rounded-full flex items-center gap-1.5 text-xs font-semibold transition whitespace-nowrap ${
                pathname === "/reviewer"
                  ? "bg-brand-50 text-brand-600"
                  : "text-ink-500 hover:text-brand-600"
              }`}
            >
              <ClipboardCheck className="w-4 h-4 shrink-0" />
              <span>HITL</span>
              {pendingHitl > 0 && (
                <span className="text-[10px] font-bold px-1.5 py-0.2 rounded-full bg-amber-100 text-amber-800">
                  {pendingHitl}
                </span>
              )}
            </Link>
          </nav>

          <button
            type="button"
            onClick={handleNewChat}
            className="pointer-events-auto w-12 h-12 rounded-full purple-grad text-white shadow-purple-glow flex items-center justify-center hover:scale-105 active:scale-95 transition shrink-0"
            title="Simpan & Percakapan Baru"
            aria-label="Simpan dan Percakapan Baru"
          >
            <Plus className="w-5 h-5" />
          </button>
        </div>
      </div>
    </div>
  );
}
