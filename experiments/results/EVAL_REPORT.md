# Hasil Evaluasi Reproducible WasilahFiqh (`seed=42`)

- **Total Dokumen Korpus:** 376 (`curated`)
- **Total Pertanyaan Uji:** 142 (121 *in-domain*, 21 *out-of-domain / adversarial*)
- **Abstention Threshold:** `0.25` | **Top-K:** `3`

| Mode | Recall@3 | Precision@3 | MRR | In-Domain Answer | True Abstention | Abstention Acc | Citation Faith. | Mazhab Attr. | Mean Latency (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `bm25` | 0.9683 | 0.7025 | 0.9876 | 1.0000 | 0.5714 | 0.9366 | 1.0000 | 1.0000 | 18.24 |
| `dense` | 0.8994 | 0.8361 | 0.9380 | 0.9752 | 0.9524 | 0.9718 | 1.0000 | 1.0000 | 17.56 |
| `hybrid` | 0.9725 | 0.7920 | 0.9959 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 18.94 |
