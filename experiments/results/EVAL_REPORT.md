# Hasil Evaluasi Reproducible WasilahFiqh (`seed=42`)

- **Total Dokumen Korpus:** 347 (`curated`)
- **Total Pertanyaan Uji:** 115 (94 *in-domain*, 21 *out-of-domain / adversarial*)
- **Abstention Threshold:** `0.25` | **Top-K:** `3`

| Mode | Recall@3 | Precision@3 | MRR | In-Domain Answer | True Abstention | Abstention Acc | Citation Faith. | Mazhab Attr. | Mean Latency (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `bm25` | 0.9840 | 0.7801 | 0.9947 | 1.0000 | 0.6190 | 0.9304 | 1.0000 | 1.0000 | 16.70 |
| `dense` | 0.9131 | 0.8723 | 0.9468 | 0.9894 | 0.9524 | 0.9826 | 1.0000 | 1.0000 | 17.26 |
| `hybrid` | 0.9787 | 0.8387 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 17.34 |
