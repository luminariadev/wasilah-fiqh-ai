"use client";

import { useCallback, useEffect, useState } from "react";
import {
  CheckCircle2,
  ClipboardList,
  Clock,
  Database,
  Download,
  Flag,
  RefreshCw,
  ShieldAlert,
  ThumbsUp,
  XCircle,
} from "lucide-react";
import { useWasilah } from "@/components/WasilahProvider";
import {
  AuditLogItem,
  AuditSummaryStats,
  getAuditExportUrl,
  getAuditLogs,
  getAuditStats,
  getHitlQueue,
  HITLTicket,
  submitHitlReview,
} from "@/lib/api";

type ActiveTab = "hitl" | "audit";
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

  // Audit Log & Training Dataset state
  const [auditLogs, setAuditLogs] = useState<AuditLogItem[]>([]);
  const [auditStats, setAuditStats] = useState<AuditSummaryStats | null>(null);
  const [auditFilter, setAuditFilter] = useState<AuditFilterMode>("all");
  const [auditLoading, setAuditLoading] = useState(false);
  const [auditError, setAuditError] = useState<string | null>(null);
  const [expandedLogIds, setExpandedLogIds] = useState<Record<string, boolean>>({});

  const loadTickets = useCallback(async (statusFilter: string) => {
    setLoading(true);
    setError(null);
    try {
      const data = await getHitlQueue(statusFilter);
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
  }, []);

  const loadAuditData = useCallback(async (mode: AuditFilterMode) => {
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

      const [statsRes, logsRes] = await Promise.all([
        getAuditStats(),
        getAuditLogs(queryParams),
      ]);
      setAuditStats(statsRes);
      setAuditLogs(logsRes);
    } catch (err) {
      setAuditError(
        err instanceof Error
          ? `Gagal memuat log audit jawaban (${err.message}).`
          : "Gagal memuat log audit jawaban."
      );
    } finally {
      setAuditLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadTickets(filter);
  }, [filter, loadTickets]);

  useEffect(() => {
    if (activeTab === "audit") {
      void loadAuditData(auditFilter);
    }
  }, [activeTab, auditFilter, loadAuditData]);

  async function handleReviewSubmit(ticketId: string) {
    if (notes.trim().length < 2) {
      setError("Catatan verifikasi reviewer wajib diisi.");
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      await submitHitlReview(ticketId, {
        reviewer_name: reviewerName.trim(),
        decision,
        reviewer_notes: notes.trim(),
        approved_mazhab: approvedMazhab.trim() || undefined,
        approved_reference: approvedRef.trim() || undefined,
      });
      setActiveTicket(null);
      setNotes("");
      setApprovedRef("");
      await Promise.all([loadTickets(filter), refreshPendingHitl()]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal menyimpan review.");
    } finally {
      setSubmitting(false);
    }
  }

  function toggleLogExpand(logId: string) {
    setExpandedLogIds((prev) => ({ ...prev, [logId]: !prev[logId] }));
  }

  return (
    <div className="flex-1 overflow-y-auto custom-scroll px-4 sm:px-6 py-5">
      <div className="max-w-4xl mx-auto space-y-5 view-enter">
        <div className="glass-card rounded-[26px] p-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <div>
            <h2 className="text-lg sm:text-xl font-bold text-ink-900">
              Dashboard Reviewer HITL &amp; Audit Data Latih
            </h2>
            <p className="text-xs sm:text-sm text-ink-500 mt-0.5">
              Pantau tiket <em>Tawaqquf</em>, laporan ketidakcocokan pengguna, serta riwayat seluruh
              perintah dan jawaban untuk evaluasi serta pelatihan data.
            </p>
          </div>
          <button
            type="button"
            onClick={() =>
              activeTab === "hitl" ? void loadTickets(filter) : void loadAuditData(auditFilter)
            }
            className="glass-btn inline-flex items-center justify-center gap-1.5 px-4 py-2 rounded-full text-xs font-semibold text-ink-900 hover:bg-white transition shrink-0"
          >
            <RefreshCw className="w-3.5 h-3.5 text-brand-600" />
            Muat Ulang
          </button>
        </div>

        {/* Main View Switcher */}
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
            Log Audit &amp; Data Latih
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
        ) : (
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

            {/* Filter & Export Controls */}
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
                <a
                  href={getAuditExportUrl("jsonl", auditFilter === "mismatch")}
                  download
                  className="glass-btn inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full text-xs font-semibold text-brand-600 hover:bg-white transition"
                >
                  <Download className="w-3.5 h-3.5" />
                  Unduh JSONL
                </a>
                <a
                  href={getAuditExportUrl("csv", auditFilter === "mismatch")}
                  download
                  className="glass-btn inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full text-xs font-semibold text-ink-700 hover:bg-white transition"
                >
                  <Download className="w-3.5 h-3.5" />
                  Unduh CSV
                </a>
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
        )}
      </div>
    </div>
  );
}
