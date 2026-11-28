# Hasil Evaluasi Reproducible WasilahFiqh (`seed=42`)

- **Total Dokumen Korpus:** 28 (`curated`)
- **Total Pertanyaan Uji:** 55 (40 *in-domain*, 15 *out-of-domain / adversarial*)
- **Abstention Threshold:** `0.25` | **Top-K:** `3`

| Mode | Recall@3 | Precision@3 | MRR | In-Domain Answer | True Abstention | Abstention Acc | Citation Faith. | Mazhab Attr. | Mean Latency (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `bm25` | 0.9938 | 0.3750 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 2.82 |
| `dense` | 0.9938 | 0.3750 | 0.9875 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 2.69 |
| `hybrid` | 0.9938 | 0.3750 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 2.88 |
