# `src/frontend/`: Antarmuka Web Next.js + Aurora Glassmorphism

Aplikasi web interaktif **WAFIQ (Wasilah Fiqh)** berbasis **Next.js (App Router) + TypeScript + Tailwind CSS**, mengadaptasi desain *Soft Pastel Glassmorphism & Aurora Mesh* yang disesuaikan khusus untuk penelusuran fikih bersanad.

## Halaman & Fitur
1. **Smart Chat Fikih (`/`):**
   - Tampilan awal dengan *iridescent AI orb*, sapaan hangat, dan 4 kartu topik fikih siap klik.
   - Percakapan multi-giliran (*multi-turn chat*) dengan *progressive streaming* (`POST /ask/stream`) seperti asisten AI modern.
   - Tombol *Salin*, badge status verifikasi etika, serta *drawer* **Rujukan & Sanad** yang menampilkan kitab/fatwa, dalil utama, dan rantai sanad keilmuan.
2. **Panel Admin & Reviewer HITL (`/admin`, alias `/reviewer`):** Antrean tinjauan pertanyaan *Tawaqquf* atau *istifta sensitif* dengan formulir keputusan pakar, Log Audit & Gap Korpus, serta Status Sistem yang diproteksi `WAFIQ_ADMIN_KEY`.
3. **Pustaka Kitab & Fatwa (`/pustaka`):** Menampilkan seluruh 396 rujukan kitab Syafi'i & Fatwa MUI bersanad lengkap dengan teks Arab asli (`matan_ar`), pencarian, paginasi, serta filter per sumber.

## Menjalankan Secara Lokal
```powershell
cd src/frontend
npm install
npm run dev
```
Aplikasi berjalan di `http://localhost:3000` (pastikan backend FastAPI berjalan di `http://localhost:8000`).
