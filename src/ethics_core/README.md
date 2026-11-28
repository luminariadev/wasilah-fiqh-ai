# `src/ethics_core/` — Modul Etika Syariah Eksplisit

Modul ini mewujudkan dimensi penilaian **Integrasi Etika & Syariah (30%)** secara eksplisit di dalam kode program yang terpisah dari logika bisnis/API dan diuji melalui `tests/ethical_compliance/`.

## Komponen yang Direncanakan (Issue #11)
1. `wasilah_guardrail.py` — Mendeteksi niat permintaan fatwa baru/pribadi (*istifta* yang membutuhkan ijtihad manusia) dan menyematkan disclaimer resmi bahwa sistem hanya berperan sebagai *wasilah* pencarian rujukan.
2. `abstention_gate.py` — Mekanisme *Tawaqquf* otomatis: menolak menjawab apabila skor relevansi *Hybrid Retrieval* berada di bawah ambang batas (*confidence threshold*) alih-alih memaksa LLM menjawab.
3. `citation_verifier.py` — Memeriksa setiap ID dokumen/pasal fatwa pada keluaran LLM agar 100% cocok dengan konteks yang benar-benar terambil dari ChromaDB/BM25 (mencegah sitasi fiktif).
4. `hitl_policy.py` — Menentukan pemicu eskalasi ke antrean *Human-in-the-Loop* (HITL) untuk ditinjau pakar/reviewer.
