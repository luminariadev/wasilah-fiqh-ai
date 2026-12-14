"use client";

import React, { createContext, useContext } from "react";
import { HITLTicket, UserProfile } from "@/lib/api";

export interface PakarPortalContextValue {
  pakarUser: UserProfile;
  pakarToken: string;
  tickets: HITLTicket[];
  loading: boolean;
  error: string | null;
  setError: (err: string | null) => void;
  reloadQueue: () => Promise<void>;
}

const PakarPortalContext = createContext<PakarPortalContextValue | null>(null);

export function PakarPortalProvider({
  value,
  children,
}: {
  value: PakarPortalContextValue;
  children: React.ReactNode;
}) {
  return (
    <PakarPortalContext.Provider value={value}>
      {children}
    </PakarPortalContext.Provider>
  );
}

export function usePakarPortal(): PakarPortalContextValue {
  const ctx = useContext(PakarPortalContext);
  if (!ctx) {
    throw new Error("usePakarPortal harus digunakan di dalam PakarLayout.");
  }
  return ctx;
}
