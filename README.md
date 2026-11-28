# WasilahFiqh (`wasilah-fiqh-ai`)

**Asisten AI Fikih Terbimbing Berbasis Model Fatwa Hibrida (*Hybrid RAG + Ethics-in-Code + Human-in-the-Loop*)**

Proyek Tugas Besar Mata Kuliah **ICT dan Islam** (`201004-705-03-005`)  
Program Studi Teknik Informatika, Fakultas Sains dan Teknologi  
**Universitas Islam Negeri (UIN) Sunan Gunung Djati Bandung** — Tahun Akademik 2026/2027  
**Kelompok 9 (Kelas D)**

---

## 1. Latar Belakang & Prinsip Dasar

Penggunaan Large Language Model (LLM) umum pada ranah keagamaan berisiko menimbulkan halusinasi dalil, pencampuran rujukan tanpa sanad, dan otorisasi fatwa sepihak oleh algoritma. **WasilahFiqh** dibangun berdasarkan **Topik A** panduan tugas besar dengan menempatkan AI secara tegas sebagai **alat bantu pencarian (*wasilah*)** — bukan mufti independen — selaras dengan kaidah fikih *al-wasail laha ahkamul maqashid* dan prinsip *Maqashid Syariah* (*Hifz al-Din* dan *Hifz al-Aql*).

Fokus korpus awal dibatasi secara terkurasi pada **25–40 dokumen rujukan primer terverifikasi**: kitab fikih **mazhab Syafi'iyah** (seperti *Matan Safinatun Najah*) sebagai rujukan utama, dukungan komparatif **empat mazhab** (Syafi'i, Hanafi, Maliki, Hanbali) yang **wajib dikutip eksplisit mazhab dan sumber kitabnya**, serta kompilasi **Fatwa DSN-MUI / MUI** (seperti Fatwa MUI No. 24/2017).

Dokumentasi teknis arsitektur dan API:
* [docs/architecture.md](docs/architecture.md)
* [docs/api_spec.md](docs/api_spec.md)

---

## 2. Tim Pengembang & Pembagian Peran

| Peran | Anggota | NIM | GitHub | Tanggung Jawab Utama |
| :--- | :--- | :---: | :--- | :--- |
| **Role 1:** Project Leader, Sharia Compliance Analyst & QA Lead | **Rizki Maulana** | `1237050088` | [@rizkimauln](https://github.com/rizkimauln) | Manajemen milestone, verifikasi dalil/korpus (`sharia-verified`), *Ethics-in-Code Matrix*, pengujian kepatuhan etika, & koordinasi sidang Q&A |
| **Role 2:** Lead Software / AI Developer | **Rizkia Nuari Fujiana** | `1237050063` | [@luminariadev](https://github.com/luminariadev) | Arsitektur sistem, *Hybrid Retrieval* (BM25 + ChromaDB), modul `src/ethics_core/`, FastAPI backend & HITL Queue, dokumentasi API, & evaluasi terotomasi |
| **Role 3:** Data Engineer, UI/UX & Technical Writer | **Rifky Daffa Pratama** | `1237050095` | [@rifkyprataama](https://github.com/rifkyprataama) | Kurasi & skema metadata korpus fatwa, frontend Next.js/React + Tailwind (Chat, Panel Sitasi, Dashboard HITL), grafik & naskah IEEE (8–12 hlm), serta video demo 1080p |

---

## 3. Arsitektur *Ethics-in-Code* (`src/ethics_core/`)

Integrasi etika syariah dirancang eksplisit di dalam kode pada modul terpisah `src/ethics_core/`:

1. **Wasilah Guardrail:** Menyematkan posisi sistem sebagai instrumen penelusuran rujukan (*wasilah*) dan mencegah klaim penetapan hukum mandiri (*istifta/ifta* otomatis).
2. **Abstention Gate (*Tawaqquf* Otomatis):** Menolak mengarang jawaban apabila skor relevansi *hybrid retrieval* berada di bawah ambang batas (*threshold*), lalu otomatis mengarahkan pertanyaan ke antrean *Human-in-the-Loop*.
3. **Strict Citation Verifier:** Memvalidasi setiap `citation_id` / nomor fatwa pada keluaran model agar 100% cocok dengan dokumen yang benar-benar terambil dari basis data vektor.
4. **Human-in-the-Loop (HITL) Escalation Queue:** Mengalihkan pertanyaan berisiko tinggi atau rendah keyakinan ke dasbor reviewer manusia (pakar/ustadz) beserta *audit log* di SQLite.

---

## 4. Rencana Stack Teknologi

* **Backend & AI/RAG:** Python 3.11, FastAPI (OpenAPI/Swagger), ChromaDB, `rank-bm25`, `sentence-transformers`, SQLite, dengan mode *fallback* anti-crash.
* **Frontend:** Next.js (React) + Tailwind CSS.
* **Pengujian & Evaluasi:** `pytest` (uji fungsional + *ethical compliance tests*), skrip evaluasi `seed=42`, dan `matplotlib` untuk visualisasi metrik laporan IEEE.

---

## 5. Struktur Repositori

```text
wasilah-fiqh-ai/
├── .github/                  # Template Issue & Pull Request + alur review
├── docs/                     # Proposal, ledger dalil, AI transparency, & panduan Kanban
├── src/
│   ├── ethics_core/          # Guardrail syariah eksplisit (Wasilah, Abstention, Verifier)
│   ├── backend/              # FastAPI, Hybrid RAG pipeline, & HITL Queue
│   └── frontend/             # Aplikasi web Next.js + Tailwind CSS
├── data/                     # Skema & korpus fatwa terkurasi + golden evaluation set
├── experiments/              # Skrip benchmark reproducible (seed=42) & output grafik IEEE
├── tests/
│   ├── functional/           # Uji integrasi & API
│   └── ethical_compliance/   # Uji otomatis kepatuhan etika syariah & anti-halusinasi
├── paper/                    # Naskah ilmiah format IEEE (8–12 halaman)
└── demo/                     # Storyboard video demo 1080p & Q&A defense playbook
```

---

## 6. Alur Kerja & Integritas Akademik

* **Kanban Workflow:** Lihat [docs/KANBAN_WORKFLOW.md](docs/KANBAN_WORKFLOW.md) untuk aturan kolom, *WIP limit*, dan syarat label `sharia-verified`.
* **Prinsip *Al-Shidq* & Transparansi AI:** Seluruh rujukan dalil wajib tercatat di [docs/sharia_references.md](docs/sharia_references.md) dan setiap penggunaan AI generatif wajib dicatat secara terbuka di [docs/TRANSPARENCY.md](docs/TRANSPARENCY.md) sesuai ketentuan integritas akademik tugas besar.
