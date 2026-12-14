"""Indonesian fiqih query normalization, slang/colloquial mapping, and bounded typo recovery."""

from __future__ import annotations

import re
from collections import Counter
from difflib import SequenceMatcher
from typing import Dict, List, Set, Tuple

# Formal + colloquial/chat Indonesian fillers filtered during tokenization.
# Semantically critical fiqih terms (e.g., tidak, bukan, tanpa, waktu, masuk, keluar,
# laki, perempuan, sedikit, banyak, wajib, haram, sunnah, makruh, halal, sah, batal,
# syarat, rukun, hukum) are intentionally preserved.
INDONESIAN_STOPWORDS: Set[str] = {
    "apa", "apakah", "apaan", "apakahnya", "bagaimana", "bagaimanakah", "gimana", "gmna",
    "gmn", "gmana", "bgm", "bgmn", "siapa", "siapakah", "sp", "kapan", "kapankah", "kpn",
    "dimana", "dmn", "mengapa", "kenapa", "kenapakah", "knp", "knpa", "yg", "yang", "dan",
    "dn", "atau", "ato", "atw", "di", "ke", "dari", "dr", "untuk", "utk", "dengan", "dgn",
    "dg", "pada", "pd", "dalam", "dlm", "tentang", "ttg", "tntg", "soal", "soalnya",
    "terkait", "mengenai", "saja", "aja", "doang", "hal", "menurut", "ada", "bila", "jika",
    "apabila", "kalo", "klo", "kl", "klu", "kalau", "itu", "ini", "tersebut", "adalah",
    "yaitu", "yakni", "oleh", "sebagai", "bagi", "saat", "ketika", "ktk", "pas", "karena",
    "krn", "karna", "sebab", "sbb", "agar", "biar", "supaya", "spy", "dapat", "dpt", "bisa",
    "bs", "bsa", "boleh", "blh", "bolehkah", "harus", "hrs", "mesti", "secara", "scr",
    "antara", "satu", "dua", "tiga", "empat", "penjelasan", "jelasin", "jlskan", "jelaskan",
    "tolong", "tlg", "cara", "sebutkan", "sebutin", "terangin", "perbandingan", "dibanding",
    "dong", "sih", "nih", "deh", "ya", "yah", "yuk", "banget", "bgt", "gitu", "gtu",
    "org", "orng", "sy", "gw", "gue", "ane", "aku", "saya", "kamu", "km", "lo", "lu",
    "min", "ustadz", "ustad", "kak", "bro", "mau", "ingin", "pengen", "pingin", "nanya",
    "tanya", "bertanya", "nny", "maksud", "maksudnya", "emang", "memang", "coba", "minta",
    "kasih", "tau", "tahu", "info", "infonya", "pke", "pake", "dipake", "kepake", "pakai", "memakai",
    "menggunakan", "gunakan", "bikin", "buat", "membuat", "jd", "jdi", "jadi", "trs", "trus", "terus",
    "sdh", "udh", "udah", "blm", "lom", "lg", "lagi", "stlh", "sblm", "tp", "tpi", "tapi", "jg",
    "jga", "juga", "lwt", "via", "kyk", "kaya", "kayak", "kya", "misal", "misalnya", "contoh",
    "contohnya", "bbrp", "brp", "berapa", "bener", "benar", "terjadi", "melakukan",
    "lakukan", "mengerjakan", "kerjakan", "kena", "terkena", "ga", "gak", "nggak", "gk",
    "tdk", "habis", "temen", "teman", "cuma", "kan", "kok", "mah", "tuh", "pun", "sempat",
    "terlanjur", "hampir", "sekarang", "kini", "baik",
}

FRAMING_META_TOKENS: Set[str] = {
    "kitab", "safinatun", "safinah", "najah", "matan", "ghayah", "taqrib", "fathul", "qarib", "qorib", "mujib",
    "minhajut", "thalibin", "abu", "syuja", "mughni", "hidayah", "mudawwanah", "majmu",
    "mazhab", "syafii", "fatwa", "mui", "dsn", "resmi", "komisi", "jilid", "halaman", "hal", "pasal",
    "ijtima", "ulama", "fikih", "fiqih", "bab", "fasal", "ketentuan", "pandangan",
    "pendapat", "islami", "tahun", "nomor", "no", "munas", "rakernas", "muzakarah", "lokakarya",
    "287", "ii", "iii", "iv", "vi", "vii", "viii",
    "1975", "1976", "1977", "1978", "1979", "1980", "1981", "1982", "1983", "1984", "1985",
    "1986", "1987", "1988", "1989", "1990", "1991", "1992", "1993", "1994", "1995", "1996",
    "1997", "1998", "1999", "2000", "2001", "2002", "2003", "2004", "2005", "2006", "2007",
    "2008", "2009", "2010", "2011", "2012", "2013", "2014", "2015", "2016", "2017", "2018",
    "2019", "2020", "2021", "2022", "2023",
    "nawawi", "salim", "imam", "syaikh", "kasyifatus", "saja",
    "indonesia", "negara", "republik", "nasional", "ri",
}

# Domain vocabulary cues shared between router abstention messages & OOD guard.
FIQH_DOMAIN_HINTS_RE: re.Pattern[str] = re.compile(
    r"\b(hukum(?:nya)?|fikih|fiqih|halal|haram|wajib|sunnah|makruh|mubah|batal|sah|rukun|syarat|"
    r"shalat|sholat|solat|wudhu|wudu|wudhuk|tayamum|tayammum|mandi|junub|najis|qashar|puasa|"
    r"zakat|fitrah|jual|beli|khiyar|riba|salam|qardh|qard|muathah|rahn|gadai|ijarah|sewa|"
    r"syirkah|mudharabah|wakalah|hiwalah|ariyah|wadiah|asuransi|mazhab|syafii|safinah|safinatun|"
    r"kasyifatus|fathul|qorib|qarib|fatwa|mui|dsn|fintech|online|olshop|kripto|cryptocurrency|"
    r"talak|cerai|rujuk|waris|faraid|nikah|kurban|qurban|aqiqah|akikah|rokok|merokok|vape|tembakau|"
    r"operasi\s+plastik|bedah\s+plastik|tindik|tato|musik|nyanyian|maulid|tahlil|khitan|poligami|wasiat|wakaf|hibah|"
    r"sedekah|infak|infaq|haji|umrah|vaksin|meningitis|transplantasi|donor|diyat|jinayat|"
    r"haid|nifas|istinja|aurat|jenazah|jumat|khutbah|khatib|basmalah|khuf|muzah|siwak|itikaf|"
    r"gerhana|istisqa|aborsi|kloning|vasektomi|tubektomi|natal|natalan|narkotika|narkoba|sabu|ganja|"
    r"pornografi|pornoaksi|bokep|bunga|kpr|korupsi|risywah|suap|ghulul|gratifikasi|pelicin|"
    r"luwak|daur\s+ulang|pacaran|khalwat|khitbah|zina|kalung|anting|gelang|begel|"
    r"tasyabbuh|waria|bencong|transgender|kelamin|sembelih|menyembelih|mushaf|mushhaf|pmk|"
    r"adopsi|mimpi|ihtilam|kodok|swike|kepiting|rajungan|kelinci|"
    r"thaharah|taharah|qullah|kulah|tahiyat|tasyahud|tasydid|saktah|ab'?adh|hai'?at|qudwah|"
    r"mufaththirat|nabsyul|samak|disamak|cuka|syahid|subuh|dzuhur|ashar|maghrib|isya|"
    r"peci|mukena|kafarat|qadha|fidyah|qunut|sahwi|makmum|jamaah|jamak|sujud|rukuk|"
    r"iftitah|taawudz|shalawat|istihadhah|mustamal|muwalah|musyammas|bejana|dhabbah|takhlil|"
    r"jabirah|perban|gips|madzi|wadi|ruhbah|harim|rawatib|witir|tahajjud|dhuha|tarawih|"
    r"masbuq|keguguran|siqth|taziyah|lahat|kijing|cungkup|peti|khulthah|rikaz|madin|ashnaf|"
    r"mud|sha|wasaq|farsakh|dzira|mitsqal|dirham|taqlid|dam|ihram|miqat|wukuf|thawaf|sai|"
    r"tahallul|mabit|jamrah|suntik|jerawat|bisul|kafan|kubur|fajar|"
    r"shulhu|ibra|muawadhah|dhaman|kafalah|ghashab|syufah|umra|ruqba|luqathah|laqith|"
    r"musaqah|mukhabarah|muzaraah|jialah|ihyaul\s+mawat|hajr|safih|muflis|iqrar|qismah|"
    r"qadhi|hakim|saksi|persaksian|kesaksian|impoten|unnah|jabb|rataq|qarn|judzam|barash|"
    r"fasakh|khulu|nusyuz|qasam|giliran|zhihar|lian|ila|ihdad|berkabung|istibra|radha|"
    r"susuan|menyusui|hadhanah|pengasuhan|qishash|qasamah|ghurrah|janin|gugurin|mudhihah|"
    r"qadzaf|sariqah|mencuri|pencuri|maling|hirabah|begal|pembegal|perampok|shiyal|bela\s+diri|"
    r"bughat|pemberontak|murtad|riddah|meninggalkan|mengingkari|malas|jizyah|ghanimah|fai|salab|"
    r"musabaqah|lomba|perlombaan|panah|memanah|muhallil|nadzar|nazar|lajjaj|sumpah|kaffarah|"
    r"kitabah|tadbir|itq|wala|ummul\s+walad|mustauladah|rausyan|sabath|balkon|kanopi|gang\s+buntu|"
    r"mahram|iddah|tafwidh|walimah|mahar|maskawin|selingkuh|nafkah|bangkai|jagal|judi|taruhan|"
    r"sayembara|lahan|sumur|wali|adhal|ijbar|kafaah|cina\s+buta|mabuk|dipaksa|taliq|taklik|istitsna|"
    r"dhimmi|dzimmi|harbi|buruan|pemburu|terlatih|adhahi|temuan|"
    r"sdsb|tpo|kupon|undian|sms\s+berhadiah|kuis|perdukunan|dukun|kahanah|peramalan|irafah|iraafah|ramalan|zodiak|"
    r"miras|alkohol|anggur\s+obat|kolesom|hiv|aids|odha|mumifikasi|memumifikasikan|museum|memuseumkan|"
    r"pengawetan|awetkan|formalin|tenaga\s+medis|perawat|stoma|ostomate|latin|qiraat|terjemah|terjemahan|"
    r"hki|hak\s+cipta|pembajakan|bajak|paten|merek|jender|gender|kesetaraan|penggusuran|gusur|"
    r"bencana|tsunami|kubur\s+massal|hidup\s+sederhana|boros|mewah|bakso|bakmi|bakwan|bakpao|bakpia|"
    r"sertu|ari\s*ari|plasenta|air\s+seni|urin|kosmetik|kosmetika|nikah\s+siri|kua|mutah|kontrak|"
    r"kusta|lepra|katup\s+jantung|kornea|bayi\s+tabung|inseminasi|kb|iud|spiral|transmigrasi|"
    r"terorisme|bom\s+bunuh\s+diri|istisyhad|ahmadiyah|qadiyaniyah|lahoriyah|lia\s+eden|jibril|"
    r"qiyadah|moshaddeq|syiah|darul\s+arqam|aurad|ingkar\s+sunnah|islam\s+jamaah|darul\s+hadits|ldii|"
    r"pluralisme|liberalisme|sekularisme|stunning|pemingsanan|gelonggong|penggelonggongan|ajinomoto|msg|micin|"
    r"reksadana|beasiswa|istitsmar|tasaruf|tasharuf|tkw|panti\s+pijat|aliran\s+kepercayaan|maslahat|maslahah|ham|"
    r"palestina|israel|boikot|luwak|walet|cochineal|karmin|stem\s*cell|punca|filler|formalin|lgbt|lesbian|gay|sodomi|"
    r"radla|istirdla|plasenta|bekicot|wet\s*cleaning|dry\s*cleaning|jallalah|gafatar|etanol|samak|penyamakan|"
    r"imunisasi|bulus|apd|hazmat|nakes|karhutla|pembakaran\s*hutan|daur\s*ulang|astrazeneca|sinovac|sinopharm|"
    r"cansino|biotis|pencurian\s*listrik|kanguru|kutek|tanam\s*benang|botox|satwa\s*langka|rekayasa\s*genetika|"
    r"gen\s*sintetik|rekombinan|dna|diploid|mikroba|shellac|kutu\s*lak|kokon|sutera|maggot|hermetia|bsf|"
    r"swab|pcr|bajing|tupai|atribut|kornet|yeast|ragi|munfarid|virtual|ishmatul|mashum|sahabat|skincare)\b",
    re.IGNORECASE,
)

