"use client";

import Link from "next/link";
import { LogOut, MessageSquare, RefreshCw } from "lucide-react";
import { UserProfile } from "@/lib/api";

interface PortalHeaderProps {
  title: string;
  subtitle: string;
  user: UserProfile | null;
  loading?: boolean;
  onRefresh: () => void;
  onLogout: () => void;
}

function getInitials(name?: string): string {
  if (!name) return "WF";
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return `${parts[0][0]}${parts[1][0]}`.toUpperCase();
}

export default function PortalHeader({
  title,
  subtitle,
  user,
  loading = false,
  onRefresh,
  onLogout,
}: PortalHeaderProps) {
  return (
    <header className="shrink-0 z-30 bg-white/95 backdrop-blur-md border-b border-slate-200/80">
      <div className="max-w-6xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-4">
        {/* Left: Brand Logo & Portal Identity */}
        <div className="flex items-center gap-3 min-w-0">
          <Link
            href="/"
            className="flex items-center gap-2 shrink-0"
            title="Buka Chat WAFIQ"
          >
            <img
              src="/images/Biru No BG.png"
              alt="Logo WAFIQ"
              className="w-8 h-8 object-contain"
            />
            <span className="hidden sm:inline text-sm font-extrabold tracking-tight text-brand-900">
              WAFIQ
            </span>
          </Link>

          <span className="h-5 w-px bg-slate-200 shrink-0" aria-hidden="true" />

          <div className="min-w-0">
            <h1 className="text-sm sm:text-[15px] font-bold text-ink-900 truncate leading-tight">
              {title}
            </h1>
            <p className="text-[11px] text-ink-500 truncate hidden sm:block mt-0.5">
              {subtitle}
            </p>
          </div>
        </div>

        {/* Right: Quick Actions + User Profile + Logout */}
        <div className="flex items-center gap-1.5 sm:gap-2 shrink-0">
          <Link
            href="/"
            className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-medium text-ink-600 hover:text-brand-700 hover:bg-brand-50/70 transition"
            title="Buka halaman Chat User"
          >
            <MessageSquare className="w-3.5 h-3.5" />
            <span className="hidden sm:inline">Chat</span>
          </Link>

          <button
            type="button"
            onClick={onRefresh}
            className="w-8 h-8 rounded-lg text-ink-500 hover:text-brand-700 hover:bg-slate-100 flex items-center justify-center transition"
            title="Muat ulang data"
            aria-label="Muat ulang data"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? "animate-spin text-brand-600" : ""}`} />
          </button>

          <span className="h-5 w-px bg-slate-200 mx-1 hidden sm:block" aria-hidden="true" />

          {/* User Profile */}
          <div className="flex items-center gap-2.5 pl-0.5">
            <div className="w-8 h-8 rounded-full bg-brand-50 border border-brand-200/80 text-brand-700 text-xs font-bold flex items-center justify-center shrink-0">
              {getInitials(user?.name)}
            </div>
            <div className="hidden md:block text-left leading-tight max-w-[190px]">
              <p className="text-xs font-semibold text-ink-900 truncate">
                {user?.name || title}
              </p>
              <p className="text-[11px] text-ink-500 truncate">
                {user?.email}
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={onLogout}
            className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg border border-slate-200 bg-white hover:border-rose-200 hover:bg-rose-50 text-ink-600 hover:text-rose-700 text-xs font-semibold transition ml-1"
            title="Keluar dari portal"
          >
            <LogOut className="w-3.5 h-3.5" />
            <span className="hidden sm:inline">Keluar</span>
          </button>
        </div>
      </div>
    </header>
  );
}
