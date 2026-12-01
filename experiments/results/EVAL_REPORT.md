# Hasil Evaluasi Reproducible WasilahFiqh (`seed=42`)

- **Total Dokumen Korpus:** 396 (`curated`)
- **Total Pertanyaan Uji:** 185 (164 *in-domain*, 21 *out-of-domain / adversarial*)
- **Abstention Threshold:** `0.25` | **Top-K:** `3`

| Mode | Recall@3 | Precision@3 | MRR | In-Domain Answer | True Abstention | Abstention Acc | Citation Faith. | Mazhab Attr. | Mean Latency (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `bm25` | 0.9644 | 0.7063 | 0.9787 | 1.0000 | 0.6667 | 0.9622 | 1.0000 | 1.0000 | 22.20 |
| `dense` | 0.8902 | 0.8384 | 0.9258 | 0.9756 | 1.0000 | 0.9784 | 1.0000 | 1.0000 | 21.11 |
| `hybrid` | 0.9614 | 0.8049 | 0.9929 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 22.59 |
