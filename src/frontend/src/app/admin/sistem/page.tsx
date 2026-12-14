"use client";

import { useCallback, useEffect, useState } from "react";
import { BookOpen, Database, X } from "lucide-react";
import { useAdminPortal } from "@/components/AdminPortalContext";
import { AdminSystemResponse, getAdminSystem } from "@/lib/api";

export default function AdminSystemPage() {
  const { adminToken, refreshTick, setIsRefreshing } = useAdminPortal();
  const [systemInfo, setSystemInfo] = useState<AdminSystemResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadSystem = useCallback(async () => {
    setIsRefreshing(true);
    setError(null);
    try {
      const info = await getAdminSystem(adminToken);
      setSystemInfo(info);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal memuat status sistem.");
    } finally {
      setIsRefreshing(false);
    }
  }, [adminToken, setIsRefreshing]);

  useEffect(() => {
    void loadSystem();
  }, [loadSystem, refreshTick]);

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

      {!systemInfo ? (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="h-44 rounded-2xl bg-slate-100 animate-pulse" />
          <div className="h-44 rounded-2xl bg-slate-100 animate-pulse" />
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="rounded-2xl bg-white border border-slate-200 p-5 space-y-3">
            <h2 className="text-sm font-bold text-ink-900 flex items-center gap-2">
              <Database className="w-4 h-4 text-brand-600" />
              Infrastruktur &amp; Model AI
            </h2>
            <dl className="divide-y divide-slate-100 text-xs">
              <div className="flex justify-between py-2.5">
                <dt className="text-ink-500">Aplikasi</dt>
                <dd className="font-semibold text-ink-900">{systemInfo.brand}</dd>
              </div>
              <div className="flex justify-between py-2.5">
                <dt className="text-ink-500">Database Backend</dt>
                <dd className="font-semibold text-brand-700">
                  {systemInfo.database_backend}
                </dd>
              </div>
              <div className="flex justify-between py-2.5">
                <dt className="text-ink-500">LLM Provider</dt>
                <dd className="font-semibold text-ink-900">{systemInfo.llm_provider}</dd>
              </div>
              <div className="flex justify-between py-2.5">
                <dt className="text-ink-500">Sumber Vektor Model</dt>
                <dd className="font-semibold text-emerald-700">
                  {systemInfo.vector_source || "artifact_npz"}
                </dd>
              </div>
            </dl>
          </div>

          <div className="rounded-2xl bg-white border border-slate-200 p-5 space-y-3">
            <h2 className="text-sm font-bold text-ink-900 flex items-center gap-2">
              <BookOpen className="w-4 h-4 text-brand-600" />
              Dataset Korpus ({systemInfo.corpus.total_documents} Dokumen)
            </h2>
            <dl className="divide-y divide-slate-100 text-xs">
              {Object.entries(systemInfo.corpus.by_mazhab).map(([mazhab, cnt]) => (
                <div key={mazhab} className="flex justify-between py-2.5">
                  <dt className="text-ink-500">{mazhab}</dt>
                  <dd className="font-semibold text-ink-900 tabular-nums">
                    {cnt} dokumen
                  </dd>
                </div>
              ))}
              <div className="flex justify-between py-2.5">
                <dt className="text-ink-500">Total Interaksi Chat</dt>
                <dd className="font-semibold text-ink-900 tabular-nums">
                  {systemInfo.audit_summary.total_logs} pertanyaan
                </dd>
              </div>
              <div className="flex justify-between py-2.5">
                <dt className="text-ink-500">Feedback (Sesuai / Tidak Sesuai)</dt>
                <dd className="font-semibold text-ink-900 tabular-nums">
                  {systemInfo.audit_summary.accurate_count} /{" "}
                  {systemInfo.audit_summary.mismatch_count}
                </dd>
              </div>
            </dl>
          </div>
        </div>
      )}
    </div>
  );
}