# Structural legal modifiers that cannot establish topical relevance without a core subject noun.
GENERIC_LEGAL_MODIFIERS: Set[str] = {
    "syarat", "sah", "rukun", "fardhu", "wajib", "sunnah", "makruh", "haram", "halal",
    "batal", "pembagian", "macam", "jenis", "kategori", "tingkatan", "ketentuan", "batas",
    "batasan", "ukuran", "kadar", "jumlah", "cara", "tata", "hukum", "larangan",
    "kewajiban", "hak", "akad", "transaksi", "masalah", "pengertian", "definisi", "arti",
    "makna", "dasar", "dalil", "sanksi", "denda", "sebab", "alasan", "uzur", "bagian",
    "perkara", "utama", "umum", "khusus", "lengkap", "rincian", "perbedaan", "beda",
    "minimal", "maksimal", "syariah", "prinsip", "tidak", "bukan", "tanpa", "orang",
    "hanya", "antara",
}

# Orthographic / spelling variants safe for BOTH corpus indexing and query normalization.
# Cross-concept synonyms (e.g., gadai->rahn, utang->qardh, olshop->online) live strictly
# in QUERY_PHRASE_RULES and QUERY_ABBREVIATION_MAP so corpus documents keep exact meanings.
FIQH_CANONICAL_MAP: Dict[str, str] = {
    # Shalat & variants
    "solat": "shalat",
    "sholat": "shalat",
    "salat": "shalat",
    "sembahyang": "shalat",
    "shalah": "shalat",
    "shlat": "shalat",
    "slt": "shalat",
    "solatnya": "shalat",
    "shalatnya": "shalat",
    "sholatnya": "shalat",
    # Wudhu & variants
    "wudu": "wudhu",
    "wudlu": "wudhu",
    "wudhuk": "wudhu",
    "wdhu": "wudhu",
    "wdu": "wudhu",
    "udhu": "wudhu",
    "berwudhu": "wudhu",
    "berwudu": "wudhu",
    "wudhunya": "wudhu",
    # Thaharah & Air
    "bersuci": "suci",
    "thaharah": "suci",
    "toharoh": "suci",
    "mensucikan": "suci",
    "menyucikan": "suci",
    "disucikan": "suci",
    "tayammum": "tayamum",
    "tymum": "tayamum",
    "tymmum": "tayamum",
    "tyamum": "tayamum",
    "bertayamum": "tayamum",
    "bertayammum": "tayamum",
    "hadast": "hadas",
    "hadats": "hadas",
    "berhadas": "hadas",
    "berhadats": "hadas",
    "aurot": "aurat",
    "kulah": "qullah",
    "kullah": "qullah",
    "qulah": "qullah",
    "mustamal": "mustamal",
    "mutanajis": "mutanajjis",
    "musyamas": "musyammas",
    "mutlaq": "mutlak",
    "thohur": "thahur",
    "najisnya": "najis",
    "airnya": "air",
    "aer": "air",
    "cebok": "istinja",
    "istinja": "istinja",
    "haidl": "haid",
    "mens": "haid",
    "menstruasi": "haid",
    "nipas": "nifas",
    "balig": "baligh",
    # Core legal modifiers & spelling
    "syrat": "syarat",
    "syrt": "syarat",
    "sarat": "syarat",
    "syaratnya": "syarat",
    "rkn": "rukun",
    "fardu": "fardhu",
    "fardlu": "fardhu",
    "btl": "batal",
    "batl": "batal",
    "membatalkan": "batal",
    "pembatal": "batal",
    "dibatalkan": "batal",
    "batalnya": "batal",
    "mubthilat": "batal",
    "bathilatus": "batal",
    "cra": "cara",
    "dikit": "sedikit",
    "byk": "banyak",
    "bnyk": "banyak",
    # Social & bodily actions
    "pria": "laki",
    "cowo": "laki",
    "cowok": "laki",
    "wanita": "perempuan",
    "cewe": "perempuan",
    "cewek": "perempuan",
    "sentuh": "sentuhan",
    "bersentuhan": "sentuhan",
    "menyentuh": "sentuhan",
    "pegang": "sentuhan",
    "salaman": "sentuhan",
    "bersalaman": "sentuhan",
    "ngomong": "berbicara",
    "omong": "berbicara",
    "bicara": "berbicara",
    "ketawa": "tertawa",
    # Prayer, Fasting, Zakat, Death spelling variants
    "takbiratul": "takbir",
    "fatikhah": "fatihah",
    "alfatihah": "fatihah",
    "sahui": "sahwi",
    "abad": "abadh",
    "basmallah": "basmalah",
    "bismillah": "basmalah",
    "kunut": "qunut",
    "qnt": "qunut",
    "qasar": "qashar",
    "qosor": "qashar",
    "kosor": "qashar",
    "qsr": "qashar",
    "mengqashar": "qashar",
    "jama": "jamak",
    "jmk": "jamak",
    "menjamak": "jamak",
    "takdir": "takdir",
    "takhir": "takhir",
    "jumah": "jumat",
    "jumatan": "jumat",
    "jmt": "jumat",
    "khotbah": "khutbah",
    "kutbah": "khutbah",
    "khtbh": "khutbah",
    "jamaah": "berjamaah",
    "berjamaah": "berjamaah",
    "jenasah": "jenazah",
    "janazah": "jenazah",
    "jnzah": "jenazah",
    "jnzh": "jenazah",
    "mayat": "mayit",
    "kafan": "kafan",
    "mengkafani": "kafan",
    "menguburkan": "kubur",
    "kuburan": "kubur",
    "ramadan": "ramadhan",
    "shaum": "puasa",
    "shiyam": "puasa",
    "berpuasa": "puasa",
    "psa": "puasa",
    "fidiyah": "fidyah",
    "qodho": "qadha",
    "qodo": "qadha",
    "qodlo": "qadha",
    "jakat": "zakat",
    "zkt": "zakat",
    # Mazhabs & Kitab spelling variants
    "mzhb": "mazhab",
    "madzhab": "mazhab",
    "madhab": "mazhab",
    "mazab": "mazhab",
    "syafiiyah": "syafii",
    "syafiiyyah": "syafii",
    "syafiyah": "syafii",
    "safii": "syafii",
    "syfii": "syafii",
    "safinah": "safinatun",
    "safinatunnajah": "safinatun",
    "syafii": "syafii",
    "safinah": "safinatun",
    "safinatunnajah": "safinatun",
    "qorib": "qarib",
    "qurib": "qarib",
    "fq1": "fathul qarib",
    "fq2": "fathul qarib",
    "qurban": "kurban",
    "krbn": "kurban",
    "qrbn": "kurban",
    "kurbn": "kurban",
    "berkurban": "kurban",
    "udhiyah": "kurban",
    "udhiyyah": "kurban",
    "akikah": "aqiqah",
    "akikoh": "aqiqah",
    "aqiqh": "aqiqah",
    "byi": "bayi anak kambing",
    "nikah": "nikah",
    "pernikahan": "nikah",
    "menikah": "nikah",
    "kawin": "nikah",
    "warisan": "waris",
    "pewaris": "waris",
    "faraidh": "faraid",
    "muzah": "khuf",
    "merokok": "rokok",
    # Inflected morphological families safe for BOTH corpus & query normalization
    "menyembelih": "sembelih",
    "menyembelihnya": "sembelih",
    "disembelih": "sembelih",
    "sembelihan": "sembelih",
    "sembelihannya": "sembelih",
    "penyembelih": "sembelih",
    "penyembelihan": "sembelih",
    "memakai": "pakai",
    "dipakai": "pakai",
    "pemakaian": "pakai",
    "berpakaian": "pakaian",
    "berpacaran": "pacaran",
    "pacar": "pacaran",
    "berkhalwat": "khalwat",
    "bertato": "tato",
    "hukumnya": "hukum",
    "bareng": "bersama",
    "dikasih": "diberi",
    "oprasi": "operasi",
    "budidaya": "membudidayakan",
    "dibudidayakan": "pembudidayaan",
    "memakan": "makan",
    "dimakan": "makan",
    "ditato": "tato",
    "menindik": "tindik",
    "ditindik": "tindik",
    "bertindik": "tindik",
    "perhiasan": "hias",
    "berhias": "hias",
    "hiasan": "hias",
    "gelangnya": "gelang",
    "kalungnya": "kalung",
    "antingnya": "anting",
    "begelnya": "begel",
    "membayar": "bayar",
    "dibayar": "bayar",
    "membayarkan": "bayar",
    "bayarkan": "bayar",
    "pembayaran": "bayar",
    "membaca": "baca",
    "dibaca": "baca",
    "pembacaan": "baca",
    "bermimpi": "mimpi",
    "mimpinya": "mimpi",
    "berkurban": "kurban",
    "berqurban": "kurban",
    "disamak": "samak",
    "menyamak": "samak",
    "penyamakan": "samak",
    "tersamak": "samak",
    "membongkar": "bongkar",
    "dibongkar": "bongkar",
    "menggali": "gali",
    "berdehem": "dehem",
    "tertawa": "tawa",
    "terbahak": "tawa",
    # Muamalah & Digital Economy spelling variants
    "khiar": "khiyar",
    "qard": "qardh",
    "hutang": "utang",
    "muatah": "muathah",
    "hoax": "hoaks",
    "gibah": "ghibah",
    "tabayun": "tabayyun",
    "kripto": "cryptocurrency",
    "crypto": "cryptocurrency",
    "bitcoin": "cryptocurrency",
    "btc": "cryptocurrency",
    # Fathul Qorib Jilid 1 safe orthographic & stem variants
    "memandikan": "memandikan",
    "dimandikan": "memandikan",
    "menyalatkan": "menyalatkan",
    "menshalati": "menyalatkan",
    "dishalati": "menyalatkan",
    "disolati": "menyalatkan",
    "mengafani": "mengafani",
    "dikafani": "mengafani",
    "menguburkan": "kubur",
    "dikubur": "kubur",
    "mengubur": "kubur",
    "memakamkan": "kubur",
    "dimakamkan": "kubur",
    "taziyyah": "taziyah",
    "takziah": "taziyah",
    "takziyah": "taziyah",
    "diperban": "perban",
    "digips": "gips",
    "jabair": "jabirah",
    "disuntik": "suntik",
    "menyuntik": "suntik",
    "farsah": "farsakh",
    "mitqal": "mitsqal",
    "asnaf": "ashnaf",
    "khultah": "khulthah",
    "khultoh": "khulthah",
    "rohbah": "ruhbah",
    "tasyrik": "tasyriq",
    # Fathul Qorib Jilid 2 safe orthographic variants
    "nazar": "nadzar",
    "qisos": "qishash",
    "qishos": "qishash",
    "qishas": "qishash",
    "kisas": "qishash",
    "diat": "diyat",
    "kodzaf": "qadzaf",
    "qodzaf": "qadzaf",
    "qazaf": "qadzaf",
    "lukotoh": "luqathah",
    "luqothoh": "luqathah",
    "luqotoh": "luqathah",
    "lakit": "laqith",
    "laqit": "laqith",
    "hadanah": "hadhanah",
    "hadhonah": "hadhanah",
    "rodho": "radha",
    "radho": "radha",
    "radhaah": "radha",
    "radla": "radha",
    "dhihar": "zhihar",
    "zihar": "zhihar",
    "khuluk": "khulu",
    "syufat": "syufah",
    "jualah": "jialah",
    "gosob": "ghashab",
    "ghosob": "ghashab",
    "gasab": "ghashab",
    "ghasab": "ghashab",
    "daman": "dhaman",
    "dlaman": "dhaman",
    "suluh": "shulhu",
    "sulhu": "shulhu",
    "shuluh": "shulhu",
    "qodi": "qadhi",
    "qadli": "qadhi",
    "kodli": "qadhi",
    "pasakh": "fasakh",
    "fasah": "fasakh",
    "mahrom": "mahram",
    "idah": "iddah",
    "kafaroh": "kafarat",
    "kaffarah": "kafarat",
    "kaffarat": "kafarat",
    # Fatwa MUI Bagian 3A safe canonical & inflection variants
    "iraafah": "irafah",
    "mushhaf": "mushaf",
    "gender": "jender",
    "narkoba": "narkotika",
    "terjemahan": "terjemah",
    "kosmetik": "kosmetika",
    "pembajak": "pembajakan",
    "membajak": "pembajakan",
    "awetkan": "pengawetan",
    "mengawetkan": "pengawetan",
    "diawetkan": "pengawetan",
    "taklik": "taliq",
    "moshadeq": "moshaddeq",
    "kiyadah": "qiyadah",
    "qodiyani": "qadiyaniyah",
    "qadiyani": "qadiyaniyah",
    "lahori": "lahoriyah",
    "gelonggongan": "penggelonggongan",
    "gelonggong": "penggelonggongan",
    "mentasharufkan": "tasaruf",
    "tasharuf": "tasaruf",
    "tasharruf": "tasaruf",
    "ditasarufkan": "tasaruf",
    "ostomi": "stoma",
    "ostomate": "stoma",
}

