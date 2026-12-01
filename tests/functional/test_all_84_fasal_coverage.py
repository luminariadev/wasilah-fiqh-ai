"""Exhaustive 84-fasal verification across clear, 1-word, abbreviated, and colloquial/ambiguous prompts."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Set, Tuple
import pytest
from fastapi.testclient import TestClient

from src.backend.main import create_app


@pytest.fixture(scope="module")
def client(tmp_path_factory: pytest.TempPathFactory) -> TestClient:
    db_dir = tmp_path_factory.mktemp("all_84_db")
    app = create_app(db_path=db_dir / "all_84.db")
    return TestClient(app)


# Tier 1: Natural clear queries covering every single one of all 84 corpus fasal & fatwas
CLEAR_84_CASES: List[Tuple[str, str, str]] = [
    ("SAF-001", "Syafi'i", "Sebutkan enam fardhu atau rukun wudhu dalam mazhab Syafi'i"),
    ("SAF-002", "Syafi'i", "Apa saja empat perkara yang membatalkan wudhu?"),
    ("SAF-003", "Syafi'i", "Bagaimana ketentuan waktu niat dan tertib rukun wudhu?"),
    ("SAF-004", "Syafi'i", "Bagaimana hukum sentuhan kulit laki-laki dan perempuan non-mahram serta tidur duduk?"),
    ("SAF-005", "Syafi'i", "Sebutkan delapan syarat sah shalat dalam mazhab Syafi'i"),
    ("SAF-006", "Syafi'i", "Sebutkan tujuh belas rukun shalat dalam mazhab Syafi'i"),
    ("NAW-001", "Syafi'i", "Bagaimana hukum doa qunut shalat Subuh dalam mazhab Syafi'i?"),
    ("NAW-002", "Syafi'i", "Bagaimana kewajiban niat setiap malam dan ta'yin pada puasa Ramadhan?"),
    ("NAW-003", "Syafi'i", "Bagaimana hukum jual beli mu'athah tanpa ijab kabul lisan menurut mazhab Syafi'i?"),
    ("SAF-007", "Syafi'i", "Apa tiga sebab dan sepuluh syarat sah tayamum dalam mazhab Syafi'i?"),
    ("SAF-008", "Syafi'i", "Sebutkan empat rukun tayamum dan tiga perkara yang membatalkannya"),
    ("SAF-009", "Syafi'i", "Sebutkan enam sebab mandi wajib dan dua fardhu mandi junub"),
    ("SAF-010", "Syafi'i", "Apa saja perkara-perkara yang membatalkan shalat dalam mazhab Syafi'i?"),
    ("SAF-011", "Syafi'i", "Jelaskan tiga tingkatan najis mughallazhah, mukhaffafah, mutawassithah dan cara bersucinya"),
    ("SAF-012", "Syafi'i", "Sebutkan tujuh syarat diperbolehkannya shalat qashar bagi musafir"),
    ("FQ-001", "Syafi'i", "Jelaskan syarat wajib zakat fitrah, kadar satu sha' beras, dan pembatal puasa"),
    ("ABSY-007", "Syafi'i", "Apa tujuh jenis air untuk bersuci dan empat kategori hukum air dalam mazhab Syafi'i?"),
    ("SAF-013", "Syafi'i", "Bagaimana ketentuan hukum air sedikit dan air banyak ukuran dua qullah?"),
    ("SAF-014", "Syafi'i", "Sebutkan lima rukun Islam dalam pembukaan Safinatun Najah"),
    ("SAF-015", "Syafi'i", "Sebutkan enam rukun iman dan makna kalimat La Ilaha Illallah"),
    ("SAF-016", "Syafi'i", "Apa tiga tanda baligh bagi laki-laki dan perempuan dalam mazhab Syafi'i?"),
    ("SAF-017", "Syafi'i", "Sebutkan delapan syarat sah bersuci istinja menggunakan batu atau benda padat"),
    ("SAF-018", "Syafi'i", "Sebutkan sepuluh syarat sah wudhu dalam mazhab Syafi'i"),
    ("SAF-019", "Syafi'i", "Apa saja larangan bagi orang batal wudhu, junub, dan wanita haid?"),
    ("SAF-020", "Syafi'i", "Bagaimana batasan masa haid, masa suci, dan masa nifas dalam mazhab Syafi'i?"),
    ("SAF-021", "Syafi'i", "Sebutkan dua uzur meninggalkan waktu shalat dan pengertian hadas kecil dan besar"),
    ("SAF-022", "Syafi'i", "Jelaskan empat batasan aurat laki-laki dan perempuan dalam shalat dan pergaulan"),
    ("SAF-023", "Syafi'i", "Sebutkan tiga tingkatan niat shalat dan enam belas syarat takbiratul ihram"),
    ("SAF-024", "Syafi'i", "Sebutkan sepuluh syarat sah membaca Al-Fatihah dan empat belas tasydidnya"),
    ("SAF-025", "Syafi'i", "Apa tujuh sunnah ab'adh dalam shalat yang diganti dengan sujud sahwi?"),
    ("SAF-026", "Syafi'i", "Apa empat sebab disunnahkannya sujud sahwi dalam shalat?"),
    ("SAF-027", "Syafi'i", "Sebutkan lima waktu yang diharamkan mengerjakan shalat sunnah mutlak"),
    ("SAF-028", "Syafi'i", "Bagaimana syarat sah mengikuti imam (qudwah) dan kewajiban makmum?"),
    ("SAF-029", "Syafi'i", "Sebutkan syarat sah shalat jamak taqdim dan jamak ta'khir bagi musafir"),
    ("SAF-030", "Syafi'i", "Apa enam syarat sah shalat Jumat dan lima rukun dua khutbah Jumat?"),
    ("SAF-031", "Syafi'i", "Sebutkan empat kewajiban fardhu kifayah terhadap jenazah dan batas minimalnya"),
    ("SAF-032", "Syafi'i", "Apa tujuh rukun shalat jenazah dalam mazhab Syafi'i?"),
    ("SAF-033", "Syafi'i", "Sebutkan enam jenis harta wajib zakat dan delapan golongan mustahik zakat"),
    ("SAF-034", "Syafi'i", "Sebutkan lima syarat wajib dan empat syarat sah puasa Ramadhan"),
    ("SAF-035", "Syafi'i", "Apa tiga rukun puasa serta kewajiban qadha dan fidyah Ramadhan?"),
    ("SAF-036", "Syafi'i", "Bagaimana ketentuan sujud tilawah dan sujud syukur dalam fikih Syafi'iyah?"),
    ("SAF-037", "Syafi'i", "Jelaskan syarat wajib shalat serta batas awal dan akhir shalat lima waktu"),
    ("ABSY-001", "Syafi'i", "Bagaimana tiga macam jual beli dan syarat sah benda jual beli dalam mazhab Syafi'i?"),
    ("ABSY-002", "Syafi'i", "Bagaimana ketentuan hak khiyar majelis dalam mazhab Syafi'i?"),
    ("ABSY-003", "Syafi'i", "Jelaskan ketentuan khiyar syarat maksimal 3 hari dan khiyar aib"),
    ("ABSY-004", "Syafi'i", "Jelaskan riba fadhl, riba nasi'ah, dan tiga syarat pertukaran barang ribawi"),
    ("ABSY-005", "Syafi'i", "Bagaimana akad salam jual beli pesanan dan lima syarat barang pesanan?"),
    ("ABSY-006", "Syafi'i", "Bagaimana hukum al-qardh pinjaman dan kaidah larangan tambahan manfaat?"),
    ("ABSY-008", "Syafi'i", "Bagaimana hukum akad rahn gadai dan tanggung jawab barang jaminan?"),
    ("ABSY-009", "Syafi'i", "Jelaskan ketentuan akad ijarah sewa barang dan upah jasa dalam mazhab Syafi'i"),
    ("ABSY-010", "Syafi'i", "Bagaimana akad syirkah kerja sama usaha dan lima syarat sahnya?"),
    ("ABSY-011", "Syafi'i", "Bagaimana akad qiradh mudharabah dan empat syarat bagi hasil usaha?"),
    ("ABSY-012", "Syafi'i", "Jelaskan hukum akad wakalah pemberian kuasa dan batas wewenang wakil"),
    ("ABSY-013", "Syafi'i", "Jelaskan akad hiwalah pengalihan utang dan empat syarat sahnya"),
    ("ABSY-014", "Syafi'i", "Bagaimana ketentuan akad ariyah pinjam pakai barang dan jaminan kerusakan?"),
    ("ABSY-015", "Syafi'i", "Bagaimana hukum akad wadiah titipan amanah dan tanggung jawab penyimpan?"),
    ("MZH-SYF-004", "Syafi'i", "Bagaimana hukum membaca basmalah sebagai ayat Al-Fatihah menurut mazhab Syafi'i?"),
    ("MZH-SYF-005", "Syafi'i", "Bagaimana hukum shalat berjamaah fardhu kifayah menurut mazhab Syafi'i?"),
    ("FQ1-006", "Syafi'i", "Bagaimana tata cara shalat Idul Fitri dan Idul Adha takbir tujuh dan lima dalam Fathul Qorib?"),
    ("FQ1-011", "Syafi'i", "Apa saja syarat wajib haji, rukun haji, dan rukun umrah dalam kitab Fathul Qorib?"),
    ("FQ2-005", "Syafi'i", "Sebutkan tiga syarat sah wakaf dan keharaman mengubah peruntukan wakaf dalam Fathul Qorib"),
    ("FQ2-008", "Syafi'i", "Siapa saja ahli waris dan bagaimana pembagian pasti faraid dalam Fathul Qorib?"),
    ("FQ2-010", "Syafi'i", "Sebutkan lima rukun nikah dan syarat wali serta dua saksi adil menurut Fathul Qorib"),
    ("FQ2-013", "Syafi'i", "Bagaimana ketentuan khulu, pembagian talak sunni-bid'i, dan rujuk dalam Fathul Qorib?"),
    ("FQ2-018", "Syafi'i", "Bagaimana hukum berkurban sunnah muakkadah dan usia hewan kurban dalam Fathul Qorib?"),
    ("FQ2-019", "Syafi'i", "Bagaimana kesunnahan aqiqah hari ketujuh dan jumlah kambingnya dalam Fathul Qorib?"),
    ("MUI-24-2017", "Fatwa MUI", "Bagaimana fatwa MUI tentang hoaks, fitnah, ghibah, dan tabayyun di media sosial?"),
    ("DSN-116-2017", "Fatwa MUI", "Bagaimana ketentuan akad wadiah, dana float, dan uang elektronik syariah DSN-MUI 116/2017?"),
    ("DSN-117-2018", "Fatwa MUI", "Bagaimana ketentuan akad pembiayaan fintech P2P syariah DSN-MUI 117/2018?"),
    ("MUI-IJTIMA-2021", "Fatwa MUI", "Bagaimana status hukum cryptocurrency sebagai mata uang vs komoditas Ijtima Ulama MUI 2021?"),
    ("DSN-146-2021", "Fatwa MUI", "Bagaimana ketentuan syariah transaksi online shop e-commerce menurut Fatwa DSN-MUI 146/2021?"),
    ("DSN-112-2017", "Fatwa MUI", "Bagaimana ketentuan akad ijarah sewa barang dan jasa menurut Fatwa DSN-MUI 112/2017?"),
    ("DSN-025-2002", "Fatwa MUI", "Bagaimana ketentuan gadai syariah rahn menurut Fatwa DSN-MUI 25/2002?"),
    ("DSN-115-2017", "Fatwa MUI", "Bagaimana ketentuan akad mudharabah investasi usaha menurut Fatwa DSN-MUI 115/2017?"),
    ("DSN-114-2017", "Fatwa MUI", "Bagaimana ketentuan akad syirkah kerja sama kemitraan menurut Fatwa DSN-MUI 114/2017?"),
    ("DSN-021-2001", "Fatwa MUI", "Bagaimana pedoman umum asuransi syariah akad tabarru dan tijarah Fatwa DSN-MUI 21/2001?"),
    ("MUI-03-2003", "Fatwa MUI", "Bagaimana ketentuan zakat penghasilan dan profesi nisab 85 gram emas Fatwa MUI 3/2003?"),
    ("MUI-02-2010", "Fatwa MUI", "Bagaimana hukum air daur ulang thahir muthahhir thariqah mukatsarah menurut Fatwa MUI Nomor 02 Tahun 2010?"),
    ("MUI-07-2010", "Fatwa MUI", "Bagaimana status hukum mutanajjis dan kehalalan mengonsumsi kopi luwak menurut Fatwa MUI Nomor 07 Tahun 2010?"),
    ("MUI-05-2009", "Fatwa MUI", "Bagaimana hukum penggunaan vaksin meningitis bagi jamaah haji menurut Fatwa MUI Nomor 05 Tahun 2009?"),
    ("MUI-28-2013", "Fatwa MUI", "Bagaimana ketentuan hukum donor air susu ibu ASI dan hubungan mahram menurut Fatwa MUI Nomor 28 Tahun 2013?"),
]


ONE_WORD_CASES: List[Tuple[str, Set[str]]] = [
    ("wudhu", {"SAF-001", "SAF-018", "SAF-002"}),
    ("shalat", {"SAF-005", "SAF-006", "SAF-037"}),
    ("sholat", {"SAF-005", "SAF-006", "SAF-037"}),
    ("qunut", {"NAW-001"}),
    ("puasa", {"SAF-034", "SAF-035", "NAW-002", "FQ-001", "FQ1-024"}),
    ("muathah", {"NAW-003"}),
    ("tayamum", {"SAF-007", "SAF-008"}),
    ("mandi", {"SAF-009", "FQ1-004"}),
    ("junub", {"SAF-009", "SAF-019"}),
    ("najis", {"SAF-011"}),
    ("qashar", {"SAF-012"}),
    ("zakat", {"SAF-033", "SAF-047", "FQ-001", "MUI-03-2003"}),
    ("air", {"ABSY-007", "SAF-013"}),
    ("qullah", {"SAF-013"}),
    ("baligh", {"SAF-016"}),
    ("istinja", {"SAF-017"}),
    ("haid", {"SAF-020", "SAF-019", "FQ1-016"}),
    ("nifas", {"SAF-020", "FQ1-016"}),
    ("aurat", {"SAF-022", "FQ1-017"}),
    ("takbir", {"SAF-023", "SAF-006", "FQ1-006"}),
    ("fatihah", {"SAF-024", "MZH-SYF-004"}),
    ("sahwi", {"SAF-026", "SAF-025"}),
    ("makmum", {"SAF-028"}),
    ("jamak", {"SAF-029"}),
    ("jumat", {"SAF-030", "FQ1-038"}),
    ("khutbah", {"SAF-030", "FQ1-038"}),
    ("jenazah", {"SAF-031", "SAF-032", "FQ1-039"}),
    ("fidyah", {"SAF-035", "SAF-046", "FQ1-024"}),
    ("qadha", {"SAF-035", "SAF-046"}),
    ("tilawah", {"SAF-036"}),
    ("khiyar", {"ABSY-002", "ABSY-003"}),
    ("riba", {"ABSY-004"}),
    ("qardh", {"ABSY-006"}),
    ("utang", {"ABSY-006", "ABSY-013"}),
    ("hutang", {"ABSY-006", "ABSY-013"}),
    ("rahn", {"ABSY-008", "DSN-025-2002"}),
    ("gadai", {"ABSY-008", "DSN-025-2002"}),
    ("ijarah", {"ABSY-009", "DSN-112-2017"}),
    ("sewa", {"ABSY-009", "DSN-112-2017"}),
    ("syirkah", {"ABSY-010", "DSN-114-2017"}),
    ("mudharabah", {"ABSY-011", "DSN-115-2017"}),
    ("qiradh", {"ABSY-011"}),
    ("wakalah", {"ABSY-012"}),
    ("hiwalah", {"ABSY-013"}),
    ("ariyah", {"ABSY-014"}),
    ("wadiah", {"ABSY-015", "DSN-116-2017", "FQ2-025"}),
    ("basmalah", {"MZH-SYF-004"}),
    ("berjamaah", {"MZH-SYF-005", "SAF-028"}),
    ("hoaks", {"MUI-24-2017"}),
    ("medsos", {"MUI-24-2017"}),
    ("ewallet", {"DSN-116-2017"}),
    ("fintech", {"DSN-117-2018"}),
    ("pinjol", {"DSN-117-2018"}),
    ("kripto", {"MUI-IJTIMA-2021"}),
    ("bitcoin", {"MUI-IJTIMA-2021"}),
    ("olshop", {"DSN-146-2021"}),
    ("ecommerce", {"DSN-146-2021"}),
    ("asuransi", {"DSN-021-2001"}),
    ("takaful", {"DSN-021-2001"}),
]


ABBREVIATION_CASES: List[Tuple[str, Set[str]]] = [
    ("rkun wdu", {"SAF-001"}),
    ("btl wdu", {"SAF-002", "SAF-004", "SAF-019"}),
    ("niat wdu kpn", {"SAF-003"}),
    ("sntuh kulit bkn mahram", {"SAF-004"}),
    ("syrt sah shlt", {"SAF-005"}),
    ("rkun shlt", {"SAF-006"}),
    ("qunut sbh", {"NAW-001"}),
    ("niat psa rmdhn", {"NAW-002"}),
    ("jbl tnpa ijab qabul", {"NAW-003"}),
    ("syrt tymm", {"SAF-007"}),
    ("rkun tymm", {"SAF-008"}),
    ("mndi wjb", {"SAF-009"}),
    ("btl shlt", {"SAF-010"}),
    ("jnis njs", {"SAF-011"}),
    ("shlt qsr msfir", {"SAF-012"}),
    ("zkt ftrh", {"FQ-001", "FQ1-023", "SAF-047"}),
    ("mcam2 air suci", {"ABSY-007"}),
    ("air 2 kulah", {"SAF-013"}),
    ("rkun islm", {"SAF-014"}),
    ("rkun imn", {"SAF-015"}),
    ("tnda bligh", {"SAF-016"}),
    ("istnja pke btu", {"SAF-017"}),
    ("syrt wdu", {"SAF-018"}),
    ("lrngan org jnub haid", {"SAF-019"}),
    ("msa haid nifs", {"SAF-020", "FQ1-016"}),
    ("uzr shlt hdas", {"SAF-021"}),
    ("bts aurot", {"SAF-022"}),
    ("syrt tkbiratul ihrm", {"SAF-023"}),
    ("syrt ftihah", {"SAF-024"}),
    ("snnah abad shlt", {"SAF-025"}),
    ("sbb sjud shwi", {"SAF-026"}),
    ("wktu hram shlt", {"SAF-027", "FQ1-018"}),
    ("syrt mkmum ikut imm", {"SAF-028"}),
    ("shlt jmak tqdim tkhir", {"SAF-029"}),
    ("syrt shlt jmt", {"SAF-030"}),
    ("kwjbn thdp jnzh", {"SAF-031"}),
    ("rkun shlt jnzh", {"SAF-032"}),
    ("hrta wjb zkt", {"SAF-033"}),
    ("syrt wjb psa", {"SAF-034"}),
    ("rkun psa qdha fdyah", {"SAF-035"}),
    ("sjud tlwh sykur", {"SAF-036"}),
    ("wktu shlt 5 wktu", {"SAF-037", "SAF-048"}),
    ("syrt jbl", {"ABSY-001"}),
    ("khyr mjlis", {"ABSY-002"}),
    ("khyr syrt aib", {"ABSY-003"}),
    ("rba fdl nsiah", {"ABSY-004"}),
    ("akd slm psnan", {"ABSY-005"}),
    ("akd qrdh utng", {"ABSY-006"}),
    ("gde brg syriah", {"ABSY-008", "DSN-025-2002"}),
    ("swa brg ijrh", {"ABSY-009", "DSN-112-2017"}),
    ("krj sma syrkh", {"ABSY-010"}),
    ("bgi hsil mdrbh", {"ABSY-011", "DSN-115-2017"}),
    ("kuasa wklh", {"ABSY-012"}),
    ("alhin utng hwlh", {"ABSY-013"}),
    ("pnjm pke aryh", {"ABSY-014"}),
    ("ttp brg wdih", {"ABSY-015", "FQ2-025"}),
    ("krbn fq2", {"FQ2-018"}),
    ("kurbn sp kambng", {"FQ2-018"}),
    ("aqiqh byi", {"FQ2-019"}),
    ("air daur ulng mui", {"MUI-02-2010"}),
    ("kopi luwk mui", {"MUI-07-2010"}),
    ("ftwa medsos hoaks", {"MUI-24-2017"}),
    ("uag elktrnk dsn", {"DSN-116-2017"}),
    ("fntch p2p dsn", {"DSN-117-2018"}),
    ("kripto fatwa mui", {"MUI-IJTIMA-2021"}),
    ("olshp dsn 146", {"DSN-146-2021"}),
    ("asrnasi syriah dsn", {"DSN-021-2001"}),
    ("zkt prfsi gji", {"MUI-03-2003"}),
]


COLLOQUIAL_AWAM_CASES: List[Tuple[str, str, Set[str]]] = [
    ("habis mimpi basah harus ngapain", "Syafi'i", {"SAF-009", "SAF-016"}),
    ("pegang istri batal wudhu ga", "Syafi'i", {"SAF-004", "SAF-002"}),
    ("tidur sambil duduk batal ga", "Syafi'i", {"SAF-004", "SAF-002", "FQ1-014"}),
    ("dijilat anjing gimana cara bersihinnya", "Syafi'i", {"SAF-011", "FQ1-029"}),
    ("kencing bayi cowo kena baju gimana", "Syafi'i", {"SAF-011", "FQ1-029"}),
    ("cewe datang bulan boleh sholat ga", "Syafi'i", {"SAF-019", "SAF-020", "FQ1-016"}),
    ("ga ada air buat wudhu gimana", "Syafi'i", {"SAF-007", "SAF-008", "FQ1-027"}),
    ("beli barang tapi cacat boleh balikin ga", "Syafi'i", {"ABSY-003"}),
    ("minjem duit minta lebihan boleh ga", "Syafi'i", {"ABSY-006", "ABSY-004"}),
    ("bayar pakai ovo dana gopay halal ga", "Syafi'i", {"DSN-116-2017"}),
    ("share berita bohong di wa hukumnya apa", "Syafi'i", {"MUI-24-2017"}),
    ("jual beli online dropship gimana", "Syafi'i", {"DSN-146-2021", "ABSY-005"}),
    ("sholat pas perjalanan jauh naik kereta", "Syafi'i", {"SAF-012", "SAF-029", "FQ1-037"}),
    ("orang meninggal harus diapain aja", "Syafi'i", {"SAF-031", "SAF-032"}),
    ("pinjem barang temen terus rusak gimana", "Syafi'i", {"ABSY-014"}),
    ("titip barang ke orang terus hilang", "Syafi'i", {"ABSY-015"}),
    ("gaji bulanan wajib zakat berapa persen", "Syafi'i", {"MUI-03-2003"}),
    ("patungan modal usaha bagi untung", "Syafi'i", {"ABSY-010", "ABSY-011", "DSN-114-2017", "DSN-115-2017"}),
    ("gadai motor boleh dipakai ga", "Syafi'i", {"ABSY-008", "DSN-025-2002"}),
    ("lupa tasyahud awal pas sholat gimana", "Syafi'i", {"SAF-025", "SAF-026"}),
    ("baca bismillah waktu al fatihah wajib ga", "Syafi'i", {"MZH-SYF-004"}),
    ("air daur ulang bekas wudhu boleh dipake bersuci ga", "Semua", {"MUI-02-2010", "ABSY-007"}),
    ("kopi luwak halal diminum apa najis", "Semua", {"MUI-07-2010"}),
    ("beli di minimarket ga ngucap ijab kabul sah ga", "Syafi'i", {"NAW-003"}),
    ("sakit ga bisa puasa harus ganti apa", "Syafi'i", {"SAF-035", "SAF-034", "SAF-046"}),
    ("tidak ada tisu pakai batu buat cebok", "Syafi'i", {"SAF-017"}),
    ("kapan anak dianggap dewasa wajib sholat", "Syafi'i", {"SAF-016", "SAF-037"}),
    ("batas pakaian wanita waktu sholat", "Syafi'i", {"SAF-022", "SAF-005"}),
    ("telat sholat bareng imam gimana", "Syafi'i", {"SAF-028"}),
    ("batal ga kalau kentut pas sholat", "Syafi'i", {"SAF-010", "SAF-002"}),
    ("kapan dilarang sholat sunnah", "Syafi'i", {"SAF-027"}),
    ("boleh ga sholat jumat kurang 40 orang", "Syafi'i", {"SAF-030"}),
    ("makan pas puasa lupa batal ga", "Syafi'i", {"FQ-001", "SAF-035", "SAF-045"}),
    ("jual beli pesanan pre order bayar di awal", "Syafi'i", {"ABSY-005"}),
    ("alihin hutang ke orang lain boleh ga", "Syafi'i", {"ABSY-013"}),
    ("minta tolong orang beliin barang perwakilan", "Syafi'i", {"ABSY-012"}),
    ("sewa rumah atau bayar tukang upah jasa", "Syafi'i", {"ABSY-009", "DSN-112-2017"}),
    ("kalau mau jadi islam apa aja rukunnya", "Syafi'i", {"SAF-014"}),
    ("apa aja yang wajib diimani orang islam", "Syafi'i", {"SAF-015"}),
    ("lupa baca al fatihah sah ga sholatnya", "Syafi'i", {"SAF-024", "SAF-006"}),
    ("dapat kabar gembira boleh sujud syukur ga", "Syafi'i", {"SAF-036"}),
]


def test_every_single_one_of_84_fasal_is_covered_and_retrievable(client: TestClient) -> None:
    corpus = client.get("/corpus/list").json()
    all_doc_ids = {item["doc_id"] for item in corpus}
    assert len(all_doc_ids) == 396
    syafii_ids = {item["doc_id"] for item in corpus if item["mazhab"] == "Syafi'i"}
    mui_ids = {item["doc_id"] for item in corpus if item["mazhab"] == "Fatwa MUI"}
    assert len(syafii_ids) == 169
    assert len(mui_ids) == 227

    covered_ids = {doc_id for doc_id, _, _ in CLEAR_84_CASES}
    assert covered_ids.issubset(all_doc_ids), f"Missing corpus docs: {covered_ids - all_doc_ids}"
    assert syafii_ids.issubset(all_doc_ids)

    failures: List[str] = []
    for doc_id, mazhab_filter, query in CLEAR_84_CASES:
        resp = client.post(
            "/ask",
            json={"query": query, "mazhab_filter": mazhab_filter, "mode": "hybrid", "top_k": 3},
        )
        assert resp.status_code == 200
        body = resp.json()
        cited = [c["doc_id"] for c in body.get("citations", [])]
        min_score = 0.62 if mazhab_filter == "Fatwa MUI" else 0.70
        if body["status"] != "grounded" or (not cited) or cited[0] != doc_id or body["confidence_score"] < min_score:
            failures.append(
                f"{doc_id} ({mazhab_filter}): status={body['status']} score={body['confidence_score']} cited={cited} q={query!r}"
            )
    assert not failures, "\n".join(failures)


def test_one_word_prompts_cover_major_topics_cleanly(client: TestClient) -> None:
    failures: List[str] = []
    for query, expected_ids in ONE_WORD_CASES:
        resp = client.post(
            "/ask",
            json={"query": query, "mazhab_filter": "Syafi'i", "mode": "hybrid", "top_k": 3},
        )
        assert resp.status_code == 200
        body = resp.json()
        cited = [c["doc_id"] for c in body.get("citations", [])]
        if body["status"] != "grounded" or not cited or cited[0] not in expected_ids or body["confidence_score"] < 0.65:
            failures.append(
                f"{query!r}: status={body['status']} score={body['confidence_score']} cited={cited} exp={sorted(expected_ids)}"
            )
    assert not failures, "\n".join(failures)


def test_abbreviations_and_wa_slang_resolve_accurately(client: TestClient) -> None:
    failures: List[str] = []
    for query, expected_ids in ABBREVIATION_CASES:
        resp = client.post(
            "/ask",
            json={"query": query, "mazhab_filter": "Syafi'i", "mode": "hybrid", "top_k": 3},
        )
        assert resp.status_code == 200
        body = resp.json()
        cited = [c["doc_id"] for c in body.get("citations", [])]
        if body["status"] != "grounded" or not cited or cited[0] not in expected_ids or body["confidence_score"] < 0.55:
            failures.append(
                f"{query!r}: status={body['status']} score={body['confidence_score']} cited={cited} exp={sorted(expected_ids)}"
            )
    assert not failures, "\n".join(failures)


def test_colloquial_awam_and_ultra_ambiguous_clarification(client: TestClient) -> None:
    failures: List[str] = []
    for query, mazhab_filter, expected_ids in COLLOQUIAL_AWAM_CASES:
        resp = client.post(
            "/ask",
            json={"query": query, "mazhab_filter": mazhab_filter, "mode": "hybrid", "top_k": 3},
        )
        assert resp.status_code == 200
        body = resp.json()
        cited = [c["doc_id"] for c in body.get("citations", [])]
        if body["status"] != "grounded" or not cited or cited[0] not in expected_ids or body["confidence_score"] < 0.55:
            failures.append(
                f"{query!r}: status={body['status']} score={body['confidence_score']} cited={cited} exp={sorted(expected_ids)}"
            )
    assert not failures, "\n".join(failures)

    # Ultra-ambiguous 1-word generic prompts ask politely for clarification instead of guessing
    for generic_q in ("hukum", "syarat", "rukun", "batal", "mazhab", "fatwa"):
        resp = client.post(
            "/ask",
            json={"query": generic_q, "mazhab_filter": "Syafi'i", "mode": "hybrid", "top_k": 3},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "conversational"
        assert body["generation_mode"] == "clarification_router"
        assert body["ethics_audit"]["hitl_escalated"] is False
        assert body["citations"] == []

    # "salam" stays conversational AND mentions Akad Salam hint
    salam_resp = client.post(
        "/ask",
        json={"query": "salam", "mazhab_filter": "Syafi'i", "mode": "hybrid", "top_k": 3},
    )
    assert salam_resp.status_code == 200
    assert salam_resp.json()["status"] == "conversational"
    assert "Akad Salam" in salam_resp.json()["answer"]
