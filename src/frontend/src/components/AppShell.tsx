"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import React, { useEffect, useState } from "react";
import {
  BookOpen,
  ClipboardCheck,
  MessageSquareText,
  Plus,
  Scale,
  Sparkles,
  X,
} from "lucide-react";
import {
  CorpusListItem,
  getCorpusList,
  getHealth,
  getHitlQueue,
  HealthResponse,
} from "@/lib/api";

interface AppShellProps {
  children: React.ReactNode;
  onNewChat?: () => void;
  mazhabFilter?: string;
  onMazhabChange?: (mazhab: string) => void;
}

export default function AppShell({
  children,
  onNewChat,
  mazhabFilter,
  onMazhabChange,
}: AppShellProps) {
  const pathname = usePathname();
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [offline, setOffline] = useState(false);
  const [pendingHitl, setPendingHitl] = useState<number>(0);

  const [libraryOpen, setLibraryOpen] = useState(false);
  const [corpusItems, setCorpusItems] = useState<CorpusListItem[]>([]);
  const [libraryFilter, setLibraryFilter] = useState("Semua");
  const [loadingLibrary, setLoadingLibrary] = useState(false);

  useEffect(() => {
    let mounted = true;
    getHealth()
      .then((h) => {
        if (mounted) {
          setHealth(h);
          setOffline(false);
        }
      })
      .catch(() => {
        if (mounted) setOffline(true);
      });

    getHitlQueue("pending")
      .then((items) => {
        if (mounted) setPendingHitl(items.length);
      })
      .catch(() => {});

    return () => {
      mounted = false;
    };
  }, [pathname]);

  async function openCorpusModal() {
    setLibraryOpen(true);
    if (corpusItems.length === 0) {
      setLoadingLibrary(true);
      try {
        const items = await getCorpusList();
        setCorpusItems(items);
      } catch {
        setCorpusItems([]);
      } finally {
        setLoadingLibrary(false);
      }
    }
  }

  const filteredCorpus =
    libraryFilter === "Semua"
      ? corpusItems
      : corpusItems.filter((item) => item.mazhab === libraryFilter);

  return (
    <div className="min-h-screen lg:h-screen lg:flex lg:overflow-hidden">
      {/* Desktop Left Frosted Glass Sidebar */}
      <aside className="hidden lg:flex lg:flex-col lg:w-[272px] shrink-0 p-4 z-20">
        <div className="glass-panel rounded-[28px] h-full flex flex-col justify-between p-5 shadow-glass">
          <div className="space-y-5">
            {/* Brand Header */}
            <div className="flex items-center gap-3 px-1">
              <div className="ai-orb-mini w-9 h-9 shrink-0" />
              <div className="min-w-0">
                <h1 className="font-bold text-[16px] tracking-tight text-ink-900 leading-tight">
                  WasilahFiqh
                </h1>
                <p className="text-[11px] font-medium text-ink-500 truncate">
                  Asisten Fikih Bersanad
                </p>
              </div>
            </div>

            {/* New Conversation Primary Action */}
            {onNewChat ? (
              <button
                type="button"
                onClick={onNewChat}
                className="w-full purple-grad text-white rounded-2xl py-3 px-4 font-semibold text-sm shadow-purple-glow hover:opacity-95 active:scale-[0.99] transition flex items-center justify-center gap-2"
              >
                <Sparkles className="w-4 h-4" />
                <span>Percakapan Baru</span>
              </button>
            ) : (
              <Link
                href="/"
                className="w-full purple-grad text-white rounded-2xl py-3 px-4 font-semibold text-sm shadow-purple-glow hover:opacity-95 active:scale-[0.99] transition flex items-center justify-center gap-2"
              >
                <Sparkles className="w-4 h-4" />
                <span>Tanya WasilahFiqh</span>
              </Link>
            )}

            {/* Navigation */}
            <nav className="space-y-1.5" aria-label="Navigasi Utama">
              <Link
                href="/"
                className={`w-full flex items-center gap-3 px-3.5 py-2.5 rounded-2xl text-sm transition ${
                  pathname === "/"
                    ? "font-bold bg-white text-brand-600 shadow-sm"
                    : "font-medium text-ink-500 hover:bg-white/60 hover:text-ink-900"
                }`}
              >
                <MessageSquareText className="w-[18px] h-[18px]" />
                <span>Smart Chat Fikih</span>
                <span className="ml-auto text-[10px] font-bold bg-brand-100 text-brand-600 px-2 py-0.5 rounded-full">
                  Live
                </span>
              </Link>

              <Link
                href="/reviewer"
                className={`w-full flex items-center gap-3 px-3.5 py-2.5 rounded-2xl text-sm transition ${
                  pathname === "/reviewer"
                    ? "font-bold bg-white text-brand-600 shadow-sm"
                    : "font-medium text-ink-500 hover:bg-white/60 hover:text-ink-900"
                }`}
              >
                <ClipboardCheck className="w-[18px] h-[18px]" />
                <span>Dashboard HITL</span>
                {pendingHitl > 0 && (
                  <span className="ml-auto text-[10px] font-bold bg-amber-100 text-amber-800 px-2 py-0.5 rounded-full">
                    {pendingHitl}
                  </span>
                )}
              </Link>

              <button
                type="button"
                onClick={() => void openCorpusModal()}
                className="w-full flex items-center gap-3 px-3.5 py-2.5 rounded-2xl text-sm font-medium text-ink-500 hover:bg-white/60 hover:text-ink-900 transition"
              >
                <BookOpen className="w-[18px] h-[18px]" />
                <span>Pustaka Kitab &amp; Fatwa</span>
              </button>
            </nav>

            {/* Quick Mazhab Focus Selector (shown on Chat page) */}
            {onMazhabChange && mazhabFilter && (
              <div className="rounded-2xl bg-white/65 border border-white p-3.5 space-y-2">
                <label className="block text-[11px] font-bold uppercase tracking-wider text-ink-500">
                  Fokus Rujukan Mazhab
                </label>
                <select
                  value={mazhabFilter}
                  onChange={(e) => onMazhabChange(e.target.value)}
                  className="w-full rounded-xl border border-brand-100 bg-white px-2.5 py-2 text-xs font-semibold text-ink-900 focus:outline-none focus:ring-2 focus:ring-brand-400"
                >
                  <option value="Syafi'i">Mazhab Syafi&apos;i (Utama)</option>
                  <option value="Semua">Komparasi 4 Mazhab + MUI</option>
                  <option value="Hanafi">Mazhab Hanafi</option>
                  <option value="Maliki">Mazhab Maliki</option>
                  <option value="Hanbali">Mazhab Hanbali</option>
                  <option value="Lintas Mazhab / MUI">Fatwa MUI &amp; DSN-MUI</option>
                </select>
              </div>
            )}
          </div>

          {/* Bottom Corpus Status & Wasilah Principle Card */}
          <div className="space-y-3">
            <div className="rounded-2xl bg-gradient-to-br from-brand-50/90 to-white/95 border border-white p-3.5 shadow-sm space-y-1.5">
              <div className="flex items-center justify-between text-xs">
                <span className="font-bold text-ink-900 flex items-center gap-1.5">
                  <Scale className="w-3.5 h-3.5 text-brand-600" />
                  Prinsip Wasilah
                </span>
                <span
                  className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
                    offline
                      ? "bg-rose-100 text-rose-700"
                      : "bg-emerald-100 text-emerald-700"
                  }`}
                >
                  {offline
                    ? "API Offline"
                    : health
                    ? `${health.corpus_documents} Rujukan`
                    : "..."}
                </span>
              </div>
              <p className="text-[11px] leading-snug text-ink-500">
                AI berperan sebagai alat pencari bersanad (QS. An-Nahl: 43), bukan mufti independen.
              </p>
            </div>
          </div>
        </div>
      </aside>

      {/* Main Content Area */}
      <main className="flex-1 flex flex-col min-w-0 min-h-screen lg:min-h-0 lg:h-full relative pb-24 lg:pb-0">
        {children}
      </main>

      {/* Mobile Floating Bottom Navigation Pill */}
      <div className="fixed bottom-4 left-0 right-0 z-30 px-4 lg:hidden pointer-events-none">
        <div className="max-w-md mx-auto flex items-center justify-between gap-3">
          <nav className="pointer-events-auto flex-1 bg-white/95 backdrop-blur-xl rounded-full shadow-nav border border-white px-3 py-2 flex items-center justify-around">
            <Link
              href="/"
              className={`px-3 py-2 rounded-full flex items-center gap-1.5 text-xs font-semibold transition ${
                pathname === "/"
                  ? "bg-brand-50 text-brand-600"
                  : "text-ink-500 hover:text-brand-600"
              }`}
            >
              <MessageSquareText className="w-4 h-4" />
              <span>Chat</span>
            </Link>

            <button
              type="button"
              onClick={() => void openCorpusModal()}
              className="px-3 py-2 rounded-full flex items-center gap-1.5 text-xs font-semibold text-ink-500 hover:text-brand-600 transition"
            >
              <BookOpen className="w-4 h-4" />
              <span>Kitab</span>
            </button>

            <Link
              href="/reviewer"
              className={`px-3 py-2 rounded-full flex items-center gap-1.5 text-xs font-semibold transition ${
                pathname === "/reviewer"
                  ? "bg-brand-50 text-brand-600"
                  : "text-ink-500 hover:text-brand-600"
              }`}
            >
              <ClipboardCheck className="w-4 h-4" />
              <span>HITL</span>
              {pendingHitl > 0 && (
                <span className="text-[10px] px-1.5 py-0.2 rounded-full bg-amber-100 text-amber-800">
                  {pendingHitl}
                </span>
              )}
            </Link>
          </nav>

          {onNewChat && (
            <button
              type="button"
              onClick={onNewChat}
              className="pointer-events-auto w-12 h-12 rounded-full purple-grad text-white shadow-purple-glow flex items-center justify-center hover:scale-105 active:scale-95 transition shrink-0"
              title="Percakapan Baru"
              aria-label="Percakapan Baru"
            >
              <Plus className="w-5 h-5" />
            </button>
          )}
        </div>
      </div>

      {/* Pustaka Korpus & Sanad Modal */}
      {libraryOpen && (
        <div className="fixed inset-0 z-50 bg-ink-900/35 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="glass-card bg-white/95 rounded-[28px] max-w-3xl w-full max-h-[85vh] flex flex-col overflow-hidden shadow-glass-hover">
            <div className="px-6 py-4 border-b border-slate-200/70 flex items-center justify-between gap-3">
              <div>
                <h2 className="text-base font-bold text-ink-900">
                  Pustaka Kitab &amp; Fatwa Terkurasi ({corpusItems.length} Dokumen)
                </h2>
                <p className="text-xs text-ink-500">
                  Seluruh rujukan memiliki metadata kitab/fatwa, dalil utama, dan rantai sanad keilmuan.
                </p>
              </div>
              <button
                type="button"
                onClick={() => setLibraryOpen(false)}
                className="w-9 h-9 rounded-full bg-slate-100 hover:bg-slate-200 flex items-center justify-center text-ink-700"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="px-6 py-3 border-b border-slate-100 flex flex-wrap gap-2">
              {["Semua", "Syafi'i", "Hanafi", "Maliki", "Hanbali", "Lintas Mazhab / MUI"].map((m) => (
                <button
                  key={m}
                  type="button"
                  onClick={() => setLibraryFilter(m)}
                  className={`px-3 py-1 rounded-full text-xs font-semibold transition ${
                    libraryFilter === m
                      ? "purple-grad text-white shadow-sm"
                      : "bg-slate-100 text-ink-700 hover:bg-brand-50"
                  }`}
                >
                  {m}
                </button>
              ))}
            </div>

            <div className="flex-1 overflow-y-auto custom-scroll p-6 space-y-3">
              {loadingLibrary ? (
                <p className="text-sm text-ink-500 text-center py-8">Memuat daftar kitab &amp; fatwa...</p>
              ) : filteredCorpus.length === 0 ? (
                <p className="text-sm text-ink-500 text-center py-8">
                  Tidak ada data termuat. Pastikan backend FastAPI aktif.
                </p>
              ) : (
                filteredCorpus.map((doc) => (
                  <div
                    key={doc.doc_id}
                    className="rounded-2xl bg-white border border-slate-200/80 p-4 space-y-1.5 shadow-sm"
                  >
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-[11px] font-bold px-2 py-0.5 rounded bg-brand-50 text-brand-600">
                        {doc.doc_id}
                      </span>
                      <span className="text-[11px] font-semibold px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700">
                        Mazhab {doc.mazhab}
                      </span>
                      <span className="text-[11px] text-ink-500">{doc.source_type}</span>
                    </div>
                    <h3 className="text-sm font-bold text-ink-900">{doc.title}</h3>
                    <p className="text-xs text-ink-500">
                      <strong>Sumber:</strong> {doc.book_or_authority} ({doc.section_or_clause})
                    </p>
                    <p className="text-[11px] text-ink-700 bg-slate-50 rounded-xl p-2.5">
                      <strong>Sanad:</strong> {doc.sanad_chain}
                    </p>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
