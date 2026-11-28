# Arsitektur Sistem `WasilahFiqh` (`wasilah-fiqh-ai`) — Issue #5

Dokumen ini merinci arsitektur end-to-end **WasilahFiqh**, asisten pencarian rujukan fikih terbimbing berbasis **Hybrid RAG**, **Mazhab-Aware Attribution**, **Ethics-in-Code (`src/ethics_core/`)**, dan **Human-in-the-Loop (HITL)**.

---

## 1. Prinsip Desain & Kebijakan Rujukan Mazhab

1. **Rujukan Primer Mazhab Syafi'iyah:** Korpus utama berfokus pada kitab fikih mu'tabarah mazhab Syafi'iyah (dimulai dari *Matan Safinatun Najah* karya Syaikh Salim bin Sumair al-Hadhrami serta perluasan terkurasi), dilengkapi fatwa DSN-MUI / MUI resmi (mis. Fatwa MUI No. 24/2017).
2. **Dukungan Komparatif 4 Mazhab (Syafi'i, Hanafi, Maliki, Hanbali):** Untuk topik khilafiyah atau mode perbandingan (`mazhab_filter="Semua"` atau mazhab tertentu), sistem dapat memuat pandangan keempat mazhab.
3. **Aturan Wajib Kutip Mazhab & Kitab (Anti-Talfiq):**
   - Ketika mode default (`Syafi'i`) dipilih, hasil diprioritaskan dari rujukan Syafi'iyah.
   - Ketika lebih dari satu mazhab muncul dalam bukti retrieval, sistem **wajib memisahkan dan mengutip nama mazhab beserta kitab/otoritas sumber secara eksplisit** pada jawaban — dilarang mencampur pendapat lintas mazhab secara diam-diam.
4. **AI sebagai *Wasilah*, Bukan Mufti:** Berlandaskan kaidah *al-wasail laha ahkamul maqashid*, QS. An-Nahl: 43, dan QS. Al-Isra: 36.

---

## 2. Diagram Arsitektur Sistem

```mermaid
flowchart TD
    UI["Next.js / React Frontend (Chat, Panel Sitasi, Dashboard HITL)"] -->|REST JSON| API["FastAPI Backend (src/backend/main.py)"]
    API --> WG["1. Wasilah Guardrail (src/ethics_core)"]
    WG --> HR["2. Hybrid Retriever: BM25 + ChromaDB (RRF + Mazhab Filter)"]
    HR --> COR["Korpus Terkurasi: Syafi'iyah (Safinatun Najah) + 4 Mazhab + MUI"]
    HR --> AG["3. Abstention Gate / Tawaqquf (Threshold Check)"]
    AG -->|Skor < Threshold / Kosong| HITL_ESC["Auto-Escalate ke Antrean HITL (SQLite)"]
    AG -->|Skor >= Threshold| GEN["4. Grounded Synthesizer / LLM + Deterministic Fallback"]
    GEN --> CV["5. Strict Citation & Anti-Talfiq Mazhab Verifier"]
    CV -->|Sitasi Fiktif / Campur Mazhab Tanpa Atribusi| HITL_ESC
    CV -->|Terverifikasi 100%| HP["6. HITL Policy Check (Sensitif Istifta?)"]
    HP -->|Ya| HITL_ESC
    HP -->|Aman| RESP["Response + Sitasi Eksplisit + Wasilah Disclaimer + Audit Log"]
    HITL_ESC --> RESP
```

---

## 3. Alur Eksekusi Pipeline `POST /ask`

```mermaid
sequenceDiagram
    participant U as User / Next.js UI
    participant F as FastAPI (/ask)
    participant E as ethics_core
    participant R as HybridRetriever (BM25+ChromaDB)
    participant G as LLM / Fallback Synthesizer
    participant DB as SQLite HITL & Audit Store

    U->>F: query, mode, mazhab_filter
    F->>E: WasilahGuardrail.inspect_query(query)
    F->>R: retrieve(query, top_k, mode, mazhab_filter)
    R-->>F: Ranked chunks + calibrated relevance_score [0..1]
    F->>E: AbstentionGate.evaluate(chunks)
    alt Bukti kosong / max_score < 0.25
        E-->>F: abstain=True (Tawaqquf)
        F->>DB: create_hitl_ticket(reason="low_confidence")
        F-->>U: status="abstained_escalated", disclaimer, ticket_id
    else Bukti memadai
        F->>G: generate_grounded_answer(query, chunks)
        G-->>F: draft_answer + used_doc_ids
        F->>E: CitationVerifier.verify(draft_answer, chunks)
        alt Sitasi tidak valid atau lintas-mazhab tanpa atribusi
            F->>DB: create_hitl_ticket(reason="citation_audit_failed")
            F-->>U: status="abstained_escalated", ticket_id
        else Audit sitasi lolos
            F->>E: HITLPolicy.evaluate(...)
            opt Query sensitif istifta (talak/waris/takfir/jinayah)
                F->>DB: create_hitl_ticket(reason="sensitive_istifta")
            end
            F->>DB: log_audit_event(...)
            F-->>U: status="grounded", answer, citations (mazhab+kitab), disclaimer
        end
    end
```

---

## 4. Rincian Komponen

### A. `src/backend/retrieval/` (Issue #10)
* **`corpus_loader.py`:** Membaca korpus produksi dari `data/corpus/*.json` (jika sudah dikurasi Role 3 & diverifikasi Role 1) atau otomatis menggunakan `data/corpus_seed/fiqh_seed_corpus.json` untuk pengembangan & pengujian awal.
* **`embeddings.py`:** Menyediakan `HashingDenseEmbeddingFunction` (vektor L2-normalized 384 dimensi deterministik berbasis word + char n-gram) yang kompatibel penuh dengan ChromaDB tanpa ketergantungan unduhan model ber-GB, serta opsi `SentenceTransformerEmbeddingFunction` melalui variabel lingkungan `EMBEDDING_BACKEND=sentence_transformers`.
* **`hybrid_retriever.py`:** Menggabungkan **BM25 (`rank_bm25.BM25Okapi`)** dan **ChromaDB** menggunakan *Reciprocal Rank Fusion* (RRF), serta menghitung `relevance_score` terkalibrasi `[0.0, 1.0]` (kombinasi cakupan leksikal dan kosinus densitas vektor) agar kueri di luar domain (*out-of-domain*) terdeteksi akurat oleh *Abstention Gate*. Mendukung `mazhab_filter` dengan prioritas default **Mazhab Syafi'i**.

### B. `src/ethics_core/` (Issue #11)
* **`wasilah_guardrail.py`:** Menyisipkan disclaimer resmi *wasilah* (QS. An-Nahl: 43, kaidah *al-wasail laha ahkamul maqashid*) dan menandai pertanyaan yang berkarakter *istifta* personal/sensitif (talak, waris/faraid, takfir, pidana/jinayah).
* **`abstention_gate.py`:** Menegakkan *tawaqquf* (QS. Al-Isra: 36) jika korpus relevan tidak ditemukan atau `max_score < threshold` (`0.25`).
* **`citation_verifier.py`:** Memeriksa seluruh tag `[doc_id]` pada jawaban agar 100% berasal dari potongan konteks hasil retrieval, memastikan metadata `mazhab` dan `book_or_authority` tersedia, serta mencegah pencampuran mazhab tanpa atribusi eksplisit.
* **`hitl_policy.py`:** Mengkonsolidasikan sinyal risiko menjadi keputusan eskalasi ke antrean HITL.

### C. `src/backend/generation/` & `src/backend/hitl/` (Issue #12)
* **`llm_service.py`:** Mendukung penyedia LLM eksternal (`gemini` / `openai_compatible`) melalui `httpx` ketika API key tersedia, dan memiliki fallback deterministik (`grounded_extractive`) yang menyusun ringkasan terstruktur langsung dari pasal kitab/fatwa yang terambil dengan sitasi lengkap per mazhab.
* **`store.py`:** Basis data SQLite menyimpan `hitl_tickets` (status `pending`, `verified`, `corrected`, `rejected`) dan `audit_logs` untuk penelusuran transparan.
