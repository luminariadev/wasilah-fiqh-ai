# Panduan Deploy Full Vercel (Opsi B: Vercel Services Beta + Neon Postgres)

WasilahFiqh siap dideploy dalam **satu proyek Vercel** menggunakan **Vercel Services (Beta pada seluruh paket Vercel)** sesuai konfigurasi di [vercel.json](../vercel.json).

## 1. Arsitektur Produksi di Vercel

* **Service `frontend` (`src/frontend`):** Aplikasi Next.js 15 + antarmuka Aurora Glassmorphism + PWA (`manifest.webmanifest`, `sw.js`, `offline.html`, ikon kitab-aurora) + Riwayat Percakapan lokal (`localStorage`).
* **Service `backend` (`src/backend/main.py`):** FastAPI Hybrid RAG + `Ethics-in-Code` memakai dependensi ramping [requirements.txt](../requirements.txt) dengan fallback kosinus NumPy eksak untuk serverless, diakses otomatis melalui rewrite `/api/*`. Berkas uji dan eksperimen non-runtime dikecualikan melalui [.vercelignore](../.vercelignore), sedangkan [requirements-dev.txt](../requirements-dev.txt) menyimpan `chromadb` dan `pytest` untuk pengembangan lokal.
* **Penyimpanan Persisten (`POSTGRES_URL` / `DATABASE_URL`):** `HITLStore` (`src/backend/hitl/store.py`) otomatis mendeteksi URL PostgreSQL dari **Neon Postgres (Vercel Marketplace)** untuk menyimpan tiket HITL dan Log Audit secara permanen. Bila belum dihubungkan, backend tetap berjalan aman memakai SQLite sementara di `/tmp/wasilah_hitl.db`.

## 2. Langkah Deploy di Dashboard / CLI Vercel

1. **Siapkan branch produksi:** Pastikan perubahan sudah siap pada branch target repositori Anda (misal `dev/mvp-prototype` untuk pratinjau/uji atau setelah digabung ke branch utama).
2. **Impor / link proyek pada root repositori (`wasilah-fiqh-ai`):** **Jangan** mengubah Root Directory ke `src/frontend` karena [vercel.json](../vercel.json) sudah mengatur service `frontend` dan `backend` sekaligus.
3. **Tambahkan Database Neon Postgres (Disarankan):**
   * Masuk ke **Project Settings > Integrations / Storage > Browse Marketplace > Neon**.
   * Pasang integrasi Neon ke proyek Vercel agar variabel `POSTGRES_URL` / `DATABASE_URL` otomatis terisi, lalu lakukan 1x redeploy.
   * *(Opsional)* Tambahkan `GEMINI_API_KEY` atau `OPENAI_API_KEY` bila ingin mengaktifkan mode sintesis LLM eksternal. Jangan set `NEXT_PUBLIC_API_URL` ke `localhost` pada environment Production/Preview agar frontend otomatis memakai `/api`.
4. **Deploy & Verifikasi PWA:**
   * Buka URL HTTPS hasil deploy dari Vercel (`https://<domain-anda>.vercel.app`).
   * Pastikan judul tab browser tampil **`WAFIQ | Wasilah Fiqh Bersanad`** beserta ikon kitab-aurora, status bilah samping menunjukkan **`376 Rujukan`**, dan `/api/health` mengembalikan `{"status":"ok","corpus_documents":376}`.
   * *(Disarankan untuk produksi)* Tambahkan Environment Variable **`WAFIQ_ADMIN_KEY`** agar panel internal `/admin` (dan `/reviewer`) serta endpoint `/hitl/*`, `/audit/*`, dan `/admin/*` terkunci kata sandi tanpa mewajibkan pengguna umum login.
