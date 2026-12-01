"""Comprehensive verification of all 73 Fathul Qorib Jilid 2 topics (14 ABSY + NAW-003 + FQ2-001..FQ2-058)."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Set, Tuple
from fastapi.testclient import TestClient

from src.backend.main import create_app


ALL_73_FQ2_TOPICS: List[Tuple[str, str]] = [
    ("ABSY-001", "tiga macam jual beli dan syarat sah benda jual beli mazhab syafii"),
    ("ABSY-002", "ketentuan hak khiyar majelis dalam jual beli mazhab syafii"),
    ("ABSY-003", "ketentuan khiyar syarat maksimal tiga hari dan khiyar aib cacat barang"),
    ("ABSY-004", "riba fadhl riba nasiah dan tiga syarat pertukaran barang ribawi"),
    ("ABSY-005", "akad salam jual beli pesanan dan lima syarat barang pesanan"),
    ("ABSY-006", "hukum al-qardh pinjaman utang piutang tanpa tambahan manfaat riba"),
    ("ABSY-008", "hukum akad rahn gadai dan tanggung jawab barang jaminan"),
    ("ABSY-009", "ketentuan akad ijarah sewa barang dan upah jasa"),
    ("ABSY-010", "akad syirkah kerja sama usaha dan lima syarat sahnya"),
    ("ABSY-011", "akad qiradh mudharabah dan empat syarat bagi hasil usaha"),
    ("ABSY-012", "hukum akad wakalah pemberian kuasa dan batas wewenang wakil"),
    ("ABSY-013", "akad hiwalah pengalihan utang dan empat syarat sahnya"),
    ("ABSY-014", "ketentuan akad ariyah pinjam pakai barang dan jaminan kerusakan"),
    ("ABSY-015", "hukum akad wadiah titipan amanah dan tanggung jawab penyimpan"),
    ("NAW-003", "hukum jual beli muathah tanpa mengucapkan ijab kabul lisan"),
    ("FQ2-001", "ketentuan akad shulhu perdamaian sengketa hak ibra dan muawadhah"),
    ("FQ2-002", "hukum dhaman penanggungan utang dan kafalah jaminan badan"),
    ("FQ2-003", "kewajiban mengembalikan barang ghashab dan ganti rugi penyusutan nilai"),
    ("FQ2-004", "ketentuan hak syufah beli paksa mitra properti kepemilikan bersama"),
    ("FQ2-005", "tiga syarat sah wakaf dan keharaman mengubah peruntukan wakaf"),
    ("FQ2-006", "syarat sah hibah umra ruqba dan larangan menarik kembali pemberian"),
    ("FQ2-007", "kewajiban mengumumkan barang temuan luqathah satu tahun dan empat macamnya"),
    ("FQ2-008", "daftar ahli waris laki perempuan dan enam bagian pasti furudh muqaddarah faraid"),
    ("FQ2-009", "batas maksimal wasiat sepertiga harta larangan wasiat untuk ahli waris"),
    ("FQ2-010", "lima rukun nikah urutan wali nasab dan enam syarat dua saksi adil"),
    ("FQ2-011", "empat belas golongan wanita mahram haram dinikahi sebab nasab persusuan perkawinan"),
    ("FQ2-012", "ketentuan maskawin mahar mitsil tafwidh dan hukum walimah pernikahan"),
    ("FQ2-013", "ketentuan khulu talak sunni bidi bilangan talak merdeka budak dan rujuk"),
    ("FQ2-014", "ketentuan masa iddah wanita hamil talak tiga quru qabla dukhul dan wafat suami"),
    ("FQ2-015", "syarat radha lima kali susuan menjadi mahram dan hak pengasuhan anak hadhanah"),
    ("FQ2-016", "tiga jenis pembunuhan sengaja semi sengaja tersalah qishash dan diyat"),
    ("FQ2-017", "syarat sah penyembelihan syari memutus hulqum mari dan hewan halal haram"),
    ("FQ2-018", "hukum berkurban sunnah muakkadah usia hewan kurban empat cacat dan waktunya"),
    ("FQ2-019", "kesunnahan aqiqah hari ketujuh dua kambing anak laki satu perempuan"),
    ("FQ2-020", "ketentuan sah sumpah aiman sumpah laghw dan kaffarah melanggar sumpah"),
    ("FQ2-021", "lima syarat saksi adil kriteria muruah tazkiyah dan penolakan saksi musuh"),
    ("FQ2-022", "enam golongan terhalang tasharruf harta hajr safih muflis sakit parah"),
    ("FQ2-023", "syarat sah pengakuan iqrar hak Allah hak adami dan istitsna"),
    ("FQ2-024", "hukum bagi hasil perawatan kebun musaqah kurma anggur syarat waktu porsi"),
    ("FQ2-025", "kewajiban fardhu kifayah mengasuh anak terlantar laqith"),
    ("FQ2-026", "tujuh hukum memandang lawan jenis batas khitbah dan larangan pacaran khalwat"),
    ("FQ2-027", "kewajiban adil giliran bermalam qasam istri baru dan penanganan istri nusyuz"),
    ("FQ2-028", "ketentuan sumpah ila menjauhi istri kafarat zhihar 60 miskin dan sumpah lian"),
    ("FQ2-029", "nafkah iddah talak raji bain hukum ihdad berkabung 4 bulan 10 hari dan nafkah kerabat"),
    ("FQ2-030", "ketentuan had zina muhshan rajam ghairu muhshan 100 cambuk liwath dan tazir"),
    ("FQ2-031", "syarat had qadzaf 80 cambuk bagi penuduh zina tanpa empat saksi adil"),
    ("FQ2-032", "keharaman khamr minuman memabukkan had 40 hingga 80 cambuk"),
    ("FQ2-033", "syarat potong tangan pencuri sariqah seperempat dinar dan empat hukuman pembegal hirabah"),
    ("FQ2-034", "hak membela diri dari penyerang shiyal dan tanggung jawab penunggang hewan"),
    ("FQ2-035", "kewajiban jihad fardhu ain kifayah tujuh syarat wajib dan status tawanan"),
    ("FQ2-036", "hukum perlombaan musabaqah memanah dan syarat hadiah muhallil bebas judi"),
    ("FQ2-037", "pembagian harta bersama qismah tujuh syarat pembagi dan beban pembuktian gugatan"),
    ("FQ2-038", "keutamaan memerdekakan budak itq waris wala tadbir kitabah dan ummul walad"),
    ("FQ2-039", "hukum menjulurkan rausyan balkon talang air ke jalan umum dan membuka pintu gang buntu"),
    ("FQ2-040", "hukum sayembara berhadiah jialah dan akad bagi hasil sawah mukhabarah muzaraah"),
    ("FQ2-041", "dua syarat membuka lahan mati ihyaul mawat dan tiga syarat wajib berbagi air sumur"),
    ("FQ2-042", "tujuh penghalang warisan pembunuh murtad beda agama urutan ashabah hijab aul radd"),
    ("FQ2-043", "larangan khitbah lamaran saat masa tunggu hak ijbar wali atas gadis izin janda dan wali adhal"),
    ("FQ2-044", "lima cacat istri dan lima cacat suami yang membolehkan fasakh pembatalan nikah"),
    ("FQ2-045", "rincian talak sharih kinayah empat orang tidak jatuh talak talak mabuk istitsna dan taliq"),
    ("FQ2-046", "lima syarat muhallil halal menikah kembali setelah talak tiga bain kubra dan rujuk"),
    ("FQ2-047", "kewajiban masa tunggu istibra satu haid atau satu bulan hamba sahaya"),
    ("FQ2-048", "takaran nafkah istri dua mud satu setengah mud satu mud dan hak fasakh tidak mampu nafkah"),
    ("FQ2-049", "syarat qishash anggota badan sepuluh macam luka kepala mudhihah diyat anggota wanita ahli kitab"),
    ("FQ2-050", "denda diyat janin ghurrah 5 unta sumpah qasamah 50 kali bukti lauts dan kafarat pembunuhan"),
    ("FQ2-051", "tiga syarat bughat pemberontak muslim kewajiban utusan dialog dan perlindungan tawanan"),
    ("FQ2-052", "hukum murtad riddah taubat dua syahadat jenazah dan orang meninggalkan shalat mengingkari vs malas"),
    ("FQ2-053", "hak salab pejuang pembagian empat perlima seperlima ghanimah fai dan tarif pajak jizyah dzimmi"),
    ("FQ2-054", "empat syarat hewan pemburu terlatih sembelihan janin induk dua bangkai halal dan darurat makan bangkai"),
    ("FQ2-055", "larangan menjual kulit daging adhahi dijadikan upah jagal hewan nadzar dan lima sunnah menyembelih"),
    ("FQ2-056", "pembagian hukum nadzar lajjaj emosi mujazah taat nadzar maksiat dan nadzar perkara mubah"),
    ("FQ2-057", "lima belas syarat hakim qadhi larangan menerima hadiah dan sepuluh keadaan makruh memutus perkara"),
    ("FQ2-058", "pembagian haqqullah dan haqqul adami jumlah saksi zina saksi wanita melahirkan haid dan saksi buta"),
]

VERIFIED_PAGE_RANGES: Dict[str, str] = {
    "ABSY-015": "Halaman 89-91",
    "FQ2-005": "Halaman 73-77",
    "FQ2-006": "Halaman 77-80",
    "FQ2-007": "Halaman 80-87",
    "FQ2-010": "Halaman 109-119",
    "FQ2-011": "Halaman 120-124",
    "FQ2-013": "Halaman 138-149",
    "FQ2-014": "Halaman 159-164",
    "FQ2-024": "Halaman 57-60",
    "FQ2-025": "Halaman 88-91",
    "FQ2-041": "Halaman 68-73",
}

FQ2_SHORTCUT_AND_AWAM_CASES: List[Tuple[str, Set[str]]] = [
    ("shulhu", {"FQ2-001"}),
    ("dhaman", {"FQ2-002"}),
    ("kafalah", {"FQ2-002"}),
    ("ghashab", {"FQ2-003"}),
    ("syufah", {"FQ2-004"}),
    ("wakaf", {"FQ2-005", "MUI-2019-WAKAF", "MUI-2002-WAKAF"}),
    ("hibah", {"FQ2-006"}),
    ("umra ruqba", {"FQ2-006"}),
    ("luqathah", {"FQ2-007"}),
    ("barang temuan", {"FQ2-007"}),
    ("faraid", {"FQ2-008", "FQ2-042"}),
    ("wasiat", {"FQ2-009"}),
    ("nikah", {"FQ2-010", "FQ2-011", "MUI-4-2005"}),
    ("mahram", {"FQ2-011"}),
    ("mahar", {"FQ2-012"}),
    ("walimah", {"FQ2-012"}),
    ("talak", {"FQ2-013", "FQ2-045"}),
    ("khulu", {"FQ2-013"}),
    ("rujuk", {"FQ2-013", "FQ2-046"}),
    ("iddah", {"FQ2-014", "FQ2-029"}),
    ("radha", {"FQ2-015"}),
    ("hadhanah", {"FQ2-015"}),
    ("qishash", {"FQ2-016", "FQ2-049"}),
    ("diyat", {"FQ2-016", "FQ2-049", "FQ2-050"}),
    ("kurban", {"FQ2-018"}),
    ("aqiqah", {"FQ2-019"}),
    ("sumpah", {"FQ2-020", "FQ2-037"}),
    ("hajr", {"FQ2-022"}),
    ("iqrar", {"FQ2-023"}),
    ("musaqah", {"FQ2-024"}),
    ("laqith", {"FQ2-025"}),
    ("pacaran", {"FQ2-026", "MUI-287-2001"}),
    ("nusyuz", {"FQ2-027"}),
    ("qasam", {"FQ2-027"}),
    ("zhihar", {"FQ2-028"}),
    ("lian", {"FQ2-028"}),
    ("ila", {"FQ2-028"}),
    ("ihdad", {"FQ2-029"}),
    ("zina", {"FQ2-030", "MUI-24-2010", "MUI-287-2001"}),
    ("qadzaf", {"FQ2-031"}),
    ("khamr", {"FQ2-032", "MUI-10-2018", "MUI-4-2003"}),
    ("sariqah", {"FQ2-033"}),
    ("hirabah", {"FQ2-033"}),
    ("shiyal", {"FQ2-034"}),
    ("jihad", {"FQ2-035", "FQ2-053"}),
    ("musabaqah", {"FQ2-036"}),
    ("qismah", {"FQ2-037"}),
    ("kitabah", {"FQ2-038"}),
    ("ummul walad", {"FQ2-038"}),
    ("rausyan", {"FQ2-039"}),
    ("jialah", {"FQ2-040"}),
    ("mukhabarah", {"FQ2-040"}),
    ("ihyaul mawat", {"FQ2-041"}),
    ("wali adhal", {"FQ2-043"}),
    ("impoten", {"FQ2-044"}),
    ("muhallil", {"FQ2-046", "FQ2-036"}),
    ("istibra", {"FQ2-047"}),
    ("qasamah", {"FQ2-050"}),
    ("ghurrah", {"FQ2-050"}),
    ("bughat", {"FQ2-051"}),
    ("murtad", {"FQ2-052", "MUI-2005-PLURALISME"}),
    ("jizyah", {"FQ2-053", "FQ2-035"}),
    ("nadzar", {"FQ2-056", "FQ2-020"}),
    ("qadhi", {"FQ2-057", "FQ2-021"}),
    # WA abbreviations & shortcuts
    ("hkum wkf", {"FQ2-005", "MUI-2019-WAKAF"}),
    ("bgs hbh dtrik", {"FQ2-006"}),
    ("brg tmuan lqth", {"FQ2-007"}),
    ("bgn wrs frd", {"FQ2-008"}),
    ("wsiat mx 1/3", {"FQ2-009"}),
    ("rkn nkh wli sksi", {"FQ2-010"}),
    ("wnta hrm dnkhi", {"FQ2-011"}),
    ("tlk rjk khlu", {"FQ2-013", "FQ2-045"}),
    ("msa idh crai wft", {"FQ2-014"}),
    ("akqh byi 2 kmbng", {"FQ2-019"}),
    ("kfrt smph", {"FQ2-020"}),
    ("syrt qdhi hkm", {"FQ2-057", "FQ2-021"}),
    ("ccat nkh fsakh", {"FQ2-044"}),
    ("tlk mbuk dpksa", {"FQ2-045"}),
    ("mrtd mngglkn shlt", {"FQ2-052"}),
    ("jual klit krbn uph jgl", {"FQ2-055"}),
    ("ndzr ljj mkst", {"FQ2-056"}),
    ("sksi wnta mlhrkn", {"FQ2-058"}),
    # Everyday colloquial Indonesian sentences
    ("nemu hp atau dompet di jalan boleh dipake ga", {"FQ2-007"}),
    ("kalau orang tua ngasih tanah terus diambil lagi boleh ga", {"FQ2-006"}),
    ("tetangga jual rumah kita bisa maksa beli duluan ga", {"FQ2-004"}),
    ("bikin kanopi atau balkon menjorok ke jalan raya boleh ga", {"FQ2-039"}),
    ("buka lahan kosong tak bertuan di hutan jadi milik kita boleh ga", {"FQ2-041"}),
    ("tetangga minta air sumur buat minum ternaknya wajib dikasih ga", {"FQ2-041"}),
    ("bikin sayembara cari barang hilang berhadiah boleh ga", {"FQ2-040"}),
    ("anak angkat atau anak beda agama dapat warisan ga", {"FQ2-042", "FQ2-008", "MUI-1984-R198"}),
    ("wasiat kasih semua harta ke satu anak aja boleh ga", {"FQ2-009"}),
    ("bapak ga mau nikahin anaknya tanpa alasan boleh pindah wali hakim ga", {"FQ2-043", "FQ2-010"}),
    ("habis akad ketahuan suami impoten atau istri sakit parah bisa batal nikah ga", {"FQ2-044"}),
    ("suami bilang cerai pas lagi mabuk atau dipaksa jatuh talak ga", {"FQ2-045"}),
    ("sudah talak tiga mau rujuk lagi syaratnya nikah cina buta boleh ga", {"FQ2-046"}),
    ("suami nuduh istri selingkuh zina ga punya empat saksi gimana", {"FQ2-028", "FQ2-031"}),
    ("istri cerai tapi belum sempat berhubungan badan ada masa iddah ga", {"FQ2-014"}),
    ("istri berkabung suami meninggal boleh dandan atau keluar rumah ga", {"FQ2-029"}),
    ("suami pelit ga kasih nafkah bisa gugat cerai fasakh ga", {"FQ2-048"}),
    ("habis cerai hak asuh anak kecil ikut ibu atau bapak", {"FQ2-015"}),
    ("gugurin atau mukul ibu hamil sampai keguguran janin kena denda apa", {"FQ2-050"}),
    ("ketiduran sampai gak shalat atau males shalat jadi murtad kafir ga", {"FQ2-052"}),
    ("maling dipotong tangan syarat minimal berapa gram atau dinar", {"FQ2-033"}),
    ("membunuh perampok atau begal demi bela diri di rumah kena hukuman ga", {"FQ2-034"}),
    ("kepepet kelaparan di hutan gak ada makanan halal boleh makan bangkai ga", {"FQ2-054"}),
    ("jual kulit kambing kurban atau kasih kulit ke tukang jagal jadi upah boleh ga", {"FQ2-055"}),
    ("lomba burung atau pacuan yang pesertanya patungan uang pendaftaran judi ga", {"FQ2-036"}),
    ("kesal terus keceplosan nadzar demi Allah bayar kafarat atau wajib jalanin", {"FQ2-056", "FQ2-020"}),
    ("hakim nerima hadiah dari orang yang lagi berperkara atau lagi emosi marah", {"FQ2-057"}),
    ("persaksian wanita hamil melahirkan atau menyusui butuh berapa saksi perempuan", {"FQ2-058"}),
]


def test_all_73_fathul_qorib_jilid2_fasals_and_shortcuts(tmp_path: Path) -> None:
    app = create_app(db_path=tmp_path / "hitl_fq2.db")
    client = TestClient(app)

    corpus_items = client.get("/corpus/list").json()
    by_id = {item["doc_id"]: item for item in corpus_items}
    fq2_ids = sorted(did for did in by_id if did.startswith("FQ2-"))
    assert len(fq2_ids) == 58
    assert fq2_ids == [f"FQ2-{i:03d}" for i in range(1, 59)]

    for did, expected_page in VERIFIED_PAGE_RANGES.items():
        assert expected_page in by_id[did]["section_or_clause"], (
            f"{did} expected page range {expected_page!r}, got {by_id[did]['section_or_clause']!r}"
        )

    failures: List[str] = []
    for target_id, query in ALL_73_FQ2_TOPICS:
        resp = client.post(
            "/ask",
            json={"query": query, "mazhab_filter": "Syafi'i", "mode": "hybrid", "top_k": 3},
        )
        assert resp.status_code == 200
        body = resp.json()
        cited = [c["doc_id"] for c in body.get("citations", [])]
        if body["status"] != "grounded" or not cited or cited[0] != target_id or body["confidence_score"] < 0.55:
            failures.append(
                f"fasal {target_id}: status={body['status']} score={body['confidence_score']} cited={cited} q={query!r}"
            )

    for query, expected_ids in FQ2_SHORTCUT_AND_AWAM_CASES:
        resp = client.post(
            "/ask",
            json={"query": query, "mazhab_filter": "Semua", "mode": "hybrid", "top_k": 3},
        )
        assert resp.status_code == 200
        body = resp.json()
        cited = [c["doc_id"] for c in body.get("citations", [])]
        if body["status"] != "grounded" or not cited or cited[0] not in expected_ids or body["confidence_score"] < 0.50:
            failures.append(
                f"shortcut {query!r}: status={body['status']} score={body['confidence_score']} cited={cited} exp={sorted(expected_ids)}"
            )

    assert not failures, "\n".join(failures)
