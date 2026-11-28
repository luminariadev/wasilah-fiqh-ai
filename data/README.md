# `data/` — Korpus Fatwa Terkurasi & Golden Evaluation Set

Direktori penyimpanan skema, korpus fatwa primer, serta dataset uji evaluasi.

## Target Kurasi (Issue #3, #8, #9, #16)
* `schema.json` — Skema metadata standar per dokumen fatwa (`doc_id`, `source_authority`, `fatwa_number`, `year`, `title`, `domain`, `verified_by`, `source_url`, `clauses`).
* `corpus/` — **25–40 dokumen fatwa primer** terkurasi (Fatwa DSN-MUI Ekonomi/Muamalah Digital & Fatwa MUI Sosial Digital), seluruhnya wajib berstatus terverifikasi oleh Role 1 (`sharia-verified`).
* `eval_questions.json` — *Golden evaluation set* berisi 40 pertanyaan *in-domain* berlabel fatwa rujukan dan 15–20 pertanyaan *out-of-domain / adversarial* untuk menguji akurasi *retrieval* dan *Abstention Gate*.
