"use client";

import { useEffect, useMemo, useState } from "react";
import { ChevronDown, ChevronUp, Search, X } from "lucide-react";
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
  const [expandedId, setExpandedId] = useState<string | null>(null);
  const [visibleCount, setVisibleCount] = useState<number>(PAGE_BATCH_SIZE);

  useEffect(() => {
    setVisibleCount(PAGE_BATCH_SIZE);
  }, [search, selectedMazhab]);

  useEffect(() => {
    if (typeof window === "undefined") return;
    const docParam = new URLSearchParams(window.location.search).get("doc")?.trim();
    if (docParam) {
      setFocusedDocId(docParam);
      setExpandedId(docParam);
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
              ? `Gagal memuat pustaka rujukan (${err.message}).`
              : "Gagal memuat pustaka rujukan."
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
        (doc.content_id || "").toLowerCase().includes(q) ||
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
    <div className="flex-1 overflow-y-auto custom-scroll [scrollbar-gutter:stable] px-4 sm:px-6 py-7">
      <div className="max-w-3xl mx-auto space-y-6 view-enter">
        {/* Clean Minimal Header */}
        <div className="space-y-1">
          <h1 className="text-2xl font-bold tracking-tight text-brand-900">
            Pustaka Rujukan
          </h1>
          <p className="text-xs sm:text-sm text-ink-500">
            {items.length} dokumen bersanad dari kitab Mazhab Syafi&apos;i dan Fatwa MUI.
          </p>
        </div>

        {/* Simple Search + Filter Row */}
        <div className="space-y-3">
          <div className="relative">
            <Search className="w-4 h-4 text-ink-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={search}
              onChange={(e) => {
                setFocusedDocId(null);
                setSearch(e.target.value);
              }}
              placeholder="Cari kitab, topik fikih, atau kode rujukan..."
              className="w-full rounded-2xl border border-slate-200 bg-white pl-10 pr-9 py-2.5 text-sm text-ink-900 placeholder:text-ink-400 focus:border-brand-500 focus:ring-2 focus:ring-brand-50 outline-none transition"
            />
            {search && (
              <button
                type="button"
                onClick={() => {
                  setFocusedDocId(null);
                  setSearch("");
                  window.history.replaceState({}, "", "/pustaka");
                }}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-ink-400 hover:text-ink-700"
                aria-label="Hapus pencarian"
              >
                <X className="w-4 h-4" />
              </button>
            )}
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-1.5">
              {MAZHAB_TABS.map((m) => {
                const active = selectedMazhab === m;
                return (
                  <button
                    key={m}
                    type="button"
                    onClick={() => {
                      setSelectedMazhab(m);
                      setMazhabFilter(m);
                    }}
                    className={`px-3 py-1.5 rounded-full text-xs font-semibold transition ${
                      active
                        ? "bg-brand-600 text-white"
                        : "text-ink-600 hover:bg-slate-100 hover:text-brand-700"
                    }`}
                  >
                    {m === "Syafi'i" ? "Mazhab Syafi'i" : m}
                  </button>
                );
              })}
            </div>

            {!loading && (
              <span className="text-xs text-ink-400 tabular-nums">
                {visibleDocs.length} / {filtered.length} rujukan
              </span>
            )}
          </div>

          {focusedDocId && (
            <div className="flex items-center justify-between gap-2 text-xs text-brand-700 pt-1">
              <span>
                Menampilkan rujukan <strong>{focusedDocId}</strong>
              </span>
              <button
                type="button"
                onClick={() => {
                  setFocusedDocId(null);
                  setExpandedId(null);
                  setSearch("");
                  window.history.replaceState({}, "", "/pustaka");
                }}
                className="font-semibold hover:underline"
              >
                Tampilkan semua
              </button>
            </div>
          )}
        </div>

        {/* Content List */}
        {error && (
          <div className="rounded-2xl bg-rose-50 border border-rose-200 text-rose-800 px-4 py-3 text-xs">
            {error}
          </div>
        )}

        {loading ? (
          <div className="space-y-3">
            <div className="h-20 rounded-2xl bg-slate-100/80 animate-pulse" />
            <div className="h-20 rounded-2xl bg-slate-100/80 animate-pulse" />
            <div className="h-20 rounded-2xl bg-slate-100/80 animate-pulse" />
          </div>
        ) : filtered.length === 0 ? (
          <div className="py-12 text-center text-sm text-ink-500">
            Tidak ada rujukan yang cocok dengan pencarian Anda.
          </div>
        ) : (
          <div className="divide-y divide-slate-200/80 border-t border-b border-slate-200/80">
            {visibleDocs.map((doc) => {
              const isExpanded =
                expandedId?.toLowerCase() === doc.doc_id.toLowerCase();
              const isFocused =
                focusedDocId?.toLowerCase() === doc.doc_id.toLowerCase();

              return (
                <article
                  key={doc.doc_id}
                  className={`py-4 transition ${
                    isFocused ? "bg-brand-50/35 -mx-3 px-3 rounded-xl" : ""
                  }`}
                >
                  <button
                    type="button"
                    onClick={() =>
                      setExpandedId(isExpanded ? null : doc.doc_id)
                    }
                    className="w-full text-left flex items-start justify-between gap-3 group"
                  >
                    <div className="min-w-0 space-y-1">
                      <div className="flex flex-wrap items-center gap-x-2 gap-y-0.5 text-[11.5px]">
                        <span className="font-bold text-brand-600">
                          {doc.doc_id}
                        </span>
                        <span className="text-slate-300">&bull;</span>
                        <span className="font-medium text-ink-600">
                          {doc.mazhab === "Syafi'i" ? "Mazhab Syafi'i" : doc.mazhab}
                        </span>
                        <span className="text-slate-300">&bull;</span>
                        <span className="text-ink-400">{doc.source_type}</span>
                      </div>

                      <h2 className="text-[14.5px] font-semibold text-ink-900 group-hover:text-brand-700 transition leading-snug">
                        {doc.title}
                      </h2>

                      <p className="text-xs text-ink-500 leading-relaxed">
                        {doc.book_or_authority} &mdash; {doc.section_or_clause}
                      </p>
                    </div>

                    <span className="text-ink-400 group-hover:text-brand-600 pt-1 shrink-0 transition">
                      {isExpanded ? (
                        <ChevronUp className="w-4 h-4" />
                      ) : (
                        <ChevronDown className="w-4 h-4" />
                      )}
                    </span>
                  </button>

                  {isExpanded && (
                    <div className="mt-3.5 pt-3.5 border-t border-slate-100 space-y-4 text-xs text-ink-700 view-enter">
                      {doc.matan_ar && (
                        <div>
                          <p className="text-[11px] font-semibold text-brand-700 mb-1.5">
                            Matan / Nash Asli
                          </p>
                          <p
                            dir="rtl"
                            lang="ar"
                            className="font-arabic text-right text-[18px] text-ink-900"
                          >
                            {doc.matan_ar}
                          </p>
                        </div>
                      )}

                      {doc.content_id && (
                        <div>
                          <p className="text-[11px] font-semibold text-brand-700 mb-1">
                            Terjemah &amp; Penjelasan
                          </p>
                          <p className="text-[13.5px] leading-relaxed text-ink-900 whitespace-pre-line">
                            {doc.content_id}
                          </p>
                        </div>
                      )}

                      {doc.source_repository && (
                        <p className="pt-2 border-t border-slate-100 text-ink-500 leading-relaxed">
                          <span className="font-semibold text-ink-700">Sumber:</span>{" "}
                          {doc.source_repository}
                        </p>
                      )}
                    </div>
                  )}
                </article>
              );
            })}
          </div>
        )}

        {visibleCount < filtered.length && (
          <div className="pt-2 pb-6 flex justify-center">
            <button
              type="button"
              onClick={() => setVisibleCount((prev) => prev + PAGE_BATCH_SIZE)}
              className="px-5 py-2 rounded-full border border-slate-200 bg-white hover:bg-brand-50 hover:border-brand-200 text-xs font-semibold text-brand-700 transition"
            >
              Muat lebih banyak ({filtered.length - visibleDocs.length} tersisa)
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
