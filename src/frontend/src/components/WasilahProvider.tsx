"use client";

import React, {
  createContext,
  SetStateAction,
  useCallback,
  useContext,
  useEffect,
  useRef,
  useState,
} from "react";
import {
  getHealth,
  getHitlQueue,
  HealthResponse,
  RetrievalMode,
} from "@/lib/api";
import {
  ChatSession,
  ChatTurn,
  createSessionId,
  deriveSessionTitle,
  loadSavedSessions,
  MAX_SAVED_SESSIONS,
  persistSavedSessions,
} from "@/lib/chatTypes";

interface WasilahContextValue {
  mazhabFilter: string;
  setMazhabFilter: (mazhab: string) => void;
  mode: RetrievalMode;
  setMode: (mode: RetrievalMode) => void;
  topK: number;
  setTopK: (k: number) => void;
  chatResetTick: number;
  requestNewChat: () => void;
  turns: ChatTurn[];
  setTurns: React.Dispatch<SetStateAction<ChatTurn[]>>;
  activeSessionId: string;
  sessions: ChatSession[];
  selectSession: (sessionId: string) => void;
  deleteSession: (sessionId: string) => void;
  clearAllSessions: () => void;
  mobileHistoryOpen: boolean;
  setMobileHistoryOpen: (open: boolean) => void;
  pendingHitl: number;
  refreshPendingHitl: () => Promise<void>;
  health: HealthResponse | null;
  offline: boolean;
}

const WasilahContext = createContext<WasilahContextValue | null>(null);

const ALLOWED_MAZHAB_FILTERS = new Set(["Semua", "Syafi'i", "Fatwa MUI"]);

export function normalizeMazhabFilter(mazhab?: string | null): string {
  const val = (mazhab || "").trim();
  if (val === "Lintas Mazhab / MUI") return "Fatwa MUI";
  if (ALLOWED_MAZHAB_FILTERS.has(val)) return val;
  return "Semua";
}

/**
 * Shared client workspace state persisted across Next.js App Router transitions
 * plus privacy-first localStorage chat history.
 */
export function WasilahProvider({ children }: { children: React.ReactNode }) {
  const [mazhabFilter, setMazhabFilterState] = useState("Semua");
  const [mode, setMode] = useState<RetrievalMode>("hybrid");
  const [topK, setTopK] = useState(3);
  const [chatResetTick, setChatResetTick] = useState(0);

  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [historyHydrated, setHistoryHydrated] = useState(false);
  const [activeSessionId, setActiveSessionId] = useState<string>(() => createSessionId());
  const [turns, setTurnsState] = useState<ChatTurn[]>([]);
  const [mobileHistoryOpen, setMobileHistoryOpen] = useState(false);

  const [pendingHitl, setPendingHitl] = useState(0);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [offline, setOffline] = useState(false);

  const mazhabRef = useRef(mazhabFilter);
  useEffect(() => {
    mazhabRef.current = mazhabFilter;
  }, [mazhabFilter]);

  // Hydrate saved local chat sessions once on client mount (avoids SSR mismatch)
  useEffect(() => {
    const stored = loadSavedSessions().map((s) => ({
      ...s,
      mazhabFilter: normalizeMazhabFilter(s.mazhabFilter),
    }));
    setSessions(stored);
    setHistoryHydrated(true);
  }, []);

  // Automatically sync non-empty active conversation into local history once streaming completes
  useEffect(() => {
    if (!historyHydrated) return;
    const isStillStreaming = turns.some((t) => t.streaming);
    if (turns.length === 0 || isStillStreaming) return;

    const nowIso = new Date().toISOString();
    const title = deriveSessionTitle(turns);

    setSessions((prev) => {
      const idx = prev.findIndex((s) => s.id === activeSessionId);
      const updatedSession: ChatSession = {
        id: activeSessionId,
        title,
        mazhabFilter: mazhabRef.current,
        turns,
        createdAt: idx >= 0 ? prev[idx].createdAt : nowIso,
        updatedAt: nowIso,
      };
      const others = prev.filter((s) => s.id !== activeSessionId);
      const next = [updatedSession, ...others].slice(0, MAX_SAVED_SESSIONS);
      persistSavedSessions(next);
      return next;
    });
  }, [turns, activeSessionId, historyHydrated]);

  const setMazhabFilter = useCallback((mazhab: string) => {
    const normalized = normalizeMazhabFilter(mazhab);
    mazhabRef.current = normalized;
    setMazhabFilterState(normalized);
    if (normalized === "Semua") {
      setTopK((prev) => Math.max(prev, 4));
    } else {
      setTopK(3);
    }
  }, []);

  const requestNewChat = useCallback(() => {
    setActiveSessionId(createSessionId());
    setTurnsState([]);
    setMobileHistoryOpen(false);
    setChatResetTick((prev) => prev + 1);
  }, []);

  const selectSession = useCallback(
    (sessionId: string) => {
      const found = sessions.find((s) => s.id === sessionId);
      if (!found) return;
      setActiveSessionId(found.id);
      setTurnsState(found.turns);
      if (found.mazhabFilter) {
        setMazhabFilter(found.mazhabFilter);
      }
      setMobileHistoryOpen(false);
    },
    [sessions, setMazhabFilter]
  );

  const deleteSession = useCallback(
    (sessionId: string) => {
      setSessions((prev) => {
        const next = prev.filter((s) => s.id !== sessionId);
        persistSavedSessions(next);
        return next;
      });
      if (activeSessionId === sessionId) {
        setActiveSessionId(createSessionId());
        setTurnsState([]);
        setChatResetTick((prev) => prev + 1);
      }
    },
    [activeSessionId]
  );

  const clearAllSessions = useCallback(() => {
    setSessions([]);
    persistSavedSessions([]);
    setActiveSessionId(createSessionId());
    setTurnsState([]);
    setMobileHistoryOpen(false);
    setChatResetTick((prev) => prev + 1);
  }, []);

  const refreshPendingHitl = useCallback(async () => {
    try {
      const items = await getHitlQueue("pending");
      setPendingHitl(items.length);
    } catch {
      // Keep prior badge count when backend is unreachable
    }
  }, []);

  useEffect(() => {
    let mounted = true;
    getHealth()
      .then((h) => {
        if (mounted) {
          setHealth(h);
          setOffline(false);
        }
      })
      .catch(() => {
        if (mounted) setOffline(true);
      });

    getHitlQueue("pending")
      .then((items) => {
        if (mounted) setPendingHitl(items.length);
      })
      .catch(() => {});

    return () => {
      mounted = false;
    };
  }, []);

  return (
    <WasilahContext.Provider
      value={{
        mazhabFilter,
        setMazhabFilter,
        mode,
        setMode,
        topK,
        setTopK,
        chatResetTick,
        requestNewChat,
        turns,
        setTurns: setTurnsState,
        activeSessionId,
        sessions,
        selectSession,
        deleteSession,
        clearAllSessions,
        mobileHistoryOpen,
        setMobileHistoryOpen,
        pendingHitl,
        refreshPendingHitl,
        health,
        offline,
      }}
    >
      {children}
    </WasilahContext.Provider>
  );
}

export function useWasilah(): WasilahContextValue {
  const ctx = useContext(WasilahContext);
  if (!ctx) {
    throw new Error("useWasilah must be used inside <WasilahProvider />");
  }
  return ctx;
}
