# Panduan Alur Kerja Kanban & Git (`WasilahFiqh`)

Dokumen ini menjadi pedoman bersama untuk menjaga pengerjaan Tugas Besar **ICT dan Islam** tetap terstruktur di **GitHub Projects Kanban Board**.

---

## 1. Struktur 5 Kolom Kanban & Aturan WIP

| Kolom | Makna & Kriteria Masuk | Batas WIP (*Work in Progress*) |
| :--- | :--- | :--- |
| **`Backlog`** | Semua card yang sudah direncanakan untuk milestone berikutnya. | Tidak dibatasi |
| **`Ready`** | Card prioritas terdekat yang deskripsi & *Acceptance Criteria*-nya sudah jelas dan siap dikerjakan. | Maks. 6 card |
| **`In Progress`** | Card yang sedang aktif dikerjakan oleh PIC terkait. | **Maks. 1–2 card per anggota** |
| **`In Review / Sharia QA`** | Pull Request (PR) sudah dibuka dan menunggu review teknis (Role 2) dan/atau validasi dalil/etika (Role 1). | Tidak dibatasi |
| **`Done`** | PR sudah di-*merge* ke `main`, seluruh uji terkait lulus, dan dokumen pendukung diperbarui. | — |

---

## 2. Konvensi Branch & Commit

Gunakan branch terpisah dari `main` untuk setiap card:
* `feat/<nomor-issue>-<ringkas>` — fitur backend, RAG, atau frontend (contoh: `feat/10-hybrid-retrieval`)
* `ethics/<nomor-issue>-<ringkas>` — modul `src/ethics_core/` dan uji kepatuhan (contoh: `ethics/11-abstention-gate`)
* `corpus/<nomor-issue>-<ringkas>` — kurasi & skema fatwa (contoh: `corpus/8-dsn-mui-batch1`)
* `docs/<nomor-issue>-<ringkas>` — proposal, ledger dalil, README, paper IEEE (contoh: `docs/4-ethics-matrix`)

Gunakan format pesan commit yang jelas: `feat:`, `fix:`, `docs:`, `test:`, `chore:`, `refactor:`.

---

## 3. Gerbang Review (`sharia-verified` Gate)

1. Setiap PR yang mengubah kode inti (`src/`) wajib dicek oleh **Role 2 (`@luminariadev`)**.
2. Setiap PR yang menambah atau mengubah korpus fatwa (`data/corpus/`), `docs/sharia_references.md`, atau aturan di `src/ethics_core/` **wajib mendapat persetujuan Role 1 (`@rizkimauln`)** dan diberi label **`sharia-verified`** sebelum masuk `Done`.
3. Setiap PR yang melibatkan bantuan AI generatif wajib mencatat ringkasan pemakaian dan verifikasinya pada [TRANSPARENCY.md](TRANSPARENCY.md).
