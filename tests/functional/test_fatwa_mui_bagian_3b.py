"""Functional hygiene, curation, and retrieval audit for all 107 Bagian 3B Fatwa MUI docs (2010-2023)."""

import json
import pathlib
import re
import tempfile
from fastapi.testclient import TestClient

from src.backend.main import create_app


REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]


def _get_mui_year(doc: dict) -> int:
    match = re.search(r"(19[7-9]\d|20[0-2]\d)", doc.get("sanad_chain", "") or doc["doc_id"])
    return int(match.group(1)) if match else 0


ALL_107_CLEAR = [
    ("MUI-32-2022", "panduan ibadah kurban saat wabah penyakit mulut dan kuku pmk gejala ringan ear tag"),
    ("MUI-21-2023", "penanganan mushaf al quran yang rusak salah cetak sobek didaur ulang dibakar"),
    ("MUI-38-2023", "hukum wanita menjadi khatib dalam rangkaian shalat jumat di hadapan laki laki"),
    ("MUI-KEP38-2022", "keputusan panduan ibadah ramadhan idul fitri 1443 masker shalat tajil zakat"),
    ("MUI-14-2017", "kehalalan produk vaksin influenza dari hualan biological bacterin china"),
    ("MUI-53-2016", "pelaksanaan shalat jumat dzikir dan kegiatan keagamaan di tempat selain masjid unjuk rasa"),
    ("MUI-83-2023", "hukum dukungan terhadap perjuangan kemerdekaan palestina boikot agresi israel"),
    ("MUI-12-2019", "hukum transplantasi organ jaringan tubuh dari pendonor mati mayat untuk orang lain"),
    ("MUI-11-2017", "meyakini kemashuman imam ishmatul imam sesat kafir menurut fatwa mui"),
    ("MUI-07-2010", "hukum kopi luwak mutanajjis halal setelah disucikan biji kopi utuh"),
    ("MUI-80-2022", "produk atau bahan yang wajib dilakukan uji laboratorium sertifikasi halal iso 17025"),
    ("MUI-47-2017", "udzur syari yang membolehkan meninggalkan shalat jumat fatwa mui 47 2017"),
    ("MUI-11-2022", "hukum vaksin covid 19 cansino biologics convidecia china memanfaatkan sel ginjal embrio"),
    ("MUI-34-2013", "pemanfaatan area masjid untuk kegiatan sosial dan bernilai ekonomis muamalah"),
    ("MUI-35-2013", "hukum rekayasa genetika dan produk pangan obat kosmetika hewan tumbuhan fatwa mui 35 2013"),
    ("MUI-26-2013", "standar kehalalan produk kosmetika berhias bahan halal suci mikrobial"),
    ("MUI-02-2012", "status kehalalan sarang burung walet dibudidayakan dan cara penyuciannya"),
    ("MUI-09-2014", "hukum jual beli tanah untuk kuburan dan bisnis lahan pemakaman mewah tabdzir israf"),
    ("MUI-33-2011", "hukum pewarna makanan minuman dari serangga cochineal halal mirip belalang"),
    ("MUI-51-2020", "penggunaan stem cell sel punca embrio tali pusat untuk tujuan pengobatan kedokteran"),
    ("MUI-41-2020", "hukum filler kecantikan dan perawatan wajah memancungkan hidung mengubah ciptaan allah"),
    ("MUI-43-2012", "penyalahgunaan formalin dan bahan berbahaya dalam penanganan pengolahan ikan"),
    ("MUI-05-2010", "arah kiblat umat islam indonesia menghadap barat laut tata ulang shaf tanpa membongkar masjid"),
    ("MUI-57-2014", "hukum lesbian gay sodomi lgbt dan pencabulan perbuatan keji fahisyah fatwa mui"),
    ("MUI-13-2021", "hukum vaksinasi covid 19 injeksi intramuskular saat sedang berpuasa ramadhan"),
    ("MUI-28-2013", "seputar masalah donor air susu ibu asi istirdla mahram radla ujrah"),
    ("MUI-30-2013", "hukum obat dan pengobatan menggunakan bahan suci halal darurat tidak ada obat halal"),
    ("MUI-47-2012", "penggunaan bulu rambut tanduk hewan halal tidak disembelih syari untuk pangan obat kosmetika"),
    ("MUI-45-2018", "penggunaan plasma darah hewan halal bukan manusia untuk bahan obat fatwa mui"),
    ("MUI-30-2011", "penggunaan plasenta hewan halal untuk bahan kosmetik luar dan obat luar"),
    ("MUI-25-2012", "hukum mengonsumsi memakan daging bekicot kategori hasyarat haram"),
    ("MUI-53-2020", "penyucian pakaian terkena najis menggunakan cara wet cleaning fatwa mui 2020"),
    ("MUI-65-2022", "hukum masalah zakat fitrah waktu pembayaran beras uang nilai fidyah penyaluran"),
    ("MUI-41-2014", "pengelolaan sampah dan daur ulang limbah untuk mencegah kerusakan lingkungan wajib kifayah"),
    ("MUI-52-2012", "hukum hewan ternak jallalah yang diberi pakan dari barang najis atau campuran babi"),
    ("MUI-14-2011", "penyaluran harta zakat dalam bentuk aset kelolaan sarana prasarana bagi mustahiq"),
    ("MUI-06-2016", "kesesatan aliran gerakan fajar nusantara gafatar metamorfosis al qiyadah al islamiyah"),
    ("MUI-08-2022", "produk vaksin covid 19 merah putih pt biotis pharmaceuticals indonesia halal"),
    ("MUI-10-2018", "produk makanan minuman mengandung alkohol etanol batas 0 5 persen khamr cuka vinegar"),
    ("MUI-56-2014", "hukum penyamakan kulit hewan ma kul al lahm bangkai anjing babi pemanfaatannya"),
    ("MUI-11-2018", "produk kosmetika mengandung alkohol etanol non khamr petrokimia fermentasi"),
    ("MUI-47-2018", "penggunaan partikel emas dalam produk kosmetika nano emas bagi laki laki"),
    ("MUI-17-2013", "hukum beristri lebih dari empat dalam waktu bersamaan poligami tafriq al qadhi"),
    ("MUI-66-2022", "pemanfaatan harta zakat zis untuk penanggulangan bencana alam dan relawan kemanusiaan"),
    ("MUI-09-2011", "pensucian alat produksi terkena najis mutawassithah sedang dengan selain air"),
    ("MUI-04-2016", "hukum imunisasi vaksinasi menjaga kekebalan tubuh mencegah wabah berbahaya"),
    ("MUI-51-2019", "hukum mengonsumsi daging bulus labi labi satwa langka disembelih syari"),
    ("MUI-17-2020", "pedoman kaifiat shalat tenaga kesehatan memakai alat pelindung diri apd pasien covid 19"),
    ("MUI-18-2020", "pedoman pengurusan jenazah tajhiz al janaiz muslim terinfeksi covid 19 memandikan peti"),
    ("MUI-13-2011", "hukum zakat atas harta haram hasil korupsi mencuri bunga bank tidak wajib zakat"),
    ("MUI-30-2016", "hukum pembakaran hutan dan lahan serta pengendalian kebakaran karhutla haram"),
    ("MUI-02-2010", "status kesucian air daur ulang thahir muthahhir untuk wudhu mandi minum"),
    ("MUI-40-2011", "hukum badal thawaf ifadhah pelaksanaan thawaf ifadhah oleh orang lain jamaah haji"),
    ("MUI-14-2021", "hukum penggunaan vaksin covid 19 produk astrazeneca mengandung tripsin babi darurat"),
    ("MUI-48-2012", "penggunaan plasenta hewan halal untuk bahan obat konsumsi non bangkai"),
    ("MUI-17-2016", "hukum pencurian energi listrik ilegal menambah watt mempengaruhi meteran haram"),
    ("MUI-08-2011", "ketentuan syarat tugas hak gaji hadiah amil zakat menurut fatwa mui"),
    ("MUI-42-2018", "hukum mengonsumsi daging kanguru herbivora mamalia halal disembelih syari"),
    ("MUI-67-2022", "hukum zakat atas barang yang digadaikan tetap wajib zakat jika memenuhi nishab haul"),
    ("MUI-49-2019", "hukum membaca al quran sambil melihat mushaf saat shalat tidak membatalkan shalat"),
    ("MUI-60-2020", "standar sertifikasi halal kosmetika tidak tembus air kedap air wudhu"),
    ("MUI-40-2020", "hukum tanam benang untuk kecantikan perawatan wajah memancungkan hidung"),
    ("MUI-54-2014", "status tanah yang di atasnya ada bangunan masjid adalah tanah wakaf sertifikasi istibdal"),
    ("MUI-23-2016", "hukum menghina dan mengkafirkan sahabat nabi muhammad saw fasiq sesat kafir"),
    ("MUI-11-2019", "hukum transplantasi organ jaringan tubuh untuk diri sendiri hajah dlarurah"),
    ("MUI-04-2014", "pelestarian satwa langka untuk menjaga keseimbangan ekosistem haram perburuan ilegal"),
    ("MUI-24-2012", "pemanfaatan bekicot untuk kepentingan non pangan obat dan kosmetika luar mubah"),
    ("MUI-36-2020", "shalat idul adha dan penyembelihan hewan kurban taukil saat wabah covid 19"),
    ("MUI-53-2014", "hukuman mati ta zir produsen bandar pengedar penyalah guna narkoba mui 53 2014"),
    ("MUI-04-2010", "hukum puasa ramadhan bagi penerbang pilot rukhshah safar musafir tetap munas 2010"),
    ("MUI-23-2020", "pemanfaatan harta zakat infak shadaqah untuk penanggulangan wabah covid 19"),
    ("MUI-31-2020", "penyelenggaraan shalat jumat dan jamaah perenggangan saf pakai masker cegah covid 19"),
    ("MUI-41-2011", "penyembelihan hewan dam haji tamattu qiran di luar tanah haram mekah"),
    ("MUI-33-2018", "penggunaan vaksin mr measles rubella produk serum institute india sii imunisasi"),
    ("MUI-001-2020", "penggunaan human diploid cell sel diploid manusia untuk bahan produksi obat vaksin"),
    ("MUI-35-2021", "hukum standar sertifikasi halal penyembelihan hewan dengan mesin memutus 4 saluran"),
    ("MUI-01-2010", "penggunaan mikroba dan produk mikrobial dalam produk pangan media suci dua qullah"),
    ("MUI-52-2014", "pembayaran dana dam haji tamattu dan qiran secara kolektif penyaluran daging"),
    ("MUI-15-2021", "standar sertifikasi halal terhadap barang gunaan berbahan hewani kulit tulang bulu"),
    ("MUI-11-2020", "hukum bedah plastik rekonstruksi anatomi vs operasi plastik estetika kecantikan"),
    ("MUI-15-2011", "penarikan pemeliharaan dan penyaluran harta zakat muqayyadah oleh amil zakat"),
    ("MUI-02-2021", "kehalalan vaksin covid 19 sinovac bio farma coronavac cov2bio"),
    ("MUI-27-2013", "penggunaan shellac kutu lak resin untuk bahan pangan obat dan kosmetika halal"),
    ("MUI-13-2019", "hukum transplantasi organ jaringan tubuh dari pendonor hidup untuk orang lain"),
    ("MUI-005-2020", "hukum penundaan pendaftaran haji bagi yang sudah mampu istithaah ala al tarakhi"),
    ("MUI-56-2016", "hukum menggunakan atribut keagamaan non muslim dan memaksa karyawan muslim memakai"),
    ("MUI-44-2020", "nama bentuk dan kemasan produk kekufuran erotis tidak dapat disertifikasi halal"),
    ("MUI-37-2019", "pengawetan dan pendistribusian daging kurban dalam bentuk olahan kornet rendang kaleng"),
    ("MUI-27-2021", "hukum penggunaan vaksin covid 19 sinopharm cnbg china mengandung tripsin babi"),
    ("MUI-03-2010", "fatwa kiblat letak geografis indonesia sebelah timur mekkah menghadap ke arah barat tidak dibongkar 2010"),
    ("MUI-19-2021", "hukum ekstraksi madu dari sarang lebah bercampur bangkai larva mafu"),
    ("MUI-11-2012", "kedudukan anak hasil zina nasab wali waris nafkah wasiat wajibah dan ta zir ayah biologis"),
    ("MUI-23-2021", "hukum tes swab nasofaring orofaring untuk deteksi covid 19 saat berpuasa ramadhan"),
    ("MUI-10-2011", "cara pensucian ekstrak ragi yeast extract dari sisa pengolahan bir brewer yeast"),
    ("MUI-10-2017", "hukum meragukan kesempurnaan al quran mushaf utsmani kafir"),
    ("MUI-48-2019", "hukum mengonsumsi daging bajing sciuridae halal vs tupai bergigi taring haram"),
    ("MUI-01-2020", "penyucian tathhir mesin peralatan terkena najis berat mughalladzah babi dengan selain air"),
    ("MUI-22-2021", "hukum penggunaan kokon kepompong ulat sutera untuk bahan kosmetika suci mubah"),
    ("MUI-28-2020", "panduan kaifiat takbir dan shalat idul fitri berjamaah di rumah saat pandemi covid 19"),
    ("MUI-24-2019", "hukum larva lalat tentara hitam hermetia illucens black soldier fly pakan ternak"),
    ("MUI-21-2020", "hukum suntik botox untuk kecantikan perawatan kerutan wajah tadlis dlarar"),
    ("MUI-003-2020", "hukum pemakaian masker wajah bagi perempuan yang sedang ihram haji atau umrah"),
    ("MUI-28-2021", "hukum penyelenggaraan shalat jumat secara virtual online live streaming tidak sah"),
    ("MUI-40-2018", "penggunaan alkohol etanol untuk bahan obat cair maupun non cair dosis aman"),
    ("MUI-46-2020", "hukum penyucian tathhir pakaian garmen menggunakan cara dry cleaning cuci kering"),
    ("MUI-004-2020", "hukum pembayaran setoran awal pendaftaran haji dengan uang utang dan pembiayaan porsi haji"),
    ("MUI-04-2021", "hukum penggunaan gen sintetik manusia dan rekombinan dna untuk bahan obat vaksin"),
]

