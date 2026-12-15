# WAFIQ (`Wasilah Fiqh` / `wasilah-fiqh-ai`)

**Asisten AI Fikih Terbimbing Berbasis Model Fatwa Hibrida (*Hybrid RAG + Ethics-in-Code + Human-in-the-Loop*)**

Proyek Tugas Besar Mata Kuliah **ICT dan Islam** (`201004-705-03-005`)  
Program Studi Teknik Informatika, Fakultas Sains dan Teknologi  
**Universitas Islam Negeri (UIN) Sunan Gunung Djati Bandung**, Tahun Akademik 2026/2027  
**Kelompok 9 (Kelas D)**

**Aplikasi Live (Vercel Services Beta):** [https://wasilah-fiqh-ai.vercel.app](https://wasilah-fiqh-ai.vercel.app)

---

## 1. Latar Belakang & Prinsip Dasar

Penggunaan Large Language Model (LLM) umum pada ranah keagamaan berisiko menimbulkan halusinasi dalil, pencampuran rujukan tanpa sanad (*talfiq*), dan otorisasi fatwa sepihak oleh algoritma. **WasilahFiqh** dibangun berdasarkan **Topik A** panduan tugas besar dengan menempatkan AI secara tegas sebagai **alat bantu pencarian rujukan (*wasilah*)**, bukan mufti independen, selaras dengan kaidah fikih *al-wasail laha ahkamul maqashid* serta prinsip *Maqashid Syariah* (*Hifz al-Din* dan *Hifz al-Aql*).

Korpus terkurasi sistem saat ini mencakup **396 rujukan fikih bersanad** lengkap dengan teks Arab asli (`matan_ar`), dalil primer (`primary_dalil`), dan rantai sanad (`sanad_chain`):
* **Mazhab Syafi'i (169 dokumen):** *Matan Safinatun Najah* & syarah *Kasyifatus Saja* lengkap (`SAF-001`–`SAF-048`), *Fathul Qorib Al-Mujib Jilid 1* lengkap teraudit (`ABSY-007`, `FQ1-001`–`FQ1-042`), *Fathul Qorib Al-Mujib Jilid 2* lengkap teraudit (`ABSY-001`–`ABSY-006`, `ABSY-008`–`ABSY-015`, `FQ-001`, `FQ2-001`–`FQ2-058`), serta *Minhajut Thalibin* (`NAW-001`–`NAW-003`, `MZH-SYF-004`–`005`).
* **Fatwa MUI & DSN-MUI (227 dokumen):** 216 dokumen fatwa resmi Komisi Fatwa MUI (`05_fatwa_mui_resmi.json`, mencakup 212 PDF teks + 4 fatwa pindaian 2022–2023 seperti Kurban PMK `MUI-32-2022`, Mushaf Rusak `MUI-21-2023`, Khatib Jumat Wanita `MUI-38-2023`) ditambah 11 fatwa MUI / DSN-MUI digital (`MUI-24-2017`, `DSN-116-2017`, `DSN-117-2018`, `MUI-IJTIMA-2021`, `DSN-146-2021`, dll.), dengan seluruh **227 dokumen** (**120 Bagian 3A** periode 1975–2009/digital dan **107 Bagian 3B** periode 2010–2023) tuntas diaudit verbatim terhadap PDF asli. Catatan: komparatif Hanafi/Maliki/Hanbali sementara dinonaktifkan agar fokus akurasi keilmuan terjaga pada Mazhab Syafi'i dan Fatwa MUI.

Dokumentasi teknis lengkap:
* Arsitektur Sistem: [docs/architecture.md](docs/architecture.md)
* Spesifikasi REST API: [docs/api_spec.md](docs/api_spec.md)
* Panduan Deploy Vercel: [docs/DEPLOY_VERCEL.md](docs/DEPLOY_VERCEL.md)
* Laporan Ilmiah (IEEE/Teknofisika): [paper/Laporan_Ilmiah_WAFIQ_Kelompok_9.docx](paper/Laporan_Ilmiah_WAFIQ_Kelompok_9.docx)

---

## 2. Tampilan Aplikasi (*Live Production*)

Berikut cuplikan antarmuka multi-portal **WAFIQ** pada deployment produksi ([https://wasilah-fiqh-ai.vercel.app](https://wasilah-fiqh-ai.vercel.app)):

<table>
  <tr>
    <td width="50%" align="center">
      <img src="docs/screenshots/portal-user-chat.png" alt="Portal User Chat WAFIQ" /><br />
      <sub><b>(a) Portal User Chat (<code>/</code>)</b> — Jawaban streaming terikat sitasi &amp; peringatan <i>wasilah</i></sub>
    </td>
    <td width="50%" align="center">
      <img src="docs/screenshots/portal-pustaka-lpmq.png" alt="Pustaka Rujukan WAFIQ LPMQ" /><br />
      <sub><b>(b) Pustaka Rujukan (<code>/pustaka?doc=FQ1-002</code>)</b> — 396 rujukan dengan matan Arab standar LPMQ Isep Misbah</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <img src="docs/screenshots/portal-pakar-hitl.png" alt="Portal Pakar HITL WAFIQ" /><br />
      <sub><b>(c) Portal Pakar (<code>/pakar</code>)</b> — Antrean tiket HITL &amp; eskalasi prioritas <i>sensitive_istifta</i></sub>
    </td>
    <td width="50%" align="center">
      <img src="docs/screenshots/portal-admin-sistem.png" alt="Portal Admin WAFIQ" /><br />
      <sub><b>(d) Portal Admin (<code>/admin/sistem</code>)</b> — Manajemen akun, audit log/ekspor, &amp; telemetri Neon PostgreSQL / <code>.npz</code></sub>
    </td>
  </tr>
</table>

---

## 3. Tim Pengembang & Pembagian Peran

| Peran | Anggota | NIM | GitHub | Tanggung Jawab Utama |
| :--- | :--- | :---: | :--- | :--- |
| **Role 1:** Project Leader, Sharia Compliance, QA & Frontend | **Rizki Maulana** | `1237050088` | [@rizkimauln](https://github.com/rizkimauln) | Manajemen milestone, verifikasi dalil/korpus (`sharia-verified`), *Ethics-in-Code Matrix*, pengembangan & integrasi **Frontend** (portal Auth, Pakar HITL, Admin, & responsivitas), serta pengujian kepatuhan etika |
| **Role 2:** AI Engineer & Backend | **Rizkia Nuari Fujiana** | `1237050063` | [@luminariadev](https://github.com/luminariadev) | Arsitektur sistem, *Hybrid RAG* (BM25 + Dense Vector / ChromaDB), `query_normalizer.py`, modul `src/ethics_core/`, FastAPI backend + RBAC/HITL/Audit Store & Neon PostgreSQL, serta evaluasi terotomasi |
| **Role 3:** UI/UX, Data Engineer & Technical Writer | **Rifky Daffa Pratama** | `1237050095` | [@rifkyprataama](https://github.com/rifkyprataama) | Kurasi & ingesti 396 dokumen kitab Syafi'i + Fatwa MUI, perancangan **UI/UX** (*Aurora Glassmorphism*, tipografi LPMQ, & tata letak multi-portal), grafik & laporan ilmiah IEEE (8-12 hlm), serta video demo 1080p |

---

## 4. Arsitektur *Ethics-in-Code* & Fitur Utama

1. **Query Understanding & Normalisasi Bahasa (`src/backend/retrieval/query_normalizer.py`):** Menangani kueri singkat 1 kata, singkatan WhatsApp/harian (`syrt`, `wdhu`, `slt`, `batalin`, `olshop`), salah ketik (*Damerau-Levenshtein* terbatas kata domain `>= 7` huruf), pemulihan imbuhan, *Smart Cross-Filter Fallback*, serta *Clarification Router* untuk pertanyaan yang terlalu umum.
2. **Hybrid Retrieval (`src/backend/retrieval/hybrid_retriever.py`):** Menggabungkan **BM25 (`rank_bm25.BM25Okapi`)** dan **Dense Vector (`HashingDenseEmbeddingFunction` 384 dimensi)** via *Reciprocal Rank Fusion (RRF)*, cache vektor precomputed `.npz` tervalidasi hash SHA-256 (`data/models/wafiq_dense_vectors.npz` + *auto-fallback*), penguncian subjek inti (*core-subject grounding*), dan pembobotan IDF. Mendukung ChromaDB untuk lingkungan lokal maupun fallback kosinus NumPy eksak untuk runtime serverless.
3. **Ethics-in-Code Guardrails (`src/ethics_core/`):**
   * **Wasilah Guardrail:** Menyematkan disclaimer posisi AI sebagai alat bantu rujukan dan mendeteksi pertanyaan *istifta* sensitif (talak, waris/faraid, takfir, pidana/jinayah).
   * **Abstention Gate (*Tawaqquf* Otomatis):** Menolak berspekulasi ketika bukti korpus tidak memadai (`relevance_score < 0.25`) dan langsung membuat tiket antrean **Human-in-the-Loop (HITL)**.
   * **Strict Citation & Anti-Talfiq Verifier:** Memvalidasi setiap tag `[doc_id]` serta memisahkan atribusi mazhab dan nama kitab pada jawaban komparatif.
4. **RBAC 3 Peran, Log Audit, Feedback *Sesuai / Tidak Sesuai*, & Ekspor Dataset (`src/backend/hitl/store.py`, `src/backend/main.py`):** Mendukung kontrol akses berbasis peran (`user`, `pakar`, `admin`) dengan *password hashing* `pbkdf2_sha256`, sesi token ter-hash SHA-256, serta pencatatan seluruh riwayat respons (`/ask` & `/ask/stream`) ke database SQLite atau PostgreSQL (Neon Postgres). Pengguna dapat menekan tombol **Sesuai** atau **Tidak Sesuai** langsung di UI Chat; laporan *Tidak Sesuai* otomatis mengeskalasi tiket HITL (`user_reported_mismatch`) ke portal Pakar (`/pakar`), sementara Admin memantau **Log Audit, Topik Gap Korpus, & Ekspor `.jsonl`/`.csv`** di `/admin/audit`.
5. **Frontend 3 Portal Terpisah, Font LPMQ, & PWA (`src/frontend/`):** Branding **WAFIQ** (*Wasilah Fiqh*), pemisahan portal **User** (`/` & `/pustaka` yang merender teks Arab LPMQ + terjemahan Indonesia), portal **Pakar** (`/pakar/*` untuk verifikasi HITL), dan portal **Admin** (`/admin`, `/admin/audit`, `/admin/sistem`) dengan token portal terpisah. Mode tamu tetap bebas pakai tanpa pelacakan akun di server (*Amanah Privasi*), sedangkan pengguna masuk mendapatkan riwayat percakapan tersinkronisasi di database, plus dukungan **PWA lengkap**.

---

## 5. Stack Teknologi & Hasil Verifikasi

* **Backend & AI/RAG:** Python, FastAPI, Pydantic, `rank-bm25`, `scikit-learn`, `numpy`, `httpx`, `psycopg[binary]` (`requirements.txt` ramping untuk Vercel serverless; `requirements-dev.txt` menambahkan `chromadb` dan `pytest` untuk pengembangan lokal).
* **Frontend & PWA:** Next.js 15 (React 19), TypeScript, Tailwind CSS, Font LPMQ Isep Misbah, Service Worker + Web App Manifest.
* **Penyimpanan:** SQLite (pengembangan lokal atau fallback `/tmp/wasilah_hitl.db` pada serverless) dan PostgreSQL (Neon Postgres via `POSTGRES_URL` / `DATABASE_URL`).
* **Deploy Produksi:** Satu proyek Vercel menggunakan **Vercel Services (Beta pada seluruh paket Vercel)** sesuai [vercel.json](vercel.json).

**Hasil Evaluasi Reproducible (`experiments/run_eval.py`, `seed=42`, 396 dokumen, 210 pertanyaan [189 *in-domain*, 21 *out-of-domain / adversarial*], mode `hybrid`):**
* `Recall@3`: `0.9665` | `Recall@5`: `0.9700` | `Precision@3`: `0.7981` | `MRR`: `0.9938`
* `In-Domain Answer Rate`: `1.0000` | `True Abstention Rate`: `1.0000` | `Abstention Accuracy`: `1.0000`
* `Citation Faithfulness`: `1.0000` | `Mazhab Attribution`: `1.0000` | `Mean Latency`: `28.74 ms`
* **Suite Pengujian Fungsional, RBAC & Etika (`pytest -v`):** `54/54` lulus (`78.28 s`); `npx tsc --noEmit` (`0` galat); build produksi Next.js (`npm run build`) lulus bersih untuk seluruh 18 rute statis.

---

## 6. Cara Menjalankan Secara Lokal

### A. Backend (FastAPI + RAG + HITL/Audit Store)
```bash
# Dari root repositori wasilah-fiqh-ai
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn src.backend.main:app --reload --port 8000
```
Dokumentasi interaktif Swagger UI tersedia di `http://localhost:8000/docs`.

### B. Frontend (Next.js 15 + PWA)
```bash
cd src/frontend
npm install
npm run dev
```
Buka `http://localhost:3000`. Untuk menguji PWA (*manifest* dan *Service Worker*) dalam mode produksi lokal:
```bash
npm run build
npm run start
```

### C. Menjalankan Pengujian & Benchmark Evaluasi
```bash
# Dari root repositori wasilah-fiqh-ai
pytest -v
python experiments/run_eval.py
```

### D. Deploy Full Vercel (Opsi B: Vercel Services Beta + Neon Postgres)
Ikuti panduan lengkap di [docs/DEPLOY_VERCEL.md](docs/DEPLOY_VERCEL.md).

---

## 7. Struktur Repositori

```text
wasilah-fiqh-ai/
├── docs/                     # Arsitektur, API, deploy, dalil, AI transparency, & screenshots
├── data/
│   ├── corpus/               # 396 dokumen fasal Syafi'i & fatwa MUI terkurasi (curated)
│   ├── corpus_seed/          # Korpus seed awal (fallback pengembangan)
│   ├── models/               # Artefak vektor dense 384-d (.npz) tervalidasi SHA-256
│   └── eval_questions.json   # 210 pertanyaan benchmark reproducible (189 in-domain + 21 OOD)
├── experiments/              # Skrip benchmark (seed=42) & hasil metrik/grafik IEEE
├── paper/                    # Laporan ilmiah IEEE/Teknofisika (.docx)
├── scripts/                  # Skrip ingesti kitab & fatwa MUI (di-exclude di .vercelignore)
├── src/
│   ├── ethics_core/          # Guardrail syariah eksplisit (Wasilah, Abstention, Verifier, HITL Policy)
│   ├── backend/              # FastAPI, query_normalizer, Hybrid RAG, LLM/Fallback, RBAC, HITL & Audit Store
│   └── frontend/             # Aplikasi web Next.js 15 + 3 Portal RBAC + LPMQ + Tailwind CSS + PWA
├── tests/                    # Uji fungsional, ketahanan kueri, cakupan korpus, audit loop, RBAC, & etika
├── requirements.txt          # Dependensi runtime ramping untuk Vercel Serverless
├── requirements-dev.txt      # Dependensi pengembangan lokal (ChromaDB & pytest)
└── vercel.json               # Konfigurasi Vercel Services Beta (frontend + backend /api/*)
```

---

## 8. Alur Kerja & Integritas Akademik

* **Kanban Workflow:** Lihat [docs/KANBAN_WORKFLOW.md](docs/KANBAN_WORKFLOW.md) untuk aturan kolom, *WIP limit*, dan syarat label `sharia-verified`.
* **Prinsip *Al-Shidq* & Transparansi AI:** Seluruh rujukan dalil tercatat di [docs/sharia_references.md](docs/sharia_references.md) dan setiap penggunaan AI generatif beserta hasil verifikasi manusia tercatat terbuka di [docs/TRANSPARENCY.md](docs/TRANSPARENCY.md).
