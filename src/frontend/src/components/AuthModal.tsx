"use client";

import React, { FormEvent, useState } from "react";
import { Lock, Mail, User, X } from "lucide-react";
import { useWasilah } from "@/components/WasilahProvider";

export default function AuthModal() {
  const { authModalMode, setAuthModalMode, login, register } = useWasilah();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!authModalMode) return null;

  const isRegister = authModalMode === "register";

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      if (isRegister) {
        await register(name.trim(), email.trim(), password);
      } else {
        await login(email.trim(), password);
      }
      setName("");
      setEmail("");
      setPassword("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Autentikasi gagal.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/40 backdrop-blur-sm">
      <div className="w-full max-w-md rounded-3xl bg-white border border-slate-200 shadow-2xl p-6 sm:p-7 relative view-enter">
        <button
          type="button"
          onClick={() => {
            setError(null);
            setAuthModalMode(null);
          }}
          className="absolute top-4 right-4 w-8 h-8 rounded-full flex items-center justify-center text-ink-500 hover:bg-slate-100 hover:text-ink-900 transition"
          aria-label="Tutup"
        >
          <X className="w-4 h-4" />
        </button>

        <div className="flex flex-col items-center text-center mb-6">
          <img
            src="/images/Biru No BG.png"
            alt="Logo WAFIQ"
            className="w-14 h-14 object-contain mb-3"
          />
          <h2 className="text-xl font-bold text-ink-900">
            {isRegister ? "Daftar Akun WAFIQ" : "Masuk ke WAFIQ"}
          </h2>
          <p className="text-xs text-ink-500 mt-1 max-w-xs">
            {isRegister
              ? "Simpan seluruh riwayat konsultasi fikih Anda secara permanen di database."
              : "Masuk dengan email dan kata sandi untuk menyimpan serta mengakses riwayat chat."}
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-3.5">
          {isRegister && (
            <div>
              <label className="block text-xs font-semibold text-ink-700 mb-1">
                Nama Lengkap
              </label>
              <div className="relative">
                <User className="w-4 h-4 text-ink-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  required
                  minLength={2}
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="Contoh: Ahmad Fauzi"
                  className="w-full pl-10 pr-3.5 py-2.5 rounded-xl border border-slate-200 bg-slate-50/70 text-sm text-ink-900 focus:bg-white focus:border-brand-500 focus:ring-2 focus:ring-brand-100 outline-none transition"
                />
              </div>
            </div>
          )}

          <div>
            <label className="block text-xs font-semibold text-ink-700 mb-1">Email</label>
            <div className="relative">
              <Mail className="w-4 h-4 text-ink-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="nama@email.com"
                className="w-full pl-10 pr-3.5 py-2.5 rounded-xl border border-slate-200 bg-slate-50/70 text-sm text-ink-900 focus:bg-white focus:border-brand-500 focus:ring-2 focus:ring-brand-100 outline-none transition"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-ink-700 mb-1">Kata Sandi</label>
            <div className="relative">
              <Lock className="w-4 h-4 text-ink-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
              <input
                type="password"
                required
                minLength={isRegister ? 6 : 1}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder={isRegister ? "Minimal 6 karakter" : "Masukkan kata sandi"}
                className="w-full pl-10 pr-3.5 py-2.5 rounded-xl border border-slate-200 bg-slate-50/70 text-sm text-ink-900 focus:bg-white focus:border-brand-500 focus:ring-2 focus:ring-brand-100 outline-none transition"
              />
            </div>
          </div>

          {error && (
            <div className="rounded-xl bg-rose-50 border border-rose-200 px-3.5 py-2.5 text-xs font-medium text-rose-700">
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="w-full py-2.5 rounded-xl bg-brand-600 hover:bg-brand-700 disabled:opacity-60 text-white text-sm font-semibold shadow-sm transition"
          >
            {submitting
              ? "Memproses..."
              : isRegister
              ? "Daftar Sekarang"
              : "Masuk"}
          </button>
        </form>

        <div className="mt-5 pt-4 border-t border-slate-100 text-center text-xs text-ink-500">
          {isRegister ? (
            <>
              Sudah punya akun?{" "}
              <button
                type="button"
                onClick={() => {
                  setError(null);
                  setAuthModalMode("login");
                }}
                className="font-semibold text-brand-600 hover:text-brand-700"
              >
                Masuk di sini
              </button>
            </>
          ) : (
            <>
              Belum punya akun?{" "}
              <button
                type="button"
                onClick={() => {
                  setError(null);
                  setAuthModalMode("register");
                }}
                className="font-semibold text-brand-600 hover:text-brand-700"
              >
                Daftar gratis
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
