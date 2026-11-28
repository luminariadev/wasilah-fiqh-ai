# `experiments/` — Evaluasi Reproducible untuk Laporan IEEE

Seluruh metrik kuantitatif, tabel perbandingan, dan grafik yang dicantumkan pada naskah ilmiah IEEE (8–12 halaman) **wajib dihasilkan langsung** oleh skrip di direktori ini menggunakan *random seed* tetap (`seed=42`) tanpa manipulasi angka (Issue #17 & #18).

## Metrik yang Diukur
1. **Retrieval Quality:** `Recall@k`, `Precision@k`, dan `MRR` (perbandingan BM25 vs Dense Vector vs Hybrid RRF).
2. **Faithfulness & Anti-Halusinasi:** *Citation Fidelity* dan *Abstention Accuracy* (keberhasilan menolak pertanyaan di luar korpus).
3. **System Performance:** Latensi rata-rata & p95 end-to-end.
