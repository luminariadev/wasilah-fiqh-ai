# `src/frontend/`: Antarmuka Web Next.js 15 + RBAC 3 Portal + PWA

Aplikasi web **WAFIQ (Wasilah Fiqih AI)** berbasis **Next.js 15 (App Router) + React 19 + TypeScript + Tailwind CSS**, dilengkapi dukungan Progressive Web App (PWA) dan rendering matan Arab berstandar tipografi Kementerian Agama RI **LPMQ Isep Misbah**.

## Portal & Fitur Utama
1. **Portal User (`/` & `/pustaka`):**
   - **Smart Chat Fikih (`/`):** Percakapan multi-giliran dengan *progressive streaming* (`POST /ask/stream`), filter mazhab (**Semua**, **Syafi'i**, **Fatwa MUI**), lencana verifikasi korpus, tombol umpan balik *Sesuai* / *Tidak Sesuai*, serta tautan sitasi langsung (`?doc=<id>`). Mode tamu berjalan tanpa pelacakan profil server (*Amanah Privasi*), sedangkan pengguna masuk mendapatkan riwayat chat tersimpan di basis data.
   - **Pustaka Rujukan (`/pustaka`):** Katalog **396 dokumen bersanad** lengkap dengan matan Arab (`LPMQ Isep Misbah`), terjemahan/penjelasan, pencarian, paginasi, dan filter sumber.
2. **Portal Pakar (`/pakar/*`):**
   - Antrean tinjauan *Human-in-the-Loop* (HITL) dengan tab status (`Semua Tiket`, `Menunggu`, `Terverifikasi`, `Dikoreksi`, `Ditolak`) serta modal telaah untuk meninjau pertanyaan, sitasi ditarik, dan keputusan (`verified`, `corrected`, `rejected`).
3. **Portal Admin (`/admin`, `/admin/audit`, `/admin/sistem`):**
   - **Manajemen Akun (`/admin`):** CRUD akun `user`, `pakar`, dan `admin` dengan isolasi token per portal.
   - **Log Audit & Ekspor (`/admin/audit`):** Pemantauan jejak interaksi, topik *gap* korpus, umpan balik pengguna, dan ekspor `.jsonl`/`.csv`.
   - **Status Sistem (`/admin/sistem`):** Observabilitas koneksi Neon PostgreSQL / SQLite, penyedia LLM aktif, status cache vektor `artifact_npz`, serta statistik korpus.

## Menjalankan Secara Lokal
```powershell
cd src/frontend
npm install
npm run dev
```
Aplikasi berjalan di `http://localhost:3000` (pastikan backend FastAPI berjalan di `http://localhost:8000`).
