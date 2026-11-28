"use client";

import { useCallback, useEffect, useState } from "react";
import { CheckCircle2, Clock, RefreshCw, ShieldAlert, XCircle } from "lucide-react";
import { useWasilah } from "@/components/WasilahProvider";
import { getHitlQueue, HITLTicket, submitHitlReview } from "@/lib/api";

export default function ReviewerPage() {
  const { refreshPendingHitl } = useWasilah();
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
      await Promise.all([loadTickets(filter), refreshPendingHitl()]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal menyimpan review.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="flex-1 overflow-y-auto custom-scroll px-4 sm:px-6 py-5">
      <div className="max-w-4xl mx-auto space-y-5 view-enter">
          <div className="glass-card rounded-[26px] p-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
            <div>
              <h2 className="text-lg sm:text-xl font-bold text-ink-900">
                Dashboard Reviewer Human-in-the-Loop (HITL)
              </h2>
              <p className="text-xs sm:text-sm text-ink-500 mt-0.5">
                Meninjau pertanyaan yang ditahan oleh <em>Abstention Gate (Tawaqquf)</em> atau terdeteksi sebagai <em>istifta sensitif</em>.
              </p>
            </div>
            <button
              type="button"
              onClick={() => void loadTickets(filter)}
              className="glass-btn inline-flex items-center justify-center gap-1.5 px-4 py-2 rounded-full text-xs font-semibold text-ink-900 hover:bg-white transition shrink-0"
            >
              <RefreshCw className="w-3.5 h-3.5 text-brand-600" />
              Muat Ulang
            </button>
          </div>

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
              Belum ada tiket HITL pada filter ini. Pertanyaan di luar cakupan korpus akan otomatis masuk ke sini.
            </div>
          ) : (
            <div className="space-y-4">
              {tickets.map((ticket) => (
                <div
                  key={ticket.ticket_id}
                  className="glass-card rounded-[24px] p-5 space-y-3"
                >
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
                      Skor Retrieval: <strong className="text-ink-900">{(ticket.confidence_score * 100).toFixed(0)}%</strong> | Filter:{" "}
                      <strong className="text-ink-900">{ticket.mazhab_filter}</strong>
                    </span>
                  </div>

                  <div>
                    <p className="text-xs font-medium text-ink-500 mb-0.5">Pertanyaan Pengguna:</p>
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
                              setDecision(e.target.value as "verified" | "corrected" | "rejected")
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
                        {ticket.status === "pending" ? "Tinjau & Beri Keputusan" : "Ubah Review"}
                      </button>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
      </div>
    </div>
  );
}
