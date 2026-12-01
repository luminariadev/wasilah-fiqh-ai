# Arsitektur Sistem `WasilahFiqh` (`wasilah-fiqh-ai`)

Dokumen ini merinci arsitektur end-to-end **WasilahFiqh**, asisten pencarian rujukan fikih terbimbing berbasis **Hybrid RAG**, **Query Understanding**, **Mazhab-Aware Attribution**, **Ethics-in-Code (`src/ethics_core/`)**, **Human-in-the-Loop (HITL) + Audit Feedback Loop**, serta deployment terpadu **Vercel Services (Beta)**.

---

## 1. Prinsip Desain & Kebijakan Rujukan Mazhab

1. **Fokus Rujukan Mazhab Syafi'i & Fatwa MUI (396 Dokumen):** Korpus kurasi saat ini difokuskan pada 169 fasal kitab fikih Mazhab Syafi'i (*Matan Safinatun Najah* & syarah *Kasyifatus Saja* 48 fasal, *Fathul Qorib Al-Mujib Jilid 1* lengkap teraudit 43 topik [`ABSY-007` + `FQ1-001`–`FQ1-042`], *Fathul Qorib Al-Mujib Jilid 2* lengkap teraudit 73 dokumen [`ABSY-001`–`ABSY-006`, `ABSY-008`–`ABSY-015`, `FQ2-001`–`FQ2-058`, plus `NAW-003`], *Minhajut Thalibin* & *Fathul Qarib* ringkas 5 dokumen) dan 227 Fatwa MUI / DSN-MUI resmi (216 himpunan Fatwa MUI + 11 fatwa digital kontemporer), lengkap dengan `matan_ar`, `primary_dalil`, dan `sanad_chain`.
2. **Sintesis Ganda Kitab Syafi'i + Fatwa MUI & Guard Ruang Lingkup:** Pada filter `"Semua"`, sistem menyandingkan rujukan klasik Syafi'i dengan Fatwa MUI komplementer secara terpisah dan terverifikasi; sementara permintaan khusus Hanafi, Maliki, atau Hanbali sementara dinonaktifkan (*Tawaqquf*) guna mencegah pencampuran lintas mazhab yang belum terverifikasi penuh.
3. **Aturan Wajib Kutip Mazhab & Kitab (Anti-Talfiq):** Setiap rujukan yang dikutip wajib menyebut mazhab dan nama kitab/otoritas sumber secara eksplisit agar pendapat lintas mazhab tidak tercampur diam-diam.
4. **AI sebagai *Wasilah*, Bukan Mufti & *Amanah Privasi*:** Berlandaskan kaidah *al-wasail laha ahkamul maqashid*, QS. An-Nahl: 43, dan QS. Al-Isra: 36. Riwayat percakapan pengguna disimpan lokal di perangkat (`localStorage`), bukan sebagai profil pribadi di server.

---

## 2. Diagram Arsitektur Sistem

```mermaid
flowchart TD
    UI["Next.js 15 Frontend + PWA + Local Chat History"] -->|"SSE / REST (/api/* via Vercel Services)"| API["FastAPI Backend (src/backend/main.py)"]
    API --> WG["1. Wasilah Guardrail & Greeting/Clarification Router"]
    WG --> QN["2. Query Normalizer (Slang/Typo/Intent & Mazhab Detect)"]
    QN --> HR["3. Hybrid Retriever: BM25 + Dense Vector (ChromaDB / NumPy Fallback)"]
    HR --> COR["Korpus 396 Rujukan: Syafi'i (169) + Fatwa MUI (227)"]
    HR --> AG["4. Abstention Gate / Tawaqquf (Threshold 0.25)"]
    AG -->|"Skor < Threshold / Kosong"| HITL_ESC["Auto-Escalate ke Antrean HITL"]
    AG -->|"Skor >= Threshold"| GEN["5. Grounded Synthesizer / LLM + Deterministic Fallback"]
    GEN --> CV["6. Strict Citation & Anti-Talfiq Mazhab Verifier"]
    CV -->|"Sitasi Tidak Valid / Campur Mazhab"| HITL_ESC
    CV -->|"Terverifikasi 100%"| HP["7. HITL Policy Check (Sensitif Istifta?)"]
    HP -->|"Ya"| HITL_ESC
    HP -->|"Aman"| AUDIT["8. Full Audit Log & User Feedback (SQLite / Neon Postgres)"]
    HITL_ESC --> AUDIT
    AUDIT -->|"Sesuai / Tidak Sesuai -> Auto-HITL + JSONL/CSV Export"| UI
```

---

## 3. Alur Eksekusi Pipeline `POST /ask` & `/ask/stream`

