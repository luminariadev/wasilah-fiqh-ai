## Ringkasan Perubahan
<!-- Jelaskan perubahan yang dilakukan secara singkat dan cantumkan nomor Issue terkait, misalnya: Closes #10 -->
Closes #

## Kategori Perubahan
- [ ] Fitur / Backend / Frontend (`src/backend`, `src/frontend`)
- [ ] Modul Etika Syariah (`src/ethics_core`)
- [ ] Kurasi Korpus / Data (`data/`)
- [ ] Pengujian (`tests/functional` atau `tests/ethical_compliance`)
- [ ] Dokumentasi / Laporan IEEE (`docs/`, `paper/`, `README.md`)

## Checklist Kualitas & Kepatuhan Etika (*Al-Shidq*)
- [ ] Perubahan sudah diuji secara lokal dan bebas *runtime error*.
- [ ] Jika menyentuh logika RAG, sitasi, atau penolakan jawaban: dampak pada `src/ethics_core/` dan `tests/ethical_compliance/` telah dicek.
- [ ] Jika menambah atau mengubah teks dalil, fatwa, atau data korpus: seluruh sumber telah diverifikasi terhadap dokumen asli dan tercatat di `docs/sharia_references.md` (siap direview oleh Role 1 untuk label `sharia-verified`).
- [ ] Jika menggunakan bantuan AI generatif pada PR ini: catatan kontribusi & verifikasi manusia telah ditambahkan ke `docs/TRANSPARENCY.md`.
