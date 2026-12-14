"use client";

import React, { createContext, useContext } from "react";
import { UserProfile } from "@/lib/api";

export interface AdminPortalContextValue {
  adminUser: UserProfile;
  adminToken: string;
  setAdminUser: React.Dispatch<React.SetStateAction<UserProfile | null>>;
  refreshTick: number;
  isRefreshing: boolean;
  setIsRefreshing: (val: boolean) => void;
}

const AdminPortalContext = createContext<AdminPortalContextValue | null>(null);

export function AdminPortalProvider({
  value,
  children,
}: {
  value: AdminPortalContextValue;
  children: React.ReactNode;
}) {
  return (
    <AdminPortalContext.Provider value={value}>
      {children}
    </AdminPortalContext.Provider>
  );
}

export function useAdminPortal(): AdminPortalContextValue {
  const ctx = useContext(AdminPortalContext);
  if (!ctx) {
    throw new Error("useAdminPortal harus digunakan di dalam AdminLayout.");
  }
  return ctx;
}
