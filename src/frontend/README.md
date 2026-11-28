# `src/frontend/` — Antarmuka Web Next.js + Tailwind CSS

Direktori aplikasi web interaktif **WasilahFiqh** berbasis **Next.js (App Router) + TypeScript + Tailwind CSS**.

## Halaman & Fitur
1. **Asisten Pencarian Fikih (`/`):** Antarmuka tanya-jawab dengan banner prinsip *wasilah*, filter fokus mazhab (*Syafi'i Utama*, *Semua 4 Mazhab + MUI*, Hanafi, Maliki, Hanbali, MUI), pilihan mode *retrieval* (Hybrid/BM25/Dense), indikator kepatuhan `ethics_core`, dan panel bukti kutipan lengkap dengan **Dalil Utama** serta **Rantai Sanad Keilmuan**.
2. **Dashboard Reviewer HITL (`/reviewer`):** Daftar antrean pertanyaan eskalasi (*Tawaqquf* / *istifta sensitif*) beserta formulir verifikasi/koreksi untuk pakar atau Role 1.

## Menjalankan Secara Lokal
```powershell
cd src/frontend
npm install
npm run dev
```
Aplikasi berjalan di `http://localhost:3000` (pastikan backend FastAPI berjalan di `http://localhost:8000`).
