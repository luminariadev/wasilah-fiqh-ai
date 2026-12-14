"use client";

import { LogIn, Menu, PanelLeftOpen } from "lucide-react";
import PwaInstallControl from "@/components/PwaManager";
import { useWasilah } from "@/components/WasilahProvider";

export default function UserHeadbar() {
  const {
    user,
    setAuthModalMode,
    sidebarCollapsed,
    setSidebarCollapsed,
    setMobileSidebarOpen,
  } = useWasilah();

  return (
    <header className="shrink-0 z-20 flex items-center justify-between gap-2 px-3 sm:px-6 h-14 bg-white/95 backdrop-blur-md border-b border-slate-100">
      <div className="flex items-center gap-1.5 sm:gap-2 min-w-0">
        <button
          type="button"
          onClick={() => setMobileSidebarOpen(true)}
          className="lg:hidden w-9 h-9 rounded-xl flex items-center justify-center text-ink-700 hover:bg-slate-100 transition"
          aria-label="Buka menu"
        >
          <Menu className="w-5 h-5" />
        </button>

        {sidebarCollapsed && (
          <button
            type="button"
            onClick={() => setSidebarCollapsed(false)}
            className="hidden lg:inline-flex items-center gap-2 px-2.5 py-1.5 rounded-xl text-ink-700 hover:bg-slate-100 transition"
            title="Buka sidebar"
          >
            <PanelLeftOpen className="w-4 h-4" />
            <span className="text-sm font-bold text-brand-900">WAFIQ</span>
          </button>
        )}

        <span className="lg:hidden inline-flex items-center gap-2">
          <img
            src="/images/Biru No BG.png"
            alt="WAFIQ"
            className="w-6 h-6 object-contain"
          />
          <span className="text-sm font-extrabold text-brand-900">WAFIQ</span>
        </span>
      </div>

      <div className="flex items-center gap-1.5 sm:gap-2 shrink-0">
        <PwaInstallControl compact />
        {user ? (
          <div
            className="w-8 h-8 rounded-full blue-grad text-white text-xs font-bold flex items-center justify-center shadow-sm"
            title={`${user.name} (${user.email})`}
          >
            {user.name.slice(0, 1).toUpperCase()}
          </div>
        ) : (
          <button
            type="button"
            onClick={() => setAuthModalMode("login")}
            className="inline-flex items-center justify-center gap-1.5 h-8 px-3 sm:px-3.5 rounded-full bg-brand-600 hover:bg-brand-700 text-white text-xs font-semibold whitespace-nowrap shrink-0 shadow-sm transition"
          >
            <LogIn className="w-3.5 h-3.5 shrink-0" />
            <span>Masuk</span>
          </button>
        )}
      </div>
    </header>
  );
}
