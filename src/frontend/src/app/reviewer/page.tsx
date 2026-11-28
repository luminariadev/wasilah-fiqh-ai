"use client";

import { useCallback, useEffect, useState } from "react";
import { CheckCircle2, Clock, RefreshCw, ShieldAlert, XCircle } from "lucide-react";
import Navbar from "@/components/Navbar";
import { getHitlQueue, HITLTicket, submitHitlReview } from "@/lib/api";

export default function ReviewerPage() {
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

  useEffect(() => {
    void loadTickets(filter);
  }, [filter, loadTickets]);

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
      await loadTickets(filter);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal menyimpan review.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="min-h-screen flex flex-col">
      <Navbar />

      <main className="max-w-6xl w-full mx-auto px-4 sm:px-6 py-6 space-y-5 flex-1">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <div>
            <h2 className="text-xl font-bold text-slate-900">
              Dashboard Reviewer Human-in-the-Loop (HITL)
            </h2>
            <p className="text-sm text-slate-600">
              Meninjau pertanyaan yang ditahan oleh <em>Abstention Gate (Tawaqquf)</em> atau terdeteksi sebagai <em>istifta sensitif</em>.
            </p>
          </div>
          <button
            type="button"
            onClick={() => void loadTickets(filter)}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg border border-slate-300 bg-white hover:bg-slate-50 text-xs font-semibold text-slate-700"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            Muat Ulang Antrean
          </button>
        </div>

        {/* Status Filter Tabs */}
        <div className="flex flex-wrap gap-2">
          {[
            { id: "all", label: "Semua" },
            { id: "pending", label: "Menunggu Review" },
            { id: "verified", label: "Terverifikasi" },
            { id: "corrected", label: "Dikoreksi" },
            { id: "rejected", label: "Ditolak / Di Luar Ranah" },
          ].map((tab) => (
            <button
              key={tab.id}
              type="button"
              onClick={() => setFilter(tab.id)}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold border transition ${
                filter === tab.id
                  ? "bg-emeraldDeep text-white border-emeraldDeep"
                  : "bg-white text-slate-700 border-slate-200 hover:bg-slate-50"
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {error && (
          <div className="bg-rose-50 border border-rose-200 text-rose-900 rounded-xl p-4 text-sm">
            {error}
          </div>
        )}

        {loading ? (
          <div className="bg-white rounded-xl border border-slate-200 p-8 text-center text-sm text-slate-500">
            Memuat daftar tiket HITL...
          </div>
        ) : tickets.length === 0 ? (
          <div className="bg-white rounded-xl border border-slate-200 p-8 text-center text-sm text-slate-500">
            Belum ada tiket HITL pada filter ini. Coba ajukan pertanyaan di luar korpus pada halaman Pencarian Fikih untuk melihat eskalasi otomatis.
          </div>
        ) : (
          <div className="space-y-4">
            {tickets.map((ticket) => (
              <div
                key={ticket.ticket_id}
                className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-3"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-xs font-bold px-2 py-0.5 rounded bg-slate-100 border border-slate-200">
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
                    <span className="inline-flex items-center gap-1 text-xs font-medium px-2.5 py-0.5 rounded-full bg-slate-100 text-slate-700">
                      {ticket.status === "pending" ? (
                        <Clock className="w-3 h-3" />
                      ) : ticket.status === "rejected" ? (
                        <XCircle className="w-3 h-3 text-rose-600" />
                      ) : (
                        <CheckCircle2 className="w-3 h-3 text-emeraldDeep" />
                      )}
                      {ticket.status}
                    </span>
                  </div>
                  <span className="text-xs text-slate-500">
                    Skor Retrieval: <strong>{(ticket.confidence_score * 100).toFixed(1)}%</strong> | Filter:{" "}
                    <strong>{ticket.mazhab_filter}</strong>
                  </span>
                </div>

                <div>
                  <p className="text-xs font-medium text-slate-500 mb-1">Pertanyaan Pengguna:</p>
                  <p className="text-sm font-semibold text-slate-900">{ticket.query}</p>
                </div>

                <div className="flex flex-wrap items-center gap-2 text-xs">
                  <span className="text-slate-500 flex items-center gap-1">
                    <ShieldAlert className="w-3.5 h-3.5 text-amber-700" />
                    Alasan Eskalasi:
                  </span>
                  {ticket.reasons.map((r) => (
                    <span
                      key={r}
                      className="font-mono text-[11px] px-2 py-0.5 rounded bg-amber-50 text-amber-900 border border-amber-200"
                    >
                      {r}
                    </span>
                  ))}
                </div>

                {ticket.reviewer_notes && (
                  <div className="bg-emerald-50 border border-emerald-200 rounded-lg p-3 text-xs text-emerald-950 space-y-1">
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
                  <div className="pt-3 border-t border-slate-100 space-y-3 bg-slate-50 p-4 rounded-xl">
                    <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                      <div>
                        <label className="block text-xs font-medium text-slate-600 mb-1">
                          Nama Reviewer
                        </label>
                        <input
                          type="text"
                          value={reviewerName}
                          onChange={(e) => setReviewerName(e.target.value)}
                          className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm bg-white"
                        />
                      </div>
                      <div>
                        <label className="block text-xs font-medium text-slate-600 mb-1">
                          Keputusan Review
                        </label>
                        <select
                          value={decision}
                          onChange={(e) =>
                            setDecision(e.target.value as "verified" | "corrected" | "rejected")
                          }
                          className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm bg-white"
                        >
                          <option value="verified">verified (Sesuai Rujukan)</option>
                          <option value="corrected">corrected (Koreksi Pakar)</option>
                          <option value="rejected">rejected (Di Luar Ranah Fikih)</option>
                        </select>
                      </div>
                      <div>
                        <label className="block text-xs font-medium text-slate-600 mb-1">
                          Mazhab Rujukan Disetujui
                        </label>
                        <input
                          type="text"
                          value={approvedMazhab}
                          onChange={(e) => setApprovedMazhab(e.target.value)}
                          className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm bg-white"
                        />
                      </div>
                    </div>

                    <div>
                      <label className="block text-xs font-medium text-slate-600 mb-1">
                        Kitab / Fatwa Rujukan Resmi (Opsional)
                      </label>
                      <input
                        type="text"
                        value={approvedRef}
                        onChange={(e) => setApprovedRef(e.target.value)}
                        placeholder="Misal: Matan Safinatun Najah Fasal Pembatal Wudhu / Fatwa DSN-MUI No. 117/2018"
                        className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm bg-white"
                      />
                    </div>

                    <div>
                      <label className="block text-xs font-medium text-slate-600 mb-1">
                        Catatan Verifikasi Pakar / Role 1
                      </label>
                      <textarea
                        rows={2}
                        value={notes}
                        onChange={(e) => setNotes(e.target.value)}
                        placeholder="Tuliskan hasil verifikasi terhadap kitab/fatwa asli..."
                        className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white"
                      />
                    </div>

                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        disabled={submitting}
                        onClick={() => void handleReviewSubmit(ticket.ticket_id)}
                        className="px-4 py-1.5 rounded-lg bg-emeraldDeep hover:bg-emeraldDark text-white text-xs font-semibold disabled:opacity-60"
                      >
                        {submitting ? "Menyimpan..." : "Simpan Keputusan Review"}
                      </button>
                      <button
                        type="button"
                        onClick={() => setActiveTicket(null)}
                        className="px-3 py-1.5 rounded-lg border border-slate-300 bg-white text-xs font-medium text-slate-700"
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
                      className="px-3 py-1.5 rounded-lg bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold"
                    >
                      {ticket.status === "pending" ? "Tinjau & Beri Keputusan" : "Ubah Review"}
                    </button>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}
