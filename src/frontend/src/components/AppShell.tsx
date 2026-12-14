"use client";

import { usePathname } from "next/navigation";
import React from "react";
import AuthModal from "@/components/AuthModal";
import UserHeadbar from "@/components/UserHeadbar";
import UserSidebar from "@/components/UserSidebar";

export default function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const isStandaloneDashboard =
    pathname?.startsWith("/admin") || pathname?.startsWith("/pakar");

  if (isStandaloneDashboard) {
    return <>{children}</>;
  }

  return (
    <div className="h-screen w-full overflow-hidden flex bg-white text-ink-900">
      <UserSidebar />

      <div className="flex-1 min-w-0 h-full flex flex-col overflow-hidden wafiq-canvas">
        <UserHeadbar />
        <main className="flex-1 min-h-0 flex flex-col overflow-hidden">
          {children}
        </main>
      </div>

      <AuthModal />
    </div>
  );
}