AWAM_3B_CASES = [
    ("sapi kurban kena pmk boleh ga", {"MUI-32-2022"}),
    ("alquran sobek rusak cara buangnya dibakar", {"MUI-21-2023"}),
    ("wanita jadi khatib jumat sah ga", {"MUI-38-2023"}),
    ("bayar zakat fitrah di awal ramadhan boleh ga", {"MUI-KEP38-2022", "MUI-65-2022"}),
    ("vaksin influenza cina halal ga", {"MUI-14-2017"}),
    ("jumatan di jalan raya pas demo sah ga", {"MUI-53-2016"}),
    ("boikot produk pro israel bantu palestina", {"MUI-83-2023"}),
    ("donor transplantasi organ orang meninggal mayat", {"MUI-12-2019", "MUI-1979-R124", "MUI-1987-R136"}),
    ("imam shalat jumat sakit boleh tinggalin jumatan ga", {"MUI-47-2017"}),
    ("kopi luwak halal atau najis", {"MUI-07-2010"}),
    ("pewarna karmin cochineal halal haram", {"MUI-33-2011"}),
    ("terapi stem cell sel punca", {"MUI-51-2020"}),
    ("suntik filler hidung dagu bibir", {"MUI-41-2020"}),
    ("ikan dikasih formalin pengawet berbahaya", {"MUI-43-2012"}),
    ("lgbt gay lesbian sodomi hukumnya", {"MUI-57-2014"}),
    ("disuntik vaksin pas lagi puasa batal ga", {"MUI-13-2021"}),
    ("donor asi sesusuan jadi mahram ga", {"MUI-28-2013"}),
    ("obat najis kalau terpaksa darurat boleh ga", {"MUI-30-2013"}),
    ("kuas bulu babi atau hewan gak disembelih", {"MUI-47-2012", "MUI-15-2021"}),
    ("makan bekicot siput haram atau halal", {"MUI-25-2012"}),
    ("skincare lendir bekicot untuk kosmetik", {"MUI-24-2012"}),
    ("cuci baju najis di laundry wet cleaning", {"MUI-53-2020"}),
    ("zakat buat penanggulangan bencana alam", {"MUI-66-2022"}),
    ("ikan lele atau ternak dikasih pakan najis kotoran jallalah", {"MUI-52-2012"}),
    ("aliran gafatar sesat ga", {"MUI-06-2016"}),
    ("minuman bir 0 persen alkohol boleh ga", {"MUI-10-2018"}),
    ("cuka apel dari khamr halal ga", {"MUI-10-2018"}),
    ("parfum mengandung alkohol etanol dipakai shalat", {"MUI-11-2018", "MUI-11-2009"}),
    ("skincare cowok pakai kandungan emas 24k", {"MUI-47-2018"}),
    ("suami punya istri lebih dari empat boleh ga", {"MUI-17-2013"}),
    ("vaksinasi imunisasi anak hukumnya", {"MUI-04-2016"}),
    ("makan daging bulus labi labi", {"MUI-51-2019"}),
    ("nakes dokter pakai hazmat apd sholatnya gimana", {"MUI-17-2020"}),
    ("pemakaman jenazah pasien covid pakai peti", {"MUI-18-2020"}),
    ("uang hasil korupsi haram wajib zakat ga", {"MUI-13-2011"}),
    ("bakar hutan buka lahan sawit karhutla", {"MUI-30-2016"}),
    ("air daur ulang limbah buat wudhu sah ga", {"MUI-02-2010"}),
    ("vaksin astrazeneca halal haram", {"MUI-14-2021"}),
    ("nyantol listrik mencuri meteran pln", {"MUI-17-2016"}),
    ("amil zakat dapat gaji boleh ambil bagian zakat ga", {"MUI-08-2011"}),
    ("makan daging kanguru halal ga", {"MUI-42-2018"}),
    ("emas yang digadaikan di pegadaian wajib zakat ga", {"MUI-67-2022"}),
    ("baca quran lihat hp atau mushaf pas shalat batal ga", {"MUI-49-2019"}),
    ("kutek nail polish gak tembus air wudhu", {"MUI-60-2020"}),
    ("tanam benang tarik wajah kecantikan", {"MUI-40-2020"}),
    ("tanah masjid gak ada sertifikat wakafnya", {"MUI-54-2014"}),
    ("hina kafirkan sahabat nabi", {"MUI-23-2016"}),
    ("berburu satwa langka dilindungi haram ga", {"MUI-04-2014"}),
    ("bandar pengedar narkoba hukum mati", {"MUI-53-2014", "MUI-10-2005"}),
    ("pilot pramugari gak puasa saat terbang", {"MUI-04-2010"}),
    ("sholat jarak jauh renggang pakai masker pas pandemi", {"MUI-31-2020"}),
    ("sembelih hewan dam haji di indonesia bukan mekah", {"MUI-41-2011"}),
    ("vaksin mr rubella campak halal ga", {"MUI-33-2018"}),
    ("samak kulit sapi kambing anjing babi buat tas", {"MUI-56-2014"}),
    ("oprasi plastik kecantikan mancungin hidung", {"MUI-11-2020"}),
    ("vaksin sinovac coronavac halal suci", {"MUI-02-2021"}),
    ("pakai topi santa baju natal karyawan muslim", {"MUI-56-2016"}),
    ("nama makanan es pocong mie iblis setan sertifikat halal", {"MUI-44-2020"}),
    ("daging kurban dikalengin kornet rendang dibagikan jauh", {"MUI-37-2019"}),
    ("status nasab waris wali nikah anak hasil zina", {"MUI-11-2012"}),
    ("tes swab pcr colok hidung batal puasa ga", {"MUI-23-2021", "MUI-KEP38-2022"}),
    ("makan daging tupai vs bajing halal mana", {"MUI-48-2019"}),
    ("pakaian cuci dry cleaning tanpa air suci ga", {"MUI-46-2020"}),
    ("shalat jumat online zoom live streaming sah ga", {"MUI-28-2021"}),
    ("budidaya maggot bsf lalat hitam buat pakan ikan", {"MUI-24-2019"}),
    ("suntik botox hilangkan kerutan wajah", {"MUI-21-2020"}),
    ("perempuan ihram haji pakai masker boleh ga", {"MUI-003-2020"}),
    ("dana talangan kredit bank buat daftar haji", {"MUI-004-2020"}),
    ("sudah kaya mampu tapi menunda daftar haji", {"MUI-005-2020"}),
    ("obat batuk sirup mengandung alkohol etanol", {"MUI-40-2018"}),
    ("rekayasa genetika makanan gmo halal ga", {"MUI-35-2013"}),
    ("bisnis jual beli kavling kuburan mewah", {"MUI-09-2014"}),
    ("sarang burung walet kena kotoran halal ga", {"MUI-02-2012"}),
    ("daur ulang sampah plastik wajib kifayah", {"MUI-41-2014"}),
    ("kiblat masjid melenceng di indonesia harus dibongkar ga", {"MUI-05-2010", "MUI-03-2010"}),
    ("kokon kepompong ulat sutera skincare kosmetik", {"MUI-22-2021"}),
    ("shellac kutu lak pengkilap permen obat", {"MUI-27-2013"}),
    ("shalat idul fitri di rumah saat covid berapa orang", {"MUI-28-2020"}),
    ("ekstrak ragi yeast sisa bir halal", {"MUI-10-2011"}),
    ("meragukan keaslian al quran mushaf utsmani", {"MUI-10-2017"}),
    ("gen sintetik rekombinan dna obat vaksin", {"MUI-04-2021"}),
    ("pmk kurban", {"MUI-32-2022"}),
    ("khatib wanita", {"MUI-38-2023"}),
    ("kopi luwak", {"MUI-07-2010"}),
    ("donor asi", {"MUI-28-2013"}),
    ("cochineal", {"MUI-33-2011"}),
    ("karmin", {"MUI-33-2011"}),
    ("stem cell", {"MUI-51-2020"}),
    ("botox", {"MUI-21-2020"}),
    ("tanam benang", {"MUI-40-2020"}),
    ("filler wajah", {"MUI-41-2020"}),
    ("gafatar", {"MUI-06-2016"}),
    ("bekicot", {"MUI-25-2012", "MUI-24-2012"}),
    ("bulus", {"MUI-51-2019"}),
    ("kanguru", {"MUI-42-2018"}),
    ("bajing tupai", {"MUI-48-2019"}),
    ("maggot bsf", {"MUI-24-2019"}),
    ("dry cleaning", {"MUI-46-2020"}),
    ("wet cleaning", {"MUI-53-2020"}),
    ("tes swab", {"MUI-23-2021"}),
    ("sinovac", {"MUI-02-2021"}),
    ("astrazeneca", {"MUI-14-2021"}),
    ("cansino", {"MUI-11-2022"}),
    ("sinopharm", {"MUI-27-2021"}),
    ("atribut natal", {"MUI-56-2016"}),
    ("bedah plastik", {"MUI-11-2020"}),
    ("oplas", {"MUI-11-2020"}),
    ("lgbt", {"MUI-57-2014"}),
    ("karhutla", {"MUI-30-2016"}),
    ("curi listrik", {"MUI-17-2016"}),
    ("shellac", {"MUI-27-2013"}),
    ("jumat virtual", {"MUI-28-2021"}),
    ("anak zina", {"MUI-11-2012"}),
    ("kornet kurban", {"MUI-37-2019"}),
    ("tajil zakat", {"MUI-KEP38-2022"}),
    ("kokon sutera", {"MUI-22-2021"}),
    ("air daur ulang", {"MUI-02-2010"}),
    ("sarang walet", {"MUI-02-2012"}),
    ("kuburan mewah", {"MUI-09-2014"}),
    ("mushaf rusak", {"MUI-21-2023"}),
    ("lihat mushaf", {"MUI-49-2019"}),
    ("utang haji", {"MUI-004-2020"}),
    ("tunda haji", {"MUI-005-2020"}),
    ("apd shalat", {"MUI-17-2020"}),
    ("boikot israel", {"MUI-83-2023"}),
]


