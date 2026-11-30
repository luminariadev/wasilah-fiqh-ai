# Spesifikasi REST API `WasilahFiqh`

* **Base URL lokal:** `http://localhost:8000`
* **Base URL produksi Vercel:** `/api` (diteruskan otomatis ke backend FastAPI melalui rewrite di [vercel.json](../vercel.json) dengan strip prefix `/api/*`)
* Dokumentasi interaktif otomatis tersedia di `GET /docs` (Swagger UI) dan `GET /openapi.json`.

---

## 1. `GET /health`
Memeriksa kesiapan layanan backend, jumlah dokumen korpus termuat, penyedia sintesis aktif, dan status `ethics_core`.

**Response `200 OK`:**
```json
{
  "status": "ok",
  "service": "wasilah-fiqh-ai",
  "corpus_documents": 358,
  "llm_provider": "grounded_extractive",
  "ethics_core": "active"
}
```

---

## 2. `GET /corpus/stats`
Mengembalikan ringkasan distribusi korpus terkurasi berdasarkan sumber rujukan dan status verifikasi.

**Response `200 OK`:**
```json
{
  "total_documents": 358,
  "corpus_source": "curated",
  "by_mazhab": {
    "Syafi'i": 131,
    "Fatwa MUI": 227
  },
  "by_verification_status": {
    "curated-verified-pending-role1": 358
  }
}
```

---

