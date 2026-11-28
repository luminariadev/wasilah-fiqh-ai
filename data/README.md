# `data/` — Korpus Kitab & Fatwa Terkurasi + Golden Evaluation Set

Direktori penyimpanan skema, korpus primer, korpus *seed* terverifikasi, serta dataset uji evaluasi.

## Target Kurasi (Issue #3, #8, #9, #16)
* `schema.json` — Skema metadata standar per dokumen rujukan (`doc_id`, `source_type`, `mazhab`, `book_or_authority`, `section_or_clause`, `title`, `content_id`, `verification_status`, `source_reference`).
* `corpus_seed/` — Korpus awal terverifikasi (*Matan Safinatun Najah* mazhab Syafi'iyah, komparasi 4 mazhab pada bab wudhu, dan Fatwa MUI No. 24/2017) agar pipeline backend & uji fungsi berjalan sebelum korpus penuh selesai dikurasi.
* `corpus/` — **25–40 dokumen rujukan primer** terkurasi (Kitab mazhab Syafi'iyah sebagai basis utama + dukungan komparatif 4 mazhab + Fatwa DSN-MUI / MUI), seluruhnya wajib berstatus terverifikasi oleh Role 1 (`sharia-verified`).
* `eval_questions.json` — *Golden evaluation set* berisi 40 pertanyaan *in-domain* berlabel rujukan mazhab/kitab/fatwa dan 15–20 pertanyaan *out-of-domain / adversarial* untuk menguji akurasi *retrieval* dan *Abstention Gate*.
