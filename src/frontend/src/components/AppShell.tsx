"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import React, { useEffect, useRef, useState } from "react";
import {
  BookOpen,
  Check,
  ChevronDown,
  ClipboardCheck,
  MessageSquareText,
  Plus,
  Scale,
  Sparkles,
} from "lucide-react";
import { useWasilah } from "@/components/WasilahProvider";
import PwaInstallControl from "@/components/PwaManager";

export default function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const {
    mazhabFilter,
    setMazhabFilter,
    requestNewChat,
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
        <div className="glass-panel rounded-[28px] h-full flex flex-col justify-between p-4 shadow-glass">
          <div className="space-y-4">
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

            {/* Primary Action Button (Identical across routes) */}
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

            {/* Persistent Fokus Rujukan Mazhab Selector across ALL routes */}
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

          {/* Polished Sidebar Footer Card */}
          <div>
            <div className="rounded-[20px] bg-gradient-to-br from-white/95 via-brand-50/70 to-white/90 border border-white px-3 py-3.5 shadow-[0_6px_20px_-6px_rgba(124,83,248,0.12)] space-y-2.5">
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

              <p className="text-[11px] leading-[1.45] text-ink-500">
                Alat pencari rujukan bersanad (QS. An-Nahl: 43), bukan mufti independen.
              </p>

              <PwaInstallControl />
            </div>
          </div>
        </div>
      </aside>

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
            title="Percakapan Baru"
            aria-label="Percakapan Baru"
          >
            <Plus className="w-5 h-5" />
          </button>
        </div>
      </div>
    </div>
  );
}
