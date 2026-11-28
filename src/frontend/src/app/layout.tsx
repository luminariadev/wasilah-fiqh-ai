import type { Metadata } from "next";
import { Plus_Jakarta_Sans } from "next/font/google";
import AppShell from "@/components/AppShell";
import { WasilahProvider } from "@/components/WasilahProvider";
import "./globals.css";

const plusJakarta = Plus_Jakarta_Sans({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700", "800"],
  variable: "--font-jakarta",
  display: "swap",
});

export const metadata: Metadata = {
  title: "WasilahFiqh — Asisten Pencarian Rujukan Fikih Bersanad",
  description:
    "Asisten AI Fikih Terbimbing Berbasis Kitab Syafi'iyah Bersanad, Komparasi 4 Mazhab, Fatwa MUI, dan Ethics-in-Code.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="id" className={plusJakarta.variable}>
      <body
        className={`${plusJakarta.className} ${plusJakarta.variable} aurora-bg min-h-screen font-sans antialiased text-ink-900 selection:bg-brand-100 selection:text-brand-600`}
      >
        <WasilahProvider>
          <AppShell>{children}</AppShell>
        </WasilahProvider>
      </body>
    </html>
  );
}
