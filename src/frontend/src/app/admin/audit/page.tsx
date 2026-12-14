"use client";

import { useCallback, useEffect, useState } from "react";
import { Download, Flag, ThumbsUp, X } from "lucide-react";
import { useAdminPortal } from "@/components/AdminPortalContext";
import {
  AdminSystemResponse,
  AuditLogItem,
  AuditSummaryStats,
  downloadAuditExport,
  getAdminSystem,
  getAuditLogs,
  getAuditStats,
} from "@/lib/api";

type AuditFilterMode =
  | "all"
  | "mismatch"
  | "accurate"
  | "unreviewed"
  | "low_confidence"
  | "abstained";

export default function AdminAuditPage() {
  const { adminToken, refreshTick, setIsRefreshing } = useAdminPortal();
  const [filterMode, setFilterMode] = useState<AuditFilterMode>("all");
  const [logs, setLogs] = useState<AuditLogItem[]>([]);
  const [stats, setStats] = useState<AuditSummaryStats | null>(null);
  const [systemInfo, setSystemInfo] = useState<AdminSystemResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [exportingFmt, setExportingFmt] = useState<"jsonl" | "csv" | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [expandedIds, setExpandedIds] = useState<Record<string, boolean>>({});

  const loadAudit = useCallback(async () => {
    setIsRefreshing(true);
    setLoading(true);
    setError(null);
    try {
      const params: {
        status?: string;
        feedback?: string;
        low_confidence?: boolean;
        limit?: number;
      } = { limit: 200 };
      if (filterMode === "mismatch" || filterMode === "accurate" || filterMode === "unreviewed") {
        params.feedback = filterMode;
      } else if (filterMode === "low_confidence") {
        params.low_confidence = true;
      } else if (filterMode === "abstained") {
        params.status = "abstained_escalated";
      }

      const [logRows, summary, sys] = await Promise.all([
        getAuditLogs(params, adminToken),
        getAuditStats(adminToken),
        getAdminSystem(adminToken),
      ]);
      setLogs(logRows);
      setStats(summary);
      setSystemInfo(sys);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal memuat log audit.");
    } finally {
      setLoading(false);
      setIsRefreshing(false);
    }
  }, [adminToken, filterMode, setIsRefreshing]);

  useEffect(() => {
    void loadAudit();
  }, [loadAudit, refreshTick]);

  async function handleExport(fmt: "jsonl" | "csv") {
    setExportingFmt(fmt);
    setError(null);
    try {
      await downloadAuditExport(fmt, filterMode === "mismatch", adminToken);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal mengunduh dataset audit.");
    } finally {
      setExportingFmt(null);
    }
  }

  return (
    <div className="space-y-4">
      {error && (
        <div className="rounded-xl bg-rose-50 border border-rose-200 px-4 py-2.5 text-xs font-medium text-rose-700 flex items-center justify-between gap-2">
          <span>{error}</span>
          <button type="button" onClick={() => setError(null)}>
            <X className="w-3.5 h-3.5" />
          </button>
        </div>
      )}

      {/* Ringkasan Statistik */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <div className="rounded-2xl bg-white border border-slate-200 p-4">
          <p className="text-[11px] font-semibold text-ink-500">Total Log Jawaban</p>
          <p className="text-2xl font-bold text-ink-900 mt-1 tabular-nums">
            {stats?.total_logs ?? 0}
          </p>
        </div>
        <div className="rounded-2xl bg-white border border-slate-200 p-4">
          <p className="text-[11px] font-semibold text-emerald-700">Tercatat Sesuai</p>
          <p className="text-2xl font-bold text-emerald-700 mt-1 tabular-nums">
            {stats?.accurate_count ?? 0}
          </p>
        </div>
        <div className="rounded-2xl bg-white border border-slate-200 p-4">
          <p className="text-[11px] font-semibold text-rose-700">Tidak Sesuai</p>
          <p className="text-2xl font-bold text-rose-700 mt-1 tabular-nums">
            {stats?.mismatch_count ?? 0}
          </p>
        </div>
        <div className="rounded-2xl bg-white border border-slate-200 p-4">
          <p className="text-[11px] font-semibold text-amber-700">Skor Rendah (&lt;65%)</p>
          <p className="text-2xl font-bold text-amber-700 mt-1 tabular-nums">
            {stats?.low_confidence_count ?? 0}
          </p>
        </div>
      </div>

      {/* Gap Korpus Teratas */}
      {systemInfo && systemInfo.top_gaps.length > 0 && (
        <div className="rounded-2xl bg-white border border-slate-200 p-4 space-y-2.5">
          <h2 className="text-xs font-bold uppercase tracking-wider text-ink-600">
            Topik Gap Korpus Teratas (Butuh Penambahan Fasal / Sinonim)
          </h2>
          <div className="flex flex-wrap gap-2">
            {systemInfo.top_gaps.map((gap) => (
              <div
                key={gap.query}
                className="rounded-xl bg-amber-50/90 border border-amber-200 px-3 py-1.5 text-xs text-amber-950 flex items-center gap-2"
              >
                <span className="font-semibold">{gap.query}</span>
                <span className="text-[10.5px] font-mono bg-white px-1.5 py-0.5 rounded-md border border-amber-200">
                  {gap.hits}x | {Math.round(gap.avg_confidence * 100)}%
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Filter & Ekspor */}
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
              onClick={() => setFilterMode(opt.id as AuditFilterMode)}
              className={`px-3 py-1.5 rounded-xl text-xs font-semibold transition ${
                filterMode === opt.id
                  ? "blue-grad text-white shadow-sm"
                  : "bg-white border border-slate-200 text-ink-700 hover:bg-slate-50"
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
            className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl text-xs font-semibold bg-white border border-slate-200 text-brand-700 hover:bg-brand-50 disabled:opacity-50 transition"
          >
            <Download className="w-3.5 h-3.5" />
            {exportingFmt === "jsonl" ? "Mengunduh..." : "Unduh JSONL"}
          </button>
          <button
            type="button"
            disabled={exportingFmt !== null}
            onClick={() => void handleExport("csv")}
            className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl text-xs font-semibold bg-white border border-slate-200 text-ink-700 hover:bg-slate-50 disabled:opacity-50 transition"
          >
            <Download className="w-3.5 h-3.5" />
            {exportingFmt === "csv" ? "Mengunduh..." : "Unduh CSV"}
          </button>
        </div>
      </div>

      {/* Daftar Log Audit */}
      {loading ? (
        <div className="space-y-3">
          <div className="h-28 rounded-2xl bg-slate-100 animate-pulse" />
          <div className="h-28 rounded-2xl bg-slate-100 animate-pulse" />
        </div>
      ) : logs.length === 0 ? (
        <div className="rounded-2xl bg-white border border-slate-200 p-8 text-center text-sm text-ink-500">
          Belum ada catatan log audit pada filter ini.
        </div>
      ) : (
        <div className="space-y-3">
          {logs.map((log) => {
            const isExpanded = Boolean(expandedIds[log.log_id]);
            return (
              <div
                key={log.log_id}
                className="rounded-2xl bg-white border border-slate-200 p-4 sm:p-5 space-y-2.5"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="font-mono text-[11px] font-bold px-2 py-0.5 rounded-md bg-brand-50 text-brand-700 border border-brand-100">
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
                    <strong className="text-ink-900 tabular-nums">
                      {(log.confidence_score * 100).toFixed(0)}%
                    </strong>{" "}
                    | Mode: <strong className="text-ink-700">{log.generation_mode}</strong>
                  </span>
                </div>

                <div>
                  <p className="text-xs font-medium text-ink-500">Pertanyaan Pengguna:</p>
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
                          className="font-mono px-1.5 py-0.5 rounded bg-brand-50 text-brand-700 border border-brand-100"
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
                        className="px-2 py-0.5 rounded-full bg-slate-50 border border-slate-200 text-ink-700"
                      >
                        {tok}
                      </span>
                    ))}
                  </div>
                )}

                {log.feedback_notes && (
                  <div className="rounded-xl bg-rose-50/90 border border-rose-200 px-3 py-2 text-xs text-rose-900">
                    <strong>Catatan Ketidaksesuaian:</strong> {log.feedback_notes}
                  </div>
                )}

                {log.answer_text && (
                  <div>
                    <button
                      type="button"
                      onClick={() =>
                        setExpandedIds((prev) => ({
                          ...prev,
                          [log.log_id]: !prev[log.log_id],
                        }))
                      }
                      className="text-xs font-semibold text-brand-600 hover:underline"
                    >
                      {isExpanded ? "Sembunyikan Jawaban" : "Lihat Jawaban Lengkap"}
                    </button>
                    {isExpanded && (
                      <div className="mt-2 rounded-xl bg-slate-50 border border-slate-200 p-3 text-xs text-ink-700 whitespace-pre-line leading-relaxed">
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
  );
}