# Query-only colloquial idiom rewrites (never applied during corpus indexing).
QUERY_PHRASE_RULES: List[Tuple[re.Pattern[str], str]] = [
    (
        re.compile(r"\b(?:tidak|tak|ga|gak|nggak|gk|tdk|tanpa)\s+ada\s+air(?:\s+(?:buat|untuk|utk)\s+(?:wudhu|wudu|wudlu|bersuci|mandi))?\b"),
        "tayamum sebab tidak ada air",
    ),
    (re.compile(r"\bmimpi\s+basah\b"), "ihtilam mandi wajib junub"),
    (re.compile(r"\bkeluar\s+mani\b"), "mani mandi wajib junub"),
    (re.compile(r"\b(?:datang|dapet|dapat)\s+bulan\b|\bhalangan\s+(?:bulanan|haid)\b"), "haid"),
    (
        re.compile(r"\b(?:dijilat|jilat|liur)\s+anjing\b|\bkena\s+(?:air\s+liur\s+)?anjing\b"),
        "anjing najis mughallazhah suci",
    ),
    (
        re.compile(
            r"\bkencing\s+bayi(?:\s+(?:cowo|cowok|laki(?:\s*laki)?|pria))?(?:\s+kena\s+(?:baju|pakaian|kain))?\b"
        ),
        "kencing bayi laki najis mukhaffafah",
    ),
    (re.compile(r"\b(?:jnis|jns|jenis)\s+(?:njs|najis)\b"), "pembagian tingkatan najis"),
    (re.compile(r"\bair\s+2\s+(?:kulah|kullah|qulah|qullah)\b"), "air dua qullah"),
    (re.compile(r"\b(?:buang\s+angin|kentut)\b"), "hadas batal"),
    (re.compile(r"\btidur\s+(?:sambil\s+)?duduk\b"), "tidur duduk batal wudhu"),
    (
        re.compile(
            r"\b(?:sentuh(?:an)?|sntuh|pegang|salaman|bersalaman)\s+(?:kulit\s+)?"
            r"(?:istri|suami|pasangan|cewe|cewek|wanita|perempuan|lawan\s+jenis|(?:bukan|bkn|non)\s+mahram)\b"
        ),
        "sentuhan kulit laki perempuan non mahram batal wudhu",
    ),
    (
        re.compile(
            r"\b(?:tidak\s+ada\s+tisu.*?\bbatu|\b(?:pakai|pake|pke)\s+batu.*?\bcebok|cebok.*?\bbatu|istinja.*?\bbatu|istnja.*?\bbtu)\b"
        ),
        "istinja batu syarat suci",
    ),
    (re.compile(r"\b(?:jadi|masuk)\s+islam\b"), "rukun islam"),
    (re.compile(r"\bwajib\s+diimani(?:\s+(?:oleh\s+)?(?:orang\s+|umat\s+)?islam)?\b"), "rukun iman"),
    (
        re.compile(r"\b(?:anak\s+)?(?:dianggap|sudah|tanda)\s+dewasa(?:\s+wajib\s+sh[oa]lat)?\b|\bakil\s+balig(?:h)?\b"),
        "tanda baligh",
    ),
    (
        re.compile(r"\b(?:batas\s+pakaian|menutup\s+aurat|tutup\s+aurat|pakaian\s+(?:wanita|perempuan|laki|pria))\b"),
        "batasan aurat",
    ),
    (
        re.compile(r"\b(?:telat\s+(?:ikut\s+|sh[oa]lat\s+)?(?:bareng\s+)?imam|masbuq|sh[oa]lat\s+bareng\s+imam)\b"),
        "syarat makmum mengikuti imam qudwah",
    ),
    (
        re.compile(
            r"\b(?:sh[oa]lat\s+(?:pas|ketika|saat)\s+)?(?:perjalanan\s+jauh|bepergian\s+jauh|safar)"
            r"(?:\s+naik\s+(?:kereta|pesawat|mobil|kapal|bus))?\b"
        ),
        "shalat musafir qashar jamak",
    ),
    (
        re.compile(r"\b(?:kulit(?:\s+(?:bangkai|hewan|sapi|kambing|binatang))?(?:\s+yang)?(?:\s+sudah)?(?:\s+mati)?.*?\b(?:dsmk|smk|samak|disamak|menyamak)|(?:dsmk|smk|samak|disamak|menyamak)\s+kulit)\b"),
        "benda najis berubah menjadi suci kulit bangkai samak",
    ),
    (
        re.compile(r"\bhukuman\s+mati\b(?:\s+(?:koruptor|tindak\s+pidana|pidana|penjahat|teroris))?"),
        "hukuman mati tindak pidana tertentu hudud qishas tazir",
    ),
    (
        re.compile(
            r"\b(?:pendonor\s+mati|orang\s+(?:meninggal|wafat|mati))\b.{0,25}\b(?:organ|donor|transplantasi)\b"
            r"|\b(?:donor|transplantasi)\s+(?:organ|jaringan)(?:\s+tubuh)?\b.{0,30}\b(?:pendonor\s+)?(?:mati|meninggal|mayat|wafat)\b"
        ),
        "transplantasi organ dari pendonor mati pendonor mati untuk orang lain",
    ),
    (re.compile(r"\bmati\s+syahid\b|\bsyuhada\b"), "syahid perang kubur jenazah"),
    (re.compile(r"(?<!pendonor )(?<!hukuman )\b(?:orang\s+)?(?:meninggal|wafat|mati)\b"), "jenazah mayit kewajiban"),
    (re.compile(r"\b(?:kurang\s+(?:dari\s+)?40\s+orang|empat\s+puluh\s+orang)\b"), "shalat jumat empat puluh syarat"),
    (re.compile(r"\b(?:tasyahud\s+awal|(?:sunnah\s+)?abadh?(?:\s+(?:sh[ao]lat|shlt|slt))?|snnah\s+abad)\b"), "tujuh sunnah abadh dalam shalat sujud sahwi"),
    (re.compile(r"\b(?:kabar|nikmat)\s+gembira\b|\bsujud\s+syukur\b"), "sujud syukur tilawah"),
    (
        re.compile(r"\b(?:waktu\s+(?:dilarang|terlarang|haram)|dilarang\s+(?:mengerjakan\s+)?sh[oa]lat\s+sunnah)\b"),
        "lima waktu diharamkan shalat sunnah",
    ),
    (re.compile(r"\b(?:5|lima)\s+waktu\b"), "shalat lima waktu batas"),
    (re.compile(r"\blupa\s+(?:baca\s+)?(?:al\s+)?fatihah\b"), "syarat membaca fatihah rukun shalat"),
    (
        re.compile(r"\b(?:sakit|tua|hamil|menyusui).*?(?:puasa|ganti)\b|\bganti\s+puasa\b"),
        "puasa qadha fidyah",
    ),
    (
        re.compile(r"\b(?:makan.*?\bpuasa.*?\blupa|lupa\s+makan.*?\bpuasa|makan\s+(?:dan\s+minum\s+)?(?:karena\s+)?lupa)\b"),
        "pembatal puasa lupa makan",
    ),
    (
        re.compile(
            r"\b(?:zakat\s+(?:profesi|gaji|penghasilan)|gaji\s+(?:bulanan\s+)?(?:wajib\s+)?zakat(?:\s+berapa\s+persen)?|"
            r"penghasilan.*?\bzakat|zkt\s+prfsi(?:\s+gji)?)\b"
        ),
        "zakat penghasilan profesi",
    ),
    (
        re.compile(
            r"\b(?:(?:beli\s+)?barang.*?\bcacat.*?(?:balikin|kembalikan|retur|batal)|"
            r"(?:barang\s+)?cacat.*?(?:balikin|kembalikan|retur|batal)|(?:balikin|retur)\s+barang(?:\s+cacat)?)\b"
        ),
        "khiyar aib cacat barang",
    ),
    (
        re.compile(r"\b(?:minjem|pinjam|pinjem)\s+(?:duit|uang).*?(?:lebih|lebihan|bunga|tambahan)\b|\bminta\s+lebihan\b"),
        "qardh pinjaman tambahan riba",
    ),
    (re.compile(r"\b(?:utang|hutang)\s+piutang\b|\b(?:pinjam|pinjem|minjem)\s+(?:uang|duit)\b"), "qardh utang pinjaman"),
    (re.compile(r"\b(?:alihin|alhin|mengalihkan|oper|pindah)\s+(?:utang|hutang|utng)\b"), "hiwalah pengalihan utang"),
    (
        re.compile(r"\b(?:(?:pinjam|pinjem|pnjm)\s+barang.*?\brusak|(?:pinjam|pinjem|pnjm)\s+(?:pakai|pke)\s+barang)\b"),
        "ariyah pinjam pakai barang kerusakan",
    ),
    (
        re.compile(r"\b(?:titip|nitip|ttp|titipan)\s+barang(?:\s+ke\s+orang)?(?:\s+terus\s+(?:hilang|rusak))?\b"),
        "wadiah titipan amanah",
    ),
    (
        re.compile(r"\b(?:minta\s+tolong.*?\bbeliin|perwakilan|mewakilkan|pemberian\s+kuasa|surat\s+kuasa)\b"),
        "wakalah pemberian kuasa wakil",
    ),
    (
        re.compile(r"\b(?:patungan\s+modal|(?:kerja\s+sama|krj\s+sma)\s+(?:modal|usaha))\b|\bbagi\s+untung\b"),
        "syirkah mudharabah bagi hasil usaha",
    ),
    (
        re.compile(
            r"\b(?:jual\s+beli\s+(?:online|onlen|digital)(?:\s+dropship(?:ping)?)?|"
            r"online\s+shop|belanja\s+online|toko\s+online|dropship(?:ping)?|"
            r"marketplace|olshop|olshp|e\s*commerce|ecommerce|shopee|tokped|tokopedia|lazada)\b"
        ),
        "online shop commerce transaksi",
    ),
    (
        re.compile(r"\b(?:pre\s*order|preorder|jual\s+beli\s+pesanan|pesan\s+barang.*?\bbayar\s+di\s+awal)\b"),
        "akad salam pesanan",
    ),
    (
        re.compile(
            r"\b(?:beli\s+(?:di\s+)?(?:minimarket|swalayan|supermarket)|"
            r"(?:ga|gak|nggak|tidak|tanpa|tnpa)\s+(?:ngucap|ucap|pakai|lafal)?\s*ijab\s*[kq]abul)\b"
        ),
        "jual beli muathah tanpa ijab kabul",
    ),
    (
        re.compile(
            r"\b(?:gadai|gde)\s+(?:motor|mobil|emas|barang|brg|hp|rumah|syariah|syriah)"
            r"(?:\s+(?:boleh\s+)?(?:dipakai|dipake|manfaatkan))?\b"
        ),
        "rahn gadai barang jaminan",
    ),
    (
        re.compile(r"\b(?:sewa|swa)\s+(?:rumah|kos|mobil|barang|brg|jasa|ijrh)\b|\bupah\s+jasa\b|\bbayar\s+tukang\b"),
        "ijarah sewa barang upah jasa",
    ),
    (
        re.compile(
            r"(?:\b(?:bayar|pakai|pke|topup|saldo)\s+)*"
            r"\b(?:(?:ovo|gopay|shopeepay|linkaja|qris|ewallet|emoney|e\s*wallet|e\s*money|dompet\s+digital)"
            r"(?:\s+|,\s*|\s+atau\s+)?)+"
            r"|\b(?:bayar|pakai|pke|topup|saldo|aplikasi|ewallet|dompet)\s+dana\b|\bdana\s+(?:float|ewallet|digital)\b"
            r"|\b(?:uag|uang)\s+(?:elktrnk|elektronik)(?:\s+dsn)?\b"
        ),
        "uang elektronik syariah penerbit dana float",
    ),
    (
        re.compile(
            r"\b(?:(?:share\s+)?berita\s+(?:bohong|palsu)(?:\s+di\s+(?:wa|whatsapp|medsos|sosmed))?|"
            r"hoaks?\s+(?:di\s+)?(?:wa|whatsapp|medsos|sosmed)|medsos|sosmed|media\s+sosial)\b"
        ),
        "hoaks media sosial bermuamalah",
    ),
    (re.compile(r"\b(?:pinjol|p2p\s+lending|fintech|fntch)\b"), "fintech pembiayaan syariah"),
    (re.compile(r"\b(?:kripto|crypto|bitcoin|btc|ethereum|eth)\b"), "cryptocurrency mata uang komoditas"),
    (re.compile(r"\b(?:asuransi|asrnasi|takaful)\b"), "asuransi syariah takaful tabarru"),
    (re.compile(r"\bair\s+daur\s+ulang\b|\bdaur\s+ulang\s+air\b"), "air daur ulang mukarrar thahir muthahhir suci"),
    (re.compile(r"\bnikah\s+(?:siri|sirri|di\s+bawah\s+tangan|bawah\s+tangan)\b"), "nikah bawah tangan pencatatan"),
    (re.compile(r"\bdonor\s+asi\b|\bair\s+susu\s+ibu\b"), "donor asi istirdla susu"),
    (re.compile(r"\b(?:transplantasi|donor)\s+organ\b"), "transplantasi organ pendonor"),
    (re.compile(r"\bkopi\s+luwak\b"), "kopi luwak"),
    (re.compile(r"\bvaksin\s+(?:meningitis|haji|umrah)\b"), "vaksin meningitis jemaah haji"),
    (re.compile(r"\bbunga\s+bank\b"), "bunga interest faidah riba bank"),
    (re.compile(r"\b(?:operasi|oplas|bedah)\s+plastik\b"), "bedah plastik rekonstruksi estetik"),
    (
        re.compile(r"\b(?:operasi|ganti|ubah|penyesuaian)\s+(?:kelamin|gender|jenis\s+kelamin)\b"),
        "operasi perubahan penyempurnaan kelamin khuntsa waria",
    ),
    (re.compile(r"\b(?:waria|bencong|banci|transgender)\b"), "waria tasyabbuh kelamin laki perempuan"),
    (
        re.compile(r"\b(?:(?:ber)?pacar(?:an)?|pdkt|khalwat|berdua(?:an)?(?:\s+(?:sama|dengan)\s+(?:pacar|lawan\s+jenis|bukan\s+mahram))?)\b"),
        "pacaran khalwat",
    ),
    (
        re.compile(r"\b(?:kalung|anting|gelang(?:\s+(?:baik\s+)?(?:kaki|tangan))?(?:\s+atau\s+(?:kaki|tangan))?|begel)\b"),
        "gelang begel laki tasyabbuh",
    ),
    (
        re.compile(r"\b(?:laki(?:\s*laki)?|pria|cowo|cowok)\s+(?:pakai|pake|memakai|menggunakan|pke)\s+(?:perhiasan|hias|emas|cincin|sutera|sutra)\b"),
        "gelang begel emas perak hias sutera cincin laki tasyabbuh",
    ),
    (
        re.compile(r"\b(?:tindik(?:\s+(?:telinga|hidung|lidah|alis))?\s+(?:pakai|pake|dengan)\s+anting)\b"),
        "gelang begel laki tasyabbuh",
    ),
    (
        re.compile(r"\b(?:mushaf|alquran|quran)\s+(?:rusak|sobek|robek|terbakar|dimusnahkan)|\b(?:bakar|membakar|daur\s+ulang|penanganan)\s+mushaf\b"),
        "penanganan mushaf rusak bakar layak",
    ),
    (
        re.compile(r"\b(?:wanita|perempuan|cewek)\s+(?:jadi|menjadi)?\s*khatib(?:\s+jumat)?\b"),
        "wanita khatib shalat jumat",
    ),
    (
        re.compile(r"\b(?:kurban|qurban|hewan|sapi|kambing).*?\b(?:pmk|mulut\s+dan\s+kuku|wabah)\b"),
        "kurban wabah pmk mulut kuku",
    ),
    (
        re.compile(
            r"\bzakat\b.{0,30}\b(?:harta\s+haram|korupsi|mencuri|bunga\s+bank)\b"
            r"|\b(?:uang|harta)\s+(?:hasil\s+)?(?:korupsi|haram)\b.{0,25}\bzakat\b"
        ),
        "zakat atas harta haram hukum zakat atas harta haram",
    ),
    (re.compile(r"\b(?:suap|menyuap|korupsi|gratifikasi|risywah|ghulul|pungli)\b"), "risywah suap ghulul korupsi hadiah pejabat"),
    (re.compile(r"\b(?:panti\s+pijat)\b"), "panti pijat"),
    (re.compile(r"\b(?:adopsi|angkat\s+anak|anak\s+angkat)\b"), "adopsi pengangkatan anak nasab"),
    (re.compile(r"\b(?:pil\s+(?:anti\s+)?haid|penunda\s+haid|tunda\s+haid)\b"), "pil anti haid haji puasa"),
    (re.compile(r"\b(?:nikah\s+mutah|kawin\s+(?:kontrak|mutah))\b"), "nikah mutah haram"),
    (re.compile(r"\b(?:natal\s+bersama|perayaan\s+natal)\b"), "perayaan natal bersama"),
    (re.compile(r"\batribut\s+(?:natal|non\s*muslim|keagamaan)\b"), "atribut keagamaan non muslim"),
    (re.compile(r"\bbayi\s+tabung\b"), "bayi tabung"),
    (re.compile(r"\bjbl\b"), "jual beli"),
    # Safinatun Najah comprehensive topic & shortcut rules
    (re.compile(r"^\s*ihtilam\s*$"), "ihtilam mimpi basah baligh"),
    (re.compile(r"\btahiyat\b"), "tahiyat tasyahud"),
    (re.compile(r"\b(?:btlin|batalin|pmbtl|pmbtln|pembatal|membatalkan)\s+(?:sh[ao]lat|shlt|slt)\b"), "perkara membatalkan shalat"),
    (
        re.compile(
            r"\b(?:pembatal|membatalkan|batal(?:nya)?|pmbtl|pmbtln|btlin|batalin)\s+(?:psa|puas|puasa)"
            r"(?:(?:\s+di)?(?:\s+bulan)?\s+ramadh?an)?(?:\s+menurut.*)?\b|\bmufaththirat\b"
        ),
        "perkara pembatal puasa mufaththirat ramadhan",
    ),
    (re.compile(r"\b(?:njis|najis)\s+(?:jd|jadi|menjadi|brbh|berubah)\s+suci\b"), "benda najis berubah menjadi suci cuka samak kulit"),
    (
        re.compile(
            r"\b(?:hubungan\s+(?:suami\s+istri|badan|intim)|berhubungan|jima|bersetubuh)\b.*?\b(?:siang(?:\s+hari)?\s+ramadh?an|saat\s+puasa)\b"
            r"|\b(?:kfrt|kafarat)\s+jima\b"
        ),
        "jima siang ramadhan kafarat qadha fidyah",
    ),
    (
        re.compile(r"\b(?:lk2|lki|laki(?:\s*laki)?|pria)\b.*?\b(?:mkmum|makmum|bermakmum)\b.*?\b(?:prmpn|prmpuan|perempuan|wanita|khuntsa)\b"),
        "empat kasus batal qudwah makmum imam perempuan laki",
    ),
    (
        re.compile(r"\b(?:dhi|dahi|jidat|kening)\b.*?\b(?:ktutup|ketutup|tertutup|terhalang|pcki|peci|kopiah|mkna|mukena|rambut)\b"),
        "syarat sah sujud dahi terbuka peci mukena",
    ),
    (re.compile(r"\b(?:bngkr|bongkar|membongkar|gali|menggali|mnggli)\s+(?:kbur|kbrn|kubur|kuburan|makam)\b|\bnabsyul\s+qubur\b"), "membongkar kuburan nabsyul qubur mayit"),
    (re.compile(r"^\s*(ashar|dzuhur|maghrib|isya)\s*$"), r"waktu shalat lima \1"),
    # Fathul Qorib Jilid 1 comprehensive topic, shortcut & colloquial rules
    (re.compile(r"^\s*(?:air\s+)?musyamm?as\s*$"), "air musyammas dipanaskan matahari makruh fathul qarib"),
    (re.compile(r"^\s*ihr[ao]m\s*$"), "ihram haji umrah larangan dam fathul qarib"),
    (re.compile(r"\b(?:lrngn|larangan)\s+(?:ihrm|ihram)\b"), "sepuluh larangan ihram haji umrah dam fathul qarib"),
    (
        re.compile(r"\b(?:dam\s+haji|hewan\s+dam|tamattu|qiran)\b.{0,25}\b(?:indonesia|luar\s+mekah|luar\s+tanah\s+haram)\b"),
        "penyembelihan hewan dam atas haji tamattu qiran di luar tanah haram",
    ),
    (re.compile(r"\b(?:dam|denda)\s+(?:hji|haji|ihrm|ihram)\b"), "lima macam dam denda pelanggaran ihram haji fathul qarib"),
    (re.compile(r"^\s*masbuq\s*$"), "makmum masbuq berjamaah imam posisi shaf fathul qarib"),
    (re.compile(r"\b(?:makmum|mkmum)\b.*?\b(?:telat|terlambat|masbuq)\b.*?\b(?:rukuk|satu\s+rakaat)\b"), "makmum masbuq dapat rukuk satu rakaat shalat berjamaah fathul qarib"),
    (re.compile(r"\b(?:perban|prbn|gips|jabirah|jbirah|pembalut\s+luka)\b"), "mengusap perban gips pembalut luka jabirah wudhu mandi tayamum qadha"),
    (re.compile(r"\b(?:jmk|jamak|jama)\b.*?\b(?:hjn|hujan(?:\s+deras)?)\b|\b(?:hjn|hujan(?:\s+deras)?)\b.*?\b(?:jmk|jamak|jama)\b"), "jamak karena hujan qashar shalat fathul qarib"),
    (re.compile(r"\b(?:sh[ao]lat|shlt)\s+(?:dlm|dlmm|dalam|di)\s+(?:prjlnn|perjalanan|kendaraan)\b"), "shalat perjalanan safar qashar jamak menghadap kiblat fathul qarib"),
    (re.compile(r"\b(?:bayi\s+)?(?:keguguran|siqth)\b"), "bayi keguguran siqth jenazah memandikan mengafani menyalatkan fathul qarib"),
    (re.compile(r"\b(?:peti\s+mati|peti\s+jenazah|kijing|cungkup)\b"), "jenazah memakamkan kubur lahat kijing cungkup peti fathul qarib"),
    (
        re.compile(
            r"\b(?:orang\s+tua|ortu|mayit|mayat|wali)\b.*?\b(?:meninggal|wafat|mati)\b.*?\b(?:hutang|utang)\s+puasa\b"
            r"|\b(?:hutang|utang)\s+puasa\b.*?\b(?:meninggal|wafat|mati)\b"
        ),
        "utang puasa mayat fidyah mud qaul jadid qadim wali qadha fathul qarib",
    ),
    (re.compile(r"\b(?:tklid|taklid|taqlid)\s+(?:imam\s+)?(?:mlk|malik|maliki)\s+(?:psa|puasa)\b"), "niat puasa ramadhan sebulan penuh taqlid imam malik fathul qarib"),
    (
        re.compile(r"\b(?:vaksin\w*|disuntik\s+vaksin)\b.{0,25}\b(?:puasa|berpuasa|ramadhan)\b"),
        "hukum vaksinasi covid 19 injeksi intramuscular saat berpuasa tidak membatalkan",
    ),
    (re.compile(r"\b(?:suntik|disuntik|obat\s+tetes\s+mata|tetes\s+mata|telinga)\b.*?\b(?:puasa|ramadhan|batal)\b"), "sepuluh pembatal puasa suntik obat mata telinga menonton fathul qarib"),
    (
        re.compile(
            r"\b(?:(?:satu|1)\s+(?:mud|sha))\b.*?\b(?:gram|kilo|kg|ons|liter)\b"
            r"|\b(?:ukrn|ukuran|berapa)\s+(?:(?:satu|1)\s+)?(?:mud|sha)\b"
        ),
        "konversi ukuran takaran mud sha gram liter beras zakat fidyah fathul qarib",
    ),
    (re.compile(r"\b(?:ukrn|ukuran|jarak)\s+(?:qshr|qashar)(?:\s+(?:km|kilometer|farsakh))?\b"), "konversi ukuran jarak qashar shalat kilometer farsakh fathul qarib"),
    (re.compile(r"\bdarah\b.*?\b(?:jerawat|bisul|luka|bekam|sedikit)\b"), "najis mafu sedikit darah nanah bisul jerawat luka sah shalat fathul qarib"),
    (re.compile(r"\b(?:bawah\s+dagu|dagu).*?\bmukena\b|\bmukena\b.*?\b(?:bawah\s+)?dagu\b"), "perbedaan shalat perempuan aurat syarat dagu mukena fathul qarib"),
    # Fathul Qorib Jilid 2 comprehensive topic, shortcut & colloquial rules
    (re.compile(r"^\s*mahram\s*$"), "empat belas wanita mahram haram dinikahi nasab persusuan perkawinan"),
    (re.compile(r"^\s*nadz?ar\s*$"), "nadzar lajjaj mujazah taat maksiat mubah"),
    (re.compile(r"^\s*(?:umra|ruqba|umra\s+ruqba)\s*$"), "hibah umra ruqba pemberian menarik"),
    (re.compile(r"^\s*impoten\s*$"), "impoten unnah cacat suami fasakh pembatalan nikah"),
    (re.compile(r"^\s*sariqah\s*$"), "sariqah pencurian potong tangan seperempat dinar"),
    (re.compile(r"^\s*musabaqah\s*$"), "musabaqah perlombaan memanah muhallil"),
    (
        re.compile(
            r"\b(?:brg|barang)\s+(?:tmuan|temuan|hilang|jatuh)(?:\s+(?:lqth|luqathah))?\b"
            r"|\b(?:nemu|menemukan|dapat|dapet)\s+(?:hp|dompet|uang|duit|barang|emas|tas)\b.*?\b(?:jalan|umum|dipake|dipakai|ambil|umumin|umumkan|pake|pakai)?\b"
        ),
        "luqathah barang temuan mengumumkan setahun",
    ),
    (
        re.compile(
            r"\b(?:bgs\s+)?(?:hbh|hibah)\s+(?:dtrik|ditarik|tarik)\b"
            r"|\b(?:orang\s+tua|ortu|bapak|ibu|ayah)\b.*?\b(?:ngasih|kasih|memberi|beri)\s+(?:tanah|rumah|harta|barang)\b.*?\b(?:ambil|diambil|tarik|ditarik|minta\s+balik)\b"
        ),
        "hibah pemberian menarik kembali orang tua anak",
    ),
    (
        re.compile(
            r"\b(?:tetangga|rekan|mitra|sekutu)\s+jual\s+(?:rumah|tanah|pekarangan|properti).*?\b(?:maksa|paksa|beli\s+duluan|prioritas|syufah)\b"
            r"|\bbeli\s+paksa\b"
        ),
        "syufah beli paksa mitra properti kepemilikan",
    ),
    (
        re.compile(
            r"\b(?:bikin|bangun|pasang|julur|menjulurkan)\s+(?:kanopi|balkon|atap|jendela|rausyan|talang(?:\s+air)?)\b.*?\b(?:jalan(?:\s+raya|\s+umum)?|gang)\b"
            r"|\bpintu\s+gang\s+buntu\b"
        ),
        "rausyan sabath talang air jalan umum gang buntu shulhu",
    ),
    (
        re.compile(r"\b(?:bikin|buat|adakan)?\s*sayembara\b(?:\s+cari\s+barang\s+hilang)?(?:\s+berhadiah)?"),
        "jialah sayembara imbalan barang hilang",
    ),
    (re.compile(r"\bbagi\s+hasil\s+(?:sawah|ladang|tanam(?:an)?)\b"), "mukhabarah muzaraah bagi hasil sawah"),
    (
        re.compile(r"\b(?:buka|garap|menghidupkan)\s+(?:lahan|tanah)\s+(?:kosong|mati|tak\s+bertuan)(?:\s+di\s+hutan)?\b"),
        "ihyaul mawat lahan mati syarat muslim",
    ),
    (
        re.compile(r"\b(?:minta|kasih|berbagi|wajib)\s+air\s+sumur\b(?:\s+buat\s+minum\s+ternak)?|\bair\s+sumur\b.*?\b(?:ternak|tetangga)\b"),
        "ihyaul mawat wajib berbagi air sumur ternak tiga syarat",
    ),
    (re.compile(r"\b(?:bgn|bagian)\s+(?:wrs|waris|warisan)(?:\s+frd)?\b"), "faraid ahli waris bagian pasti enam furudh"),
    (
        re.compile(
            r"\b(?:anak\s+(?:angkat|adopsi)|adopsi)\b.*?\b(?:beda\s+agama|waris|warisan)\b"
            r"|\b(?:beda\s+agama|non\s+muslim)\b.*?\b(?:dapat|menerima)?\s*(?:waris|warisan)\b"
        ),
        "penghalang warisan beda agama murtad pembunuh adopsi nasab",
    ),
    (
        re.compile(r"\b(?:wsiat|wasiat)\s+(?:mx|maks|maksimal)?\s*(?:1/3|sepertiga)?\b|\bwasiat\b.*?\b(?:semua\s+harta|satu\s+anak|ahli\s+waris)\b"),
        "wasiat maksimal sepertiga harta ahli waris",
    ),
    (re.compile(r"\brkn\s+nkh(?:\s+wli\s+sksi)?\b"), "rukun nikah wali dua saksi adil"),
    (re.compile(r"\bwnta\s+hrm\s+dnkhi\b"), "empat belas wanita mahram haram dinikahi"),
    (
        re.compile(r"\b(?:bapak|ayah|wali)\b.*?\b(?:ga|gak|tidak|enggan|nolak|menolak)\s+(?:mau\s+)?(?:nikahin|menikahkan)\b.*?\b(?:wali\s+hakim)?\b"),
        "wali adhal pindah wali hakim nikah",
    ),
    (
        re.compile(
            r"\b(?:ccat|cacat|aib)\s+(?:nkh|nikah)(?:\s+(?:fsakh|fasakh))?\b"
            r"|\b(?:impoten|unnah|jabb|rataq|qarn)\b"
            r"|\b(?:gila|kusta|lepra|belang|judzam|barash)\b.*?\b(?:batal|fasakh|cerai|nikah|kawin|istri|suami)\b"
            r"|\b(?:batal|fasakh|cerai|nikah|kawin|istri|suami)\b.*?\b(?:gila|kusta|lepra|belang|judzam|barash)\b"
        ),
        "lima cacat aib istri suami fasakh pembatalan nikah",
    ),
    (
        re.compile(r"\btlk\s+rjk\s+khlu\b"),
        "talak khulu rujuk sunni bidi",
    ),
    (
        re.compile(
            r"\b(?:suami|laki)\s+(?:bilang|ngomong|ucap|menjatuhkan)\s+(?:cerai|talak)\b.*?\b(?:mabuk|dipaksa|emosi|tidur|gila)\b"
            r"|\b(?:tlk|talak)\s+(?:mbuk|mabuk)\s*(?:dpksa|dipaksa)?\b"
        ),
        "empat orang tidak jatuh talak talak mabuk dipaksa sharih kinayah",
    ),
    (
        re.compile(r"\b(?:nikah\s+cina\s+buta|cina\s+buta)\b|\btalak\s+(?:tiga|3)\b.*?\b(?:rujuk|nikah|muhallil)\b"),
        "muhallil talak tiga bain kubra lima syarat rujuk",
    ),
    (
        re.compile(
            r"\b(?:msa\s+)?(?:idh|iddah)\s+(?:crai|cerai)\s+(?:wft|wafat)\b"
            r"|\b(?:belum|blm)\s+(?:sempat\s+)?(?:berhubungan\s+badan|jima|dukhul)\b.*?\biddah\b"
        ),
        "masa iddah cerai wafat qabla dukhul quru",
    ),
    (re.compile(r"\b(?:suami|laki)\s+(?:nuduh|menuduh|tuduh)\s+(?:istri\s+)?(?:selingkuh|zina)\b"), "sumpah lian qadzaf tuduh zina empat saksi"),
    (
        re.compile(r"\bsuami\b.*?\b(?:pelit|ga|gak|tidak|miskin|susah)\b.*?\b(?:kasih|beri|memberi)?\s*nafkah\b"),
        "nafkah istri kadar mud fasakh tidak mampu nafkah",
    ),
    (re.compile(r"\bhak\s+asuh\s+anak(?:\s+kecil)?\b"), "hadhanah pengasuhan anak tamyiz tujuh tahun ibu ayah"),
    (
        re.compile(
            r"\b(?:(?:mukul|pukul|memukul|aniaya).*?(?:janin|kandungan|ibu\s+hamil).*?(?:keguguran|gugur|denda|diyat|sanksi)?"
            r"|(?:gugurin|menggugurkan|pukul)\s+(?:janin|kandungan|ibu\s+hamil).*?\b(?:denda|diyat|ghurrah|sanksi|kafarat)\b"
            r"|\bdiyat\s+janin\b)"
        ),
        "diyat janin ghurrah lima unta qasamah kafarat pembunuhan",
    ),
    (
        re.compile(
            r"\b(?:mrtd|murtad)\s+(?:mngglkn|meninggalkan)\s+(?:shlt|shalat)\b"
            r"|\b(?:ketiduran|malas|males)\b.*?\b(?:ga|gak|tidak)\s+sh[oa]lat\b"
        ),
        "murtad riddah meninggalkan shalat mengingkari malas",
    ),
    (
        re.compile(r"\b(?:membunuh|lawan|melawan|hajar)\s+(?:perampok|begal|maling|penyerang)\b.*?\b(?:bela\s+diri|melindungi)(?:\s+di\s+rumah)?\b"),
        "bela diri penyerang shiyal tanpa qishash diyat",
    ),
    (re.compile(r"\b(?:kepepet|darurat|kelaparan)\b.*?\bbangkai\b"), "darurat makan bangkai hewan buruan terlatih dua bangkai halal"),
    (
        re.compile(
            r"\b(?:jual|menjual)\s+(?:klit|kulit|daging|bulu)\s+(?:kambing\s+)?(?:krbn|kurban)\b"
            r"|\b(?:uph|upah)\s+(?:jgl|jagal|tukang\s+jagal)\b"
            r"|\b(?:klit|kulit)\b.*?\b(?:tukang\s+jagal|jagal)\b"
        ),
        "larangan menjual kulit daging adhahi upah jagal sembelihan",
    ),
    (
        re.compile(r"\b(?:lomba|perlombaan|pacuan|balap)\b.*?\b(?:patungan|taruhan|uang\s+pendaftaran|hadiah|judi)\b"),
        "musabaqah perlombaan iwadh muhallil bebas judi maisir",
    ),
    (
        re.compile(r"\b(?:kesal|emosi|marah|keceplosan)\b.*?\b(?:nadzar|nazar)\b|\bndzr\s+ljj\s+mkst\b"),
        "nadzar nazar lajjaj mujazah maksiat kaffarah sumpah",
    ),
    (re.compile(r"\bkfrt\s+smph\b"), "kaffarah sumpah aiman sepuluh miskin"),
    (
        re.compile(r"\bsyrt\s+qdhi\s+hkm\b|\bhakim\b.*?\b(?:terima|nerima|menerima)\s+hadiah\b"),
        "syarat hakim qadhi larangan hadiah makruh memutus perkara marah",
    ),
    (
        re.compile(
            r"\bsksi\s+wnta\s+mlhrkn\b"
            r"|\b(?:persaksian|kesaksian|saksi)\s+(?:wanita|perempuan)\b.*?\b(?:hamil|melahirkan|haid|menyusui)\b"
        ),
        "hak adami kesaksian empat wanita melahirkan haid menyusui",
    ),
    # Fatwa MUI Bagian 3A (1975-2009 + Digital/DSN-MUI) topic, abbreviation & colloquial rules
    (
        re.compile(r"\b(?:sdsb|sumbangan\s+dana\s+sosial\s+berhadiah)\b"),
        "sumbangan dana sosial berhadiah sdsb perjudian",
    ),
    (
        re.compile(r"\b(?:tpo|tiket\s+peduli\s+olahraga|kupon\s+(?:tpo|olahraga\s+berhadiah))\b"),
        "pedoman penggalian dana olahraga nasional tpo kupon berhadiah koni",
    ),
    (
        re.compile(r"\b(?:sms\s+berhadiah|kuis\s+sms|undian\s+sms|sms\s+undian)\b"),
        "sms berhadiah maysir tabdzir gharar dharar ighra israf",
    ),
    (
        re.compile(r"\b(?:dukun|perdukunan|kahanah|peramalan|ramalan|meramal|zodiak|shio|primbon|paranormal)\b"),
        "perdukunan kahanah peramalan irafah",
    ),
    (
        re.compile(r"\b(?:katup\s+jantung|donor\s+katup|transplantasi\s+katup\s+jantung)\b"),
        "pengambilan penggunaan katup jantung izin wasiat ahli waris",
    ),
    (
        re.compile(r"\b(?:kornea\s+mata|donor\s+kornea|donor\s+mata)\b"),
        "wasiat menghibahkan kornea mata ahli waris bedah",
    ),
    (
        re.compile(r"\b(?:pornografi|pornoaksi|bokep|video\s+porno)\b"),
        "pornografi pornoaksi erotis nafsu birahi khalwat",
    ),
    (
        re.compile(r"\bpakaian\s+(?:ketat|tembus\s+pandang)\b"),
        "pornografi pornoaksi pakaian ketat tembus pandang nafsu birahi",
    ),
    (
        re.compile(
            r"\b(?:mumifikasi|memumifikasikan|memuseumkan|museum)\b.*?\b(?:mayat|jenazah)\b"
            r"|\b(?:mayat|jenazah)\b.*?\b(?:mumifikasi|memumifikasikan|memuseumkan|museum)\b"
        ),
        "memuseumkan mayat memumifikasikan penyelidikan ilmiah wajib mengubur",
    ),
    (
        re.compile(
            r"\b(?:awet|awetkan|mengawetkan|pengawetan|formalin)\b.*?\b(?:mayat|jenazah|praktikum|medis|kedokteran|penelitian)\b"
        ),
        "pengawetan jenazah kepentingan penelitian medis hifdz nafs",
    ),
    (
        re.compile(
            r"\b(?:kubur|penguburan|pemakaman)\s+massal\b"
            r"|\b(?:tsunami|gempa\s+bumi|bencana)\b.*?\b(?:jenazah|mayat|kubur|shalat\s+ghaib)\b"
        ),
        "pengurusan jenazah tajhiz janaiz darurat bencana tsunami kubur massal",
    ),
    (
        re.compile(r"\b(?:pindah|memindah|memindahkan)\s+(?:kubur|kuburan|makam|jenazah|mayat)\b|\bpindah\s+kuburan\b"),
        "memindahkan jenazah kuburan tanah suci kemaslahatan",
    ),
    (
        re.compile(r"\b(?:narkoba|narkotika|sabu|ganja|putaw|ekstasi|obat\s+bius)\b"),
        "penyalahgunaan narkotika obat bius haram",
    ),
    (
        re.compile(r"\b(?:anggur\s+obat|kolesom|arak\s+obat)\b"),
        "alkohol dalam produk minuman anggur obat kolesom arak obat",
    ),
    (
        re.compile(r"\b(?:miras|minuman\s+keras)\b"),
        "alkohol dalam produk minuman keras beralkohol haram",
    ),
    (
        re.compile(r"\b(?:parfum|kosmetik|kosmetika)\b.{0,35}\b(?:obat|petrokimia)\b.{0,35}\b(?:obat|najis)\b"),
        "hukum alkohol industri non khamr petrokimia kosmetika obat mubah tidak najis mui 11 2009",
    ),
    (
        re.compile(
            r"\bproduk\s+kosmetik\w*\b(?!.*?\bobat\b).{0,25}\b(?:alkohol|etanol)\b(?:.{0,45}\b(?:fermentasi|petrokimia|non\s*khamr)\b)?"
            r"|\b(?:khamr|alkohol|etanol|parfum|minyak\s+wangi)\b(?!.*?\bobat\b).{0,35}\b(?:kosmetik\w*|parfum|shalat|oles|semprot|fermentasi)\b"
            r"|\b(?:kosmetik\w*|parfum|minyak\s+wangi)\b(?!.*?\bobat\b).{0,30}\b(?:alkohol|etanol)\b"
        ),
        "produk kosmetika kosmetika mengoles menempel memercik menyemprot alkohol etanol bukan dari industri khamr",
    ),
    (
        re.compile(
            r"\balkohol\b(?:\s+(?:non\s*khamr|petrokimia|untuk|pada|dalam|di))?(?:\s+[a-z0-9]+){0,2}\s+"
            r"(?:parfum|kosmetik|kosmetika|petrokimia|non\s*khamr)\b"
        ),
        "alkohol industri non khamr petrokimia kosmetika obat mubah tidak najis",
    ),
    (
        re.compile(r"\b(?:bakso|bakmi|bakwan|bakpia|bakpao|sertu|mencuci\s+bekas\s+babi)\b"),
        "standardisasi fatwa halal bakso bakmi bakpao sertu mencuci bekas babi anjing",
    ),
    (
        re.compile(r"\b(?:sh[ao]lat|solat)\b.*?\b(?:bahasa\s+indonesia|terjemah|terjemahan)\b"),
        "shalat disertai terjemah bacaannya tidak sah bidah",
    ),
    (
        re.compile(r"\b(?:aborsi|(?:gugurin|menggugurkan)\s+(?:kandungan|janin))\b"),
        "aborsi pengguguran janin kandungan nafkh al ruh darurat",
    ),
    (
        re.compile(r"\bhak\s+cipta\b"),
        "hak cipta huquq maliyyah perlindungan pembajakan",
    ),
    (
        re.compile(r"\b(?:hki|hak\s+kekayaan\s+intelektual|hak\s+paten|merek)\b"),
        "perlindungan hak kekayaan intelektual hki huquq maliyyah pembajakan",
    ),
    (
        re.compile(r"\b(?:bajak|membajak)(?:\s+(?:buku|film|karya|software))?\b"),
        "hak cipta pembajakan perlindungan huquq maliyyah",
    ),
    (
        re.compile(r"\b(?:jenguk|menjenguk|rawat|merawat|bergaul|sikap)(?:\s+penderita)?\s+(?:hiv|aids|hiv/aids|odha)\b|\bodha\b"),
        "tuntunan bersikap bergaul merawat penderita hiv aids",
    ),
    (
        re.compile(r"\b(?:hiv|aids|hiv/aids)\b"),
        "penanggulangan penderita hiv aids kondom darurat",
    ),
    (
        re.compile(r"\b(?:sighat\s+)?(?:ta['’]?lik|taklik)\s+tala[kq]\b"),
        "pengucapan sighat taliq talaq upacara akad nikah",
    ),
    (
        re.compile(
            r"\b(?:pakaian|baju|seragam)\s+(?:kerja\s+)?(?:perawat|dokter|bidan|tenaga\s+medis)(?:\s+(?:perempuan|wanita|muslimah))?\b"
            r"|\b(?:perawat|dokter)\s+(?:muslimah|perempuan)\b.*?\b(?:aurat|lengan|siku)\b"
        ),
        "pakaian kerja tenaga medis perempuan aurat tangan sebatas siku",
    ),
    (
        re.compile(r"\b(?:penyakit\s+kusta|kusta|lepra)\b(?!.*?\b(?:nikah|kawin|fasakh|istri|suami)\b)"),
        "penyakit kusta bakteri bukan kutukan tuhan obat dini",
    ),
    (
        re.compile(r"\b(?:nulis|menulis|penulisan)\s+(?:al\s*)?qur['’]?an\b.*?\b(?:latin|selain\s+(?:huruf\s+)?arab)\b"),
        "penulisan al quran huruf selain arab latin tajwid",
    ),
    (
        re.compile(r"\b(?:dana\s+)?zakat\s+(?:untuk\s+|buat\s+)?beasiswa\b"),
        "pemberian zakat beasiswa pendidikan ashnaf fi sabilillah",
    ),
    (
        re.compile(r"\b(?:dana\s+)?zakat\b[^\n]{0,28}\b(?:istitsmar|investasi|bergulir)\b"),
        "penggunaan dana zakat istitsmar investasi modal bergulir fauriyah",
    ),
    (
        re.compile(r"\b(?:dana\s+)?zakat\b[^\n]{0,28}\b(?:modal\s+usaha|produktif|tasaruf|tasharuf|mentasharufkan)\b"),
        "dana zakat fakir miskin bersifat produktif sabilillah maslahah ammah tasaruf",
    ),
    (
        re.compile(r"\baudit\b.*?\b(?:pemotongan|penyembelihan|stunning)\b(?:\s+\d+\s*volt)?\b"),
        "pedoman pelaporan hasil audit pemotongan hewan laporan tertulis stunning 40 volt",
    ),
    (
        re.compile(
            r"\b(?:potong|sembelih|pemotongan|penyembelihan)\s+(?:hewan|sapi|ayam|ternak)\b.*?\b(?:mesin|mekanis|pemingsanan|stunning|rph)\b"
        ),
        "penyembelihan hewan mekanis pemingsanan ihsan halal rph",
    ),
    (
        re.compile(r"\b(?:sapi|daging|hewan)\s+(?:gelonggong|gelonggongan|penggelonggongan)\b"),
        "penggelonggongan hewan standar sertifikasi penyembelihan halal rph",
    ),
    (
        re.compile(r"\b(?:narapidana|napi|tahanan|penjara)\b.*?\b(?:haji|badal\s+haji|menghajikan)\b"),
        "ibadah haji bagi narapidana istithaah biaya membiayai orang menghajikan",
    ),
    (
        re.compile(r"\b(?:vasektomi|vasectomi|tubektomi|tubectomi|sterilisasi\s+kb|kb\s+permanen)\b"),
        "vasectomi tubectomi vasektomi tubektomi pemandulan keluarga berencana haram",
    ),
    (
        re.compile(r"\b(?:natalan|perayaan\s+natal|upacara\s+natal|ikut\s+natal(?:an)?)\b"),
        "mengikuti upacara perayaan natal bersama haram syubhat",
    ),
    (
        re.compile(r"\b(?:bias\s+(?:jender|gender)|kesetaraan\s+(?:jender|gender))\b"),
        "bias jender memahami ajaran islam",
    ),
    (
        re.compile(r"\b(?:gusur|penggusuran|pencabutan\s+hak\s+milik|pembebasan\s+lahan)\b"),
        "pencabutan hak milik pribadi kepentingan umum musyawarah ganti rugi tsamanul mitsli",
    ),
    (
        re.compile(r"\bplasenta\b.{0,25}\b(?:hewan|sapi|kambing|ternak|halal)\b(?=.*?\b(?:kosmetik\w*|luar)\b)"),
        "plasenta hewan halal untuk bahan kosmetik luar dan obat luar",
    ),
    (
        re.compile(r"\bplasenta\b.{0,25}\b(?:hewan|sapi|kambing|ternak|halal)\b(?!.*?\b(?:kosmetik\w*|luar)\b)"),
        "penggunaan plasenta hewan halal untuk bahan obat kepentingan konsumtif",
    ),
    (
        re.compile(r"\b(?:ari\s*ari|air\s+seni|urin|organ\s+tubuh)\b.*?\b(?:obat|kosmetik|kosmetika|kecantikan)\b|\bplasenta\b(?!.*?\bhewan\b).*?\b(?:obat|kosmetik|kosmetika|kecantikan)\b"),
        "penggunaan organ tubuh ariari air seni manusia obat kosmetika",
    ),
    (
        re.compile(r"\bmakanan(?:\s+minuman)?\b.*?\b(?:syubhat|diragukan|kecampur|bercampur)\b.*?\b(?:barang\s+haram|najis)\b(?:\s+uji\s+lab)?"),
        "makanan minuman bercampur barang haram najis diragukan laboratorium",
    ),
    (
        re.compile(r"\b(?:hidup\s+sederhana|(?:gak|tidak|larangan)\s+(?:hidup\s+)?(?:boros|mewah|pamer\s+mewah))\b"),
        "anjuran pola hidup sederhana melarang hidup mewah berlebih",
    ),
    (
        re.compile(
            r"\bnikah\s+(?:siri|sirri|di\s+bawah\s+tangan|bawah\s+tangan)"
            r"(?:\s+(?:di\s+)?bawah\s+tangan)?"
            r"(?:\s+(?:tidak|gak|ga|belum|blm|tanpa)\s+(?:di)?catat(?:\s+(?:di\s+)?(?:kua|resmi|negara))?)?\b"
        ),
        "nikah di bawah tangan pencatatan resmi madharrat",
    ),
    (
        re.compile(r"\b(?:kpr\s+bank(?:\s+konvensional)?|bank\s+konvensional|bunga\s+(?:bank|pinjaman|tabungan|deposito))\b"),
        "bunga interest faidah riba nasiah haram lembaga keuangan konvensional",
    ),
    (
        re.compile(r"\b(?:kantong|kantung)\s+stoma\b|\bstoma(?:\s+bag)?\b"),
        "shalat penyandang stoma ostomate kantung stoma daim al hadats",
    ),
    (
        re.compile(r"\bmabit\s+(?:di\s+)?mina\b"),
        "kewajiban mabit mina ibadah haji udzur",
    ),
    (
        re.compile(r"\b(?:muzdalifah|mabit\s+(?:di\s+)?muzdalifah)\b"),
        "kewajiban mabit muzdalifah wukuf arafah haji",
    ),
    (
        re.compile(r"\bmath?la\b"),
        "penetapan awal ramadhan syawal idul fitri dzulhijjah idul adha mathla",
    ),
    # --- Bagian 3A & 3B disambiguation + Fatwa MUI 2010-2023 topic normalization ---
    (
        re.compile(r"\btanah\s+warisan\b.{0,30}\b(?:sempit|dibagi|dikelola|bersama|bareng)\b"),
        "pendayagunaan tanah warisan relatif sempit tidak dipecah koperatif dijual",
    ),
    (
        re.compile(r"\b(?:sertifikasi\s+produk\s+)?lppom\s+mui\b|\blp[\s-]*pom(?:\s+mui)?\b"),
        "lp pom mui penetapan beberapa produk halal audit lppom",
    ),
    (
        re.compile(r"\b(?:ikan|pangan|makanan|pengawet)\b.{0,25}\bformalin\b|\bformalin\b.{0,25}\b(?:ikan|pangan|makanan|pengawet)\b"),
        "penyalahgunaan formalin bahan berbahaya pengolahan ikan",
    ),
    (
        re.compile(r"\b(?:cuka|vinegar)\b.{0,25}\b(?:khamr|apel|anggur|halal)\b"),
        "vinegar cuka berasal khamr halal produk makanan minuman alkohol etanol",
    ),
    (
        re.compile(r"\b(?:bir|minuman)\s+0\s*(?:persen|%)\b|\b0\s*(?:persen|%)\s+alkohol\b"),
        "produk makanan minuman mengandung alkohol etanol kadar 0 5 persen khamr",
    ),
    (
        re.compile(r"\b(?:obat\s+(?:batuk|sirup)|obat)\b(?!.*?\bkosmetik\w*\b).{0,25}\b(?:alkohol|etanol)\b"),
        "penggunaan alkohol etanol untuk bahan obat dosis aman",
    ),
    (
        re.compile(
            r"\bmemutus\s+(?:4|empat)\s+saluran\b"
            r"|\b(?:sembelih|penyembelihan)\b.{0,30}\bmenggunakan\s+mesin\b"
        ),
        "hukum standar sertifikasi halal penyembelihan hewan dengan menggunakan mesin memutus empat saluran hulqum mari wadajain",
    ),
    (
        re.compile(r"\b(?:jumat(?:an)?|shalat\s+jumat|kegiatan\s+keagamaan)\b.{0,30}\b(?:jalan\s+raya|lapangan|demo|unjuk\s+rasa|selain\s+masjid)\b"),
        "pelaksanaan shalat jumat dzikir kegiatan keagamaan tempat selain masjid unjuk rasa",
    ),
    (
        re.compile(r"\b(?:boikot|bantu|dukungan)\b.{0,25}\b(?:israel|palestina)\b|\bboikot\s+israel\b"),
        "hukum dukungan terhadap perjuangan kemerdekaan palestina agresi israel",
    ),
    (
        re.compile(r"\blen?dir\s+bekicot\b|\bbekicot\b.{0,25}\b(?:skincare|kosmetik\w*|obat\s+luar|non\s*pangan)\b"),
        "pemanfaatan bekicot untuk kepentingan non pangan obat dan kosmetika luar",
    ),
    (
        re.compile(r"\bwet\s+cleaning\b"),
        "penyucian tathhir menggunakan cara wet cleaning pakaian najis",
    ),
    (
        re.compile(r"\bdry\s+cleaning\b"),
        "penyucian tathhir menggunakan cara dry cleaning cuci kering garmen",
    ),
    (
        re.compile(r"\b(?:lele|ternak|ikan)\b.{0,25}\b(?:pakan|makan)\s+(?:najis|kotoran|babi)\b|\bjallalah\b"),
        "hukum hewan ternak jallalah diberi pakan dari barang najis campuran babi",
    ),
    (
        re.compile(
            r"\b(?:partikel\s+emas|kandungan\s+emas|emas\s+24k?)\b.{0,25}\b(?:kosmetik\w*|skincare|laki|cowo\w*)\b"
            r"|\b(?:skincare|kosmetik\w*)\s+(?:cowo\w*|laki)\b.{0,20}\bemas\b"
        ),
        "penggunaan partikel emas dalam produk kosmetika bagi laki laki",
    ),
    (
        re.compile(r"\b(?:nakes|tenaga\s+kesehatan|dokter|perawat)\b.{0,25}\b(?:apd|hazmat)\b|\bapd\s+shalat\b"),
        "pedoman kaifiat shalat tenaga kesehatan memakai alat pelindung diri apd pasien covid 19",
    ),
    (
        re.compile(r"\b(?:karhutla|bakar\s+hutan|pembakaran\s+hutan|buka\s+lahan|lahan\s+sawit)\b"),
        "hukum pembakaran hutan dan lahan serta pengendaliannya haram",
    ),
    (
        re.compile(r"\b(?:nyantol|mencuri|curi)\b.{0,25}\b(?:listrik|meteran|pln|watt)\b"),
        "hukum pencurian energi listrik ilegal menambah watt haram",
    ),
    (
        re.compile(r"\b(?:kutek|nail\s+polish|tinta\s+pemilu)\b|(?<!termasuk )\bcat\s+kuku\b"),
        "standar sertifikasi halal kosmetika tidak tembus air waterproof wudhu",
    ),
    (
        re.compile(r"\b(?:hina|menghina|kafirkan|mengkafirkan)\s+sahabat\b"),
        "hukum menghina dan mengkafirkan sahabat nabi muhammad saw",
    ),
    (
        re.compile(r"\b(?:pilot|pramugari|penerbang)\b.{0,25}\b(?:puasa|terbang|musafir)\b"),
        "puasa ramadhan bagi penerbang pilot rukhshah safar",
    ),
    (
        re.compile(
            r"\b(?:saf|shaf|sholat|shalat)\b.{0,25}\b(?:jarak\s+jauh|renggang|perenggangan|masker)\b.{0,25}\b(?:pandemi|wabah|covid|jumat|berjamaah)\b"
            r"|\bperenggangan\s+saf\b"
        ),
        "penyelenggaraan shalat jumat dan jamaah perenggangan saf memakai masker cegah covid 19",
    ),
    (
        re.compile(r"\b(?:op[lr]as(?:i)?\s+plastik|oplas)\b"),
        "bedah plastik rekonstruksi estetika kecantikan mengubah ciptaan",
    ),
    (
        re.compile(r"\b(?:atribut\s+(?:natal|keagamaan\s+non\s*muslim)|topi\s+santa|baju\s+natal)\b"),
        "hukum menggunakan atribut keagamaan non muslim memaksa karyawan muslim",
    ),
    (
        re.compile(r"\b(?:nama\s+makanan|merek|kemasan)\b.{0,35}\b(?:pocong|iblis|setan|kekufuran|erotis|porno)\b"),
        "penggunaan nama bentuk dan kemasan produk kekufuran erotis tidak dapat disertifikasi halal",
    ),
    (
        re.compile(r"\b(?:tes\s+swab|swab|pcr|colok\s+hidung)\b"),
        "hukum tes swab nasofaring orofaring untuk deteksi covid 19 saat berpuasa",
    ),
    (
        re.compile(r"\b(?:shalat\s+jumat|jumat)\b.{0,25}\b(?:virtual|online|live\s+streaming|zoom)\b|\bjumat\s+virtual\b"),
        "hukum penyelenggaraan shalat jumat secara virtual tidak sah",
    ),
    (
        re.compile(r"\b(?:maggot|bsf|hermetia\s+illucens|lalat\s+tentara\s+hitam)\b"),
        "larva lalat tentara hitam hermetia illucens black soldier fly hasyarat pakan hewan",
    ),
    (
        re.compile(r"\b(?:dana\s+talangan|utang|kredit)\b.{0,25}\b(?:haji|daftar\s+haji|setoran\s+awal)\b|\butang\s+haji\b"),
        "pembayaran setoran awal haji dengan utang dan pembiayaan porsi haji",
    ),
    (
        re.compile(r"\b(?:karmin|cochineal)\b"),
        "pewarna makanan dan minuman dari serangga cochineal halal",
    ),
    (
        re.compile(r"\blgbt\b"),
        "lesbian gay sodomi dan pencabulan haram",
    ),
    (
        re.compile(r"\blihat\s+mushaf\b|\bbaca\s+quran\b.{0,20}\bmushaf\b"),
        "hukum melihat mushaf saat shalat tidak membatalkan",
    ),
    (
        re.compile(r"\btunda\s+haji\b|\bmenunda\b.{0,20}\bhaji\b"),
        "penundaan pendaftaran haji bagi yang sudah mampu istithaah",
    ),
    (
        re.compile(r"\bmushaf\s+rusak\b|\bal\s*quran\s+sobek\b"),
        "penanganan mushaf al quran yang rusak dan tidak layak guna",
    ),
    (
        re.compile(r"\bkhatib\s+wanita\b|\bwanita\s+jadi\s+khatib\b"),
        "hukum wanita menjadi khatib dalam rangkaian shalat jumat",
    ),
    (
        re.compile(r"\btajil\s+zakat\b|\bzakat\s+awal\s+ramadhan\b"),
        "keputusan dewan pimpinan panduan ibadah ramadhan masker shalat tajil zakat kep 38",
    ),
    (
        re.compile(r"\bkornet\s+kurban\b|\brendang\s+kurban\b"),
        "pengawetan dan pendistribusian daging kurban dalam bentuk olahan kornet rendang",
    ),
    (
        re.compile(r"\btanam\s+benang\b"),
        "tanam benang untuk kecantikan perawatan wajah",
    ),
    (
        re.compile(r"\bfiller\b"),
        "filler untuk kecantikan perawatan wajah",
    ),
    (
        re.compile(r"\bbotox\b"),
        "suntik botox kecantikan perawatan wajah",
    ),
    (
        re.compile(r"\bstem\s*cell\b|\bsel\s+punca\b"),
        "stem cell sel punca untuk tujuan pengobatan",
    ),
]

