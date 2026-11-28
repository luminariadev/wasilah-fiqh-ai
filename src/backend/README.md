# `src/backend/` — Backend FastAPI & Pipeline Hybrid RAG

Direktori layanan backend Python 3.11 berbasis **FastAPI**.

## Komponen Utama (Issue #10 & #12)
* `retrieval/` — Pipeline *Hybrid Search* menggabungkan **BM25** (`rank-bm25`) dan **Dense Vector Search** (**ChromaDB** + *multilingual sentence-transformers*) lengkap dengan *Reciprocal Rank Fusion* (RRF) / pembobotan skor gabungan.
* `generation/` — Integrasi LLM dengan mode *fallback* (extractive grounded summary / model lokal) agar sistem tetap tahan gangguan API saat demonstrasi.
* `hitl/` — Manajemen antrean eskalasi *Human-in-the-Loop* dan *audit log* menggunakan SQLite.
* `api/` — Endpoint FastAPI (`/ask`, `/citations`, `/hitl/queue`, `/hitl/review`, `/health`) dengan dokumentasi OpenAPI/Swagger otomatis.