def test_all_107_bagian_3b_corpus_hygiene_and_curation() -> None:
    """Verify exact 107 Bagian 3B count, 396 total corpus docs, clean metadata, and curated transcriptions."""
    dig = json.loads((REPO_ROOT / "data/corpus/04_fatwa_mui_digital.json").read_text(encoding="utf-8"))
    resmi = json.loads((REPO_ROOT / "data/corpus/05_fatwa_mui_resmi.json").read_text(encoding="utf-8"))
    m3a = dig + [d for d in resmi if _get_mui_year(d) <= 2009]
    m3b = [d for d in resmi if _get_mui_year(d) >= 2010]
    assert len(m3a) == 120
    assert len(m3b) == 107
    assert len(dig) + len(resmi) == 227
    assert {doc_id for doc_id, _ in ALL_107_CLEAR} == {d["doc_id"] for d in m3b}

    by_id = {d["doc_id"]: d for d in m3b}
    for d in m3b:
        cid = d["content_id"]
        title = d["title"]
        assert "\n" not in cid and "\n" not in title, f"Newline in {d['doc_id']}"
        assert not re.search(r"[\u2014\u2013]|--", cid + " " + title), f"Dash artifact in {d['doc_id']}"
        assert not re.search(
            r"\(\s*[,.:;\-–…]*\s*\)|\{\s*[,.:;\-–…]*\s*\}|(?:^|\s)\)\s*[,.:;\-–…]*\s*\((?=\s|$)",
            cid,
        ), f"Empty parenthesis in {d['doc_id']}"
        assert not re.search(r"\bDEWAN\s+PIMPINAN\b", cid + " " + title), f"Uppercase header in {d['doc_id']}"
        assert not re.search(
            r"\b(?:ttd|Ketua\s*:|Ketua,|Sekretaris\s*:|Sekretaris,|Himpunan\s+Fatwa|Mengetahui,|Ketentuan\s+Penutup|Mejelis)\b"
            r"|Tanggal\s*:\s*\d|Fatwa\s+Tentang\b|r\s+g\s*\(|mengandung\s+i\b",
            cid + " " + title,
            re.IGNORECASE,
        ), f"Footer/signature/typo leak in {d['doc_id']}"
        assert len(cid) >= 160, f"Too short ({len(cid)}) in {d['doc_id']}"
        assert cid[-1] in ".!?\"'”", f"Abrupt ending in {d['doc_id']}: {cid[-30:]!r}"

    assert by_id["MUI-54-2014"]["title"] == "Status Tanah yang di Atasnya Ada Bangunan Masjid Menurut Fatwa MUI"
    assert by_id["MUI-35-2013"]["title"] == "Rekayasa Genetika dan Produknya Menurut Fatwa MUI"
    assert "rekayasa genetika" in by_id["MUI-35-2013"]["content_id"].lower()
    assert "tidak membatalkan shalat" in by_id["MUI-49-2019"]["content_id"].lower()
    assert "atribut keagamaan non-muslim" in by_id["MUI-56-2016"]["content_id"].lower()
    assert "ujrah" in by_id["MUI-28-2013"]["content_id"].lower()
    assert "tajhiz al-jana'iz" in by_id["MUI-18-2020"]["content_id"].lower()
    assert "taqabbalallahu minna wa minkum" in by_id["MUI-28-2020"]["content_id"].lower()
    assert "(2023)" in by_id["MUI-21-2023"]["sanad_chain"]
    assert "(2023)" in by_id["MUI-38-2023"]["sanad_chain"]

    with tempfile.TemporaryDirectory() as td:
        app = create_app(db_path=pathlib.Path(td) / "hygiene3b.db")
        with TestClient(app) as client:
            stats = client.get("/corpus/stats").json()
            assert stats["total_documents"] == 396
            docs = client.get("/corpus/list").json()
            assert len(docs) == 396


