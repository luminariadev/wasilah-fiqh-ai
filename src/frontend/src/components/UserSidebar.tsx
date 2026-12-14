"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useMemo, useRef, useState } from "react";
import {
  BookOpen,
  LogIn,
  LogOut,
  MessageSquare,
  MoreVertical,
  PanelLeftClose,
  Pin,
  Search,
  SquarePen,
  Trash2,
  X,
} from "lucide-react";
import { useWasilah } from "@/components/WasilahProvider";

export default function UserSidebar() {
  const pathname = usePathname();
  const router = useRouter();
  const {
    user,
    authLoading,
    setAuthModalMode,
    logout,
    requestNewChat,
    turns,
    activeSessionId,
    sessions,
    sessionsLoading,
    selectSession,
    togglePinSession,
    deleteSession,
    sidebarCollapsed,
    setSidebarCollapsed,
    mobileSidebarOpen,
    setMobileSidebarOpen,
    health,
  } = useWasilah();

  const [searchOpen, setSearchOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [openMenu, setOpenMenu] = useState<{
    sessionId: string;
    isPinned: boolean;
    top: number;
    left: number;
  } | null>(null);
  const menuRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!openMenu) return;
    function handleOutsideClick(e: MouseEvent) {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) {
        setOpenMenu(null);
      }
    }
    function handleKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape") setOpenMenu(null);
    }
    document.addEventListener("mousedown", handleOutsideClick);
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("mousedown", handleOutsideClick);
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [openMenu]);

  const filteredSessions = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return sessions;
    return sessions.filter((s) => s.title.toLowerCase().includes(q));
  }, [sessions, searchQuery]);

  function handleNewChat() {
    requestNewChat();
    if (pathname !== "/") {
      router.push("/");
    }
  }

  async function handleSelectHistory(sessionId: string) {
    await selectSession(sessionId);
    if (pathname !== "/") {
      router.push("/");
    }
  }

  const renderContent = (isMobile: boolean) => (
    <div className="flex flex-col h-full">
      {/* Brand + Search + Collapse */}
      <div className="flex items-center justify-between gap-2 px-3.5 pt-3.5 pb-2 shrink-0">
        <Link
          href="/"
          onClick={() => {
            requestNewChat();
            if (isMobile) setMobileSidebarOpen(false);
          }}
          className="flex items-center gap-2.5 min-w-0"
        >
          <img
            src="/images/Biru No BG.png"
            alt="Logo WAFIQ"
            className="w-8 h-8 object-contain shrink-0"
          />
          <div className="min-w-0">
            <p className="text-[15px] font-extrabold tracking-tight text-brand-900 leading-none">
              WAFIQ
            </p>
            <p className="text-[10px] font-medium text-ink-500 mt-0.5 truncate">
              Wasilah Fiqih AI
            </p>
          </div>
        </Link>

        <div className="flex items-center gap-1 shrink-0">
          {user && (
            <button
              type="button"
              onClick={() => {
                setSearchOpen((v) => !v);
                if (searchOpen) setSearchQuery("");
              }}
              className={`w-8 h-8 rounded-lg flex items-center justify-center transition ${
                searchOpen
                  ? "bg-brand-100 text-brand-700"
                  : "text-ink-500 hover:bg-slate-200/70 hover:text-ink-900"
              }`}
              title="Cari riwayat percakapan"
            >
              <Search className="w-4 h-4" />
            </button>
          )}
          <button
            type="button"
            onClick={() =>
              isMobile ? setMobileSidebarOpen(false) : setSidebarCollapsed(true)
            }
            className="w-8 h-8 rounded-lg flex items-center justify-center text-ink-500 hover:bg-slate-200/70 hover:text-ink-900 transition"
            title="Tutup sidebar"
          >
            {isMobile ? (
              <X className="w-4 h-4" />
            ) : (
              <PanelLeftClose className="w-4 h-4" />
            )}
          </button>
        </div>
      </div>

      {/* Primary Navigation */}
      <div className="px-2.5 pt-2 pb-3 space-y-1 shrink-0">
        <button
          type="button"
          onClick={handleNewChat}
          className={`w-full flex items-center gap-2.5 px-3 py-2.5 rounded-full text-[13.5px] font-semibold transition ${
            pathname === "/" && turns.length === 0
              ? "bg-brand-100/90 text-brand-900"
              : "bg-white/90 text-ink-900 hover:bg-brand-50 border border-slate-200/70 shadow-sm"
          }`}
        >
          <SquarePen className="w-4 h-4 text-brand-600 shrink-0" />
          <span>Percakapan baru</span>
        </button>

        <Link
          href="/pustaka"
          onClick={() => isMobile && setMobileSidebarOpen(false)}
          className={`w-full flex items-center justify-between gap-2 px-3 py-2 rounded-xl text-[13px] font-medium transition ${
            pathname?.startsWith("/pustaka")
              ? "bg-brand-100/80 text-brand-900 font-semibold"
              : "text-ink-700 hover:bg-slate-200/60"
          }`}
        >
          <span className="flex items-center gap-2.5">
            <BookOpen className="w-4 h-4 text-brand-600 shrink-0" />
            <span>Pustaka Rujukan</span>
          </span>
          <span className="text-xs font-semibold text-ink-500 tabular-nums">
            {health?.corpus_documents ?? 396}
          </span>
        </Link>
      </div>

      {/* Inline Search Input */}
      {searchOpen && user && (
        <div className="px-3 pb-2 shrink-0">
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Cari judul chat..."
            autoFocus
            className="w-full px-3 py-1.5 rounded-xl bg-white border border-slate-200 text-xs text-ink-900 focus:border-brand-500 outline-none"
          />
        </div>
      )}

      {/* History List */}
      <div className="flex-1 min-h-0 flex flex-col px-2.5 pt-1 border-t border-slate-200/70">
        <div className="flex items-center justify-between px-2 py-2 shrink-0">
          <span className="text-[11px] font-semibold uppercase tracking-wider text-ink-500">
            Semua {user ? `(${filteredSessions.length})` : ""}
          </span>
        </div>

        {authLoading ? (
          <div className="px-2.5 py-3 space-y-2">
            <div className="h-7 rounded-lg bg-slate-200/60 animate-pulse" />
            <div className="h-7 rounded-lg bg-slate-200/60 animate-pulse w-4/5" />
          </div>
        ) : !user ? (
          <div className="mx-1 mt-1 p-3.5 rounded-2xl bg-white border border-slate-200/90 text-left space-y-2.5">
            <div className="flex items-center gap-2 text-brand-900">
              <MessageSquare className="w-4 h-4 text-brand-600 shrink-0" />
              <p className="text-xs font-bold">Riwayat Chat</p>
            </div>
            <p className="text-[11.5px] leading-relaxed text-ink-500">
              Masuk untuk menyimpan semua riwayat percakapan Anda. Tanpa masuk, chat akan hilang
              saat halaman dimuat ulang.
            </p>
            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => setAuthModalMode("login")}
                className="flex-1 py-1.5 rounded-xl bg-brand-600 hover:bg-brand-700 text-white text-xs font-semibold transition"
              >
                Masuk
              </button>
              <button
                type="button"
                onClick={() => setAuthModalMode("register")}
                className="flex-1 py-1.5 rounded-xl bg-brand-50 hover:bg-brand-100 text-brand-700 text-xs font-semibold transition"
              >
                Daftar
              </button>
            </div>
          </div>
        ) : sessionsLoading && sessions.length === 0 ? (
          <div className="px-2.5 py-3 space-y-2">
            <div className="h-7 rounded-lg bg-slate-200/60 animate-pulse" />
            <div className="h-7 rounded-lg bg-slate-200/60 animate-pulse w-3/4" />
          </div>
        ) : filteredSessions.length === 0 ? (
          <p className="px-2.5 py-3 text-xs text-ink-400 leading-relaxed">
            {searchQuery.trim()
              ? "Tidak ada percakapan yang cocok."
              : "Belum ada riwayat tersimpan. Mulai pertanyaan pertama Anda."}
          </p>
        ) : (
          <div
            onScroll={() => openMenu && setOpenMenu(null)}
            className="flex-1 min-h-0 overflow-y-auto custom-scroll space-y-0.5 pb-2"
          >
            {filteredSessions.map((sess) => {
              const isActive = sess.session_id === activeSessionId && pathname === "/";
              const isMenuOpen = openMenu?.sessionId === sess.session_id;
              return (
                <div
                  key={sess.session_id}
                  className={`group flex items-center gap-1.5 rounded-xl px-2.5 py-2 transition ${
                    isActive
                      ? "bg-brand-100/90 text-brand-900 font-semibold"
                      : "text-ink-700 hover:bg-slate-200/60"
                  }`}
                >
                  <button
                    type="button"
                    onClick={() => void handleSelectHistory(sess.session_id)}
                    className="flex-1 min-w-0 flex items-center gap-1.5 text-left"
                  >
                    {sess.is_pinned && (
                      <Pin className="w-3 h-3 text-brand-600 shrink-0" />
                    )}
                    <p className="text-[12.5px] truncate leading-snug">{sess.title}</p>
                  </button>

                  <button
                    type="button"
                    onClick={(e) => {
                      e.stopPropagation();
                      if (isMenuOpen) {
                        setOpenMenu(null);
                        return;
                      }
                      const rect = e.currentTarget.getBoundingClientRect();
                      const menuWidth = 148;
                      const menuHeight = 84;
                      const left = Math.min(
                        Math.max(8, rect.right - menuWidth),
                        window.innerWidth - menuWidth - 8
                      );
                      const top =
                        rect.bottom + menuHeight + 8 > window.innerHeight
                          ? rect.top - menuHeight - 4
                          : rect.bottom + 4;
                      setOpenMenu({
                        sessionId: sess.session_id,
                        isPinned: sess.is_pinned,
                        top,
                        left,
                      });
                    }}
                    className={`w-6 h-6 rounded-md flex items-center justify-center transition shrink-0 ${
                      isMenuOpen
                        ? "bg-slate-200/80 text-ink-900 opacity-100"
                        : "text-ink-400 lg:opacity-0 lg:group-hover:opacity-100 focus:opacity-100 hover:bg-slate-200/70 hover:text-ink-800"
                    }`}
                    title="Opsi percakapan"
                    aria-label="Opsi percakapan"
                  >
                    <MoreVertical className="w-3.5 h-3.5" />
                  </button>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Bottom Profile / Login Bar */}
      <div className="p-3 border-t border-slate-200/80 shrink-0">
        {user ? (
          <div className="flex items-center justify-between gap-2 px-2 py-1.5 rounded-2xl bg-white border border-slate-200/80">
            <div className="flex items-center gap-2.5 min-w-0">
              <div className="w-8 h-8 rounded-full blue-grad text-white text-xs font-bold flex items-center justify-center shrink-0">
                {user.name.slice(0, 1).toUpperCase()}
              </div>
              <div className="min-w-0">
                <p className="text-xs font-bold text-ink-900 truncate">{user.name}</p>
                <p className="text-[10.5px] text-ink-400 truncate">{user.email}</p>
              </div>
            </div>
            <button
              type="button"
              onClick={() => void logout()}
              className="w-8 h-8 rounded-lg flex items-center justify-center text-ink-500 hover:bg-rose-50 hover:text-rose-600 transition shrink-0"
              title="Keluar"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        ) : (
          <button
            type="button"
            onClick={() => setAuthModalMode("login")}
            className="w-full flex items-center justify-center gap-2 px-3 py-2.5 rounded-xl bg-white hover:bg-brand-50 text-brand-700 border border-slate-200 text-xs font-semibold transition"
          >
            <LogIn className="w-4 h-4" />
            <span>Masuk / Daftar Akun</span>
          </button>
        )}
      </div>
    </div>
  );

  return (
    <>
      {/* Fixed Desktop Sidebar */}
      {!sidebarCollapsed && (
        <aside className="hidden lg:flex flex-col w-[272px] shrink-0 h-full gemini-sidebar z-30">
          {renderContent(false)}
        </aside>
      )}

      {/* Mobile Sidebar Drawer */}
      {mobileSidebarOpen && (
        <div className="lg:hidden fixed inset-0 z-50 flex">
          <div
            className="fixed inset-0 bg-slate-900/35 backdrop-blur-xs"
            onClick={() => setMobileSidebarOpen(false)}
          />
          <aside className="relative w-[285px] max-w-[85vw] h-full gemini-sidebar shadow-2xl z-10">
            {renderContent(true)}
          </aside>
        </div>
      )}
      {/* Floating 3-Dots Action Menu (Pin / Delete) */}
      {openMenu && (
        <div
          ref={menuRef}
          style={{ top: openMenu.top, left: openMenu.left }}
          className="fixed z-[60] w-[148px] rounded-xl bg-white border border-slate-200 shadow-lg py-1 text-xs"
        >
          <button
            type="button"
            onClick={() => {
              const { sessionId, isPinned } = openMenu;
              setOpenMenu(null);
              void togglePinSession(sessionId, !isPinned);
            }}
            className="w-full flex items-center gap-2 px-3 py-2 text-left text-ink-700 hover:bg-brand-50 hover:text-brand-700 font-medium transition"
          >
            <Pin className="w-3.5 h-3.5 shrink-0" />
            <span>{openMenu.isPinned ? "Lepas pin" : "Pin"}</span>
          </button>
          <button
            type="button"
            onClick={() => {
              const { sessionId } = openMenu;
              setOpenMenu(null);
              void deleteSession(sessionId);
            }}
            className="w-full flex items-center gap-2 px-3 py-2 text-left text-rose-600 hover:bg-rose-50 font-medium transition"
          >
            <Trash2 className="w-3.5 h-3.5 shrink-0" />
            <span>Hapus</span>
          </button>
        </div>
      )}
    </>
  );
}
