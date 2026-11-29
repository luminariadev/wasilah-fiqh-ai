# Hasil Evaluasi Reproducible WasilahFiqh (`seed=42`)

- **Total Dokumen Korpus:** 296 (`curated`)
- **Total Pertanyaan Uji:** 87 (72 *in-domain*, 15 *out-of-domain / adversarial*)
- **Abstention Threshold:** `0.25` | **Top-K:** `3`

| Mode | Recall@3 | Precision@3 | MRR | In-Domain Answer | True Abstention | Abstention Acc | Citation Faith. | Mazhab Attr. | Mean Latency (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `bm25` | 0.9514 | 0.7986 | 0.9861 | 1.0000 | 0.7333 | 0.9540 | 1.0000 | 1.0000 | 13.16 |
| `dense` | 0.9306 | 0.9375 | 0.9653 | 0.9861 | 1.0000 | 0.9885 | 1.0000 | 1.0000 | 14.50 |
| `hybrid` | 0.9514 | 0.9005 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 17.40 |
