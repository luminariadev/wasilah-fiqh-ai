"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import React, { FormEvent, useEffect, useState } from "react";
import { Activity, ArrowLeft, ClipboardList, Lock, Mail, ShieldCheck, Users } from "lucide-react";
import { AdminPortalProvider } from "@/components/AdminPortalContext";
import PortalHeader from "@/components/PortalHeader";
import {
  getCurrentUser,
  getPortalToken,
  loginUser,
  logoutUser,
  setPortalToken,
  UserProfile,
} from "@/lib/api";

const ADMIN_MENUS = [
  { href: "/admin", label: "Manajemen Akun", icon: Users, exact: true },
  { href: "/admin/audit", label: "Log Audit & Ekspor", icon: ClipboardList, exact: false },
  { href: "/admin/sistem", label: "Status Sistem", icon: Activity, exact: false },
];

export default function AdminLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const [adminUser, setAdminUser] = useState<UserProfile | null>(null);
  const [adminToken, setAdminToken] = useState<string | null>(null);
  const [authLoading, setAuthLoading] = useState(true);

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loginError, setLoginError] = useState<string | null>(null);
  const [loggingIn, setLoggingIn] = useState(false);

  const [refreshTick, setRefreshTick] = useState(0);
  const [isRefreshing, setIsRefreshing] = useState(false);

  useEffect(() => {
    let mounted = true;
    const saved = getPortalToken("admin");
    if (!saved) {
      setAuthLoading(false);
      return;
    }
    getCurrentUser(saved)
      .then((profile) => {
        if (!mounted) return;
        if (profile.role === "admin") {
          setAdminUser(profile);
          setAdminToken(saved);
        } else {
          setPortalToken("admin", null);
        }
      })
      .catch(() => {
        setPortalToken("admin", null);
      })
      .finally(() => {
        if (mounted) setAuthLoading(false);
      });
    return () => {
      mounted = false;
    };
  }, []);

  async function handleLogin(e: FormEvent) {
    e.preventDefault();
    setLoginError(null);
    setLoggingIn(true);
    try {
      const res = await loginUser({ email: email.trim(), password });
      if (res.user.role !== "admin") {
        await logoutUser(res.token).catch(() => undefined);
        setLoginError(
          `Akun ini berstatus ${res.user.role.toUpperCase()}. Dashboard Admin hanya untuk Administrator.`
        );
      } else {
        setPortalToken("admin", res.token);
        setAdminToken(res.token);
        setAdminUser(res.user);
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
    if (adminToken) {
      await logoutUser(adminToken).catch(() => undefined);
    }
    setPortalToken("admin", null);
    setAdminToken(null);
    setAdminUser(null);
  }

  if (authLoading) {
    return (
      <div className="min-h-screen wafiq-canvas flex items-center justify-center p-6">
        <div className="w-8 h-8 rounded-full border-2 border-brand-600 border-t-transparent animate-spin" />
      </div>
    );
  }

  if (!adminUser || !adminToken || adminUser.role !== "admin") {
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
              <ShieldCheck className="w-3.5 h-3.5" />
              Portal Administrator WAFIQ
            </span>
            <h1 className="text-xl font-bold text-ink-900">Login Dashboard Admin</h1>
            <p className="text-xs text-ink-500 mt-1">
              Masuk dengan email dan kata sandi Administrator untuk mengelola akun dan status sistem.
            </p>
          </div>

          <form onSubmit={handleLogin} className="space-y-3.5">
            <div>
              <label className="block text-xs font-semibold text-ink-700 mb-1">
                Email Administrator
              </label>
              <div className="relative">
                <Mail className="w-4 h-4 text-ink-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="admin@wafiq.ai"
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
              {loggingIn ? "Memverifikasi..." : "Masuk ke Dashboard Admin"}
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
    <AdminPortalProvider
      value={{
        adminUser,
        adminToken,
        setAdminUser,
        refreshTick,
        isRefreshing,
        setIsRefreshing,
      }}
    >
      <div className="h-screen w-full overflow-hidden flex flex-col bg-slate-50/50">
        {/* Fixed Headbar */}
        <PortalHeader
          title="Dashboard Admin"
          subtitle="Manajemen Akun & Status Sistem"
          user={adminUser}
          loading={isRefreshing}
          onRefresh={() => setRefreshTick((v) => v + 1)}
          onLogout={() => void handleLogout()}
        />

        {/* Fixed Menu Navigation Bar */}
        <nav className="shrink-0 bg-white border-b border-slate-200/80">
          <div className="max-w-6xl mx-auto px-4 sm:px-6 flex items-center gap-6">
            {ADMIN_MENUS.map((item) => {
              const Icon = item.icon;
              const isActive = item.exact
                ? pathname === item.href
                : pathname?.startsWith(item.href);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`inline-flex items-center gap-2 py-3 text-xs sm:text-[13px] font-semibold border-b-2 -mb-px transition ${
                    isActive
                      ? "border-brand-600 text-brand-700"
                      : "border-transparent text-ink-500 hover:text-ink-900"
                  }`}
                >
                  <Icon className="w-4 h-4" />
                  <span>{item.label}</span>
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
    </AdminPortalProvider>
  );
}