# Query-only WA/chat abbreviations and informal word aliases (never applied during corpus indexing).
QUERY_ABBREVIATION_MAP: Dict[str, str] = {
    "rkun": "rukun",
    "rkn": "rukun",
    "syrt": "syarat",
    "syrat": "syarat",
    "btl": "batal",
    "wdu": "wudhu",
    "wdhu": "wudhu",
    "shlt": "shalat",
    "slt": "shalat",
    "sbh": "subuh",
    "tymm": "tayamum",
    "tymum": "tayamum",
    "mndi": "mandi",
    "wjb": "wajib",
    "jnis": "jenis",
    "jns": "jenis",
    "njs": "najis",
    "qsr": "qashar",
    "msfir": "musafir",
    "msfr": "musafir",
    "zkt": "zakat",
    "ftrh": "fitrah",
    "mcam2": "macam",
    "mcm2": "macam",
    "macam2": "macam",
    "islm": "islam",
    "imn": "iman",
    "tnda": "tanda",
    "bligh": "baligh",
    "blig": "baligh",
    "istnja": "istinja",
    "btu": "batu",
    "lrngan": "larangan",
    "jnub": "junub",
    "msa": "masa",
    "nifs": "nifas",
    "uzr": "uzur",
    "hdas": "hadas",
    "bts": "batasan",
    "tkbiratul": "takbir",
    "tkbir": "takbir",
    "tkbr": "takbir",
    "ihrm": "ihram",
    "ftihah": "fatihah",
    "snnah": "sunnah",
    "snh": "sunnah",
    "sbb": "sebab",
    "sjud": "sujud",
    "sjd": "sujud",
    "shwi": "sahwi",
    "wktu": "waktu",
    "wkt": "waktu",
    "hram": "haram",
    "hrm": "haram",
    "mkmum": "makmum",
    "imm": "imam",
    "jmak": "jamak",
    "jmk": "jamak",
    "tqdim": "taqdim",
    "tkhir": "takhir",
    "jmt": "jumat",
    "kwjbn": "kewajiban",
    "thdp": "terhadap",
    "jnzh": "jenazah",
    "jnzah": "jenazah",
    "hrta": "harta",
    "psa": "puasa",
    "rmdhn": "ramadhan",
    "rmdn": "ramadhan",
    "qdha": "qadha",
    "fdyah": "fidyah",
    "tlwh": "tilawah",
    "sykur": "syukur",
    "khyr": "khiyar",
    "mjlis": "majelis",
    "rba": "riba",
    "fdl": "fadhl",
    "nsiah": "nasiah",
    "akd": "akad",
    "slm": "salam",
    "psnan": "pesanan",
    "qrdh": "qardh",
    "qrd": "qardh",
    "utng": "utang",
    "htng": "utang",
    "gde": "gadai",
    "gadai": "rahn",
    "brg": "barang",
    "syriah": "syariah",
    "swa": "sewa",
    "sewa": "ijarah",
    "ijrh": "ijarah",
    "krj": "kerja",
    "sma": "sama",
    "syrkh": "syirkah",
    "bgi": "bagi",
    "hsil": "hasil",
    "mdrbh": "mudharabah",
    "wklh": "wakalah",
    "alhin": "pengalihan",
    "alihin": "pengalihan",
    "hwlh": "hiwalah",
    "pnjm": "pinjam",
    "minjem": "pinjam",
    "pinjem": "pinjam",
    "aryh": "ariyah",
    "ttp": "titip",
    "nitip": "titip",
    "wdih": "wadiah",
    "hnf": "hanafi",
    "hnfi": "hanafi",
    "mlk": "maliki",
    "mlki": "maliki",
    "hnbl": "hanbali",
    "hnbli": "hanbali",
    "syf": "syafii",
    "syfi": "syafii",
    "syfii": "syafii",
    "jmaah": "berjamaah",
    "bsmalah": "basmalah",
    "ftwa": "fatwa",
    "uag": "uang",
    "elktrnk": "elektronik",
    "prfsi": "profesi",
    "gji": "gaji",
    "bkn": "bukan",
    "tnpa": "tanpa",
    "sntuh": "sentuhan",
    "bersihin": "suci",
    "bersihinnya": "suci",
    "nyucinya": "suci",
    "ngapain": "wajib",
    "diapain": "kewajiban",
    "luwk": "luwak",
    "balikin": "kembali",
    "duit": "uang",
    "btlin": "batal",
    "batalin": "batal",
    "pmbtl": "pembatal",
    "pmbtln": "pembatal",
    "dsmk": "samak",
    "smk": "samak",
    "dhi": "dahi",
    "ktutup": "tertutup",
    "ketutup": "tertutup",
    "pcki": "peci",
    "pci": "peci",
    "mkna": "mukena",
    "sjd": "sujud",
    "tsyhd": "tasyahud",
    "thyt": "tasyahud",
    "tsydid": "tasydid",
    "bngkr": "bongkar",
    "kbur": "kuburan",
    "kbrn": "kuburan",
    "lk2": "laki",
    "lki": "laki",
    "prmpn": "perempuan",
    "prmpuan": "perempuan",
    "anggt": "anggota",
    "haiat": "haiat",
    "hiat": "haiat",
    "kfrt": "kafarat",
    # Fathul Qorib Jilid 1 abbreviations
    "bjna": "bejana",
    "ems": "emas",
    "prk": "perak",
    "lrngn": "larangan",
    "hji": "haji",
    "jbirah": "jabirah",
    "jbrh": "jabirah",
    "prbn": "perban",
    "hjn": "hujan",
    "dlmm": "dalam",
    "prjlnn": "perjalanan",
    "grhn": "gerhana",
    "tklid": "taqlid",
    "ukrn": "ukuran",
    "qshr": "qashar",
    "org": "orang",
    "khtbh": "khutbah",
    # Fathul Qorib Jilid 2 abbreviations
    "hkum": "hukum",
    "wkf": "wakaf",
    "bgs": "bagus",
    "hbh": "hibah",
    "dtrik": "ditarik",
    "tmuan": "temuan",
    "lqth": "luqathah",
    "bgn": "bagian",
    "wrs": "waris",
    "frd": "faraid",
    "wsiat": "wasiat",
    "mx": "maksimal",
    "nkh": "nikah",
    "wli": "wali",
    "sksi": "saksi",
    "wnta": "wanita",
    "dnkhi": "dinikahi",
    "tlk": "talak",
    "rjk": "rujuk",
    "khlu": "khulu",
    "idh": "iddah",
    "crai": "cerai",
    "wft": "wafat",
    "akqh": "aqiqah",
    "kmbng": "kambing",
    "smph": "sumpah",
    "qdhi": "qadhi",
    "hkm": "hakim",
    "ccat": "cacat",
    "fsakh": "fasakh",
    "mbuk": "mabuk",
    "dpksa": "dipaksa",
    "mrtd": "murtad",
    "mngglkn": "meninggalkan",
    "klit": "kulit",
    "uph": "upah",
    "jgl": "jagal",
    "ndzr": "nadzar",
    "ljj": "lajjaj",
    "mkst": "maksiat",
    "mlhrkn": "melahirkan",
    "dyt": "diyat",
    "qshsh": "qishash",
    "grh": "ghurrah",
    "jld": "jilid",
    # Fatwa MUI Bagian 3A abbreviations & awam vocabulary
    "sdsb": "sumbangan dana sosial berhadiah",
    "tpo": "penggalian dana olahraga kupon",
    "hki": "hak kekayaan intelektual",
    "tkw": "pengiriman tenaga kerja wanita tkw luar negeri",
    "opv": "vaksin polio oral opv",
    "ipv": "vaksin polio khusus ipv",
    "bmi": "bank muamalat indonesia",
    "sabu": "narkotika",
    "ganja": "narkotika",
    "bokep": "pornografi",
    "dukun": "perdukunan",
    "zodiak": "peramalan",
    "ramalan": "peramalan",
    "miras": "beralkohol",
    "arak": "beralkohol",
    "kolesom": "beralkohol",
    "bajak": "pembajakan",
    "paten": "hak kekayaan intelektual",
    "merek": "hak kekayaan intelektual",
    "odha": "hiv aids",
    "jenguk": "bersikap",
    "rawat": "merawat",
    "natalan": "natal bersama",
    "gusur": "pencabutan hak milik",
    "penggusuran": "pencabutan hak milik",
    "kpr": "bunga riba bank",
    "micin": "penyedap rasa msg ajinomoto",
    "ajinomoto": "penyedap rasa msg ajinomoto",
    "swike": "kodok",
    "dokter": "tenaga medis",
    "perawat": "tenaga medis",
    "urin": "air seni",
    "tsunami": "darurat bencana",
    "mumifikasi": "memumifikasikan mayat",
    "museum": "memuseumkan mayat",
    "ldii": "islam jamaah darul hadits",
    "bencong": "waria",
    "pelicin": "risywah suap",
    "gratif": "hadiah pejabat",
    "gratifikasi": "hadiah pejabat",
    "stoma": "stoma ostomate",
    "kantong": "kantung",
    "kua": "resmi",
    "dicatat": "pencatatan",
    "kecampur": "bercampur",
    "syubhat": "diragukan",
    "persen": "kadar",
    "bir": "minuman beralkohol khamr",
    "skincare": "kosmetika perawatan",
    "laundry": "penyucian pakaian",
    "pmk": "penyakit mulut kuku",
    "hazmat": "alat pelindung diri apd",
    "nakes": "tenaga kesehatan",
    "daring": "virtual",
    "streaming": "virtual",
}


