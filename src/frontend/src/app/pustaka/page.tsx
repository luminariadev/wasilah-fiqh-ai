"use client";

import { useEffect, useMemo, useState } from "react";
import { BookOpen, GitBranch, Search } from "lucide-react";
import { useWasilah } from "@/components/WasilahProvider";
import { CorpusListItem, getCorpusList } from "@/lib/api";

const MAZHAB_TABS = ["Semua", "Syafi'i", "Fatwa MUI"];
const PAGE_BATCH_SIZE = 30;

export default function PustakaPage() {
  const { mazhabFilter, setMazhabFilter } = useWasilah();
  const [items, setItems] = useState<CorpusListItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const [selectedMazhab, setSelectedMazhab] = useState<string>(
    MAZHAB_TABS.includes(mazhabFilter) ? mazhabFilter : "Semua"
  );
  const [focusedDocId, setFocusedDocId] = useState<string | null>(null);
  const [visibleCount, setVisibleCount] = useState<number>(PAGE_BATCH_SIZE);

  useEffect(() => {
    setVisibleCount(PAGE_BATCH_SIZE);
  }, [search, selectedMazhab]);

  useEffect(() => {
    if (typeof window === "undefined") return;
    const docParam = new URLSearchParams(window.location.search).get("doc")?.trim();
    if (docParam) {
      setFocusedDocId(docParam);
      setSelectedMazhab("Semua");
      setSearch(docParam);
      return;
    }
    if (MAZHAB_TABS.includes(mazhabFilter)) {
      setSelectedMazhab(mazhabFilter);
    }
  }, [mazhabFilter]);

  useEffect(() => {
    let mounted = true;
    setLoading(true);
    getCorpusList()
      .then((data) => {
        if (mounted) {
          setItems(data);
          setError(null);
        }
      })
      .catch((err) => {
        if (mounted) {
          setError(
            err instanceof Error
              ? `Gagal memuat pustaka kitab (${err.message}).`
              : "Gagal memuat pustaka kitab."
          );
        }
      })
      .finally(() => {
        if (mounted) setLoading(false);
      });
    return () => {
      mounted = false;
    };
  }, []);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    const matched = items.filter((doc) => {
      const matchMazhab = selectedMazhab === "Semua" || doc.mazhab === selectedMazhab;
      if (!matchMazhab) return false;
      if (!q) return true;
      return (
        doc.doc_id.toLowerCase().includes(q) ||
        doc.title.toLowerCase().includes(q) ||
        (doc.matan_ar || "").toLowerCase().includes(q) ||
        doc.book_or_authority.toLowerCase().includes(q) ||
        doc.section_or_clause.toLowerCase().includes(q) ||
        doc.primary_dalil.toLowerCase().includes(q) ||
        doc.sanad_chain.toLowerCase().includes(q)
      );
    });
    if (focusedDocId) {
      const targetId = focusedDocId.toLowerCase();
      return [...matched].sort((a, b) => {
        const aExact = a.doc_id.toLowerCase() === targetId ? 0 : 1;
        const bExact = b.doc_id.toLowerCase() === targetId ? 0 : 1;
        return aExact - bExact;
      });
    }
    return matched;
  }, [items, selectedMazhab, search, focusedDocId]);

  const visibleDocs = filtered.slice(0, visibleCount);

  return (
    <div className="flex-1 overflow-y-auto custom-scroll px-4 sm:px-6 py-5">
      <div className="max-w-4xl mx-auto space-y-5 view-enter">
        <div className="glass-card rounded-[26px] p-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div className="space-y-1">
            <div className="inline-flex items-center gap-2 text-xs font-bold text-brand-600">
              <BookOpen className="w-4 h-4" />
              <span>Korpus Kitab &amp; Fatwa Bersanad</span>
            </div>
            <h2 className="text-lg sm:text-xl font-bold text-ink-900">
              Pustaka Kitab &amp; Fatwa Terkurasi ({items.length} Fasal &amp; Fatwa)
            </h2>
            <p className="text-xs sm:text-sm text-ink-500">
              Seluruh rujukan memiliki metadata kitab atau fatwa resmi, dalil utama, serta rantai sanad keilmuan.
            </p>
          </div>
        </div>

        <div className="glass-card rounded-[24px] p-4 space-y-3">
          <div className="relative">
            <Search className="w-4 h-4 text-ink-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={search}
              onChange={(e) => {
                setFocusedDocId(null);
                setSearch(e.target.value);
              }}
              placeholder="Cari judul kitab, kode rujukan, dalil, atau sanad..."
              className="w-full rounded-2xl border border-slate-200/80 bg-white pl-10 pr-4 py-2.5 text-sm text-ink-900 placeholder:text-ink-400 focus:outline-none focus:ring-2 focus:ring-brand-400"
            />
          </div>

          {focusedDocId && (
            <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-brand-50/90 border border-brand-100 px-3 py-2 text-xs text-brand-700">
              <span>
                Menampilkan rujukan terfokus: <strong>{focusedDocId}</strong>
              </span>
              <button
                type="button"
                onClick={() => {
                  setFocusedDocId(null);
                  setSearch("");
                  window.history.replaceState({}, "", "/pustaka");
                }}
                className="font-semibold underline hover:text-brand-900"
              >
                Tampilkan Semua Fasal
              </button>
            </div>
          )}

          <div className="flex flex-wrap gap-2">
            {MAZHAB_TABS.map((m) => (
              <button
                key={m}
                type="button"
                onClick={() => {
                  setSelectedMazhab(m);
                  setMazhabFilter(m);
                }}
                className={`px-3.5 py-1.5 rounded-full text-xs font-semibold transition ${
                  selectedMazhab === m
                    ? "purple-grad text-white shadow-sm"
                    : "glass-btn text-ink-700 hover:text-brand-600"
                }`}
              >
                {m === "Syafi'i" ? "Mazhab Syafi'i" : m}
              </button>
            ))}
          </div>
        </div>

        {error && (
          <div className="bg-rose-50/95 border border-rose-200 text-rose-900 rounded-2xl p-4 text-sm">
            {error}
          </div>
        )}

        {loading ? (
          <div className="glass-card rounded-[24px] p-8 text-center text-sm text-ink-500">
            Memuat daftar kitab &amp; fatwa bersanad...
          </div>
        ) : filtered.length === 0 ? (
          <div className="glass-card rounded-[24px] p-8 text-center text-sm text-ink-500">
            Tidak ada dokumen yang cocok dengan pencarian atau filter mazhab saat ini.
          </div>
        ) : (
          <div className="space-y-3 pb-6">
            <div className="flex items-center justify-between px-1 text-xs text-ink-500">
              <span>
                Menampilkan <strong>{visibleDocs.length}</strong> dari{" "}
                <strong>{filtered.length}</strong> dokumen terkurasi
              </span>
            </div>
            {visibleDocs.map((doc) => (
              <article
                key={doc.doc_id}
                className={`glass-card rounded-[22px] p-4 sm:p-5 space-y-2.5 ${
                  focusedDocId && doc.doc_id.toLowerCase() === focusedDocId.toLowerCase()
                    ? "ring-2 ring-brand-400"
                    : ""
                }`}
              >
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-mono text-[11px] font-bold px-2.5 py-0.5 rounded-md bg-brand-50 text-brand-600 border border-brand-100">
                    {doc.doc_id}
                  </span>
                  <span className="text-[11px] font-semibold px-2.5 py-0.5 rounded-full bg-emerald-50 text-emerald-700">
                    {doc.mazhab === "Fatwa MUI" || doc.mazhab.includes("MUI")
                      ? doc.mazhab
                      : `Mazhab ${doc.mazhab}`}
                  </span>
                  <span className="text-[11px] px-2.5 py-0.5 rounded-full bg-amber-50 text-amber-800">
                    {doc.source_type}
                  </span>
                </div>

                <h3 className="text-sm sm:text-[15px] font-bold text-ink-900">
                  {doc.title}
                </h3>

                <p className="text-xs text-ink-500">
                  <strong className="text-ink-700">Kitab / Otoritas:</strong>{" "}
                  {doc.book_or_authority} ({doc.section_or_clause})
                </p>

                {doc.matan_ar && (
                  <div className="rounded-xl bg-brand-50/55 border border-brand-100/80 px-3.5 py-2.5">
                    <p className="text-[10px] font-bold uppercase tracking-wider text-brand-600 mb-1">
                      Teks Matan / Nash Asli
                    </p>
                    <p
                      dir="rtl"
                      lang="ar"
                      className="text-right text-[15px] leading-loose font-medium text-ink-900"
                    >
                      {doc.matan_ar}
                    </p>
                  </div>
                )}

                <div className="rounded-xl bg-slate-50/90 border border-slate-100 p-3 space-y-1.5 text-[11.5px] text-ink-700">
                  <p>
                    <strong>Dalil Utama:</strong> {doc.primary_dalil}
                  </p>
                  <p className="flex items-start gap-1.5">
                    <GitBranch className="w-3.5 h-3.5 text-brand-500 shrink-0 mt-0.5" />
                    <span>
                      <strong>Rantai Sanad:</strong> {doc.sanad_chain}
                    </span>
                  </p>
                  <p className="text-ink-500">
                    <strong className="text-ink-700">Repositori:</strong> {doc.source_repository}
                  </p>
                </div>
              </article>
            ))}
            {visibleCount < filtered.length && (
              <div className="pt-2 flex justify-center">
                <button
                  type="button"
                  onClick={() => setVisibleCount((prev) => prev + PAGE_BATCH_SIZE)}
                  className="glass-btn rounded-full px-5 py-2 text-xs font-bold text-brand-700 hover:text-brand-900 shadow-sm"
                >
                  Muat 30 Dokumen Lagi ({filtered.length - visibleDocs.length} tersisa)
                </button>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
