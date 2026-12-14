"use client";

import { Download, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";

interface BeforeInstallPromptEvent extends Event {
  prompt: () => Promise<void>;
  userChoice: Promise<{ outcome: "accepted" | "dismissed"; platform: string }>;
}

let cachedInstallPrompt: BeforeInstallPromptEvent | null = null;

export default function PwaInstallControl({ compact = false }: { compact?: boolean }) {
  const [installPrompt, setInstallPrompt] = useState<BeforeInstallPromptEvent | null>(
    () => cachedInstallPrompt
  );
  const [installed, setInstalled] = useState(false);
  const [showGuide, setShowGuide] = useState(false);
  const containerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (typeof window === "undefined") return;

    if ("serviceWorker" in navigator) {
      navigator.serviceWorker
        .register("/sw.js", { scope: "/" })
        .then((reg) => {
          document.documentElement.dataset.pwaSw = reg.active ? "active" : "registered";
          void reg.update();
        })
        .catch(() => {
          document.documentElement.dataset.pwaSw = "error";
        });
    } else {
      document.documentElement.dataset.pwaSw = "unsupported";
    }

    const standalone =
      window.matchMedia?.("(display-mode: standalone)").matches ||
      (window.navigator as Navigator & { standalone?: boolean }).standalone === true;
    if (standalone) {
      setInstalled(true);
    }

    function handleBeforeInstall(event: Event) {
      event.preventDefault();
      cachedInstallPrompt = event as BeforeInstallPromptEvent;
      setInstallPrompt(cachedInstallPrompt);
    }

    function handleAppInstalled() {
      cachedInstallPrompt = null;
      setInstalled(true);
      setInstallPrompt(null);
      setShowGuide(false);
    }

    window.addEventListener("beforeinstallprompt", handleBeforeInstall);
    window.addEventListener("appinstalled", handleAppInstalled);
    return () => {
      window.removeEventListener("beforeinstallprompt", handleBeforeInstall);
      window.removeEventListener("appinstalled", handleAppInstalled);
    };
  }, []);

  useEffect(() => {
    if (!showGuide) return;
    function handleOutside(e: MouseEvent) {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setShowGuide(false);
      }
    }
    document.addEventListener("mousedown", handleOutside);
    return () => document.removeEventListener("mousedown", handleOutside);
  }, [showGuide]);

  async function handleInstallClick() {
    const promptEvt = installPrompt || cachedInstallPrompt;
    if (promptEvt) {
      await promptEvt.prompt();
      const choice = await promptEvt.userChoice;
      if (choice.outcome === "accepted") {
        cachedInstallPrompt = null;
        setInstalled(true);
        setInstallPrompt(null);
      }
      return;
    }
    setShowGuide((prev) => !prev);
  }

  if (installed) {
    return null;
  }

  return (
    <div ref={containerRef} className="relative">
      <button
        type="button"
        onClick={() => void handleInstallClick()}
        className={
          compact
            ? "inline-flex items-center justify-center gap-1.5 h-8 px-2.5 sm:px-3.5 rounded-full bg-white text-ink-700 border border-slate-200 hover:bg-brand-50 hover:text-brand-700 hover:border-brand-200 transition text-xs font-semibold whitespace-nowrap shrink-0 shadow-sm"
            : "w-full inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-xl bg-brand-50 text-brand-700 border border-brand-200 hover:bg-brand-100 transition text-xs font-semibold"
        }
      >
        <Download className="w-3.5 h-3.5 shrink-0" />
        {compact ? (
          <>
            <span className="sm:hidden">Download</span>
            <span className="hidden sm:inline">Download aplikasi</span>
          </>
        ) : (
          <span>Download aplikasi</span>
        )}
      </button>

      {showGuide && (
        <div className="absolute right-0 mt-2 w-72 max-w-[calc(100vw-2rem)] rounded-2xl bg-white border border-slate-200 shadow-xl p-3.5 z-40 text-left view-enter">
          <div className="flex items-start justify-between gap-2 mb-1.5">
            <p className="text-xs font-bold text-brand-900">Pasang Aplikasi WAFIQ</p>
            <button
              type="button"
              onClick={() => setShowGuide(false)}
              className="text-ink-400 hover:text-ink-700"
              aria-label="Tutup panduan"
            >
              <X className="w-3.5 h-3.5" />
            </button>
          </div>
          <p className="text-[11.5px] text-ink-600 leading-relaxed">
            Klik ikon <strong>Install</strong> di ujung kanan address bar browser Anda (atau buka{" "}
            <strong>Menu Browser &rarr; Install WAFIQ / Tambahkan ke Layar Utama</strong>).
          </p>
        </div>
      )}
    </div>
  );
}