def normalize_fiqh_text(text: str) -> str:
    """Normalize Indonesian fiqih spelling variants safe for both corpus indexing and queries."""
    cleaned = text.lower().replace("'", "").replace("’", "")
    tokens = re.findall(r"[a-z0-9]+", cleaned)
    mapped = [FIQH_CANONICAL_MAP.get(tok, tok) for tok in tokens]
    return " ".join(mapped)


def expand_query_colloquialisms(query: str) -> str:
    """Expand everyday Indonesian idioms, slang, and WA abbreviations strictly on user queries."""
    cleaned = query.lower().replace("'", "").replace("’", "")
    for pattern, replacement in QUERY_PHRASE_RULES:
        cleaned = pattern.sub(f" {replacement} ", cleaned)
    tokens = re.findall(r"[a-z0-9]+", cleaned)
    mapped = [
        QUERY_ABBREVIATION_MAP.get(tok, FIQH_CANONICAL_MAP.get(tok, tok))
        for tok in tokens
    ]
    return " ".join(mapped)


def tokenize_indonesian(text: str) -> List[str]:
    """Lowercase alphanumeric tokenization for corpus indexing and normalized retrieval."""
    normalized = normalize_fiqh_text(text)
    raw_tokens = normalized.split()
    filtered = [tok for tok in raw_tokens if len(tok) > 1 and tok not in INDONESIAN_STOPWORDS]
    return filtered if filtered else raw_tokens


