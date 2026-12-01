# Hasil Evaluasi Reproducible WasilahFiqh (`seed=42`)

- **Total Dokumen Korpus:** 396 (`curated`)
- **Total Pertanyaan Uji:** 160 (139 *in-domain*, 21 *out-of-domain / adversarial*)
- **Abstention Threshold:** `0.25` | **Top-K:** `3`

| Mode | Recall@3 | Precision@3 | MRR | In-Domain Answer | True Abstention | Abstention Acc | Citation Faith. | Mazhab Attr. | Mean Latency (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `bm25` | 0.9640 | 0.6882 | 0.9820 | 1.0000 | 0.6667 | 0.9563 | 1.0000 | 1.0000 | 19.30 |
| `dense` | 0.8945 | 0.8213 | 0.9233 | 0.9784 | 0.9524 | 0.9750 | 1.0000 | 1.0000 | 18.39 |
| `hybrid` | 0.9652 | 0.7854 | 0.9916 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 19.76 |
