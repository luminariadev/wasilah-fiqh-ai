# Hasil Evaluasi Reproducible WasilahFiqh (`seed=42`)

- **Total Dokumen Korpus:** 358 (`curated`)
- **Total Pertanyaan Uji:** 126 (105 *in-domain*, 21 *out-of-domain / adversarial*)
- **Abstention Threshold:** `0.25` | **Top-K:** `3`

| Mode | Recall@3 | Precision@3 | MRR | In-Domain Answer | True Abstention | Abstention Acc | Citation Faith. | Mazhab Attr. | Mean Latency (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `bm25` | 0.9778 | 0.7317 | 0.9905 | 1.0000 | 0.6190 | 0.9365 | 1.0000 | 1.0000 | 17.54 |
| `dense` | 0.9175 | 0.8857 | 0.9619 | 0.9905 | 0.9524 | 0.9841 | 1.0000 | 1.0000 | 19.21 |
| `hybrid` | 0.9825 | 0.8079 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 19.49 |
