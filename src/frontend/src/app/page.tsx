"use client";

import Link from "next/link";
import { FormEvent, useState } from "react";
import {
  AlertTriangle,
  BookMarked,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  GitBranch,
  Scale,
  Search,
  Send,
  ShieldAlert,
  Sparkles,
} from "lucide-react";
import Navbar from "@/components/Navbar";
import { askWasilah, AskResponse, CitationItem, RetrievalMode } from "@/lib/api";

interface ExamplePrompt {
  label: string;
  query: string;
  mazhab: string;
  topK: number;
}

const EXAMPLE_PROMPTS: ExamplePrompt[] = [
  {
    label: "Syafi'i: Pembatal Wudhu (Safinatun Najah)",
    query: "Apa saja hal yang membatalkan wudhu menurut kitab Safinatun Najah mazhab Syafi'i?",
    mazhab: "Syafi'i",
    topK: 3,
  },
  {
    label: "Syafi'i: Khiyar & Riba (Abu Syuja' / Fathul Qarib)",
    query: "Bagaimana ketentuan khiyar syarat dan larangan riba dalam jual beli mazhab Syafi'i?",
    mazhab: "Syafi'i",
    topK: 3,
  },
  {
    label: "Komparasi 4 Mazhab: Sentuhan Kulit",
    query: "Bagaimana perbedaan 4 mazhab mengenai bersentuhan kulit laki-laki dan perempuan non-mahram?",
    mazhab: "Semua",
    topK: 4,
  },
  {
    label: "DSN-MUI: Uang Elektronik & Fintech Syariah",
    query: "Bagaimana ketentuan akad uang elektronik syariah dan denda ta'zir pada fintech syariah menurut Fatwa DSN-MUI?",
    mazhab: "Lintas Mazhab / MUI",
    topK: 3,
  },
  {
    label: "Uji Tawaqquf (Di Luar Korpus)",
    query: "Bagaimana resep membuat nasi goreng spesial dan rumus fisika kuantum?",
    mazhab: "Syafi'i",
    topK: 3,
  },
];

