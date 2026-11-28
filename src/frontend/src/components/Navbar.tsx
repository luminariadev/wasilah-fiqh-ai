"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { BookOpenCheck, ShieldCheck, ClipboardCheck, Activity } from "lucide-react";
import { getHealth, HealthResponse } from "@/lib/api";

export default function Navbar() {
  const pathname = usePathname();
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [offline, setOffline] = useState(false);

  useEffect(() => {
    let mounted = true;
    getHealth()
      .then((data) => {
        if (mounted) {
          setHealth(data);
          setOffline(false);
        }
      })
      .catch(() => {
        if (mounted) setOffline(true);
      });
    return () => {
      mounted = false;
    };
  }, []);

  return (
    <header className="bg-emeraldDeep text-white shadow-sm border-b border-emeraldDark">
      <div className="max-w-6xl mx-auto px-4 sm:px-6 py-3 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-lg bg-white/10 border border-white/20">
            <BookOpenCheck className="w-6 h-6 text-amber-200" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-lg font-bold tracking-tight">WasilahFiqh</h1>
              <span className="text-[11px] px-2 py-0.5 rounded-full bg-goldAccent/90 text-white font-medium">
                Hybrid RAG + Sanad
              </span>
            </div>
            <p className="text-xs text-emerald-100">
              Asisten Pencarian Rujukan Fikih Syafi&apos;iyah, 4 Mazhab &amp; Fatwa MUI — Kelompok 9 ICT &amp; Islam
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <nav className="flex items-center gap-1 bg-black/15 p-1 rounded-lg">
            <Link
              href="/"
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium transition ${
                pathname === "/"
                  ? "bg-white text-emeraldDeep shadow-sm"
                  : "text-emerald-50 hover:bg-white/10"
              }`}
            >
              <ShieldCheck className="w-3.5 h-3.5" />
              Pencarian Fikih
            </Link>
            <Link
              href="/reviewer"
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium transition ${
                pathname === "/reviewer"
                  ? "bg-white text-emeraldDeep shadow-sm"
                  : "text-emerald-50 hover:bg-white/10"
              }`}
            >
              <ClipboardCheck className="w-3.5 h-3.5" />
              Dashboard HITL
            </Link>
          </nav>

          <div
            className={`flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs border ${
              offline
                ? "bg-rose-950/60 border-rose-400/40 text-rose-100"
                : health
                ? "bg-emerald-950/50 border-emerald-300/30 text-emerald-100"
                : "bg-white/10 border-white/20 text-emerald-100"
            }`}
          >
            <Activity className="w-3.5 h-3.5" />
            {offline ? (
              <span>Backend Offline</span>
            ) : health ? (
              <span>{health.corpus_documents} Dokumen Terkurasi</span>
            ) : (
              <span>Memeriksa API...</span>
            )}
          </div>
        </div>
      </div>
    </header>
  );
}
