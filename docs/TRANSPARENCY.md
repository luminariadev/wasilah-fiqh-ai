# Lembar Pernyataan Kontribusi & Transparansi Penggunaan AI (*Transparency Declaration*)

Dokumen ini disusun untuk memenuhi ketentuan **Tata Tertib dan Integritas Akademik (Pasal 7.1 & 7.2)** pada Panduan Tugas Besar ICT dan Islam:
> *"Mahasiswa diperkenankan menggunakan AI generatif sebagai instrumen bantu penulisan kode atau perbaikan bahasa, namun wajib menyertakan lembar pernyataan kontribusi dan atribusi keterbukaan (transparency declaration)."*

---

## 1. Pernyataan Kontribusi Anggota Kelompok 9 (Kelas D)

| Peran | Nama Mahasiswa | NIM | Akun GitHub | Ruang Lingkup Kontribusi Nyata |
| :--- | :--- | :---: | :--- | :--- |
| **Role 1** | Rizki Maulana | `1237050088` | `@rizkimauln` | Perencanaan proyek, verifikasi dalil & korpus (`sharia-verified`), *Ethics-in-Code Matrix*, pengujian kepatuhan etika, & koordinasi Q&A |
| **Role 2** | Rizkia Nuari Fujiana | `1237050063` | `@luminariadev` | Desain arsitektur, inisialisasi repo, implementasi Hybrid RAG, `src/ethics_core/`, FastAPI & HITL Queue, skrip evaluasi & pengujian |
| **Role 3** | Rifky Daffa Pratama | `1237050095` | `@rifkyprataama` | Kurasi korpus fatwa DSN-MUI/MUI, pengembangan frontend Next.js + Tailwind, visualisasi grafik & laporan IEEE (8–12 hlm), video demo 1080p |

---

## 2. Log Penggunaan AI Generatif & Verifikasi Manusia

| Tanggal | Fase / PR | Anggota | Instrumen AI | Tujuan Pemakaian | Verifikasi & Validasi Manusia |
| :---: | :---: | :--- | :--- | :--- | :--- |
| 2026-11-28 | M0 (Kickoff) | Rizkia (`@luminariadev`) | Antigravity AI Assistant | Perancangan struktur monorepo, template GitHub/Kanban, dan draf awal dokumen tata kelola (`README.md`, `KANBAN_WORKFLOW.md`, `sharia_references.md`) | Seluruh struktur diperiksa manual; dalil Al-Qur'an (QS. An-Nahl: 43, QS. Al-Isra: 36), kaidah fikih, dan rujukan Fatwa MUI No. 24/2017 diverifikasi terhadap sumber primer sebelum disimpan |
| 2026-11-28 | M1–M2 (#5, #10–#12, #15) | Rizkia (`@luminariadev`) | Antigravity AI Assistant | Penyusunan dokumen arsitektur/API, implementasi Hybrid Retrieval (`BM25 + ChromaDB`), modul `src/ethics_core/`, FastAPI backend + SQLite HITL store, serta unit/integration tests | Seluruh konten seed *Matan Safinatun Najah* dan perbandingan 4 mazhab diverifikasi terhadap referensi otoritatif; seluruh test suite `pytest tests/functional/` dieksekusi langsung hingga lulus 100% |
| 2026-11-28 | MVP Branch (`dev/mvp-prototype`) | Rizkia (`@luminariadev`) | Antigravity AI Assistant | Perluasan 28 dokumen korpus bersanad (Safinatun Najah, Minhajut Thalibin, Abu Syuja'/Fathul Qarib, komparasi 4 mazhab, DSN-MUI/MUI), pengembangan frontend Next.js + Tailwind, uji kepatuhan etika, & benchmark evaluasi 55 pertanyaan (`seed=42`) | Rantai sanad keilmuan & dalil diverifikasi terhadap literatur Syafi'iyah dan fatwa MUI resmi; `npm run build` lulus tanpa error; seluruh 18 tes `pytest` lulus 100%; seluruh angka evaluasi dihasilkan riil oleh `experiments/run_eval.py` |
| 2026-11-28 | UX & Retrieval Upgrade (`dev/mvp-prototype`) | Rizkia (`@luminariadev`) | Antigravity AI Assistant | Perluasan korpus menjadi 35 dokumen bersanad (`SAF-007`–`FQ-001`), normalisasi ejaan fikih Indonesia (`FIQH_CANONICAL_MAP`), penyetelan bobot RRF & filter presisi sekunder, prosa natural bebas tanda hubung AI (`clean_prose`), SSE streaming (`/ask/stream`), penanganan salam/OOD/ngawur & `/corpus/list`, serta desain ulang UI *Aurora Glassmorphism* mengacu `design/` | `pytest -v` lulus 21/21 tes (100%); `npm run build` (`next build` 15.5.29) lulus exit 0; evaluasi 63 pertanyaan (`48` in-domain + `15` OOD) mode `hybrid` menghasilkan `Recall@3=0.9844`, `Precision@3=0.8993`, `MRR=1.0000`, `In-Domain Answer=1.0000`, `True Abstention=1.0000`, `Citation Faith.=1.0000` (`experiments/run_eval.py`) |
| 2026-11-28 | UI/UX Polish & Hukum Air Calibration (`dev/mvp-prototype`) | Rizkia (`@luminariadev`) | Antigravity AI Assistant | Penambahan 2 dokumen Hukum Air (`ABSY-007`, `SAF-013`) menjadi 37 dokumen bersanad, kalibrasi skor relevansi terdukung (`IN-DOMAIN median=0.8516`, `hukum air` `0.8987`, `syarat sah solat` `0.9171`), `WasilahProvider` & `AppShell` persisten lintas rute, rute `/pustaka`, perbaikan font `Plus Jakarta Sans`, grid 2x2 mobile, serta penghilangan scroll berlebih di layar kosong chat | `pytest -v` lulus 22/22 tes (100%); `npm run build` (`next build` 15.5.29) lulus exit 0 (`/`, `/pustaka`, `/reviewer`); evaluasi 65 pertanyaan (`50` in-domain + `15` OOD) mode `hybrid` menghasilkan `Recall@3=0.9650`, `Precision@3=0.9133`, `MRR=1.0000`, `In-Domain Answer=1.0000`, `True Abstention=1.0000` (`experiments/run_eval.py`) |
