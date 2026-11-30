"""Comprehensive verification of all 43 Fathul Qorib Jilid 1 topics (ABSY-007 + FQ1-001..FQ1-042)."""

from __future__ import annotations

from pathlib import Path
from typing import List, Set, Tuple
from fastapi.testclient import TestClient

from src.backend.main import create_app


ALL_43_FQ1_TOPICS: List[Tuple[str, str]] = [
    ("ABSY-007", "air musyammas yang dipanaskan matahari dan takaran dua qullah fathul qorib"),
    ("FQ1-001", "hukum menyamak kulit bangkai tulang bulu dan janin hewan sembelihan fathul qorib"),
    ("FQ1-002", "hukum tambalan perak dhabbah dan sepuhan emas pada bejana wadah makan fathul qorib"),
    ("FQ1-003", "keutamaan bersiwak lima waktu ditekankan dan hukum siwak saat puasa fathul qorib"),
    ("FQ1-004", "sebutkan tujuh belas mandi yang disunnahkan menurut kitab fathul qorib"),
    ("FQ1-005", "syarat sah batas waktu dan tiga pembatal mengusap dua khuf muzah fathul qorib"),
    ("FQ1-006", "tata cara shalat idul fitri dan idul adha takbir tujuh lima serta takbir muqayyad fathul qorib"),
    ("FQ1-007", "tata cara shalat gerhana matahari kusuf dan bulan khusuf dua rukuk fathul qorib"),
    ("FQ1-008", "tata cara shalat istisqa meminta hujan puasa tiga hari dan membalik selendang fathul qorib"),
    ("FQ1-009", "hukum pakaian campuran katun dan sutra serta cincin perak kelingking pria fathul qorib"),
    ("FQ1-010", "rukun syarat sah itikaf nadzar dan pembatal itikaf di masjid fathul qorib"),
    ("FQ1-011", "tujuh syarat wajib haji rukun haji umrah miqat makani dan tawaf wada fathul qorib"),
    ("FQ1-012", "sepuluh larangan ihram dan lima macam dam denda pelanggaran haji fathul qorib"),
    ("FQ1-013", "kewajiban istinja batu atau air serta adab buang hajat wc tertutup fathul qorib"),
    ("FQ1-014", "lima perkara pembatal wudhu termasuk sentuhan non mahram dan tidur duduk fathul qorib"),
    ("FQ1-015", "hukum tato menghalangi air wudhu mandi wajib dan lipatan kulup dubur fathul qorib"),
    ("FQ1-016", "haid nifas tujuh mustahadhah membawa terjemah tafsir dan perbedaan ruhbah harim masjid"),
    ("FQ1-017", "lima perbedaan shalat perempuan laki-laki batas aurat dan syarat dagu mukena fathul qorib"),
    ("FQ1-018", "lima waktu makruh tahrim shalat sunnah tanpa sebab dan pengecualian tanah haram"),
    ("FQ1-019", "tiga bentuk tata cara shalat khauf saat kondisi perang terancam musuh fathul qorib"),
    ("FQ1-020", "nishab zakat emas perak dan keharaman gelang atau begel untuk laki-laki fathul qorib"),
    ("FQ1-021", "nishab zakat unta sapi kambing dan tujuh syarat khulthah serikat ternak fathul qorib"),
    ("FQ1-022", "zakat pertanian lima wasaq irigasi 5 10 persen tijarah tambang dan rikaz fathul qorib"),
    ("FQ1-023", "syarat wajib zakat fitrah satu sha beras waktu penunaian dan delapan ashnaf fathul qorib"),
    ("FQ1-024", "lima hari haram puasa kafarat jima ramadhan fidyah utang puasa mayat dan pekerja berat"),
    ("FQ1-025", "enam fardhu wudhu jenggot lebat tipis dan sepuluh sunnah wudhu istinsyaq muwalah fathul qorib"),
    ("FQ1-026", "enam penyebab mandi wajib tiga klasifikasi mati syahid dan lima sunnah mandi fathul qorib"),
    ("FQ1-027", "tayamum lengkap lima syarat batas mencari air haddul ghauts dan faqiduth thahurain"),
    ("FQ1-028", "tata cara wudhu mandi mengusap perban gips luka jabirah dan kapan wajib qadha shalat"),
    ("FQ1-029", "benda najis madzi wadi najis mafu darah bisul dan hukum khamr berubah jadi cuka fathul qorib"),
    ("FQ1-030", "waktu fadhilah ikhtiyar jawaz karahah tahrim shalat lima waktu dan syarat mukallaf fathul qorib"),
    ("FQ1-031", "shalat sunnah rawatib 10 17 rakaat witir tahajjud dhuha dan tarawih dua puluh rakaat"),
    ("FQ1-032", "lima syarat sah shalat sebelum takbir ijtihad waktu dan dua pengecualian kiblat safar"),
    ("FQ1-033", "delapan belas rukun shalat muqaranah urfi niat takbir dan pengganti al fatihah fathul qorib"),
    ("FQ1-034", "adzan iqamah telinga bayi kerasukan dua sunnah abadh qunut dan lima belas sunnah haiat"),
    ("FQ1-035", "sebelas pembatal shalat tata cara shalat sakit berbaring dan sujud sahwi rukun tertinggal"),
    ("FQ1-036", "shalat berjamaah makmum masbuq jarak 300 dzira posisi shaf dan larangan imam ummi"),
    ("FQ1-037", "lima syarat qashar 80 km jamak taqdim takhir dan kebolehan jamak karena hujan fathul qorib"),
    ("FQ1-038", "tujuh syarat wajib jumat syarat sah 40 jamaah lima rukun dua khutbah dan adab jumat"),
    ("FQ1-039", "pengurusan jenazah memandikan kafan 3 5 lapis shalat kubur lahat bayi keguguran taziyah"),
    ("FQ1-040", "lima jenis harta zakat beda fakir miskin dan lima golongan haram menerima zakat fathul qorib"),
    ("FQ1-041", "syarat rukun puasa taqlid imam malik sepuluh pembatal puasa suntik obat mata menonton"),
    ("FQ1-042", "konversi ukuran jarak qashar 80 km dua qullah liter satu sha mud wasaq dzira mitsqal"),
]


