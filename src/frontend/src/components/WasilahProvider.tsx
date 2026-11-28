"use client";

import React, {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
} from "react";
import {
  getHealth,
  getHitlQueue,
  HealthResponse,
  RetrievalMode,
} from "@/lib/api";

interface WasilahContextValue {
  mazhabFilter: string;
  setMazhabFilter: (mazhab: string) => void;
  mode: RetrievalMode;
  setMode: (mode: RetrievalMode) => void;
  topK: number;
  setTopK: (k: number) => void;
  chatResetTick: number;
  requestNewChat: () => void;
  pendingHitl: number;
  refreshPendingHitl: () => Promise<void>;
  health: HealthResponse | null;
  offline: boolean;
}

const WasilahContext = createContext<WasilahContextValue | null>(null);

/**
 * Shared client workspace state persisted across Next.js App Router transitions
 * so sidebar filters, corpus metrics, and HITL counters never reset or flicker.
 */
export function WasilahProvider({ children }: { children: React.ReactNode }) {
  const [mazhabFilter, setMazhabFilterState] = useState("Syafi'i");
  const [mode, setMode] = useState<RetrievalMode>("hybrid");
  const [topK, setTopK] = useState(3);
  const [chatResetTick, setChatResetTick] = useState(0);
  const [pendingHitl, setPendingHitl] = useState(0);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [offline, setOffline] = useState(false);

  const setMazhabFilter = useCallback((mazhab: string) => {
    setMazhabFilterState(mazhab);
    if (mazhab === "Semua") {
      setTopK((prev) => Math.max(prev, 4));
    }
  }, []);

  const requestNewChat = useCallback(() => {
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
