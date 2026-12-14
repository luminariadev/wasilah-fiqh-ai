"""Comprehensive verification of all 48 Matan Safinatun Najah & Kasyifatus Saja fasals."""

from __future__ import annotations

from pathlib import Path
from typing import List, Set, Tuple
from fastapi.testclient import TestClient

from src.backend.main import create_app


ALL_48_SAFINAH_FASALS: List[Tuple[str, str]] = [
    ("SAF-001", "enam fardhu rukun wudhu dalam safinatun najah"),
    ("SAF-002", "pingsan atau mabuk apakah membatalkan wudhu"),
    ("SAF-003", "hukum melafalkan nawaitu saat niat wudhu dan arti tartib"),
    ("SAF-004", "sentuhan kulit suami istri atau non mahram batal wudhu ga"),
    ("SAF-005", "delapan syarat sah sholat"),
    ("SAF-006", "17 rukun shalat dalam safinatun najah"),
    ("SAF-007", "tiga sebab dan sepuluh syarat tayamum"),
    ("SAF-008", "empat rukun tayamum dan tiga pembatalnya"),
    ("SAF-009", "enam sebab mandi wajib junub dan rukun mandi"),
    ("SAF-010", "empat belas pembatal shalat seperti berdehem dan makan"),
    ("SAF-011", "najis anjing babi dan kencing bayi laki maupun perempuan"),
    ("SAF-012", "syarat qashar shalat musafir jarak dua marhalah"),
    ("SAF-013", "ukuran air dua qullah dan air sedikit terkena najis"),
    ("SAF-014", "lima rukun islam dalam pembukaan kitab safinatun najah"),
    ("SAF-015", "enam rukun iman dan makna kalimat la ilaha illallah"),
    ("SAF-016", "tiga tanda baligh laki laki dan perempuan"),
    ("SAF-017", "syarat istinja pakai batu atau tisu kering tanpa air"),
    ("SAF-018", "sepuluh syarat sah wudhu termasuk cat kuku"),
    ("SAF-019", "larangan bagi orang batal wudhu junub dan haid"),
    ("SAF-020", "batas masa haid minimal maksimal suci dan nifas"),
    ("SAF-021", "uzur shalat tertidur atau lupa dan pembagian hadas"),
    ("SAF-022", "empat batasan aurat laki laki dan perempuan"),
    ("SAF-023", "tingkatan niat shalat dan 16 syarat takbiratul ihram"),
    ("SAF-024", "sepuluh syarat sah membaca al fatihah"),
    ("SAF-025", "tujuh sunnah abadh shalat diganti sujud sahwi"),
    ("SAF-026", "empat sebab disunnahkan sujud sahwi"),
    ("SAF-027", "lima waktu terlarang mengerjakan shalat sunnah mutlak"),
    ("SAF-028", "sebelas syarat qudwah mengikuti imam berjamaah"),
    ("SAF-029", "syarat jamak taqdim dan jamak takhir saat safar"),
    ("SAF-030", "enam syarat sah shalat jumat dan lima rukun khutbah"),
    ("SAF-031", "empat kewajiban fardhu kifayah terhadap jenazah mayit"),
    ("SAF-032", "tujuh rukun shalat jenazah empat kali takbir"),
    ("SAF-033", "enam jenis harta wajib zakat dan delapan ashnaf"),
    ("SAF-034", "syarat wajib dan syarat sah puasa ramadhan"),
    ("SAF-035", "tiga rukun puasa ramadhan dalam safinatun najah"),
    ("SAF-036", "sujud tilawah ayat sajdah dan sujud syukur"),
    ("SAF-037", "batas awal dan akhir shalat lima waktu"),
    ("SAF-038", "tiga najis menjadi suci arak jadi cuka kulit bangkai disamak"),
    ("SAF-039", "dahi ketutup peci atau sujud di atas ujung mukena"),
    ("SAF-040", "empat rukun wajib thumaninah angkat tangan dan saktah"),
    ("SAF-041", "tasydid al fatihah tasyahud akhir shalawat dan salam minimal"),
    ("SAF-042", "sunnah haiat seperti iftitah dan surat pendek tidak sujud sahwi"),
    ("SAF-043", "empat shalat wajib niat imam dan laki laki bermakmum ke wanita"),
    ("SAF-044", "empat sebab membongkar kuburan nabsyul qubur dan jenazah syahid"),
    ("SAF-045", "delapan perkara pembatal puasa mufaththirat dan lupa makan"),
    ("SAF-046", "empat keadaan berbuka qadha fidyah telat qadha dan kafarat jima"),
    ("SAF-047", "zakat fitrah satu sha dan nishab emas perak kasyifatus saja"),
    ("SAF-048", "tingkatan waktu fadhilah ikhtiyar hurmah dan qadha shalat"),
]