FQ1_SHORTCUT_AND_AWAM_CASES: List[Tuple[str, Set[str]]] = [
    # 1-2 word shortcuts
    ("musyammas", {"ABSY-007"}),
    ("siwak", {"FQ1-003"}),
    ("bejana emas", {"FQ1-002"}),
    ("dhabbah", {"FQ1-002"}),
    ("khuf", {"FQ1-005"}),
    ("idul fitri", {"FQ1-006"}),
    ("gerhana", {"FQ1-007"}),
    ("istisqa", {"FQ1-008"}),
    ("shalat khauf", {"FQ1-019"}),
    ("itikaf", {"FQ1-010"}),
    ("haji", {"FQ1-011"}),
    ("umrah", {"FQ1-011"}),
    ("ihram", {"FQ1-011", "FQ1-012"}),
    ("dam", {"FQ1-012"}),
    ("rikaz", {"FQ1-022"}),
    ("khulthah", {"FQ1-021"}),
    ("perban", {"FQ1-028"}),
    ("jabirah", {"FQ1-028"}),
    ("gips", {"FQ1-028"}),
    ("madzi", {"FQ1-029"}),
    ("wadi", {"FQ1-029"}),
    ("ruhbah", {"FQ1-016"}),
    ("witir", {"FQ1-031"}),
    ("dhuha", {"FQ1-031"}),
    ("tahajjud", {"FQ1-031"}),
    ("tarawih", {"FQ1-031"}),
    ("rawatib", {"FQ1-031"}),
    ("masbuq", {"FQ1-036", "FQ1-034", "SAF-028"}),
    ("jamak hujan", {"FQ1-037", "SAF-029"}),
    ("keguguran", {"FQ1-039", "FQ1-026"}),
    ("taziyah", {"FQ1-039"}),
    ("suntik puasa", {"FQ1-041"}),
    ("1 mud", {"FQ1-042", "FQ1-024"}),
    ("farsakh", {"FQ1-042", "FQ1-037"}),
    # WA abbreviations
    ("syrt khuf", {"FQ1-005"}),
    ("bjna ems prk", {"FQ1-002"}),
    ("shlt grhn", {"FQ1-007"}),
    ("shlt istisqa", {"FQ1-008"}),
    ("shlt id", {"FQ1-006"}),
    ("17 mndi snnh", {"FQ1-004"}),
    ("lrngn ihrm", {"FQ1-012"}),
    ("dam hji", {"FQ1-012"}),
    ("jbirah prbn", {"FQ1-028"}),
    ("wdu jbirah", {"FQ1-028"}),
    ("jmk hjn", {"FQ1-037", "SAF-029"}),
    ("shlt dlmm prjlnn", {"FQ1-032", "FQ1-037"}),
    ("rkun khtbh jmt", {"FQ1-038", "SAF-030"}),
    ("shlt jnzh 4 tkbir", {"FQ1-039"}),
    ("5 org hrm zkt", {"FQ1-040"}),
    ("tklid mlk psa", {"FQ1-041"}),
    ("ukrn qshr km", {"FQ1-037", "FQ1-042"}),
    # Everyday colloquial Indonesian sentences
    ("tangan lagi diperban atau digips gimana cara wudhu dan mandinya", {"FQ1-028"}),
    ("kalau shalat hujan deras di masjid boleh jamak sholat ga", {"FQ1-037", "SAF-029"}),
    ("bayi keguguran masih 4 bulan harus dimandikan dan dishalati ga", {"FQ1-039"}),
    ("siapa saja orang yang haram atau tidak boleh menerima zakat", {"FQ1-040"}),
    ("boleh ga sih memakai baju campuran katun dan sutra buat laki laki", {"FQ1-009"}),
    ("apakah disuntik atau pakai obat tetes mata pas puasa membatalkan puasa", {"FQ1-041"}),
    ("orang tua meninggal masih punya hutang puasa gimana cara bayarnya", {"FQ1-024", "SAF-046"}),
    ("kadar satu mud atau satu sha beras berapa gram dan kilo ya", {"FQ1-023", "FQ1-042"}),
    ("lupa rakaat shalat ragu tiga atau empat harus gimana", {"FQ1-035", "SAF-026"}),
    ("makmum datang telat dapat imam lagi rukuk dihitung satu rakaat ga", {"FQ1-036"}),
    ("sisa darah jerawat atau bisul sedikit di baju bikin sholat batal ga", {"FQ1-029"}),
    ("laki laki dandan pakai gelang atau kalung emas hukumnya apa", {"FQ1-020", "MUI-1997-R054"}),
    ("buka mukena kelihatan bawah dagu waktu shalat sah ga", {"FQ1-017"}),
    ("sudah witir habis isya boleh witir lagi setelah tahajud ga", {"FQ1-031"}),
    ("menguburkan mayit pakai peti atau bangun kijing di kuburan umum boleh ga", {"FQ1-039"}),
]


def test_all_43_fathul_qorib_jilid1_fasals_and_shortcuts(tmp_path: Path) -> None:
    app = create_app(db_path=tmp_path / "hitl_fq1.db")
    client = TestClient(app)

    corpus_ids = {item["doc_id"] for item in client.get("/corpus/list").json()}
    fq1_ids = sorted(did for did in corpus_ids if did.startswith("FQ1-"))
    assert len(fq1_ids) == 42
    assert fq1_ids == [f"FQ1-{i:03d}" for i in range(1, 43)]
    assert "ABSY-007" in corpus_ids

    failures: List[str] = []
    for target_id, query in ALL_43_FQ1_TOPICS:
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

    for query, expected_ids in FQ1_SHORTCUT_AND_AWAM_CASES:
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
