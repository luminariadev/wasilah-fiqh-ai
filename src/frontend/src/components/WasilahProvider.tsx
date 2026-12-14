"use client";

import React, {
  createContext,
  SetStateAction,
  useCallback,
  useContext,
  useEffect,
  useState,
} from "react";
import {
  ChatSessionSummary,
  clearAllChatSessions,
  deleteChatSession,
  getAuthToken,
  getChatSessionDetail,
  getChatSessions,
  getCurrentUser,
  getHealth,
  HealthResponse,
  loginUser,
  logoutUser,
  registerUser,
  RetrievalMode,
  setAuthToken,
  updateChatSession,
  UserProfile,
} from "@/lib/api";
import { ChatTurn } from "@/lib/chatTypes";

export type AuthModalMode = "login" | "register" | null;

interface WasilahContextValue {
  user: UserProfile | null;
  authLoading: boolean;
  authModalMode: AuthModalMode;
  setAuthModalMode: (mode: AuthModalMode) => void;
  login: (email: string, password: string) => Promise<UserProfile>;
  register: (name: string, email: string, password: string) => Promise<UserProfile>;
  logout: () => Promise<void>;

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
  activeSessionId: string | null;
  setActiveSessionId: (sid: string | null) => void;
  sessions: ChatSessionSummary[];
  sessionsLoading: boolean;
  refreshSessions: () => Promise<void>;
  selectSession: (sessionId: string) => Promise<void>;
  togglePinSession: (sessionId: string, pinned: boolean) => Promise<void>;
  deleteSession: (sessionId: string) => Promise<void>;
  clearAllSessions: () => Promise<void>;

  sidebarCollapsed: boolean;
  setSidebarCollapsed: (collapsed: boolean) => void;
  mobileSidebarOpen: boolean;
  setMobileSidebarOpen: (open: boolean) => void;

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

export function WasilahProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [authLoading, setAuthLoading] = useState(true);
  const [authModalMode, setAuthModalMode] = useState<AuthModalMode>(null);

  const [mazhabFilter, setMazhabFilterState] = useState("Semua");
  const [mode, setMode] = useState<RetrievalMode>("hybrid");
  const [topK, setTopK] = useState(4);
  const [chatResetTick, setChatResetTick] = useState(0);

  // Always start on a clean New Chat when the page loads/refreshes (both guest and logged-in)
  const [activeSessionId, setActiveSessionId] = useState<string | null>(null);
  const [turns, setTurnsState] = useState<ChatTurn[]>([]);
  const [sessions, setSessions] = useState<ChatSessionSummary[]>([]);
  const [sessionsLoading, setSessionsLoading] = useState(false);

  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false);

  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [offline, setOffline] = useState(false);

  const setMazhabFilter = useCallback((mazhab: string) => {
    const normalized = normalizeMazhabFilter(mazhab);
    setMazhabFilterState(normalized);
    setTopK(normalized === "Semua" ? 4 : 3);
  }, []);

  const refreshSessions = useCallback(async () => {
    if (!getAuthToken()) {
      setSessions([]);
      return;
    }
    setSessionsLoading(true);
    try {
      const list = await getChatSessions();
      setSessions(list);
    } catch {
      // Keep existing list on transient error
    } finally {
      setSessionsLoading(false);
    }
  }, []);

  // Hydrate auth session on client mount (without loading any old chat into active view)
  useEffect(() => {
    let mounted = true;
    const token = getAuthToken();
    if (!token) {
      setAuthLoading(false);
      return;
    }
    getCurrentUser(token)
      .then(async (profile) => {
        if (!mounted) return;
        setUser(profile);
        try {
          const list = await getChatSessions();
          if (mounted) setSessions(list);
        } catch {
          if (mounted) setSessions([]);
        }
      })
      .catch(() => {
        setAuthToken(null);
        if (mounted) {
          setUser(null);
          setSessions([]);
        }
      })
      .finally(() => {
        if (mounted) setAuthLoading(false);
      });
    return () => {
      mounted = false;
    };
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
    return () => {
      mounted = false;
    };
  }, []);

  const login = useCallback(async (email: string, password: string): Promise<UserProfile> => {
    const res = await loginUser({ email, password });
    setAuthToken(res.token);
    setUser(res.user);
    setAuthModalMode(null);
    const list = await getChatSessions().catch(() => []);
    setSessions(list);
    return res.user;
  }, []);

  const register = useCallback(
    async (name: string, email: string, password: string): Promise<UserProfile> => {
      const res = await registerUser({ name, email, password });
      setAuthToken(res.token);
      setUser(res.user);
      setAuthModalMode(null);
      setSessions([]);
      return res.user;
    },
    []
  );

  const logout = useCallback(async () => {
    const token = getAuthToken();
    try {
      if (token) await logoutUser(token);
    } catch {
      // Ignore network failure during logout
    }
    setAuthToken(null);
    setUser(null);
    setSessions([]);
    setActiveSessionId(null);
    setTurnsState([]);
    setChatResetTick((prev) => prev + 1);
  }, []);

  const requestNewChat = useCallback(() => {
    setActiveSessionId(null);
    setTurnsState([]);
    setMobileSidebarOpen(false);
    setChatResetTick((prev) => prev + 1);
  }, []);

  const selectSession = useCallback(
    async (sessionId: string) => {
      try {
        const detail = await getChatSessionDetail(sessionId);
        const mappedTurns: ChatTurn[] = detail.messages.map((m) => ({
          id: m.message_id,
          role: m.role,
          content: m.content,
          response: m.response || undefined,
          feedback: m.feedback || null,
          feedbackTicketId: m.response?.ethics_audit?.hitl_ticket_id || null,
        }));
        setActiveSessionId(detail.session_id);
        setTurnsState(mappedTurns);
        if (detail.mazhab_filter) {
          setMazhabFilter(detail.mazhab_filter);
        }
        setMobileSidebarOpen(false);
      } catch {
        // Ignore deleted session
      }
    },
    [setMazhabFilter]
  );

  const togglePinSession = useCallback(async (sessionId: string, pinned: boolean) => {
    await updateChatSession(sessionId, { is_pinned: pinned });
    const list = await getChatSessions().catch(() => []);
    setSessions(list);
  }, []);

  const deleteSession = useCallback(
    async (sessionId: string) => {
      await deleteChatSession(sessionId);
      setSessions((prev) => prev.filter((s) => s.session_id !== sessionId));
      if (activeSessionId === sessionId) {
        setActiveSessionId(null);
        setTurnsState([]);
        setChatResetTick((prev) => prev + 1);
      }
    },
    [activeSessionId]
  );

  const clearAllSessions = useCallback(async () => {
    await clearAllChatSessions();
    setSessions([]);
    setActiveSessionId(null);
    setTurnsState([]);
    setMobileSidebarOpen(false);
    setChatResetTick((prev) => prev + 1);
  }, []);

  return (
    <WasilahContext.Provider
      value={{
        user,
        authLoading,
        authModalMode,
        setAuthModalMode,
        login,
        register,
        logout,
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
        setActiveSessionId,
        sessions,
        sessionsLoading,
        refreshSessions,
        selectSession,
        togglePinSession,
        deleteSession,
        clearAllSessions,
        sidebarCollapsed,
        setSidebarCollapsed,
        mobileSidebarOpen,
        setMobileSidebarOpen,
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
