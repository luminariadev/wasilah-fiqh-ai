import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "WasilahFiqh — Asisten Pencarian Fatwa & Kitab Fikih Terbimbing",
  description:
    "Hybrid RAG Berbasis Kitab Syafi'iyah Bersanad, Komparasi 4 Mazhab, Fatwa MUI, dan Ethics-in-Code (ICT & Islam — UIN SGD Bandung).",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="id">
      <body className="min-h-screen antialiased bg-ivory text-slate-800">
        {children}
      </body>
    </html>
  );
}