function CitationCard({ item }: { item: CitationItem }) {
  const [openSanad, setOpenSanad] = useState(true);

  return (
    <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
      <div className="flex flex-wrap items-start justify-between gap-2 mb-2">
        <div className="flex flex-wrap items-center gap-2">
          <span className="font-mono text-xs font-bold px-2 py-0.5 rounded bg-slate-100 text-slate-800 border border-slate-200">
            {item.doc_id}
          </span>
          <span className="text-xs font-semibold px-2.5 py-0.5 rounded-full bg-emerald-50 text-emeraldDeep border border-emerald-200">
            Mazhab {item.mazhab}
          </span>
          <span className="text-xs px-2 py-0.5 rounded-full bg-amber-50 text-amber-800 border border-amber-200">
            {item.source_type}
          </span>
        </div>
        <span className="text-xs font-medium text-slate-500">
          Skor Relevansi: <strong className="text-slate-700">{(item.relevance_score * 100).toFixed(1)}%</strong>
        </span>
      </div>

      <h4 className="font-semibold text-slate-900 text-sm mb-1">{item.title}</h4>
      <p className="text-xs text-slate-600 mb-2">
        <strong>Sumber:</strong> {item.book_or_authority} &mdash; <em>{item.section_or_clause}</em>
      </p>

      <p className="text-sm text-slate-700 leading-relaxed bg-slate-50 p-3 rounded-lg border border-slate-100">
        {item.excerpt}
      </p>

      <button
        type="button"
        onClick={() => setOpenSanad(!openSanad)}
        className="mt-3 inline-flex items-center gap-1.5 text-xs font-medium text-emeraldDeep hover:underline"
      >
        <GitBranch className="w-3.5 h-3.5" />
        {openSanad ? "Sembunyikan Dalil & Rantai Sanad" : "Tampilkan Dalil & Rantai Sanad"}
        {openSanad ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
      </button>

      {openSanad && (
        <div className="mt-2 pt-2.5 border-t border-slate-100 space-y-1.5 text-xs text-slate-600">
          {item.primary_dalil && (
            <p>
              <strong className="text-slate-800">Dalil Utama:</strong> {item.primary_dalil}
            </p>
          )}
          {item.sanad_chain && (
            <p>
              <strong className="text-slate-800">Rantai Sanad Keilmuan:</strong> {item.sanad_chain}
            </p>
          )}
          {item.source_repository && (
            <p>
              <strong className="text-slate-800">Repositori Rujukan:</strong> {item.source_repository}
            </p>
          )}
          <p>
            <strong className="text-slate-800">Status Verifikasi:</strong>{" "}
            <span className="font-mono text-[11px] px-1.5 py-0.5 rounded bg-slate-100">
              {item.verification_status}
            </span>
          </p>
        </div>
      )}
    </div>
  );
}

export default function HomePage() {
  const [query, setQuery] = useState("");
  const [mazhabFilter, setMazhabFilter] = useState("Syafi'i");
  const [mode, setMode] = useState<RetrievalMode>("hybrid");
  const [topK, setTopK] = useState(3);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [response, setResponse] = useState<AskResponse | null>(null);

  async function runQuery(q: string, mazhab: string, retrievalMode: RetrievalMode, k: number) {
    if (q.trim().length < 3) {
      setError("Masukkan pertanyaan minimal 3 karakter.");
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const data = await askWasilah({
        query: q.trim(),
        mazhab_filter: mazhab,
        mode: retrievalMode,
        top_k: k,
      });
      setResponse(data);
    } catch (err) {
      setError(
        err instanceof Error
          ? `Gagal menghubungi backend FastAPI (${err.message}). Pastikan server backend berjalan di port 8000.`
          : "Terjadi kesalahan saat memanggil API."
      );
    } finally {
      setLoading(false);
    }
  }

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    void runQuery(query, mazhabFilter, mode, topK);
  }

  function handlePickExample(ex: ExamplePrompt) {
    setQuery(ex.query);
    setMazhabFilter(ex.mazhab);
    setTopK(ex.topK);
    void runQuery(ex.query, ex.mazhab, mode, ex.topK);
  }

  return (
    <div className="min-h-screen flex flex-col">
      <Navbar />

      <main className="max-w-6xl w-full mx-auto px-4 sm:px-6 py-6 space-y-6 flex-1">
        {/* Persistent Wasilah Guardrail Banner */}
        <section className="bg-amber-50 border border-amber-200 rounded-xl p-4 flex items-start gap-3">
          <Scale className="w-5 h-5 text-amber-700 shrink-0 mt-0.5" />
          <div className="text-xs sm:text-sm text-amber-950 leading-relaxed">
            <strong>Prinsip Wasilah (QS. An-Nahl: 43 &amp; Kaidah Al-Wasail laha Ahkamul Maqashid):</strong>{" "}
            Sistem ini berfungsi sebagai alat bantu penelusuran kitab fikih Syafi&apos;iyah bersanad,
            komparasi 4 mazhab, dan fatwa DSN-MUI — <strong>bukan mufti independen</strong>.
            Apabila rujukan tidak ditemukan di korpus, sistem otomatis melakukan <em>Tawaqquf</em> (QS. Al-Isra: 36)
            dan mengeskalasi pertanyaan ke antrean <strong>Human-in-the-Loop (HITL)</strong>.
          </div>
        </section>

        {/* Query Form */}
        <section className="bg-white rounded-2xl border border-slate-200 shadow-sm p-5 space-y-4">
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label htmlFor="query" className="block text-sm font-semibold text-slate-800 mb-1.5">
                Ajukan Pertanyaan Fikih atau Muamalah Digital
              </label>
              <textarea
                id="query"
                rows={3}
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Contoh: Apa saja hal yang membatalkan wudhu dalam kitab Safinatun Najah mazhab Syafi'i?"
                className="w-full rounded-xl border border-slate-300 px-4 py-3 text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-emeraldDeep focus:border-transparent"
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-4 gap-3 items-end">
              <div>
                <label className="block text-xs font-medium text-slate-600 mb-1">
                  Fokus Rujukan Mazhab
                </label>
                <select
                  value={mazhabFilter}
                  onChange={(e) => setMazhabFilter(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white"
                >
                  <option value="Syafi'i">Mazhab Syafi&apos;i (Utama)</option>
                  <option value="Semua">Semua (Komparasi 4 Mazhab + MUI)</option>
                  <option value="Hanafi">Mazhab Hanafi</option>
                  <option value="Maliki">Mazhab Maliki</option>
                  <option value="Hanbali">Mazhab Hanbali</option>
                  <option value="Lintas Mazhab / MUI">Fatwa MUI / DSN-MUI</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-600 mb-1">
                  Metode Retrieval
                </label>
                <select
                  value={mode}
                  onChange={(e) => setMode(e.target.value as RetrievalMode)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white"
                >
                  <option value="hybrid">Hybrid (BM25 + ChromaDB RRF)</option>
                  <option value="bm25">BM25 Leksikal</option>
                  <option value="dense">Dense Vector (ChromaDB)</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-600 mb-1">
                  Jumlah Rujukan (Top-K)
                </label>
                <select
                  value={topK}
                  onChange={(e) => setTopK(Number(e.target.value))}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white"
                >
                  <option value={3}>Top 3</option>
                  <option value={4}>Top 4 (Cocok Komparasi)</option>
                  <option value={5}>Top 5</option>
                </select>
              </div>

              <button
                type="submit"
                disabled={loading}
                className="inline-flex items-center justify-center gap-2 rounded-lg bg-emeraldDeep hover:bg-emeraldDark text-white font-semibold px-4 py-2 text-sm transition disabled:opacity-60"
              >
                {loading ? (
                  <>
                    <Search className="w-4 h-4 animate-spin" />
                    Menelusuri...
                  </>
                ) : (
                  <>
                    <Send className="w-4 h-4" />
                    Telusuri Rujukan
                  </>
                )}
              </button>
            </div>
          </form>

          {/* Example Query Chips */}
          <div className="pt-2 border-t border-slate-100">
            <p className="text-xs font-medium text-slate-500 mb-2 flex items-center gap-1.5">
              <Sparkles className="w-3.5 h-3.5 text-goldAccent" />
              Contoh Skenario Pengujian Cepat:
            </p>
            <div className="flex flex-wrap gap-2">
              {EXAMPLE_PROMPTS.map((ex) => (
                <button
                  key={ex.label}
                  type="button"
                  onClick={() => handlePickExample(ex)}
                  className="text-xs px-3 py-1.5 rounded-full border border-slate-200 bg-slate-50 hover:bg-emerald-50 hover:border-emerald-300 text-slate-700 transition"
                >
                  {ex.label}
                </button>
              ))}
            </div>
          </div>
        </section>

        {error && (
          <div className="bg-rose-50 border border-rose-200 text-rose-900 rounded-xl p-4 text-sm flex items-start gap-2.5">
            <AlertTriangle className="w-5 h-5 text-rose-600 shrink-0 mt-0.5" />
            <span>{error}</span>
          </div>
        )}

        {/* Answer & Ethics Audit Result */}
        {response && (
          <section className="space-y-5">
            <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-5 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-slate-100">
                <div className="flex flex-wrap items-center gap-2">
                  {response.status === "grounded" ? (
                    <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-emerald-100 text-emeraldDeep">
                      <CheckCircle2 className="w-3.5 h-3.5" />
                      Terjawab Berbasis Rujukan (Grounded)
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-amber-100 text-amber-900">
                      <ShieldAlert className="w-3.5 h-3.5" />
                      Tawaqquf &mdash; Dieskalasi ke HITL
                    </span>
                  )}

                  {response.is_multi_mazhab && (
                    <span className="px-2.5 py-1 rounded-full text-xs font-medium bg-indigo-50 text-indigo-800 border border-indigo-200">
                      Komparasi Lintas Mazhab (Anti-Talfiq)
                    </span>
                  )}

                  {response.mazhab_detected.map((m) => (
                    <span
                      key={m}
                      className="px-2.5 py-1 rounded-full text-xs font-medium bg-slate-100 text-slate-700"
                    >
                      {m}
                    </span>
                  ))}
                </div>

                <div className="text-xs text-slate-500 flex flex-wrap gap-3">
                  <span>
                    Confidence:{" "}
                    <strong className="text-slate-800">
                      {(response.confidence_score * 100).toFixed(1)}%
                    </strong>
                  </span>
                  <span>
                    Mode: <strong className="text-slate-800">{response.retrieval_mode}</strong> /{" "}
                    <strong className="text-slate-800">{response.generation_mode}</strong>
                  </span>
                </div>
              </div>

              <div className="text-sm sm:text-base text-slate-800 leading-relaxed whitespace-pre-line">
                {response.answer}
              </div>

              {/* Ethics-in-Code Telemetry Strip */}
              <div className="bg-slate-50 border border-slate-200 rounded-xl p-3 flex flex-wrap items-center justify-between gap-2 text-xs">
                <div className="flex flex-wrap items-center gap-3">
                  <span className="font-semibold text-slate-700">Audit ethics_core:</span>
                  <span
                    className={
                      response.ethics_audit.citations_verified
                        ? "text-emeraldDeep font-medium"
                        : "text-rose-700 font-medium"
                    }
                  >
                    Sitasi: {response.ethics_audit.citations_verified ? "Valid" : "Gagal"}
                  </span>
                  <span
                    className={
                      response.ethics_audit.mazhab_attribution_ok
                        ? "text-emeraldDeep font-medium"
                        : "text-rose-700 font-medium"
                    }
                  >
                    Atribusi Mazhab:{" "}
                    {response.ethics_audit.mazhab_attribution_ok ? "Eksplisit" : "Tidak Lengkap"}
                  </span>
                  {response.ethics_audit.sensitive_istifta && (
                    <span className="px-2 py-0.5 rounded bg-rose-100 text-rose-800 font-medium">
                      Istifta Sensitif Terdeteksi
                    </span>
                  )}
                </div>

                {response.ethics_audit.hitl_escalated && response.ethics_audit.hitl_ticket_id && (
                  <Link
                    href="/reviewer"
                    className="inline-flex items-center gap-1 font-semibold text-amber-800 hover:underline"
                  >
                    Tiket HITL: <span className="font-mono">{response.ethics_audit.hitl_ticket_id}</span> &rarr; Buka Dashboard
                  </Link>
                )}
              </div>

              <p className="text-xs text-slate-500 italic">{response.wasilah_disclaimer}</p>
            </div>

            {/* Source Citations & Sanad Drawer */}
            {response.citations.length > 0 && (
              <div className="space-y-3">
                <h3 className="text-sm font-bold text-slate-800 flex items-center gap-2">
                  <BookMarked className="w-4 h-4 text-emeraldDeep" />
                  Bukti Rujukan Kitab / Fatwa &amp; Rantai Sanad ({response.citations.length})
                </h3>
                <div className="grid grid-cols-1 gap-3">
                  {response.citations.map((item) => (
                    <CitationCard key={item.doc_id} item={item} />
                  ))}
                </div>
              </div>
            )}
          </section>
        )}
      </main>
    </div>
  );
}
