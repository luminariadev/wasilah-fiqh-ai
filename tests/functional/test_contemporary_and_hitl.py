"""Regression tests for contemporary fiqh retrieval, Fathul Qorib/MUI coverage, and honest HITL."""

from __future__ import annotations

from pathlib import Path
from typing import List, Set, Tuple
from fastapi.testclient import TestClient

from src.backend.main import create_app


CONTEMPORARY_GROUNDED_CASES: List[Tuple[str, Set[str], float]] = [
    ("pacaran", {"FQ2-026", "MUI-287-2001"}, 0.70),
    ("apa hukumnya berpacaran", {"FQ2-026", "MUI-287-2001"}, 0.70),
    (
        "laki laki yang menggunakan kalung, anting atau gelang baik kaki atau tangan",
        {"FQ1-020", "MUI-1997-R054"},
        0.65,
    ),
    ("tato saat wudhu dan mandi", {"FQ1-015"}, 0.85),
    ("sembelih", {"FQ2-017", "MUI-12-2009", "MUI-35-2021"}, 0.75),
    ("Hukum operasi plastik", {"MUI-11-2020"}, 0.65),
    ("operasi ganti kelamin", {"MUI-1980-R094", "MUI-1997-R054"}, 0.70),
    ("wanita menjadi khatib shalat jumat", {"MUI-38-2023", "MUI-47-2017"}, 0.80),
    ("kurban saat wabah pmk", {"MUI-32-2022"}, 0.80),
    ("penanganan mushaf alquran rusak", {"MUI-21-2023"}, 0.75),
    ("bayi tabung", {"MUI-1979-R042"}, 0.75),
    ("merayakan natal bersama", {"MUI-1981-R093"}, 0.80),
    ("hukum makan kodok", {"MUI-1984-R008"}, 0.85),
    ("hukum makan kepiting", {"MUI-2002-R003"}, 0.80),
    ("hukum makan kodok dan kepiting", {"MUI-1984-R008", "MUI-2002-R003"}, 0.65),
    ("hukum suap risywah korupsi", {"MUI-2000-R185"}, 0.85),
    ("hukum adopsi anak", {"MUI-1984-R198", "FQ2-011"}, 0.75),
    ("minum pil anti haid saat haji", {"MUI-1979-R061"}, 0.75),
    ("nikah mutah kawin kontrak", {"MUI-35-1997", "MUI-10-2008"}, 0.80),
    ("Hukum nifas", {"SAF-020", "FQ1-016"}, 0.60),
    ("Hukum baca basmalah", {"MZH-SYF-004"}, 0.75),
    ("Hukum bayar zakat", {"SAF-033"}, 0.50),
]


def test_brutal_contemporary_and_hitl_honesty(tmp_path: Path) -> None:
    app = create_app(db_path=tmp_path / "hitl_contemporary.db")
    client = TestClient(app)

    failures: List[str] = []
    for query, expected_ids, min_score in CONTEMPORARY_GROUNDED_CASES:
        resp = client.post(
            "/ask",
            json={"query": query, "mazhab_filter": "Semua", "mode": "hybrid", "top_k": 3},
        )
        assert resp.status_code == 200
        body = resp.json()
        cited = {c["doc_id"] for c in body.get("citations", [])}
        if (
            body["status"] != "grounded"
            or not (cited & expected_ids)
            or body["confidence_score"] < min_score
        ):
            failures.append(
                f"{query!r}: status={body['status']} score={body['confidence_score']} "
                f"cited={sorted(cited)} expected_any={sorted(expected_ids)}"
            )

    # Dual-source queries must pair Kitab Syafi'i + Fatwa MUI cleanly
    for dual_query, required_pair in [
        ("pacaran", {"FQ2-026", "MUI-287-2001"}),
        (
            "laki laki yang menggunakan kalung, anting atau gelang baik kaki atau tangan",
            {"FQ1-020", "MUI-1997-R054"},
        ),
    ]:
        resp = client.post(
            "/ask",
            json={"query": dual_query, "mazhab_filter": "Semua", "mode": "hybrid", "top_k": 3},
        )
        assert resp.status_code == 200
        cited = {c["doc_id"] for c in resp.json().get("citations", [])}
        if not required_pair.issubset(cited):
            failures.append(
                f"dual {dual_query!r}: cited={sorted(cited)} missing={sorted(required_pair - cited)}"
            )

    assert not failures, "\n".join(failures)

    # Honest HITL / Tawaqquf on uncurated topics (never hallucinate MUI-10-2005 or fabrications)
    for ood_query in [
        "rokok",
        "vape",
        "Hukum menggunakan tindik",
        "siapa presiden indonesia sekarang",
    ]:
        resp = client.post(
            "/ask",
            json={"query": ood_query, "mazhab_filter": "Semua", "mode": "hybrid", "top_k": 3},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "abstained_escalated", f"{ood_query!r} -> {body['status']}"
        assert body["citations"] == []
        assert "MUI-10-2005" not in body["answer"]
        assert body["ethics_audit"]["abstained"] is True
        assert body["ethics_audit"]["hitl_escalated"] is True
        assert body["ethics_audit"]["hitl_ticket_id"] is not None

    # Meta-conversational guidance handled without spurious retrieval or HITL ticket
    meta_resp = client.post(
        "/ask",
        json={"query": "Apakah bisa di persingkat jawabannya", "mazhab_filter": "Semua"},
    )
    assert meta_resp.status_code == 200
    meta_body = meta_resp.json()
    assert meta_body["status"] == "conversational"
    assert meta_body["ethics_audit"]["hitl_escalated"] is False
    assert meta_body["ethics_audit"]["hitl_ticket_id"] is None
    assert meta_body["citations"] == []