SAFINAH_SHORTCUT_AND_AWAM_CASES: List[Tuple[str, Set[str]]] = [
    ("ihtilam", {"SAF-016"}),
    ("tahiyat", {"SAF-041", "SAF-025"}),
    ("ashar", {"SAF-027", "SAF-037"}),
    ("samak", {"SAF-038", "FQ1-001"}),
    ("cuka", {"SAF-038"}),
    ("hai'at", {"SAF-042"}),
    ("saktah", {"SAF-040"}),
    ("mufaththirat", {"SAF-045"}),
    ("syahid", {"SAF-044", "SAF-031"}),
    ("syrt sjud", {"SAF-039"}),
    ("dhi ktutup pcki sujud", {"SAF-039"}),
    ("njis jd suci", {"SAF-038"}),
    ("kulit dsmk", {"SAF-038", "FQ1-001"}),
    ("snnh haiat", {"SAF-042"}),
    ("abadh shlt", {"SAF-025"}),
    ("pmbtl psa", {"SAF-045"}),
    ("batal puas", {"SAF-045"}),
    ("kfrt jima rmdhn", {"SAF-046"}),
    ("telat qdha psa", {"SAF-046"}),
    ("bngkr kbur", {"SAF-044"}),
    ("nabsyul qubur", {"SAF-044"}),
    ("16 syrt tkbir", {"SAF-023"}),
    ("14 btlin shlt", {"SAF-010"}),
    ("11 syrt mkmum", {"SAF-028"}),
    ("21 tsydid tsyhd", {"SAF-041"}),
    ("lk2 jdi mkmum prmpn", {"SAF-043"}),
    ("kalau sujud dahi ketutup peci atau mukena sholatnya sah gak", {"SAF-039"}),
    ("kulit sapi mati disamak jadi suci gak menurut kitab safinatun najah", {"SAF-038"}),
    ("suami istri berhubungan siang hari ramadhan dendanya apa", {"SAF-046"}),
    ("apa saja yang membatalkan puasa di bulan ramadhan menurut safinatun najah", {"SAF-045"}),
    ("lupa baca doa iftitah atau surat pendek perlu sujud sahwi ga", {"SAF-042"}),
    ("apakah anak 8 tahun keluar darah termasuk haid menurut safinatun najah", {"SAF-020"}),
]


def test_all_48_safinatun_najah_fasals_and_shortcuts(tmp_path: Path) -> None:
    app = create_app(db_path=tmp_path / "hitl_safinah.db")
    client = TestClient(app)

    corpus_ids = {item["doc_id"] for item in client.get("/corpus/list").json()}
    saf_ids = sorted(did for did in corpus_ids if did.startswith("SAF-"))
    assert len(saf_ids) == 48
    assert saf_ids == [f"SAF-{i:03d}" for i in range(1, 49)]

    failures: List[str] = []
    for target_id, query in ALL_48_SAFINAH_FASALS:
        resp = client.post(
            "/ask",
            json={"query": query, "mazhab_filter": "Semua", "mode": "hybrid", "top_k": 3},
        )
        assert resp.status_code == 200
        body = resp.json()
        cited = [c["doc_id"] for c in body.get("citations", [])]
        if body["status"] != "grounded" or target_id not in cited or body["confidence_score"] < 0.55:
            failures.append(
                f"fasal {target_id}: status={body['status']} score={body['confidence_score']} cited={cited} q={query!r}"
            )

    for query, expected_ids in SAFINAH_SHORTCUT_AND_AWAM_CASES:
        resp = client.post(
            "/ask",
            json={"query": query, "mazhab_filter": "Semua", "mode": "hybrid", "top_k": 3},
        )
        assert resp.status_code == 200
        body = resp.json()
        cited = [c["doc_id"] for c in body.get("citations", [])]
        if body["status"] != "grounded" or not (set(cited) & expected_ids) or body["confidence_score"] < 0.50:
            failures.append(
                f"shortcut {query!r}: status={body['status']} score={body['confidence_score']} cited={cited} exp={sorted(expected_ids)}"
            )

    assert not failures, "\n".join(failures)
