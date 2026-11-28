# Panduan Deploy Full Vercel (Opsi B: Vercel Services + Neon Postgres)

WasilahFiqh siap dideploy dalam **satu proyek Vercel** menggunakan **Vercel Services (Beta pada seluruh paket Vercel)** sesuai konfigurasi di [vercel.json](../vercel.json).

## 1. Arsitektur Produksi di Vercel

- **Service `frontend` (`src/frontend`):** Aplikasi Next.js 15 + antarmuka Aurora Glassmorphism + PWA (`manifest.webmanifest`, `sw.js`, ikon fikih-aurora).
- **Service `backend` (`src/backend/main.py`):** FastAPI Hybrid RAG + `Ethics-in-Code` dengan fallback NumPy bila runtime serverless membatasi ChromaDB, diakses otomatis melalui rewrite `/api/*`.
- **Penyimpanan Persisten (`POSTGRES_URL` / `DATABASE_URL`):** `HITLStore` (`src/backend/hitl/store.py`) otomatis mendeteksi URL PostgreSQL dari **Neon Postgres (Vercel Marketplace)** untuk menyimpan tiket HITL dan Log Audit secara permanen. Bila belum dihubungkan, backend tetap berjalan aman memakai SQLite sementara di `/tmp/wasilah_hitl.db`.

## 2. Langkah Deploy di Dashboard / CLI Vercel

1. **Siapkan branch produksi:** Pastikan perubahan sudah digabung ke branch utama repositori GitHub Anda.
2. **Impor repositori di Vercel:** Pilih root repositori utama (`wasilah-fiqh-ai`), **jangan** mengubah Root Directory ke `src/frontend` karena [vercel.json](../vercel.json) sudah mengatur service `frontend` dan `backend` sekaligus.
3. **Tambahkan Database Neon Postgres (Disarankan):**
   - Masuk ke **Project Settings > Integrations / Storage > Browse Marketplace > Neon**.
   - Pasang integrasi Neon ke proyek Vercel agar variabel `POSTGRES_URL` / `DATABASE_URL` otomatis terisi.
   - *(Opsional)* Tambahkan `GEMINI_API_KEY` atau `OPENAI_API_KEY` bila ingin mengaktifkan mode sintesis LLM eksternal. Jangan set `NEXT_PUBLIC_API_URL` ke `localhost` pada environment Production/Preview agar frontend otomatis memakai `/api`.
4. **Deploy & Verifikasi PWA:**
   - Buka URL HTTPS produksi dari Vercel (`https://<domain-anda>.vercel.app`).
   - Pastikan judul tab browser tampil **`WasilahFiqh | Asisten Fikih Bersanad`** beserta ikon kitab-aurora, tombol **Pasang Aplikasi (PWA)** atau ikon install muncul di Chrome/Edge/Android/iOS, dan `/api/health` mengembalikan `{"status":"ok","corpus_documents":84}`.
