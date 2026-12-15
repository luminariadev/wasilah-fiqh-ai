"use client";

import Link from "next/link";
import { FormEvent, useMemo, useState } from "react";
import {
  CheckCircle2,
  ClipboardList,
  Clock,
  Eye,
  Search,
  ShieldAlert,
  X,
} from "lucide-react";
import { usePakarPortal } from "@/components/PakarPortalContext";
import { HITLTicket, submitHitlReview } from "@/lib/api";

export type PakarFilterStatus = "all" | "pending" | "verified" | "corrected" | "rejected";

function StatusDot({ status }: { status: HITLTicket["status"] }) {
  if (status === "pending") {
    return (
      <span className="inline-flex items-center gap-1.5 text-xs font-medium text-amber-700">
        <span className="w-1.5 h-1.5 rounded-full bg-amber-500" />
        Menunggu
      </span>
    );
  }
  if (status === "verified") {
    return (
      <span className="inline-flex items-center gap-1.5 text-xs font-medium text-emerald-700">
        <span className="w-1.5 h-1.5 rounded-full bg-emerald-500" />
        Terverifikasi
      </span>
    );
  }
  if (status === "corrected") {
    return (
      <span className="inline-flex items-center gap-1.5 text-xs font-medium text-brand-700">
        <span className="w-1.5 h-1.5 rounded-full bg-brand-600" />
        Dikoreksi
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1.5 text-xs font-medium text-rose-700">
      <span className="w-1.5 h-1.5 rounded-full bg-rose-500" />
      Ditolak
    </span>
  );
}

export default function PakarTicketView({ status }: { status: PakarFilterStatus }) {
  const { pakarUser, pakarToken, tickets, loading, error, setError, reloadQueue } =
    usePakarPortal();

  const [searchQuery, setSearchQuery] = useState("");
  const [selectedTicket, setSelectedTicket] = useState<HITLTicket | null>(null);
  const [decision, setDecision] = useState<"verified" | "corrected" | "rejected">("verified");
  const [approvedMazhab, setApprovedMazhab] = useState("Syafi'i");
  const [approvedRef, setApprovedRef] = useState("");
  const [notes, setNotes] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  const visibleTickets = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return tickets.filter((t) => {
      if (status !== "all" && t.status !== status) return false;
      if (!q) return true;
      return (
        t.query.toLowerCase().includes(q) ||
        t.ticket_id.toLowerCase().includes(q) ||
        t.mazhab_filter.toLowerCase().includes(q)
      );
    });
  }, [tickets, status, searchQuery]);

  const pendingCount = tickets.filter((t) => t.status === "pending").length;
  const verifiedCount = tickets.filter((t) => t.status === "verified").length;
  const correctedCount = tickets.filter((t) => t.status === "corrected").length;
  const highPriorityCount = tickets.filter(
    (t) => t.priority === "high" && t.status === "pending"
  ).length;

  function openReviewModal(t: HITLTicket) {
    setSelectedTicket(t);
    setDecision(
      t.status === "verified" || t.status === "corrected" || t.status === "rejected"
        ? t.status
        : "verified"
    );
    setApprovedMazhab(t.approved_mazhab || "Syafi'i");
    setApprovedRef(t.approved_reference || "");
    setNotes(t.reviewer_notes || "");
    setError(null);
  }

  function closeReviewModal() {
    setSelectedTicket(null);
  }

  async function handleReviewSubmit(e: FormEvent) {
    e.preventDefault();
    if (!selectedTicket || !notes.trim()) return;
    setSubmitting(true);
    setError(null);
    setSuccessMsg(null);
    try {
      await submitHitlReview(
        selectedTicket.ticket_id,
        {
          reviewer_name: pakarUser.name,
          decision,
          reviewer_notes: notes.trim(),
          approved_mazhab: approvedMazhab || undefined,
          approved_reference: approvedRef.trim() || undefined,
        },
        pakarToken
      );
      setSuccessMsg(`Putusan untuk tiket ${selectedTicket.ticket_id} berhasil disimpan.`);
      setSelectedTicket(null);
      await reloadQueue();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal menyimpan putusan pakar.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="space-y-5">
      {/* Feedback Banners */}
      {error && (
        <div className="rounded-xl bg-rose-50 border border-rose-200 px-4 py-2.5 text-xs font-medium text-rose-700 flex items-center justify-between gap-2">
          <span>{error}</span>
          <button type="button" onClick={() => setError(null)}>
            <X className="w-3.5 h-3.5" />
          </button>
        </div>
      )}
      {successMsg && (
        <div className="rounded-xl bg-emerald-50 border border-emerald-200 px-4 py-2.5 text-xs font-medium text-emerald-800 flex items-center justify-between gap-2">
          <span>{successMsg}</span>
          <button type="button" onClick={() => setSuccessMsg(null)}>
            <X className="w-3.5 h-3.5" />
          </button>
        </div>
      )}

      {/* KPI Row (matching Admin card style) */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3.5">
        <div className="rounded-2xl bg-white border border-slate-200/80 p-4">
          <div className="flex items-center justify-between text-xs font-medium text-ink-500">
            <span>Menunggu</span>
            <Clock className="w-4 h-4 text-amber-500" />
          </div>
          <p className="text-2xl font-bold text-ink-900 mt-1.5 tabular-nums">
            {pendingCount}
          </p>
        </div>
        <div className="rounded-2xl bg-white border border-slate-200/80 p-4">
          <div className="flex items-center justify-between text-xs font-medium text-ink-500">
            <span>Prioritas Tinggi</span>
            <ShieldAlert className="w-4 h-4 text-rose-500" />
          </div>
          <p className="text-2xl font-bold text-rose-600 mt-1.5 tabular-nums">
            {highPriorityCount}
          </p>
        </div>
        <div className="rounded-2xl bg-white border border-slate-200/80 p-4">
          <div className="flex items-center justify-between text-xs font-medium text-ink-500">
            <span>Terverifikasi</span>
            <CheckCircle2 className="w-4 h-4 text-emerald-500" />
          </div>
          <p className="text-2xl font-bold text-emerald-600 mt-1.5 tabular-nums">
            {verifiedCount}
          </p>
        </div>
        <div className="rounded-2xl bg-white border border-slate-200/80 p-4">
          <div className="flex items-center justify-between text-xs font-medium text-ink-500">
            <span>Dikoreksi</span>
            <ClipboardList className="w-4 h-4 text-brand-600" />
          </div>
          <p className="text-2xl font-bold text-brand-700 mt-1.5 tabular-nums">
            {correctedCount}
          </p>
        </div>
      </div>

      {/* Search Bar */}
      <div className="flex items-center justify-between gap-3">
        <div className="relative flex-1 max-w-sm">
          <Search className="w-4 h-4 text-ink-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Cari pertanyaan atau ID tiket..."
            className="w-full pl-9 pr-3 py-2 rounded-xl border border-slate-200 bg-white text-xs text-ink-900 focus:border-brand-500 focus:ring-2 focus:ring-brand-50 outline-none"
          />
        </div>
        <span className="text-xs text-ink-400 tabular-nums shrink-0">
          {visibleTickets.length} tiket
        </span>
      </div>

      {/* Clean Ticket Table (matching Admin CRUD Table) */}
      <div className="rounded-2xl bg-white border border-slate-200 overflow-hidden">
        {loading && tickets.length === 0 ? (
          <div className="p-6 space-y-3">
            <div className="h-12 rounded-xl bg-slate-100 animate-pulse" />
            <div className="h-12 rounded-xl bg-slate-100 animate-pulse" />
            <div className="h-12 rounded-xl bg-slate-100 animate-pulse" />
          </div>
        ) : visibleTickets.length === 0 ? (
          <div className="py-12 px-6 text-center">
            <CheckCircle2 className="w-8 h-8 text-emerald-500 mx-auto mb-2" />
            <p className="text-sm font-semibold text-ink-900">Antrean Bersih</p>
            <p className="text-xs text-ink-500 mt-1">
              Belum ada tiket pada kategori ini.
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50/90 text-ink-500 border-b border-slate-200">
                <tr>
                  <th className="px-5 py-3.5 font-semibold">Pertanyaan</th>
                  <th className="px-4 py-3.5 font-semibold hidden md:table-cell">
                    Prioritas
                  </th>
                  <th className="px-4 py-3.5 font-semibold">Status</th>
                  <th className="px-4 py-3.5 font-semibold hidden sm:table-cell">
                    Skor
                  </th>
                  <th className="px-5 py-3.5 font-semibold text-right">Aksi</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {visibleTickets.map((t) => (
                  <tr key={t.ticket_id} className="hover:bg-slate-50/60 transition">
                    <td className="px-5 py-3.5 max-w-md">
                      <p className="font-semibold text-ink-900 line-clamp-2 leading-snug">
                        {t.query}
                      </p>
                      <p className="text-[11px] text-ink-400 mt-1">
                        {t.ticket_id} &bull; {t.mazhab_filter}
                        {t.reasons.length > 0 && ` • ${t.reasons[0]}`}
                      </p>
                    </td>
                    <td className="px-4 py-3.5 hidden md:table-cell">
                      <span
                        className={`text-xs font-medium ${
                          t.priority === "high" ? "text-rose-600" : "text-ink-500"
                        }`}
                      >
                        {t.priority === "high" ? "Tinggi" : "Normal"}
                      </span>
                    </td>
                    <td className="px-4 py-3.5 whitespace-nowrap">
                      <StatusDot status={t.status} />
                    </td>
                    <td className="px-4 py-3.5 text-ink-600 tabular-nums hidden sm:table-cell">
                      {Math.round(t.confidence_score * 100)}%
                    </td>
                    <td className="px-5 py-3.5 text-right whitespace-nowrap">
                      <button
                        type="button"
                        onClick={() => openReviewModal(t)}
                        className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition ${
                          t.status === "pending"
                            ? "bg-brand-600 hover:bg-brand-700 text-white"
                            : "border border-slate-200 bg-white hover:bg-brand-50 hover:border-brand-200 hover:text-brand-700 text-ink-700"
                        }`}
                      >
                        <Eye className="w-3.5 h-3.5" />
                        <span>{t.status === "pending" ? "Tinjau" : "Detail"}</span>
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* CLEAN REVIEW MODAL */}
      {selectedTicket && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/40 backdrop-blur-xs">
          <div className="w-full max-w-2xl max-h-[90vh] flex flex-col rounded-3xl bg-white border border-slate-200 shadow-2xl overflow-hidden view-enter">
            {/* Modal Header */}
            <div className="px-6 py-4 border-b border-slate-100 flex items-center justify-between gap-3 shrink-0">
              <div className="min-w-0">
                <p className="text-[11px] font-semibold text-brand-600">
                  {selectedTicket.ticket_id} &bull; {selectedTicket.mazhab_filter} &bull; Skor{" "}
                  {Math.round(selectedTicket.confidence_score * 100)}%
                </p>
                <h2 className="text-sm sm:text-base font-bold text-ink-900 mt-0.5 leading-snug">
                  {selectedTicket.query}
                </h2>
              </div>
              <button
                type="button"
                onClick={closeReviewModal}
                className="w-8 h-8 rounded-full flex items-center justify-center text-ink-400 hover:bg-slate-100 hover:text-ink-800 shrink-0"
                aria-label="Tutup"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {/* Modal Body */}
            <form
              onSubmit={handleReviewSubmit}
              className="flex-1 overflow-y-auto custom-scroll px-6 py-5 space-y-5"
            >
              {/* Alasan & Rujukan */}
              <div className="space-y-2 text-xs text-ink-600">
                {selectedTicket.reasons.length > 0 && (
                  <p>
                    <span className="font-semibold text-ink-800">Alasan eskalasi:</span>{" "}
                    {selectedTicket.reasons.join(", ")}
                  </p>
                )}
                {selectedTicket.cited_doc_ids.length > 0 && (
                  <p className="flex flex-wrap items-center gap-x-2 gap-y-1">
                    <span className="font-semibold text-ink-800">Rujukan terkait:</span>
                    {selectedTicket.cited_doc_ids.map((cid) => (
                      <Link
                        key={cid}
                        href={`/pustaka?doc=${encodeURIComponent(cid)}`}
                        className="font-semibold text-brand-600 hover:underline"
                      >
                        {cid}
                      </Link>
                    ))}
                  </p>
                )}
              </div>

              {/* Draft Answer */}
              {selectedTicket.draft_answer && (
                <div>
                  <p className="text-xs font-semibold text-ink-800 mb-1.5">
                    Draf Jawaban AI
                  </p>
                  <div className="rounded-xl bg-slate-50 border border-slate-200/80 p-3.5 text-xs text-ink-700 whitespace-pre-line leading-relaxed max-h-48 overflow-y-auto custom-scroll">
                    {selectedTicket.draft_answer}
                  </div>
                </div>
              )}

              {/* Decision Form */}
              <div className="pt-2 border-t border-slate-100 space-y-3.5">
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                  <div>
                    <label className="block text-xs font-semibold text-ink-700 mb-1">
                      Keputusan
                    </label>
                    <select
                      value={decision}
                      onChange={(e) =>
                        setDecision(
                          e.target.value as "verified" | "corrected" | "rejected"
                        )
                      }
                      className="w-full px-3 py-2 rounded-xl bg-white border border-slate-200 text-xs font-medium outline-none focus:border-brand-500"
                    >
                      <option value="verified">Terverifikasi</option>
                      <option value="corrected">Perlu Koreksi</option>
                      <option value="rejected">Ditolak</option>
                    </select>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-ink-700 mb-1">
                      Mazhab / Otoritas
                    </label>
                    <select
                      value={approvedMazhab}
                      onChange={(e) => setApprovedMazhab(e.target.value)}
                      className="w-full px-3 py-2 rounded-xl bg-white border border-slate-200 text-xs font-medium outline-none focus:border-brand-500"
                    >
                      <option value="Syafi'i">Syafi&apos;i</option>
                      <option value="Fatwa MUI">Fatwa MUI</option>
                      <option value="Syafi'i & Fatwa MUI">
                        Syafi&apos;i &amp; Fatwa MUI
                      </option>
                    </select>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-ink-700 mb-1">
                      Rujukan Kitab / Fatwa
                    </label>
                    <input
                      type="text"
                      value={approvedRef}
                      onChange={(e) => setApprovedRef(e.target.value)}
                      placeholder="Opsional (mis. Fathul Qorib)"
                      className="w-full px-3 py-2 rounded-xl bg-white border border-slate-200 text-xs outline-none focus:border-brand-500"
                    />
                  </div>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-ink-700 mb-1">
                    Jawaban &amp; Catatan Keilmuan Pakar
                  </label>
                  <textarea
                    rows={4}
                    required
                    minLength={2}
                    value={notes}
                    onChange={(e) => setNotes(e.target.value)}
                    placeholder="Tuliskan jawaban keilmuan atau koreksi rujukan. Saat disetujui/dikoreksi, jawaban ini tersimpan dan langsung menjawab pertanyaan serupa dari pengguna..."
                    className="w-full px-3 py-2 rounded-xl bg-slate-50/70 focus:bg-white border border-slate-200 text-xs outline-none focus:border-brand-500"
                  />
                </div>
              </div>

              {/* Modal Footer */}
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={closeReviewModal}
                  className="px-4 py-2 rounded-xl border border-slate-200 text-xs font-semibold text-ink-600 hover:bg-slate-50"
                >
                  Batal
                </button>
                <button
                  type="submit"
                  disabled={submitting || notes.trim().length < 2}
                  className="px-4 py-2 rounded-xl bg-brand-600 hover:bg-brand-700 disabled:opacity-60 text-white text-xs font-semibold transition"
                >
                  {submitting ? "Menyimpan..." : "Simpan Putusan"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