```mermaid
sequenceDiagram
    participant U as User / Next.js PWA
    participant F as FastAPI (/ask atau /ask/stream)
    participant Q as QueryNormalizer & Intent
    participant R as HybridRetriever (BM25 + Dense)
    participant E as ethics_core
    participant DB as HITL & Audit Store (SQLite / Neon Postgres)

    U->>F: query, mode, mazhab_filter
    F->>E: WasilahGuardrail.inspect_query(query)
    alt Sapaan atau kueri generik tanpa subjek inti
        F->>DB: log_audit(status="conversational")
        F-->>U: Balasan ramah / klarifikasi bab fikih
    else Kueri substantif
        F->>Q: inspect_query_intent(query) & routing mazhab eksplisit
        F->>R: retrieve(query, top_k, mode, effective_filter)
        opt Skor filter aktif < 0.50 & ada kecocokan kuat lintas filter
            F->>R: Smart Cross-Filter Fallback (mazhab_filter="Semua")
        end
        F->>E: AbstentionGate.evaluate(chunks)
        alt Bukti kosong / max_score < 0.25
            F->>DB: create_ticket(reason) + log_audit(status="abstained_escalated")
            F-->>U: Pesan Tawaqquf + ticket_id
        else Bukti memadai
            F->>E: CitationVerifier.verify(draft_answer, chunks) + HITLPolicy
            F->>DB: log_audit(status="grounded") (+ tiket HITL jika sensitif)
            F-->>U: Jawaban + citations (matan_ar, dalil, sanad) + tombol Sesuai/Tidak Sesuai
        end
    end
```

---

## 4. Rincian Komponen

### A. `src/backend/retrieval/`
* **`corpus_loader.py`:** Memuat 396 dokumen produksi dari `data/corpus/*.json` (`curated`) dengan fallback ke `data/corpus_seed/*.json` (`seed`), memvalidasi kolom wajib termasuk `matan_ar`, `primary_dalil`, dan `sanad_chain`.
* **`query_normalizer.py`:** Memisahkan pemetaan ejaan baku korpus (`FIQH_CANONICAL_MAP`) dari idiom/singkatan kueri pengguna (`QUERY_PHRASE_RULES`, `QUERY_ABBREVIATION_MAP`), pemulihan imbuhan, serta koreksi salah ketik *Damerau-Levenshtein* terbatas kata domain `>= 7` huruf agar kata di luar domain tidak terseret keliru.
* **`embeddings.py`:** Menyediakan `HashingDenseEmbeddingFunction` (vektor L2-normalized 384 dimensi berbasis word + char n-gram) serta guard impor opsional sehingga berjalan mulus tanpa `chromadb` di lingkungan serverless.
* **`hybrid_retriever.py`:** Menggabungkan **BM25 (`BM25Okapi`)** dan kemiripan kosinus dense (via ChromaDB secara lokal atau perkalian dot NumPy eksak saat ChromaDB tidak terpasang), ditambah penguncian subjek inti (*core-subject grounding*), pembobotan IDF, peningkat kesesuaian judul, dan keragaman mazhab.

### B. `src/ethics_core/`
* **`wasilah_guardrail.py`:** Menyisipkan disclaimer *wasilah* (QS. An-Nahl: 43) dan mendeteksi pertanyaan *istifta* personal/sensitif.
* **`abstention_gate.py`:** Menegakkan *tawaqquf* (QS. Al-Isra: 36) jika korpus relevan tidak ditemukan atau `max_score < 0.25`.
* **`citation_verifier.py`:** Memeriksa keaslian `[doc_id]` serta mencegah pencampuran pendapat antar mazhab tanpa penanda eksplisit.
* **`hitl_policy.py`:** Mengkonsolidasikan sinyal risiko menjadi keputusan eskalasi dan prioritas tiket HITL.

### C. `src/backend/generation/`, `src/backend/hitl/`, & Deployment
* **`llm_service.py`:** Mendukung LLM eksternal (`gemini` / `openai_compatible`) melalui `httpx` bila API key disetel, dengan fallback deterministik (`grounded_extractive`) bebas halusinasi.
* **`store.py`:** Mendukung penyimpanan ganda secara otomatis: PostgreSQL (**Neon Postgres** via `POSTGRES_URL` / `DATABASE_URL` dan driver `psycopg[binary]`) atau SQLite (lokal `data/wasilah_hitl.db`, maupun fallback `/tmp/wasilah_hitl.db` saat `VERCEL=1`). Menyimpan `hitl_tickets` dan `audit_logs` lengkap dengan umpan balik *Sesuai / Tidak Sesuai* serta ekspor JSONL/CSV.
* **Vercel Services (Beta) & Frontend PWA:** [vercel.json](../vercel.json) menyatukan service `frontend` (`src/frontend`, Next.js 15 + Tailwind CSS + `manifest.ts` + `sw.js` + `offline.html` + `WasilahProvider.tsx` untuk riwayat lokal `wasilah_chat_sessions_v1`) dan service `backend` (`src/backend/main.py`) pada satu domain melalui rewrite `/api/*`.
