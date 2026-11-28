"use client";

import { Download } from "lucide-react";
import { useEffect, useState } from "react";

interface BeforeInstallPromptEvent extends Event {
  prompt: () => Promise<void>;
  userChoice: Promise<{ outcome: "accepted" | "dismissed"; platform: string }>;
}

export default function PwaInstallControl() {
  const [installPrompt, setInstallPrompt] = useState<BeforeInstallPromptEvent | null>(null);
  const [installed, setInstalled] = useState(false);

  useEffect(() => {
    if (typeof window === "undefined") return;

    if ("serviceWorker" in navigator) {
      navigator.serviceWorker
        .register("/sw.js", { scope: "/" })
        .then((reg) => {
          document.documentElement.dataset.pwaSw = reg.active ? "active" : "registered";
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
      setInstallPrompt(event as BeforeInstallPromptEvent);
    }

    function handleAppInstalled() {
      setInstalled(true);
      setInstallPrompt(null);
    }

    window.addEventListener("beforeinstallprompt", handleBeforeInstall);
    window.addEventListener("appinstalled", handleAppInstalled);
    return () => {
      window.removeEventListener("beforeinstallprompt", handleBeforeInstall);
      window.removeEventListener("appinstalled", handleAppInstalled);
    };
  }, []);

  async function handleInstallClick() {
    if (!installPrompt) return;
    await installPrompt.prompt();
    const choice = await installPrompt.userChoice;
    if (choice.outcome === "accepted") {
      setInstalled(true);
      setInstallPrompt(null);
    }
  }

  if (installed || !installPrompt) {
    return null;
  }

  return (
    <button
      type="button"
      onClick={() => void handleInstallClick()}
      className="w-full inline-flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-xl bg-brand-50 text-brand-600 border border-brand-100 hover:bg-brand-100/80 transition text-[11.5px] font-semibold"
    >
      <Download className="w-3.5 h-3.5" />
      <span>Pasang Aplikasi (PWA)</span>
    </button>
  );
}
