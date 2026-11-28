# `src/ethics_core/` — Modul Etika Syariah Eksplisit

Modul ini mewujudkan dimensi penilaian **Integrasi Etika & Syariah (30%)** secara eksplisit di dalam kode program yang terpisah dari logika bisnis/API dan diuji melalui `tests/ethical_compliance/`.

## Komponen yang Diimplementasikan (Issue #11)
1. `wasilah_guardrail.py` — Mendeteksi niat permintaan fatwa personal/sensitif (*istifta* yang membutuhkan ijtihad manusia) dan menyematkan disclaimer resmi bahwa sistem hanya berperan sebagai *wasilah* pencarian rujukan (QS. An-Nahl: 43, kaidah *al-wasail laha ahkamul maqashid*).
2. `abstention_gate.py` — Mekanisme *Tawaqquf* otomatis (QS. Al-Isra: 36): menolak menjawab apabila skor relevansi *Hybrid Retrieval* berada di bawah ambang batas (*confidence threshold*) alih-alih memaksa LLM mengarang jawaban.
3. `citation_verifier.py` — Memeriksa setiap ID dokumen pada keluaran model agar 100% cocok dengan konteks hasil retrieval (mencegah sitasi fiktif) serta **menegakkan atribusi eksplisit Mazhab & Kitab/Fatwa** (mencegah *talfiq* / pencampuran lintas mazhab tanpa keterangan).
4. `hitl_policy.py` — Menentukan pemicu eskalasi ke antrean *Human-in-the-Loop* (HITL) untuk ditinjau pakar/reviewer.
