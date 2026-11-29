# Hasil Evaluasi Reproducible WasilahFiqh (`seed=42`)

- **Total Dokumen Korpus:** 84 (`curated`)
- **Total Pertanyaan Uji:** 85 (70 *in-domain*, 15 *out-of-domain / adversarial*)
- **Abstention Threshold:** `0.25` | **Top-K:** `3`

| Mode | Recall@3 | Precision@3 | MRR | In-Domain Answer | True Abstention | Abstention Acc | Citation Faith. | Mazhab Attr. | Mean Latency (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `bm25` | 0.9393 | 0.8429 | 0.9857 | 1.0000 | 0.8667 | 0.9765 | 1.0000 | 1.0000 | 5.59 |
| `dense` | 0.9250 | 0.9405 | 0.9786 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 5.18 |
| `hybrid` | 0.9393 | 0.9167 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 5.27 |
