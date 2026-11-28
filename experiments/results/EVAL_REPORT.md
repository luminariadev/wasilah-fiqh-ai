# Hasil Evaluasi Reproducible WasilahFiqh (`seed=42`)

- **Total Dokumen Korpus:** 84 (`curated`)
- **Total Pertanyaan Uji:** 85 (70 *in-domain*, 15 *out-of-domain / adversarial*)
- **Abstention Threshold:** `0.25` | **Top-K:** `3`

| Mode | Recall@3 | Precision@3 | MRR | In-Domain Answer | True Abstention | Abstention Acc | Citation Faith. | Mazhab Attr. | Mean Latency (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `bm25` | 0.9321 | 0.7881 | 0.9857 | 1.0000 | 0.8000 | 0.9647 | 1.0000 | 1.0000 | 5.05 |
| `dense` | 0.9357 | 0.9357 | 0.9786 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 4.68 |
| `hybrid` | 0.9429 | 0.8714 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 4.84 |