## 3. `GET /corpus/list`
Mengembalikan seluruh daftar dokumen korpus (358 rujukan Syafi'i & Fatwa MUI) untuk halaman direktori `/pustaka` dan tautan cepat rujukan `/pustaka?doc=<DOC_ID>`.

**Response `200 OK` (array JSON):**
Setiap elemen memuat `doc_id`, `mazhab`, `source_type`, `book_or_authority`, `section_or_clause`, `title`, `matan_ar`, `primary_dalil`, `sanad_chain`, `source_repository`, dan `verification_status`.

---

## 4. `POST /ask`
Menjalankan pipeline lengkap: Wasilah Guardrail -> Greeting / Clarification Router -> Query Normalizer & Intent Inspection -> Hybrid Retrieval (+ Smart Cross-Filter Fallback) -> Abstention Gate (*Tawaqquf*) -> Grounded Synthesizer -> Strict Citation & Anti-Talfiq Verifier -> HITL Policy -> Full Audit Log.

### Request Body
```json
{
  "query": "Apa saja hal yang membatalkan wudhu dalam mazhab Syafi'i?",
  "mazhab_filter": "Syafi'i",
  "mode": "hybrid",
  "top_k": 3
}
```
* `query` (`string`, wajib, panjang `2..1000` karakter)
* `mazhab_filter` (`string`, opsional, default `"Semua"`): `"Semua"` (Syafi'i & Fatwa MUI), `"Syafi'i"`, atau `"Fatwa MUI"` (alias `"Lintas Mazhab / MUI"` juga didukung). Permintaan atau filter khusus `Hanafi` / `Maliki` / `Hanbali` ditahan (*Tawaqquf*) dengan alasan `unsupported_mazhab_scope`.
* `mode` (`string`, opsional, default `"hybrid"`): `"hybrid"`, `"bm25"`, atau `"dense"`.
* `top_k` (`integer`, opsional, default `3`, rentang `1..10`).

### Variasi Status Response `200 OK`
1. **`status: "grounded"`:** Rujukan ditemukan di atas ambang *abstention* (`0.25`) dan lolos verifikasi sitasi serta pemisahan sumber (Kitab Syafi'i dan/atau Fatwa MUI) dalam format 2 bagian (`1. Jawaban`, `2. Sumber Referensi` lengkap `/pustaka?doc=`, & `Catatan WasilahFiqh`). Jika pertanyaan menyentuh *istifta* sensitif (misal talak/waris), `ethics_audit.hitl_escalated` bernilai `true`.
2. **`status: "abstained_escalated"`:** Terjadi saat pertanyaan berada di luar korpus atau meminta mazhab non-aktif (skor `< 0.25` atau `unsupported_mazhab_scope`, merujuk prinsip *Tawaqquf* QS. Al-Isra: 36). Otomatis membuat tiket HITL (`hitl_ticket_id`) dan mengosongkan `citations`.
3. **`status: "conversational"`:**
   * `generation_mode: "conversational_router"` untuk sapaan/ucapan terima kasih (`assalamualaikum`, `halo`, `makasih`, `salam`).
   * `generation_mode: "clarification_router"` untuk kueri fikih yang terlalu umum tanpa subjek spesifik (misal hanya mengetik `"syarat sah"` atau `"rukun"`).

---

## 5. `POST /ask/stream`
Menjalankan pipeline yang sama dengan `POST /ask` dan mengalirkan respons melalui **Server-Sent Events (`text/event-stream`)** dengan header `Cache-Control: no-cache` dan `X-Accel-Buffering: no`.

Urutan event SSE (`data: <json>\n\n`):
1. `{"type": "meta", "status": "...", "confidence_score": 0.91}`
2. Beberapa event `{"type": "delta", "text": "..."}` berisi potongan teks jawaban setelah verifikasi `ethics_core`.
3. `{"type": "done", "payload": <objek AskResponse lengkap>}`

---

## 6. `GET /citations/{doc_id}`
Mengambil detail lengkap satu dokumen kitab atau fatwa (termasuk `content_id` penuh dan `matan_ar`) untuk ditampilkan pada *CitationDrawer* di UI.

* **Path Param:** `doc_id` (contoh: `SAF-018`, `ABSY-008`, `MUI-IJTIMA-2021`)
* **Response `200 OK`:** Objek dokumen lengkap.
* **Response `404 Not Found`:** Jika `doc_id` tidak ditemukan.

---

## 7. `GET /hitl/queue`
Mengambil daftar tiket pertanyaan yang dieskalasi ke reviewer manusia (*Human-in-the-Loop*), baik dari *Tawaqquf*, kueri *istifta* sensitif, maupun laporan ketidakcocokan pengguna (`user_reported_mismatch`).

* **Query Param Opsional:** `status` (`pending` | `verified` | `corrected` | `rejected`)
* **Response `200 OK`:** Array `HITLTicketResponse`.

---

## 8. `POST /hitl/review/{ticket_id}`
Mencatat keputusan verifikasi atau koreksi dari pakar / Role 1 pada Dashboard Reviewer (`/reviewer`).

### Request Body
```json
{
  "reviewer_name": "Rizki Maulana (Role 1)",
  "decision": "verified",
  "reviewer_notes": "Rujukan sudah sesuai Matan Safinatun Najah Fasal Nawaqidhul Wudhu.",
  "approved_mazhab": "Syafi'i",
  "approved_reference": "Matan Safinatun Najah, Fasal Pembatal Wudhu"
}
```
* `decision`: `"verified"` | `"corrected"` | `"rejected"`
* **Response `200 OK`:** `HITLTicketResponse` terbaru beserta timestamp `reviewed_at`.

---

## 9. `GET /audit/logs`
Mengambil daftar seluruh log percakapan dan hasil retrieval/verifikasi yang tersimpan di `audit_logs`.

* **Query Params Opsional:**
  * `status`: `grounded` | `abstained_escalated` | `conversational`
  * `feedback`: `accurate` | `mismatch` | `unreviewed`
  * `low_confidence`: `boolean` (default `false`; jika `true`, memfilter skor `< 0.65`)
  * `limit`: integer `1..1000` (default `200`)
* **Response `200 OK`:** Array `AuditLogResponse`.

---

## 10. `GET /audit/stats`
Mengembalikan ringkasan statistik agregat log audit (`total_logs`, `grounded_count`, `abstained_count`, `conversational_count`, `accurate_count`, `mismatch_count`, `unreviewed_count`, `low_confidence_count`).

---

## 11. `POST /audit/feedback/{request_id}`
Merekam umpan balik pengguna dari UI Chat (`Sesuai` atau `Tidak Sesuai`). Apabila `verdict == "mismatch"`, sistem otomatis membuat tiket HITL berprioritas `high` dengan alasan `user_reported_mismatch` agar tim dapat mengkurasi ulang data/logika.

### Request Body
```json
{
  "verdict": "mismatch",
  "notes": "Jawaban belum menyertakan bab yang dimaksud.",
  "expected_topic": "Fasal Rukun Wudhu (SAF-018)"
}
```
* `verdict`: `"accurate"` | `"mismatch"`
* **Response `200 OK`:** Objek `AuditLogResponse` terbarui (`user_feedback`, `hitl_escalated`, `hitl_ticket_id`, `feedback_at`).

---

## 12. `GET /audit/export`
Mengunduh data log audit & umpan balik sebagai dataset pelatihan/evaluasi.

* **Query Params Opsional:**
  * `format`: `"jsonl"` (default) | `"csv"`
  * `only_mismatch`: `boolean` (default `false`)
  * `status`: `grounded` | `abstained_escalated` | `conversational`
* **Response `200 OK`:** Berkas unduhan `wasilah_audit_dataset.jsonl` (`application/x-ndjson`) atau `wasilah_audit_dataset.csv` (`text/csv`).
