"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import React, { FormEvent, useCallback, useEffect, useState } from "react";
import { ArrowLeft, Lock, Mail, UserCheck } from "lucide-react";
import { PakarPortalProvider } from "@/components/PakarPortalContext";
import PortalHeader from "@/components/PortalHeader";
import {
  getCurrentUser,
  getHitlQueue,
  getPortalToken,
  HITLTicket,
  loginUser,
  logoutUser,
  setPortalToken,
  UserProfile,
} from "@/lib/api";

const PAKAR_MENUS = [
  { href: "/pakar", label: "Semua Tiket", exact: true },
  { href: "/pakar/pending", label: "Menunggu", exact: false },
  { href: "/pakar/verified", label: "Terverifikasi", exact: false },
  { href: "/pakar/corrected", label: "Dikoreksi", exact: false },
  { href: "/pakar/rejected", label: "Ditolak", exact: false },
];

export default function PakarLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const [pakarUser, setPakarUser] = useState<UserProfile | null>(null);
  const [pakarToken, setPakarToken] = useState<string | null>(null);
  const [authLoading, setAuthLoading] = useState(true);

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loginError, setLoginError] = useState<string | null>(null);
  const [loggingIn, setLoggingIn] = useState(false);

  const [tickets, setTickets] = useState<HITLTicket[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let mounted = true;
    const saved = getPortalToken("pakar");
    if (!saved) {
      setAuthLoading(false);
      return;
    }
    getCurrentUser(saved)
      .then((profile) => {
        if (!mounted) return;
        if (profile.role === "pakar") {
          setPakarUser(profile);
          setPakarToken(saved);
        } else {
          setPortalToken("pakar", null);
        }
      })
      .catch(() => {
        setPortalToken("pakar", null);
      })
      .finally(() => {
        if (mounted) setAuthLoading(false);
      });
    return () => {
      mounted = false;
    };
  }, []);

  const isAuthorizedPakar = Boolean(pakarUser && pakarToken && pakarUser.role === "pakar");

  const reloadQueue = useCallback(async () => {
    if (!isAuthorizedPakar || !pakarToken) return;
    setLoading(true);
    setError(null);
    try {
      const items = await getHitlQueue("all", pakarToken);
      setTickets(items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal memuat antrean HITL.");
    } finally {
      setLoading(false);
    }
  }, [isAuthorizedPakar, pakarToken]);

  useEffect(() => {
    if (isAuthorizedPakar) {
      void reloadQueue();
    }
  }, [isAuthorizedPakar, reloadQueue]);

  async function handleLogin(e: FormEvent) {
    e.preventDefault();
    setLoginError(null);
    setLoggingIn(true);
    try {
      const res = await loginUser({ email: email.trim(), password });
      if (res.user.role !== "pakar") {
        await logoutUser(res.token).catch(() => undefined);
        setLoginError(
          `Akun ini berstatus ${res.user.role.toUpperCase()}. Dashboard Pakar hanya untuk akun ber-role Pakar.`
        );
      } else {
        setPortalToken("pakar", res.token);
        setPakarToken(res.token);
        setPakarUser(res.user);
        setEmail("");
        setPassword("");
      }
    } catch (err) {
      setLoginError(err instanceof Error ? err.message : "Email atau kata sandi salah.");
    } finally {
      setLoggingIn(false);
    }
  }

  async function handleLogout() {
    if (pakarToken) {
      await logoutUser(pakarToken).catch(() => undefined);
    }
    setPortalToken("pakar", null);
    setPakarToken(null);
    setPakarUser(null);
    setTickets([]);
  }

  if (authLoading) {
    return (
      <div className="min-h-screen wafiq-canvas flex items-center justify-center p-6">
        <div className="w-8 h-8 rounded-full border-2 border-brand-600 border-t-transparent animate-spin" />
      </div>
    );
  }

  if (!isAuthorizedPakar || !pakarUser || !pakarToken) {
    return (
      <div className="min-h-screen wafiq-canvas flex items-center justify-center p-4">
        <div className="w-full max-w-md rounded-3xl bg-white border border-slate-200 shadow-glass p-7">
          <div className="flex flex-col items-center text-center mb-6">
            <img
              src="/images/Biru No BG.png"
              alt="Logo WAFIQ"
              className="w-14 h-14 object-contain mb-3"
            />
            <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-brand-50 text-brand-700 text-[11px] font-bold mb-2">
              <UserCheck className="w-3.5 h-3.5" />
              Portal Verifikasi Pakar
            </span>
            <h1 className="text-xl font-bold text-ink-900">Login Dashboard Pakar</h1>
            <p className="text-xs text-ink-500 mt-1">
              Masuk dengan akun email dan kata sandi Pakar Fikih untuk memverifikasi antrean HITL.
            </p>
          </div>

          <form onSubmit={handleLogin} className="space-y-3.5">
            <div>
              <label className="block text-xs font-semibold text-ink-700 mb-1">
                Email Pakar
              </label>
              <div className="relative">
                <Mail className="w-4 h-4 text-ink-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="pakar@wafiq.ai"
                  className="w-full pl-10 pr-3.5 py-2.5 rounded-xl border border-slate-200 bg-slate-50/70 text-sm focus:bg-white focus:border-brand-500 focus:ring-2 focus:ring-brand-100 outline-none"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-ink-700 mb-1">
                Kata Sandi
              </label>
              <div className="relative">
                <Lock className="w-4 h-4 text-ink-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Masukkan kata sandi"
                  className="w-full pl-10 pr-3.5 py-2.5 rounded-xl border border-slate-200 bg-slate-50/70 text-sm focus:bg-white focus:border-brand-500 focus:ring-2 focus:ring-brand-100 outline-none"
                />
              </div>
            </div>

            {loginError && (
              <div className="rounded-xl bg-rose-50 border border-rose-200 px-3.5 py-2.5 text-xs font-medium text-rose-700">
                {loginError}
              </div>
            )}

            <button
              type="submit"
              disabled={loggingIn}
              className="w-full py-2.5 rounded-xl bg-brand-600 hover:bg-brand-700 disabled:opacity-60 text-white text-sm font-semibold transition"
            >
              {loggingIn ? "Memverifikasi..." : "Masuk ke Dashboard Pakar"}
            </button>
          </form>

          <div className="mt-5 pt-4 border-t border-slate-100 text-center text-xs">
            <Link
              href="/"
              className="inline-flex items-center gap-1 text-ink-500 hover:text-brand-600 font-medium"
            >
              <ArrowLeft className="w-3.5 h-3.5" />
              Kembali ke Chat
            </Link>
          </div>
        </div>
      </div>
    );
  }

  return (
    <PakarPortalProvider
      value={{
        pakarUser,
        pakarToken,
        tickets,
        loading,
        error,
        setError,
        reloadQueue,
      }}
    >
      <div className="h-screen w-full overflow-hidden flex flex-col bg-slate-50/50">
        {/* Fixed Headbar */}
        <PortalHeader
          title="Dashboard Pakar"
          subtitle="Verifikasi Antrean HITL"
          user={pakarUser}
          loading={loading}
          onRefresh={() => void reloadQueue()}
          onLogout={() => void handleLogout()}
        />

        {/* Fixed Menu Navigation Bar */}
        <nav className="shrink-0 bg-white border-b border-slate-200/80">
          <div className="max-w-6xl mx-auto px-4 sm:px-6 flex items-center gap-5 sm:gap-6 overflow-x-auto">
            {PAKAR_MENUS.map((item) => {
              const isActive = item.exact
                ? pathname === item.href
                : pathname?.startsWith(item.href);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`shrink-0 py-3 text-xs sm:text-[13px] font-semibold border-b-2 -mb-px transition ${
                    isActive
                      ? "border-brand-600 text-brand-700"
                      : "border-transparent text-ink-500 hover:text-ink-900"
                  }`}
                >
                  {item.label}
                </Link>
              );
            })}
          </div>
        </nav>

        {/* Scrollable Content Region */}
        <main className="flex-1 min-h-0 overflow-y-auto custom-scroll [scrollbar-gutter:stable]">
          <div className="max-w-6xl mx-auto px-4 sm:px-6 py-6">{children}</div>
        </main>
      </div>
    </PakarPortalProvider>
  );
}
