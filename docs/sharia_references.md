# Verified Sharia Reference Ledger (`WasilahFiqh`)

Dokumen ini adalah **buku induk rujukan syariat terverifikasi** (*single source of truth*). Seluruh ayat Al-Qur'an, Hadis, kaidah fikih, dan fatwa yang dikutip dalam kode (`src/ethics_core/`), dataset (`data/`), antarmuka pengguna, maupun laporan ilmiah IEEE **wajib tercatat dan diverifikasi terlebih dahulu di sini** oleh **Role 1 (`@rizkimauln`)** untuk mencegah halusinasi dalil (*Al-Shidq*).

---

## 1. Dalil Primer Terverifikasi (Landasan Arsitektur)

| Kode Ref | Sumber | Teks / Matan Ringkas | Terjemahan / Inti Makna | Implementasi pada Sistem | Status |
| :--- | :--- | :--- | :--- | :--- | :---: |
| `REF-Q01` | **QS. An-Nahl: 43** | وَمَا أَرْسَلْنَا مِنْ قَبْلِكَ إِلَّا رِجَالًا نُوحِي إِلَيْهِمْ ۖ فَسْأَلُوا أَهْلَ الذِّكْرِ إِنْ كُنْتُمْ لَا تَعْلَمُونَ | *"Kami tidak mengutus sebelum engkau (Nabi Muhammad), melainkan laki-laki yang Kami beri wahyu kepadanya. Maka, bertanyalah kepada orang-orang yang mempunyai pengetahuan jika kamu tidak mengetahui."* (Terjemahan Kemenag RI) | Menegaskan bahwa rujukan hukum agama tetap berada pada ahli ilmu (*ahludz-dzikr*/ulama). Sistem memfasilitasi penelusuran dan mengeskalasi pertanyaan kompleks/ambigu ke antrean **Human-in-the-Loop (HITL)**. | Verified |
| `REF-Q02` | **QS. Al-Isra: 36** | وَلَا تَقْفُ مَا لَيْسَ لَكَ بِهِ عِلْمٌ ۚ إِنَّ السَّمْعَ وَالْبَصَرَ وَالْفُؤَادَ كُلُّ أُولَئِكَ كَانَ عَنْهُ مَسْئُولًا | *"Dan janganlah kamu mengikuti apa yang kamu tidak mempunyai pengetahuan tentangnya. Sesungguhnya pendengaran, penglihatan, dan hati, semuanya itu akan diminta pertanggungjawabannya."* (Terjemahan Kemenag RI) | Menjadi landasan **Abstention Gate (*Tawaqquf*)** dan **Strict Citation Verifier**: AI dilarang menebak/mengarang hukum bila bukti korpus tidak mencukupi. | Verified |
| `REF-K01` | **Kaidah Fikih** | الوسائل لها أحكام المقاصد (*Al-wasail laha ahkamul maqashid*) | Hukum sarana/perantara bergantung pada hukum tujuannya. | **Wasilah Guardrail**: menempatkan AI secara eksplisit sebagai alat bantu pencarian (*wasilah*), bukan mufti independen. | Verified |
| `REF-F01` | **Fatwa MUI No. 24 Tahun 2017** | Hukum dan Pedoman Bermuamalah Melalui Media Sosial | Kewajiban melakukan *tabayyun* sebelum menyebarkan informasi keagamaan dan larangan menyebarkan kabar yang belum jelas kebenarannya (*tasyabuh*). | Menjadi korpus inti sosial-digital serta aturan verifikasi kutipan sumber sebelum ditampilkan kepada pengguna. | Verified |
| `REF-M01` | **Sikap / Kajian MUI terkait AI** | AI sebagai *wasilah* ("staf ahli") dengan kendali manusia (*human-in-the-loop*) | AI dapat mempercepat penelusuran literatur fatwa, tetapi tidak boleh menggantikan otoritas ulama dan tradisi *sanad* keilmuan dalam menetapkan fatwa. | Arsitektur hibrida RAG terkurasi + wajib sitasi + peninjauan pakar (*HITL*). | Verified |

---

## 2. Korelasi Maqashid Syariah

1. ***Hifz al-Din* (Penjagaan Agama):** Mencegah distorsi ajaran dan pencampuran pendapat liar melalui pembatasan korpus pada fatwa otoritatif terkurasi serta *Strict Citation Verifier*.
2. ***Hifz al-Aql* (Penjagaan Akal):** Melindungi nalar publik dari kesesatan informasi keagamaan melalui transparansi rujukan (*source citation tracking*) dan fitur penolakan jawaban (*Abstention Gate*) saat bukti tidak cukup.

---

## 3. Antrean Audit Tambahan (Untuk Role 1 — `@rizkimauln`)

Tambahkan setiap fatwa DSN-MUI / MUI yang akan dimasukkan ke `data/corpus/` ke tabel di bawah ini sebelum diberi label `sharia-verified`:

| ID Fatwa | Nomor & Tahun Fatwa | Judul Resmi Fatwa | Sumber Primer (URL / Dokumen) | Diverifikasi Oleh | Tanggal |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `FATWA-01` | *Menunggu kurasi Issue #8 & #9* | — | — | — | — |
