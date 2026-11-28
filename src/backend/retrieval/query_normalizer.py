"""Indonesian fiqih query normalization, slang/colloquial mapping, and bounded typo recovery."""

from __future__ import annotations

import re
from collections import Counter
from difflib import SequenceMatcher
from typing import Dict, List, Set, Tuple

# Formal + colloquial/chat Indonesian fillers filtered during retrieval tokenization.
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
    "kasih", "tau", "tahu", "info", "infonya", "pke", "pake", "pakai", "memakai",
    "menggunakan", "gunakan", "bikin", "buat", "membuat", "jd", "jdi", "jadi", "trs", "trus", "terus",
    "sdh", "udh", "udah", "blm", "lom", "lg", "lagi", "stlh", "sblm", "tp", "tpi", "jg",
    "jga", "lwt", "via", "kyk", "kaya", "kayak", "kya", "misal", "misalnya", "contoh",
    "contohnya", "bbrp", "brp", "berapa", "bener", "benar", "terjadi", "melakukan",
    "lakukan", "mengerjakan", "kerjakan", "kena", "terkena", "ga", "gak", "nggak", "gk",
    "tdk",
}

FRAMING_META_TOKENS: Set[str] = {
    "kitab", "safinatun", "najah", "matan", "ghayah", "taqrib", "fathul", "qarib",
    "minhajut", "thalibin", "abu", "syuja", "mughni", "hidayah", "mudawwanah", "majmu",
    "mazhab", "syafii", "hanafi", "maliki", "hanbali", "fatwa", "mui", "dsn",
    "ijtima", "ulama", "fikih", "fiqih", "bab", "fasal", "ketentuan", "pandangan",
    "pendapat", "islam", "islami", "tahun", "nomor", "no", "2001", "2002", "2003",
    "2017", "2018", "2021", "nawawi", "salim", "imam", "syaikh", "kasyifatus", "saja",
}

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
    "junub": "mandi",
    "janabah": "mandi",
    "ghusl": "mandi",
    "balig": "baligh",
    # Core legal modifiers / abbreviations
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
    # Human & social nouns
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
    # Prayer, Fasting, Zakat, Death chapters
    "fatikhah": "fatihah",
    "alfatihah": "fatihah",
    "sahui": "sahwi",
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
    # Mazhabs & Scholars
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
    "hanafiyah": "hanafi",
    "hnfi": "hanafi",
    "malikiyah": "maliki",
    "mlki": "maliki",
    "hanabilah": "hanbali",
    "hambali": "hanbali",
    "hnbli": "hanbali",
    # Muamalah & Digital Economy
    "khiar": "khiyar",
    "qard": "qardh",
    "utang": "qardh",
    "hutang": "qardh",
    "pinjaman": "qardh",
    "muatah": "muathah",
    "gadai": "rahn",
    "sewa": "ijarah",
    "menyewa": "ijarah",
    "titipan": "wadiah",
    "menitipkan": "wadiah",
    "pinjam": "ariyah",
    "olshop": "online",
    "ecommerce": "online",
    "marketplace": "online",
    "shopee": "online",
    "tokped": "online",
    "kripto": "cryptocurrency",
    "crypto": "cryptocurrency",
    "bitcoin": "cryptocurrency",
    "btc": "cryptocurrency",
    "pinjol": "fintech",
    "emoney": "elektronik",
    "ewallet": "elektronik",
    "profesi": "penghasilan",
    "gaji": "penghasilan",
    "asuransi": "asuransi",
    "hoax": "hoaks",
    "gibah": "ghibah",
    "tabayun": "tabayyun",
}


def normalize_fiqh_text(text: str) -> str:
    """Normalize Indonesian fiqih spelling, chat slang, and orthographic variants."""
    cleaned = text.lower().replace("'", "").replace("’", "")
    tokens = re.findall(r"[a-z0-9]+", cleaned)
    mapped = [FIQH_CANONICAL_MAP.get(tok, tok) for tok in tokens]
    return " ".join(mapped)


def tokenize_indonesian(text: str) -> List[str]:
    """Lowercase alphanumeric tokenization with fiqih canonicalization & stopword filtering."""
    normalized = normalize_fiqh_text(text)
    raw_tokens = normalized.split()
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
                mapped = FIQH_CANONICAL_MAP.get(stem, stem)
                if mapped in self.vocab_freq:
                    return mapped
        # 2. Indonesian prefix stripping (only if stem >= 4 exists in corpus or canonical map)
        for pref in ("ber", "ter", "men", "mem", "me", "di", "ke"):
            if tok.startswith(pref) and len(tok) - len(pref) >= 4:
                stem = tok[len(pref) :]
                mapped = FIQH_CANONICAL_MAP.get(stem, stem)
                if mapped in self.vocab_freq:
                    return mapped
        return None

    def _recover_token(self, tok: str) -> str | None:
        if len(tok) < 4 or tok.isdigit() or tok in self.vocab_freq or tok in INDONESIAN_STOPWORDS:
            return None

        affix_hit = self._try_affix_recovery(tok)
        if affix_hit:
            return affix_hit

        ch = tok[0]
        # 2. Consonant-skeleton recovery (only for >=4 consonant skeletons like jnzh->jenazah)
        skel = re.sub(r"[aiueo]", "", tok)
        if len(skel) >= 4:
            skel_cands = [
                cand
                for cand in self._by_skeleton.get((ch, skel), [])
                if abs(len(tok) - len(cand)) <= 3
            ]
            if skel_cands:
                return max(skel_cands, key=lambda c: self.vocab_freq[c])

        # 3. Bounded Damerau-Levenshtein recovery (only on longer domain words >= 7 chars
        #    so common 4-6 letter Indonesian words like 'nasi'/'saham'/'daging' never collide)
        if len(tok) < 7:
            return None
        max_dist = 1 if len(tok) <= 8 else 2
        best_cand: str | None = None
        best_rank: Tuple[int, int] = (999, -1)  # minimize dist, maximize -freq
        for cand in self._by_initial.get(ch, []):
            if len(cand) < 7 or abs(len(tok) - len(cand)) > 2:
                continue
            dist = _damerau_levenshtein(tok, cand)
            if dist > max_dist:
                continue
            if SequenceMatcher(None, tok, cand).ratio() < 0.80:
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
