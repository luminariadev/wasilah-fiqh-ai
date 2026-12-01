# Hasil Evaluasi Reproducible WasilahFiqh (`seed=42`)

- **Total Dokumen Korpus:** 396 (`curated`)
- **Total Pertanyaan Uji:** 210 (189 *in-domain*, 21 *out-of-domain / adversarial*)
- **Abstention Threshold:** `0.25` | **Top-K:** `3`

| Mode | Recall@3 | Precision@3 | MRR | In-Domain Answer | True Abstention | Abstention Acc | Citation Faith. | Mazhab Attr. | Mean Latency (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `bm25` | 0.9709 | 0.6922 | 0.9762 | 1.0000 | 0.6667 | 0.9667 | 1.0000 | 1.0000 | 22.19 |
| `dense` | 0.9101 | 0.8527 | 0.9409 | 0.9947 | 1.0000 | 0.9952 | 1.0000 | 1.0000 | 21.19 |
| `hybrid` | 0.9665 | 0.7981 | 0.9938 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 23.32 |