def test_all_107_bagian_3b_retrieval_and_awam_queries() -> None:
    """Verify Rank-1 retrieval for all 107 Bagian 3B docs and Top-3 grounded retrieval for 125 awam queries."""
    with tempfile.TemporaryDirectory() as td:
        app = create_app(db_path=pathlib.Path(td) / "retrieval3b.db")
        with TestClient(app) as client:
            for doc_id, query in ALL_107_CLEAR:
                resp = client.post(
                    "/ask",
                    json={"query": query, "mazhab_filter": "Fatwa MUI", "mode": "hybrid", "top_k": 3},
                ).json()
                cited = [c["doc_id"] for c in resp.get("citations", [])]
                assert resp["status"] == "grounded", f"Clear query failed for {doc_id}: {resp}"
                assert resp["confidence_score"] >= 0.55, f"Low score for {doc_id}: {resp['confidence_score']}"
                assert cited and cited[0] == doc_id, f"Rank-1 mismatch for {doc_id}: got {cited}"

            for query, expected_ids in AWAM_3B_CASES:
                resp = client.post(
                    "/ask",
                    json={"query": query, "mazhab_filter": "Semua", "mode": "hybrid", "top_k": 3},
                ).json()
                cited = [c["doc_id"] for c in resp.get("citations", [])]
                assert resp["status"] == "grounded", f"Awam query failed for {query!r}: {resp}"
                assert resp["confidence_score"] >= 0.50, f"Low score for {query!r}: {resp['confidence_score']}"
                assert any(cid in expected_ids for cid in cited), (
                    f"Top-3 miss for {query!r}: got {cited}, expected one of {sorted(expected_ids)}"
                )
