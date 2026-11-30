"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import {
  Activity,
  ArrowLeft,
  CheckCircle2,
  ClipboardList,
  Clock,
  Database,
  Download,
  Flag,
  KeyRound,
  Lock,
  LogOut,
  RefreshCw,
  ShieldAlert,
  ThumbsUp,
  XCircle,
} from "lucide-react";
import { useWasilah } from "@/components/WasilahProvider";
import {
  AdminSystemResponse,
  AuditLogItem,
  AuditSummaryStats,
  downloadAuditExport,
  getAdminSystem,
  getAuditLogs,
  getAuditStats,
  getHitlQueue,
  HITLTicket,
  submitHitlReview,
  verifyAdminKey,
} from "@/lib/api";

const ADMIN_KEY_STORAGE = "wafiq_admin_key_v1";

type ActiveTab = "hitl" | "audit" | "system";
type AuditFilterMode =
  | "all"
  | "mismatch"
  | "accurate"
  | "unreviewed"
  | "low_confidence"
  | "abstained";

export default function ReviewerPage() {
  const { refreshPendingHitl } = useWasilah();
  const [activeTab, setActiveTab] = useState<ActiveTab>("hitl");

  // Lightweight Admin Gate State (Zero public user login required)
  const [authChecked, setAuthChecked] = useState(false);
  const [authRequired, setAuthRequired] = useState(false);
  const [unlocked, setUnlocked] = useState(false);
  const [adminKey, setAdminKey] = useState("");
  const [passInput, setPassInput] = useState("");
  const [authError, setAuthError] = useState<string | null>(null);
  const [verifyingAuth, setVerifyingAuth] = useState(false);

  // HITL Queue state
  const [tickets, setTickets] = useState<HITLTicket[]>([]);
  const [filter, setFilter] = useState<string>("all");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeTicket, setActiveTicket] = useState<string | null>(null);

  const [reviewerName, setReviewerName] = useState("Rizki Maulana (Role 1)");
  const [decision, setDecision] = useState<"verified" | "corrected" | "rejected">("verified");
  const [approvedMazhab, setApprovedMazhab] = useState("Syafi'i");
  const [approvedRef, setApprovedRef] = useState("");
  const [notes, setNotes] = useState("");
  const [submitting, setSubmitting] = useState(false);

  // Audit Log, Corpus Gaps & System Status state
  const [auditLogs, setAuditLogs] = useState<AuditLogItem[]>([]);
  const [auditStats, setAuditStats] = useState<AuditSummaryStats | null>(null);
  const [auditFilter, setAuditFilter] = useState<AuditFilterMode>("all");
  const [auditLoading, setAuditLoading] = useState(false);
  const [auditError, setAuditError] = useState<string | null>(null);
  const [exportingFmt, setExportingFmt] = useState<"jsonl" | "csv" | null>(null);
  const [expandedLogIds, setExpandedLogIds] = useState<Record<string, boolean>>({});

  const [systemInfo, setSystemInfo] = useState<AdminSystemResponse | null>(null);
  const [systemLoading, setSystemLoading] = useState(false);
  const [systemError, setSystemError] = useState<string | null>(null);

  useEffect(() => {
    let mounted = true;
    const saved =
      typeof window !== "undefined" ? sessionStorage.getItem(ADMIN_KEY_STORAGE) || "" : "";

    verifyAdminKey(saved)
      .then((res) => {
        if (!mounted) return;
        setAuthRequired(res.auth_required);
        setAdminKey(saved);
        setUnlocked(true);
        setAuthChecked(true);
      })
      .catch(() => {
        if (!mounted) return;
        if (typeof window !== "undefined") sessionStorage.removeItem(ADMIN_KEY_STORAGE);
        setAuthRequired(true);
        setUnlocked(false);
        setAuthChecked(true);
      });

    return () => {
      mounted = false;
    };
  }, []);

  async function handleAdminUnlock(e: React.FormEvent) {
    e.preventDefault();
    setVerifyingAuth(true);
    setAuthError(null);
    const trimmed = passInput.trim();
    try {
      const res = await verifyAdminKey(trimmed);
      setAuthRequired(res.auth_required);
      setAdminKey(trimmed);
      if (typeof window !== "undefined" && trimmed) {
        sessionStorage.setItem(ADMIN_KEY_STORAGE, trimmed);
      }
      setPassInput("");
      setUnlocked(true);
    } catch {
      setAuthError("Kata sandi admin tidak valid. Periksa WAFIQ_ADMIN_KEY.");
    } finally {
      setVerifyingAuth(false);
    }
  }

  function handleLockAdmin() {
    if (typeof window !== "undefined") {
      sessionStorage.removeItem(ADMIN_KEY_STORAGE);
    }
    setAdminKey("");
    setUnlocked(false);
    setTickets([]);
    setAuditLogs([]);
    setSystemInfo(null);
  }

  const loadTickets = useCallback(
    async (statusFilter: string) => {
      if (!unlocked) return;
      setLoading(true);
      setError(null);
      try {
        const data = await getHitlQueue(statusFilter, adminKey);
        setTickets(data);
      } catch (err) {
        setError(
          err instanceof Error
            ? `Gagal memuat antrean HITL (${err.message}).`
            : "Gagal memuat antrean HITL."
        );
      } finally {
        setLoading(false);
      }
    },
    [unlocked, adminKey]
  );

  const loadSystemData = useCallback(async () => {
    if (!unlocked) return;
    setSystemLoading(true);
    setSystemError(null);
    try {
      const info = await getAdminSystem(adminKey);
      setSystemInfo(info);
    } catch (err) {
      setSystemError(
        err instanceof Error
          ? `Gagal memuat status sistem (${err.message}).`
          : "Gagal memuat status sistem."
      );
    } finally {
      setSystemLoading(false);
    }
  }, [unlocked, adminKey]);

  const loadAuditData = useCallback(
    async (mode: AuditFilterMode) => {
      if (!unlocked) return;
      setAuditLoading(true);
      setAuditError(null);
      try {
        const queryParams: {
          status?: string;
          feedback?: string;
          low_confidence?: boolean;
          limit: number;
        } = { limit: 200 };
        if (mode === "mismatch" || mode === "accurate" || mode === "unreviewed") {
          queryParams.feedback = mode;
        } else if (mode === "low_confidence") {
          queryParams.low_confidence = true;
        } else if (mode === "abstained") {
          queryParams.status = "abstained_escalated";
        }

        const [statsRes, logsRes, sysRes] = await Promise.all([
          getAuditStats(adminKey),
          getAuditLogs(queryParams, adminKey),
          getAdminSystem(adminKey).catch(() => null),
        ]);
        setAuditStats(statsRes);
        setAuditLogs(logsRes);
        if (sysRes) setSystemInfo(sysRes);
      } catch (err) {
        setAuditError(
          err instanceof Error
            ? `Gagal memuat log audit jawaban (${err.message}).`
            : "Gagal memuat log audit jawaban."
        );
      } finally {
        setAuditLoading(false);
      }
    },
    [unlocked, adminKey]
  );

  useEffect(() => {
    if (unlocked) {
      void loadTickets(filter);
    }
  }, [unlocked, filter, loadTickets]);

  useEffect(() => {
    if (!unlocked) return;
    if (activeTab === "audit") {
      void loadAuditData(auditFilter);
    } else if (activeTab === "system") {
      void loadSystemData();
    }
  }, [unlocked, activeTab, auditFilter, loadAuditData, loadSystemData]);

  async function handleExport(fmt: "jsonl" | "csv") {
    setExportingFmt(fmt);
    setAuditError(null);
    try {
      await downloadAuditExport(fmt, auditFilter === "mismatch", adminKey);
    } catch (err) {
      setAuditError(
        err instanceof Error ? `Gagal mengunduh berkas (${err.message}).` : "Gagal mengunduh."
      );
    } finally {
      setExportingFmt(null);
    }
  }

  async function handleReviewSubmit(ticketId: string) {
    if (notes.trim().length < 2) {
      setError("Catatan verifikasi reviewer wajib diisi.");
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      await submitHitlReview(
        ticketId,
        {
          reviewer_name: reviewerName.trim(),
          decision,
          reviewer_notes: notes.trim(),
          approved_mazhab: approvedMazhab.trim() || undefined,
          approved_reference: approvedRef.trim() || undefined,
        },
        adminKey
      );
      setActiveTicket(null);
      setNotes("");
      setApprovedRef("");
      await Promise.all([loadTickets(filter), refreshPendingHitl(adminKey)]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal menyimpan review.");
    } finally {
      setSubmitting(false);
    }
  }

  function toggleLogExpand(logId: string) {
    setExpandedLogIds((prev) => ({ ...prev, [logId]: !prev[logId] }));
  }

  if (!authChecked) {
    return (
      <div className="flex-1 flex items-center justify-center p-6">
        <div className="glass-card rounded-[26px] p-8 max-w-sm w-full text-center text-sm text-ink-500">
          Memeriksa sesi Panel Admin WAFIQ...
        </div>
      </div>
    );
  }

  if (!unlocked) {
    return (
      <div className="flex-1 flex items-center justify-center p-4 sm:p-6">
        <div className="glass-card rounded-[28px] p-6 sm:p-8 max-w-md w-full space-y-5 view-enter">
          <div className="flex items-center gap-3">
            <div className="w-11 h-11 rounded-2xl purple-grad text-white flex items-center justify-center shadow-purple-glow shrink-0">
              <Lock className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-lg font-bold text-ink-900">Panel Admin &amp; Maintenance WAFIQ</h2>
              <p className="text-xs text-ink-500">
                Halaman internal khusus reviewer &amp; pemeliharaan korpus. Pengguna umum tetap dapat memakai WAFIQ tanpa login.
              </p>
            </div>
          </div>

          {authError && (
            <div className="rounded-2xl bg-rose-50/95 border border-rose-200 px-3.5 py-2.5 text-xs text-rose-900">
              {authError}
            </div>
          )}

          <form onSubmit={handleAdminUnlock} className="space-y-3">
            <label className="block space-y-1.5">
              <span className="text-xs font-semibold text-ink-700">Kata Sandi Admin</span>
              <div className="relative">
                <KeyRound className="w-4 h-4 text-ink-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  type="password"
                  value={passInput}
                  onChange={(e) => setPassInput(e.target.value)}
                  placeholder="Masukkan kata sandi admin WAFIQ..."
                  required
                  className="w-full rounded-2xl border border-slate-200 bg-white/95 pl-10 pr-4 py-2.5 text-sm text-ink-900 focus:outline-none focus:ring-2 focus:ring-brand-400"
                />
              </div>
            </label>
            <button
              type="submit"
              disabled={verifyingAuth}
              className="w-full purple-grad text-white rounded-2xl py-2.5 px-4 text-xs sm:text-sm font-semibold shadow-purple-glow hover:opacity-95 disabled:opacity-50 transition"
            >
              {verifyingAuth ? "Memverifikasi..." : "Masuk Panel Admin"}
            </button>
          </form>

          <div className="pt-2 border-t border-slate-200/70 text-center">
            <Link
              href="/"
              className="inline-flex items-center gap-1.5 text-xs font-semibold text-ink-500 hover:text-brand-600 transition"
            >
              <ArrowLeft className="w-3.5 h-3.5" />
              Kembali ke Halaman Publik WAFIQ
            </Link>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="flex-1 overflow-y-auto custom-scroll px-4 sm:px-8 py-6">
      <div className="max-w-5xl mx-auto space-y-5 view-enter">
        <div className="glass-card rounded-[26px] p-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <div className="flex items-start gap-3">
            <div className="w-10 h-10 rounded-2xl purple-grad text-white flex items-center justify-center shadow-sm shrink-0">
              <Lock className="w-4 h-4" />
            </div>
            <div>
              <h2 className="text-lg sm:text-xl font-bold text-ink-900">
                Panel Admin &amp; Maintenance WAFIQ
              </h2>
              <p className="text-xs sm:text-sm text-ink-500 mt-0.5">
                Ruang kerja internal terpisah untuk tinjauan <em>Tawaqquf</em>, gap korpus, ekspor data latih, dan status sistem.
              </p>
            </div>
          </div>
          <div className="flex flex-wrap items-center gap-2 shrink-0">
            <Link
              href="/"
              className="glass-btn inline-flex items-center justify-center gap-1.5 px-3.5 py-2 rounded-full text-xs font-semibold text-ink-700 hover:bg-white transition"
            >
              <ArrowLeft className="w-3.5 h-3.5" />
              Web Publik
            </Link>
            <button
              type="button"
              onClick={() => {
                if (activeTab === "hitl") void loadTickets(filter);
                else if (activeTab === "audit") void loadAuditData(auditFilter);
                else void loadSystemData();
              }}
              className="glass-btn inline-flex items-center justify-center gap-1.5 px-4 py-2 rounded-full text-xs font-semibold text-ink-900 hover:bg-white transition"
            >
              <RefreshCw className="w-3.5 h-3.5 text-brand-600" />
              Muat Ulang
            </button>
            {authRequired && (
              <button
                type="button"
                onClick={handleLockAdmin}
                className="glass-btn inline-flex items-center justify-center gap-1.5 px-3.5 py-2 rounded-full text-xs font-semibold text-rose-700 hover:bg-rose-50 transition"
              >
                <LogOut className="w-3.5 h-3.5" />
                Kunci Sesi
              </button>
            )}
          </div>
        </div>

        {/* Main 3-Tab Switcher */}
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => setActiveTab("hitl")}
            className={`inline-flex items-center gap-1.5 px-4 py-2 rounded-full text-xs font-bold transition ${
              activeTab === "hitl"
                ? "purple-grad text-white shadow-sm"
                : "glass-btn text-ink-700 hover:text-brand-600"
            }`}
          >
            <ClipboardList className="w-3.5 h-3.5" />
            Antrean HITL ({tickets.length})
          </button>
          <button
            type="button"
            onClick={() => setActiveTab("audit")}
            className={`inline-flex items-center gap-1.5 px-4 py-2 rounded-full text-xs font-bold transition ${
              activeTab === "audit"
                ? "purple-grad text-white shadow-sm"
                : "glass-btn text-ink-700 hover:text-brand-600"
            }`}
          >
            <Database className="w-3.5 h-3.5" />
            Log Audit &amp; Gap Korpus
          </button>
          <button
            type="button"
            onClick={() => setActiveTab("system")}
            className={`inline-flex items-center gap-1.5 px-4 py-2 rounded-full text-xs font-bold transition ${
              activeTab === "system"
                ? "purple-grad text-white shadow-sm"
                : "glass-btn text-ink-700 hover:text-brand-600"
            }`}
          >
            <Activity className="w-3.5 h-3.5" />
            Status Sistem
          </button>
        </div>

        {activeTab === "hitl" ? (
          <>
            <div className="flex flex-wrap gap-2">
              {[
                { id: "all", label: "Semua" },
                { id: "pending", label: "Menunggu Review" },
                { id: "verified", label: "Terverifikasi" },
                { id: "corrected", label: "Dikoreksi" },
                { id: "rejected", label: "Di Luar Ranah" },
              ].map((tab) => (
                <button
                  key={tab.id}
                  type="button"
                  onClick={() => setFilter(tab.id)}
                  className={`px-3.5 py-1.5 rounded-full text-xs font-semibold transition ${
                    filter === tab.id
                      ? "purple-grad text-white shadow-sm"
                      : "glass-btn text-ink-700 hover:text-brand-600"
                  }`}
                >
                  {tab.label}
                </button>
              ))}
            </div>

            {error && (
              <div className="bg-rose-50/95 border border-rose-200 text-rose-900 rounded-2xl p-4 text-sm">
                {error}
              </div>
            )}

            {loading ? (
              <div className="glass-card rounded-[24px] p-8 text-center text-sm text-ink-500">
                Memuat daftar tiket HITL...
              </div>
            ) : tickets.length === 0 ? (
              <div className="glass-card rounded-[24px] p-8 text-center text-sm text-ink-500">
                Belum ada tiket HITL pada filter ini. Pertanyaan di luar cakupan atau laporan
                ketidakcocokan akan otomatis masuk ke sini.
              </div>
            ) : (
              <div className="space-y-4">
                {tickets.map((ticket) => (
                  <div key={ticket.ticket_id} className="glass-card rounded-[24px] p-5 space-y-3">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-mono text-xs font-bold px-2.5 py-0.5 rounded-full bg-brand-50 text-brand-600 border border-brand-100">
                          {ticket.ticket_id}
                        </span>
                        <span
                          className={`text-xs font-semibold px-2.5 py-0.5 rounded-full ${
                            ticket.priority === "high"
                              ? "bg-rose-100 text-rose-800"
                              : "bg-amber-100 text-amber-800"
                          }`}
                        >
                          Prioritas: {ticket.priority}
                        </span>
                        <span className="inline-flex items-center gap-1 text-xs font-medium px-2.5 py-0.5 rounded-full bg-slate-100 text-ink-700">
                          {ticket.status === "pending" ? (
                            <Clock className="w-3 h-3" />
                          ) : ticket.status === "rejected" ? (
                            <XCircle className="w-3 h-3 text-rose-600" />
                          ) : (
                            <CheckCircle2 className="w-3 h-3 text-emerald-600" />
                          )}
                          {ticket.status}
                        </span>
                      </div>
                      <span className="text-xs text-ink-500">
                        Skor Retrieval:{" "}
                        <strong className="text-ink-900">
                          {(ticket.confidence_score * 100).toFixed(0)}%
                        </strong>{" "}
                        | Filter: <strong className="text-ink-900">{ticket.mazhab_filter}</strong>
                      </span>
                    </div>

                    <div>
                      <p className="text-xs font-medium text-ink-500 mb-0.5">
                        Pertanyaan Pengguna:
                      </p>
                      <p className="text-sm font-bold text-ink-900">{ticket.query}</p>
                    </div>

                    <div className="flex flex-wrap items-center gap-2 text-xs">
                      <span className="text-ink-500 flex items-center gap-1">
                        <ShieldAlert className="w-3.5 h-3.5 text-amber-700" />
                        Alasan Eskalasi:
                      </span>
                      {ticket.reasons.map((r) => (
                        <span
                          key={r}
                          className="font-mono text-[11px] px-2 py-0.5 rounded-md bg-amber-50 text-amber-900 border border-amber-200"
                        >
                          {r}
                        </span>
                      ))}
                    </div>

                    {ticket.draft_answer && (
                      <div className="rounded-2xl bg-slate-50/90 border border-slate-100 p-3 text-xs text-ink-700 whitespace-pre-line">
                        <p className="text-[11px] font-bold text-ink-500 mb-1">
                          Cuplikan Jawaban Sistem:
                        </p>
                        <p className="line-clamp-4">{ticket.draft_answer}</p>
                      </div>
                    )}

                    {ticket.reviewer_notes && (
                      <div className="bg-emerald-50/90 border border-emerald-200 rounded-2xl p-3.5 text-xs text-emerald-950 space-y-1">
                        <p>
                          <strong>Reviewer:</strong> {ticket.reviewer_name} ({ticket.status})
                        </p>
                        <p>
                          <strong>Catatan:</strong> {ticket.reviewer_notes}
                        </p>
                        {ticket.approved_reference && (
                          <p>
                            <strong>Rujukan Disetujui ({ticket.approved_mazhab || "-"}):</strong>{" "}
                            {ticket.approved_reference}
                          </p>
                        )}
                      </div>
                    )}

                    {activeTicket === ticket.ticket_id ? (
                      <div className="pt-3 border-t border-slate-100 space-y-3 bg-white/75 p-4 rounded-2xl">
                        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                          <div>
                            <label className="block text-xs font-semibold text-ink-700 mb-1">
                              Nama Reviewer
                            </label>
                            <input
                              type="text"
                              value={reviewerName}
                              onChange={(e) => setReviewerName(e.target.value)}
                              className="w-full rounded-xl border border-slate-200 px-3 py-1.5 text-sm bg-white"
                            />
                          </div>
                          <div>
                            <label className="block text-xs font-semibold text-ink-700 mb-1">
                              Keputusan Review
                            </label>
                            <select
                              value={decision}
                              onChange={(e) =>
                                setDecision(
                                  e.target.value as "verified" | "corrected" | "rejected"
                                )
                              }
                              className="w-full rounded-xl border border-slate-200 px-3 py-1.5 text-sm bg-white"
                            >
                              <option value="verified">verified (Sesuai Rujukan)</option>
                              <option value="corrected">corrected (Koreksi Pakar)</option>
                              <option value="rejected">rejected (Di Luar Ranah Fikih)</option>
                            </select>
                          </div>
                          <div>
                            <label className="block text-xs font-semibold text-ink-700 mb-1">
                              Mazhab Rujukan
                            </label>
                            <input
                              type="text"
                              value={approvedMazhab}
                              onChange={(e) => setApprovedMazhab(e.target.value)}
                              className="w-full rounded-xl border border-slate-200 px-3 py-1.5 text-sm bg-white"
                            />
                          </div>
                        </div>

                        <div>
                          <label className="block text-xs font-semibold text-ink-700 mb-1">
                            Kitab / Fatwa Rujukan Resmi (Opsional)
                          </label>
                          <input
                            type="text"
                            value={approvedRef}
                            onChange={(e) => setApprovedRef(e.target.value)}
                            placeholder="Misal: Matan Safinatun Najah Fasal Syarat Sah Shalat"
                            className="w-full rounded-xl border border-slate-200 px-3 py-1.5 text-sm bg-white"
                          />
                        </div>

                        <div>
                          <label className="block text-xs font-semibold text-ink-700 mb-1">
                            Catatan Verifikasi Pakar / Role 1
                          </label>
                          <textarea
                            rows={2}
                            value={notes}
                            onChange={(e) => setNotes(e.target.value)}
                            placeholder="Tuliskan hasil verifikasi terhadap kitab atau fatwa asli..."
                            className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm bg-white"
                          />
                        </div>

                        <div className="flex items-center gap-2">
                          <button
                            type="button"
                            disabled={submitting}
                            onClick={() => void handleReviewSubmit(ticket.ticket_id)}
                            className="purple-grad text-white px-4 py-2 rounded-full text-xs font-semibold shadow-sm disabled:opacity-60"
                          >
                            {submitting ? "Menyimpan..." : "Simpan Keputusan Review"}
                          </button>
                          <button
                            type="button"
                            onClick={() => setActiveTicket(null)}
                            className="px-4 py-2 rounded-full border border-slate-200 bg-white text-xs font-medium text-ink-700"
                          >
                            Batal
                          </button>
                        </div>
                      </div>
                    ) : (
                      <div>
                        <button
                          type="button"
                          onClick={() => {
                            setActiveTicket(ticket.ticket_id);
                            setNotes(ticket.reviewer_notes || "");
                            setApprovedMazhab(ticket.approved_mazhab || ticket.mazhab_filter);
                            setApprovedRef(ticket.approved_reference || "");
                          }}
                          className="purple-grad text-white px-4 py-1.5 rounded-full text-xs font-semibold shadow-sm hover:opacity-95 transition"
                        >
                          {ticket.status === "pending"
                            ? "Tinjau & Beri Keputusan"
                            : "Ubah Review"}
                        </button>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </>
        ) : activeTab === "audit" ? (
          <div className="space-y-4">
            {/* Summary Cards */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
              <div className="glass-card rounded-[20px] p-4">
                <p className="text-[11px] font-semibold text-ink-500">Total Log Jawaban</p>
                <p className="text-2xl font-bold text-ink-900 mt-1">
                  {auditStats?.total_logs ?? 0}
                </p>
              </div>
              <div className="glass-card rounded-[20px] p-4">
                <p className="text-[11px] font-semibold text-emerald-700">Tercatat Sesuai</p>
                <p className="text-2xl font-bold text-emerald-700 mt-1">
                  {auditStats?.accurate_count ?? 0}
                </p>
              </div>
              <div className="glass-card rounded-[20px] p-4">
                <p className="text-[11px] font-semibold text-rose-700">Tidak Sesuai</p>
                <p className="text-2xl font-bold text-rose-700 mt-1">
                  {auditStats?.mismatch_count ?? 0}
                </p>
              </div>
              <div className="glass-card rounded-[20px] p-4">
                <p className="text-[11px] font-semibold text-amber-700">Skor Rendah (&lt;65%)</p>
                <p className="text-2xl font-bold text-amber-700 mt-1">
                  {auditStats?.low_confidence_count ?? 0}
                </p>
              </div>
            </div>

            {systemInfo && systemInfo.top_gaps.length > 0 && (
              <div className="glass-card rounded-[22px] p-4 space-y-2.5">
                <h3 className="text-xs font-bold uppercase tracking-wider text-ink-600">
                  Topik Gap Korpus Teratas (Butuh Penambahan Fasal / Sinonim)
                </h3>
                <div className="flex flex-wrap gap-2">
                  {systemInfo.top_gaps.map((gap) => (
                    <div
                      key={gap.query}
                      className="rounded-xl bg-amber-50/90 border border-amber-200 px-3 py-1.5 text-xs text-amber-950 flex items-center gap-2"
                    >
                      <span className="font-semibold">{gap.query}</span>
                      <span className="text-[10.5px] font-mono bg-white/80 px-1.5 py-0.5 rounded-md">
                        {gap.hits}x | {Math.round(gap.avg_confidence * 100)}%
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Filter & Authenticated Export Controls */}
            <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
              <div className="flex flex-wrap gap-1.5">
                {[
                  { id: "all", label: "Semua" },
                  { id: "mismatch", label: "Tidak Sesuai" },
                  { id: "accurate", label: "Sesuai" },
                  { id: "unreviewed", label: "Belum Dinilai" },
                  { id: "low_confidence", label: "Skor Rendah (<65%)" },
                  { id: "abstained", label: "Tawaqquf" },
                ].map((opt) => (
                  <button
                    key={opt.id}
                    type="button"
                    onClick={() => setAuditFilter(opt.id as AuditFilterMode)}
                    className={`px-3 py-1.5 rounded-full text-xs font-semibold transition ${
                      auditFilter === opt.id
                        ? "purple-grad text-white shadow-sm"
                        : "glass-btn text-ink-700 hover:text-brand-600"
                    }`}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>

              <div className="flex flex-wrap items-center gap-2 shrink-0">
                <button
                  type="button"
                  disabled={exportingFmt !== null}
                  onClick={() => void handleExport("jsonl")}
                  className="glass-btn inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full text-xs font-semibold text-brand-600 hover:bg-white disabled:opacity-50 transition"
                >
                  <Download className="w-3.5 h-3.5" />
                  {exportingFmt === "jsonl" ? "Mengunduh..." : "Unduh JSONL"}
                </button>
                <button
                  type="button"
                  disabled={exportingFmt !== null}
                  onClick={() => void handleExport("csv")}
                  className="glass-btn inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full text-xs font-semibold text-ink-700 hover:bg-white disabled:opacity-50 transition"
                >
                  <Download className="w-3.5 h-3.5" />
                  {exportingFmt === "csv" ? "Mengunduh..." : "Unduh CSV"}
                </button>
              </div>
            </div>

            {auditError && (
              <div className="bg-rose-50/95 border border-rose-200 text-rose-900 rounded-2xl p-4 text-sm">
                {auditError}
              </div>
            )}

            {auditLoading ? (
              <div className="glass-card rounded-[24px] p-8 text-center text-sm text-ink-500">
                Memuat log audit perintah dan jawaban...
              </div>
            ) : auditLogs.length === 0 ? (
              <div className="glass-card rounded-[24px] p-8 text-center text-sm text-ink-500">
                Belum ada catatan log audit pada filter ini.
              </div>
            ) : (
              <div className="space-y-3.5">
                {auditLogs.map((log) => {
                  const isExpanded = Boolean(expandedLogIds[log.log_id]);
                  return (
                    <div key={log.log_id} className="glass-card rounded-[22px] p-4 sm:p-5 space-y-2.5">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <span className="font-mono text-[11px] font-bold px-2 py-0.5 rounded-md bg-brand-50 text-brand-600 border border-brand-100">
                            {log.request_id}
                          </span>
                          <span
                            className={`text-[11px] font-semibold px-2.5 py-0.5 rounded-full ${
                              log.status === "grounded"
                                ? "bg-emerald-50 text-emerald-700"
                                : log.status === "abstained_escalated"
                                ? "bg-amber-50 text-amber-800"
                                : "bg-slate-100 text-ink-700"
                            }`}
                          >
                            {log.status}
                          </span>
                          {log.user_feedback === "accurate" && (
                            <span className="inline-flex items-center gap-1 text-[11px] font-semibold px-2.5 py-0.5 rounded-full bg-emerald-100 text-emerald-800">
                              <ThumbsUp className="w-3 h-3" />
                              Sesuai
                            </span>
                          )}
                          {log.user_feedback === "mismatch" && (
                            <span className="inline-flex items-center gap-1 text-[11px] font-semibold px-2.5 py-0.5 rounded-full bg-rose-100 text-rose-800">
                              <Flag className="w-3 h-3" />
                              Tidak Sesuai
                            </span>
                          )}
                          {!log.user_feedback && (
                            <span className="text-[11px] px-2.5 py-0.5 rounded-full bg-slate-100 text-ink-500">
                              Belum Dinilai
                            </span>
                          )}
                        </div>
                        <span className="text-xs text-ink-500">
                          Relevansi:{" "}
                          <strong className="text-ink-900">
                            {(log.confidence_score * 100).toFixed(0)}%
                          </strong>{" "}
                          | Mode: <strong className="text-ink-700">{log.generation_mode}</strong>
                        </span>
                      </div>

                      <div>
                        <p className="text-xs font-medium text-ink-500">Perintah Pengguna:</p>
                        <p className="text-sm font-bold text-ink-900">{log.query}</p>
                      </div>

                      <div className="flex flex-wrap items-center gap-2 text-[11px] text-ink-500">
                        <span>
                          Filter:{" "}
                          <strong className="text-ink-700">
                            {log.effective_mazhab_filter || log.mazhab_filter}
                          </strong>
                        </span>
                        {log.cited_doc_ids.length > 0 && (
                          <span className="flex flex-wrap items-center gap-1">
                            | Sitasi:
                            {log.cited_doc_ids.map((cid) => (
                              <span
                                key={cid}
                                className="font-mono px-1.5 py-0.5 rounded bg-brand-50 text-brand-600 border border-brand-100"
                              >
                                {cid}
                              </span>
                            ))}
                          </span>
                        )}
                        {log.hitl_ticket_id && (
                          <span className="font-mono px-2 py-0.5 rounded-full bg-amber-50 text-amber-800 border border-amber-200">
                            Tiket: {log.hitl_ticket_id}
                          </span>
                        )}
                      </div>

                      {log.normalized_tokens.length > 0 && (
                        <div className="flex flex-wrap items-center gap-1 text-[11px] text-ink-500">
                          <span>Pemahaman kueri:</span>
                          {log.normalized_tokens.map((tok, i) => (
                            <span
                              key={`${tok}-${i}`}
                              className="px-2 py-0.5 rounded-full bg-white/80 border border-slate-200 text-ink-700"
                            >
                              {tok}
                            </span>
                          ))}
                        </div>
                      )}

                      {log.feedback_notes && (
                        <div className="rounded-xl bg-rose-50/85 border border-rose-200 px-3 py-2 text-xs text-rose-900">
                          <strong>Catatan Ketidaksesuaian:</strong> {log.feedback_notes}
                        </div>
                      )}

                      {log.answer_text && (
                        <div>
                          <button
                            type="button"
                            onClick={() => toggleLogExpand(log.log_id)}
                            className="text-xs font-semibold text-brand-600 hover:underline"
                          >
                            {isExpanded ? "Sembunyikan Jawaban" : "Lihat Jawaban Lengkap"}
                          </button>
                          {isExpanded && (
                            <div className="mt-2 rounded-2xl bg-slate-50/90 border border-slate-100 p-3 text-xs text-ink-700 whitespace-pre-line leading-relaxed">
                              {log.answer_text}
                            </div>
                          )}
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        ) : (
          <div className="space-y-4">
            {systemError && (
              <div className="bg-rose-50/95 border border-rose-200 text-rose-900 rounded-2xl p-4 text-sm">
                {systemError}
              </div>
            )}
            {systemLoading ? (
              <div className="glass-card rounded-[24px] p-8 text-center text-sm text-ink-500">
                Memuat telemetri sistem WAFIQ...
              </div>
            ) : systemInfo ? (
              <>
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                  <div className="glass-card rounded-[22px] p-4 space-y-1">
                    <p className="text-[11px] font-semibold text-ink-500">Total Korpus Terkurasi</p>
                    <p className="text-2xl font-bold text-ink-900">
                      {systemInfo.corpus.total_documents}
                    </p>
                    <p className="text-[11.5px] text-ink-600">
                      Syafi&apos;i: {systemInfo.corpus.by_mazhab["Syafi'i"] ?? 0} | Fatwa MUI:{" "}
                      {systemInfo.corpus.by_mazhab["Fatwa MUI"] ?? 0}
                    </p>
                  </div>
                  <div className="glass-card rounded-[22px] p-4 space-y-1">
                    <p className="text-[11px] font-semibold text-ink-500">Basis Data Penyimpanan</p>
                    <p className="text-base font-bold text-ink-900">{systemInfo.database_backend}</p>
                    <p className="text-[11.5px] text-ink-600">
                      Kunci Admin: {systemInfo.auth_required ? "Aktif (Terkunci)" : "Mode Lokal"}
                    </p>
                  </div>
                  <div className="glass-card rounded-[22px] p-4 space-y-1">
                    <p className="text-[11px] font-semibold text-ink-500">Mesin Sintesis Jawaban</p>
                    <p className="text-base font-bold text-ink-900">{systemInfo.llm_provider}</p>
                    <p className="text-[11.5px] text-ink-600">
                      Hybrid BM25 + Dense Vector + Ethics Core
                    </p>
                  </div>
                </div>

                <div className="glass-card rounded-[24px] p-5 space-y-2.5 text-xs sm:text-sm text-ink-700">
                  <h3 className="font-bold text-ink-900">Panduan Maintenance Berkala WAFIQ</h3>
                  <ul className="list-disc pl-5 space-y-1.5 leading-relaxed">
                    <li>
                      Pantau tab <strong>Antrean HITL</strong> dan <strong>Gap Korpus</strong> untuk
                      melihat pertanyaan nyata yang belum terjangkau kitab atau fatwa MUI.
                    </li>
                    <li>
                      Tambahkan sinonim, singkatan WA, atau ejaan baru di{" "}
                      <code>query_normalizer.py</code>, lalu perluas fasal/fatwa di{" "}
                      <code>scripts/ingest_kitab_mui_corpus.py</code> bila sumber resminya sudah tersedia.
                    </li>
                    <li>
                      Unduh dataset <strong>JSONL/CSV</strong> di tab Audit untuk evaluasi akurasi
                      benchmark <code>experiments/run_eval.py</code> sebelum redeploy.
                    </li>
                  </ul>
                </div>
              </>
            ) : null}
          </div>
        )}
      </div>
    </div>
  );
}
