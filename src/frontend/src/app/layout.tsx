import type { Metadata, Viewport } from "next";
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
  applicationName: "WAFIQ",
  title: {
    default: "WAFIQ | Wasilah Fiqh Bersanad",
    template: "%s | WAFIQ",
  },
  description:
    "WAFIQ (Wasilah Fiqh): Asisten pencarian rujukan fikih bersanad berbasis kitab Mazhab Syafi'i (Safinatun Najah, Kasyifatus Saja, Fathul Qorib), Fatwa MUI, dan Ethics-in-Code.",
  manifest: "/manifest.webmanifest",
  appleWebApp: {
    capable: true,
    statusBarStyle: "default",
    title: "WAFIQ",
  },
  icons: {
    icon: [
      { url: "/favicon.ico", sizes: "any" },
      { url: "/icons/icon.svg", type: "image/svg+xml" },
      { url: "/icons/icon-192.png", sizes: "192x192", type: "image/png" },
    ],
    apple: [{ url: "/icons/icon-192.png", sizes: "192x192", type: "image/png" }],
  },
};

export const viewport: Viewport = {
  themeColor: "#1D4ED8",
  width: "device-width",
  initialScale: 1,
  viewportFit: "cover",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="id" className={plusJakarta.variable}>
      <body
        className={`${plusJakarta.className} ${plusJakarta.variable} wafiq-canvas min-h-screen font-sans antialiased text-ink-900 selection:bg-brand-100 selection:text-brand-700`}
      >
        <WasilahProvider>
          <AppShell>{children}</AppShell>
        </WasilahProvider>
      </body>
    </html>
  );
}
