# Panduan Deploy Full Vercel (Opsi B: Vercel Services Beta + Neon Postgres)

**WAFIQ (Wasilah Fiqih AI)** dideploy dalam **satu proyek Vercel** menggunakan **Vercel Services (Beta)** sesuai konfigurasi di [vercel.json](../vercel.json).

## 1. Arsitektur Produksi di Vercel

* **Service `frontend` (`src/frontend`):** Aplikasi Next.js 15 + antarmuka 3 portal terpisah (`/`, `/pustaka`, `/pakar`, `/admin`, `/admin/audit`, `/admin/sistem`) + font Arab standar **LPMQ Isep Misbah** + PWA (`manifest.webmanifest`, `sw.js`, `offline.html`).
* **Service `backend` (`src/backend/main.py`):** FastAPI Hybrid RAG + `Ethics-in-Code` (`src/ethics_core/`) memakai dependensi ramping [requirements.txt](../requirements.txt) dan artefak vektor pra-komputasi tervalidasi hash SHA-256 (`data/models/wafiq_dense_vectors.npz` + *auto-fallback* kosinus NumPy untuk serverless), diakses melalui rewrite `/api/*`. Berkas uji dan non-runtime dikecualikan melalui [.vercelignore](../.vercelignore).
* **Penyimpanan Persisten (`POSTGRES_URL` / `DATABASE_URL`):** `HITLStore` (`src/backend/hitl/store.py`) otomatis mendeteksi URL PostgreSQL dari **Neon Postgres (Vercel Marketplace)** untuk menyimpan akun RBAC (`users`), sesi (`auth_sessions`), riwayat chat terautentikasi, tiket HITL (`hitl_tickets`), dan jejak audit (`audit_logs`). Bila belum dihubungkan, backend jatuh aman ke SQLite sementara di `/tmp/wasilah_hitl.db`.

## 2. Langkah Deploy di Dashboard / CLI Vercel

1. **Siapkan branch produksi:** Pastikan perubahan terbaru berada di `main`.
2. **Impor / link proyek pada root repositori (`wasilah-fiqh-ai`):** Jangan mengubah Root Directory ke `src/frontend` karena [vercel.json](../vercel.json) mengoordinasikan service `frontend` dan `backend` sekaligus.
3. **Konfigurasi Database & Environment Variables (Production):**
   * Hubungkan **Neon Postgres** dari Vercel Marketplace agar `POSTGRES_URL` / `DATABASE_URL` terisi otomatis.
   * Wajib set kredensial akun bawaan produksi secara aman via Vercel Environment Variables: `DEFAULT_ADMIN_EMAIL`, `DEFAULT_ADMIN_PASSWORD`, `DEFAULT_PAKAR_EMAIL`, `DEFAULT_PAKAR_PASSWORD` (karena mode produksi `VERCEL=1` menolak inisialisasi sandi default lemah).
   * *(Opsional)* Tambahkan `WAFIQ_ADMIN_KEY`, `GEMINI_API_KEY` / `OPENAI_API_KEY`, atau `CORS_ORIGINS`. Jangan set `NEXT_PUBLIC_API_URL` ke `localhost` pada environment Production/Preview agar frontend otomatis memakai `/api`.
4. **Deploy & Verifikasi:**
   * Buka URL HTTPS hasil deploy (mis. `https://wasilah-fiqh-ai.vercel.app`).
   * Pastikan judul tab tampil **`WAFIQ | Wasilah Fiqh Bersanad`**, Pustaka Rujukan menampilkan **`396` dokumen**, dan `/api/health` mengembalikan `{"status":"ok","corpus_documents":396}`.
