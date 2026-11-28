# Hasil Evaluasi Reproducible WasilahFiqh (`seed=42`)

- **Total Dokumen Korpus:** 35 (`curated`)
- **Total Pertanyaan Uji:** 63 (48 *in-domain*, 15 *out-of-domain / adversarial*)
- **Abstention Threshold:** `0.25` | **Top-K:** `3`

| Mode | Recall@3 | Precision@3 | MRR | In-Domain Answer | True Abstention | Abstention Acc | Citation Faith. | Mazhab Attr. | Mean Latency (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `bm25` | 0.9740 | 0.8854 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 2.52 |
| `dense` | 0.9844 | 0.9410 | 0.9896 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 2.51 |
| `hybrid` | 0.9844 | 0.8993 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 2.45 |
