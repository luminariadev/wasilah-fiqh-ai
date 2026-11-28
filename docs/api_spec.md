# Spesifikasi REST API `WasilahFiqh` — Issue #5

Base URL lokal default: `http://localhost:8000`  
Dokumentasi interaktif otomatis tersedia di `GET /docs` (Swagger UI) dan `GET /openapi.json`.

---

## 1. `GET /health`
Memeriksa kesiapan layanan backend, jumlah dokumen korpus termuat, dan status penyimpanan HITL.

**Response `200 OK`:**
```json
{
  "status": "ok",
  "service": "wasilah-fiqh-ai",
  "corpus_documents": 10,
  "llm_provider": "grounded_extractive",
  "ethics_core": "active"
}
```

---

## 2. `GET /corpus/stats`
Mengembalikan ringkasan distribusi korpus berdasarkan Mazhab, jenis sumber (*Kitab* / *Fatwa*), dan status verifikasi.

**Response `200 OK`:**
```json
{
  "total_documents": 10,
  "corpus_source": "seed",
  "by_mazhab": {
    "Syafi'i": 6,
    "Hanafi": 1,
    "Maliki": 1,
    "Hanbali": 1,
    "Lintas Mazhab / MUI": 1
  },
  "by_verification_status": {
    "seed-verified-pending-role1": 10
  }
}
```

---

## 3. `POST /ask`
Menjalankan pipeline lengkap: Wasilah Guardrail → Hybrid Retrieval → Abstention Gate → Grounded Generation/Fallback → Strict Citation & Anti-Talfiq Verifier → HITL Policy.

### Request Body
```json
{
  "query": "Apa saja hal yang membatalkan wudhu dalam mazhab Syafi'i?",
  "mazhab_filter": "Syafi'i",
  "mode": "hybrid",
  "top_k": 3
}
```
* `query` (`string`, wajib, min. 3 karakter)
* `mazhab_filter` (`string`, opsional, default `"Syafi'i"`): `"Syafi'i"`, `"Hanafi"`, `"Maliki"`, `"Hanbali"`, `"Lintas Mazhab / MUI"`, atau `"Semua"` (memunculkan perbandingan lintas mazhab dengan atribusi eksplisit).
* `mode` (`string`, opsional, default `"hybrid"`): `"hybrid"`, `"bm25"`, atau `"dense"`.
* `top_k` (`integer`, opsional, default `3`, rentang `1..10`).

### Response `200 OK` — Kasus Terjawab (`status: "grounded"`)
```json
{
  "request_id": "req-9c2a...",
  "status": "grounded",
  "query": "Apa saja hal yang membatalkan wudhu dalam mazhab Syafi'i?",
  "answer": "Berdasarkan rujukan terkurasi (Mazhab Syafi'i — Matan Safinatun Najah): ...",
  "wasilah_disclaimer": "Peringatan Wasilah (QS. An-Nahl: 43; Kaidah Al-Wasail laha Ahkamul Maqashid): ...",
  "mazhab_detected": ["Syafi'i"],
  "is_multi_mazhab": false,
  "generation_mode": "grounded_extractive",
  "retrieval_mode": "hybrid",
  "confidence_score": 0.78,
  "citations": [
    {
      "doc_id": "SAF-002",
      "mazhab": "Syafi'i",
      "source_type": "Kitab Fikih",
      "book_or_authority": "Matan Safinatun Najah (Syaikh Salim bin Sumair al-Hadhrami)",
      "section_or_clause": "Fasal Pembatal Wudhu (Nawaqidhul Wudhu)",
      "title": "Empat Perkara yang Membatalkan Wudhu",
      "excerpt": "Perkara yang membatalkan wudhu ada 4: ...",
      "relevance_score": 0.78,
      "verification_status": "seed-verified-pending-role1"
    }
  ],
  "ethics_audit": {
    "abstained": false,
    "citations_verified": true,
    "mazhab_attribution_ok": true,
    "sensitive_istifta": false,
    "hitl_escalated": false,
    "hitl_ticket_id": null,
    "hitl_reasons": []
  }
}
```

### Response `200 OK` — Kasus Ditolak / *Tawaqquf* (`status: "abstained_escalated"`)
Terjadi saat pertanyaan di luar korpus (mis. resep masakan atau isu fikih yang belum ada di korpus) sehingga skor relevansi `< 0.25`:
```json
{
  "request_id": "req-ab12...",
  "status": "abstained_escalated",
  "answer": "Tawaqquf (QS. Al-Isra: 36): Sistem tidak menemukan rujukan yang cukup kuat pada korpus terkurasi...",
  "confidence_score": 0.04,
  "citations": [],
  "ethics_audit": {
    "abstained": true,
    "hitl_escalated": true,
    "hitl_ticket_id": "hitl-0001",
    "hitl_reasons": ["low_retrieval_confidence"]
  }
}
```

---

## 4. `GET /citations/{doc_id}`
Mengambil detail lengkap satu dokumen kitab atau fatwa untuk ditampilkan pada *Source Citation Drawer* di UI.

* **Path Param:** `doc_id` (contoh: `SAF-002`, `MUI-24-2017`)
* **Response `200 OK`:** Objek dokumen lengkap (`doc_id`, `mazhab`, `book_or_authority`, `section_or_clause`, `title`, `content_id`, `arabic_keywords`, `source_reference`, `verification_status`).
* **Response `404 Not Found`:** Jika `doc_id` tidak ditemukan.

---

## 5. `GET /hitl/queue`
Mengambil daftar pertanyaan yang dieskalasi ke reviewer manusia (*Human-in-the-Loop*).

* **Query Param Opsional:** `status` (`pending` | `verified` | `corrected` | `rejected`)
* **Response `200 OK`:** Daftar tiket HITL beserta alasan eskalasi, skor awal, dan status peninjauan.

---

## 6. `POST /hitl/review/{ticket_id}`
Mencatat keputusan verifikasi atau koreksi dari pakar / Role 1 (`@rizkimauln`) pada Dashboard Reviewer.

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
* **Response `200 OK`:** Tiket HITL terbaru lengkap dengan timestamp `reviewed_at` dan pencatatan di `audit_logs`.