def tokenize_query(query: str) -> List[str]:
    """Expand user-side idioms/abbreviations and strip conversational Indonesian stopwords."""
    expanded = expand_query_colloquialisms(query)
    raw_tokens = expanded.split()
    filtered = [tok for tok in raw_tokens if len(tok) > 1 and tok not in INDONESIAN_STOPWORDS]
    return filtered if filtered else raw_tokens


def _damerau_levenshtein(a: str, b: str) -> int:
    """Optimal string alignment distance handling insertions, deletions, subs, & adjacent swaps."""
    la, lb = len(a), len(b)
    if a == b:
        return 0
    if la == 0:
        return lb
    if lb == 0:
        return la
    dp = [[0] * (lb + 1) for _ in range(la + 1)]
    for i in range(la + 1):
        dp[i][0] = i
    for j in range(lb + 1):
        dp[0][j] = j
    for i in range(1, la + 1):
        for j in range(1, lb + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            best = min(
                dp[i - 1][j] + 1,
                dp[i][j - 1] + 1,
                dp[i - 1][j - 1] + cost,
            )
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                best = min(best, dp[i - 2][j - 2] + 1)
            dp[i][j] = best
    return dp[la][lb]


# Short vowel-minimal or uncurated tokens that must NEVER be overwritten into unrelated corpus words.
PROTECTED_DOMAIN_TOKENS: Set[str] = {
    "tindik", "tindak", "pacar", "pacaran", "kalung", "gelang", "anting",
    "begel", "cincin", "tato", "rokok", "vape", "tembakau", "mimpi",
    "sembelih", "kodok", "kepiting", "waria", "nikah", "talak", "kurban",
    "stoma", "bakso", "bakmi", "bakpao", "sertu", "sabu", "ganja", "miras",
    "dukun", "zodiak", "bajak", "gusur", "kuis", "undian",
}


class QueryCorrector:
    """Corpus-vocabulary stemmer, consonant-skeleton matcher, and bounded typo corrector."""

    def __init__(self, vocab_freq: Counter[str]) -> None:
        self.vocab_freq: Counter[str] = Counter(
            {
                tok: freq
                for tok, freq in vocab_freq.items()
                if len(tok) >= 4 and not tok.isdigit() and tok not in INDONESIAN_STOPWORDS
            }
        )
        self._by_initial: Dict[str, List[str]] = {}
        self._by_skeleton: Dict[Tuple[str, str], List[str]] = {}
        for tok in self.vocab_freq:
            ch = tok[0]
            self._by_initial.setdefault(ch, []).append(tok)
            skel = re.sub(r"[aiueo]", "", tok)
            if len(skel) >= 3:
                self._by_skeleton.setdefault((ch, skel), []).append(tok)

    def _try_affix_recovery(self, tok: str) -> str | None:
        # 1. Enclitic suffix stripping (-nya, -kah, -lah, -ku, -mu)
        for suf in ("nya", "kah", "lah", "ku", "mu"):
            if tok.endswith(suf) and len(tok) - len(suf) >= 3:
                stem = tok[: -len(suf)]
                mapped = QUERY_ABBREVIATION_MAP.get(stem, FIQH_CANONICAL_MAP.get(stem, stem))
                if mapped in self.vocab_freq:
                    return mapped
        # 2. Indonesian prefix + nasal assimilation recovery (e.g., menyembelih -> sembelih)
        nasal_rules = (
            ("meny", "s"),
            ("peny", "s"),
            ("meng", "k"),
            ("peng", "k"),
            ("mem", "p"),
            ("pem", "p"),
            ("men", "t"),
            ("pen", "t"),
        )
        for pref, root_ch in nasal_rules:
            if tok.startswith(pref) and len(tok) - len(pref) >= 3:
                cand = root_ch + tok[len(pref) :]
                mapped = QUERY_ABBREVIATION_MAP.get(cand, FIQH_CANONICAL_MAP.get(cand, cand))
                if mapped in self.vocab_freq:
                    return mapped
        # 3. Direct Indonesian prefix stripping (only if stem >= 4 exists in corpus or canonical map)
        for pref in ("ber", "ter", "meng", "men", "mem", "me", "peng", "pen", "pem", "pe", "di", "ke"):
            if tok.startswith(pref) and len(tok) - len(pref) >= 4:
                stem = tok[len(pref) :]
                mapped = QUERY_ABBREVIATION_MAP.get(stem, FIQH_CANONICAL_MAP.get(stem, stem))
                if mapped in self.vocab_freq:
                    return mapped
        return None

    def _recover_token(self, tok: str) -> str | None:
        if (
            len(tok) < 4
            or tok.isdigit()
            or tok in self.vocab_freq
            or tok in INDONESIAN_STOPWORDS
            or tok in PROTECTED_DOMAIN_TOKENS
        ):
            return None

        affix_hit = self._try_affix_recovery(tok)
        if affix_hit:
            return affix_hit

        ch = tok[0]
        # 2. Consonant-skeleton recovery strictly for vowel-dropped chat abbreviations (e.g., jnzh->jenazah)
        vowels = sum(1 for c in tok if c in "aiueo")
        vowel_ratio = vowels / max(len(tok), 1)
        skel = re.sub(r"[aiueo]", "", tok)
        if len(skel) >= 4 and vowel_ratio <= 0.25:
            skel_cands = [
                cand
                for cand in self._by_skeleton.get((ch, skel), [])
                if abs(len(tok) - len(cand)) <= 4 and cand not in PROTECTED_DOMAIN_TOKENS
            ]
            if skel_cands:
                return max(skel_cands, key=lambda c: self.vocab_freq[c])

        # 3. Single-typo Damerau-Levenshtein on domain words >= 7 chars (ratio >= 0.84)
        #    so non-domain OOD terms like 'daging'/'persamaan'/'pencatatan'/'tindik' never mutate.
        if len(tok) < 7:
            return None
        best_cand: str | None = None
        best_rank: Tuple[int, int] = (999, -1)
        for cand in self._by_initial.get(ch, []):
            if len(cand) < 7 or abs(len(tok) - len(cand)) > 1:
                continue
            dist = _damerau_levenshtein(tok, cand)
            if dist > 1:
                continue
            if SequenceMatcher(None, tok, cand).ratio() < 0.84:
                continue
            rank = (dist, -self.vocab_freq[cand])
            if rank < best_rank:
                best_rank = rank
                best_cand = cand
        return best_cand

    def correct_tokens(self, tokens: List[str]) -> Tuple[List[str], Dict[str, str]]:
        """Recover inflected/typo tokens against indexed corpus vocabulary without mutating OOD terms."""
        corrected: List[str] = []
        changes: Dict[str, str] = {}
        for tok in tokens:
            rep = self._recover_token(tok)
            if rep and rep != tok:
                corrected.append(rep)
                changes[tok] = rep
            else:
                corrected.append(tok)
        return corrected, changes
