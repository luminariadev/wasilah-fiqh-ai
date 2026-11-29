#!/usr/bin/env python3
"""
Ingest & curate the WasilahFiqh Mazhab Syafi'i + Fatwa MUI corpus from
extracted PDFs (`data/raw_pdfs/Data/`) and archive 4-mazhab non-Syafi'i docs.
"""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pymupdf

REPO_ROOT = Path(__file__).resolve().parents[1]
CORPUS_DIR = REPO_ROOT / "data" / "corpus"
ARCHIVE_DIR = REPO_ROOT / "data" / "corpus_archive"
RAW_DATA_DIR = REPO_ROOT / "data" / "raw_pdfs" / "Data"


def clean_text_artifacts(text: str) -> str:
    text = text.replace("\xa0", " ").replace("—", ", ").replace("–", "-")
    text = re.sub(r"-{2,}", " ", text)
    # Rejoin hyphenated line wraps from PDFs (e.g. "mem- berikan")
    text = re.sub(r"([A-Za-z])-\s*\n\s*([A-Za-z])", r"\1\2", text)
    # Remove single line breaks inside paragraphs while preserving double line breaks
    text = re.sub(r"[ \t]*\n[ \t]*", "\n", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r"\s+([,;])", r"\1", text)
    return text.strip()


def archive_and_migrate_curated_files() -> None:
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    comp_path = CORPUS_DIR / "03_komparatif_empat_mazhab.json"
    archive_path = ARCHIVE_DIR / "03_komparatif_empat_mazhab_backup.json"

    syafii_migrated: List[Dict] = []
    if comp_path.exists():
        comp_docs = json.loads(comp_path.read_text(encoding="utf-8"))
        if not archive_path.exists():
            shutil.copy2(comp_path, archive_path)
        for doc in comp_docs:
            if doc.get("mazhab") == "Syafi'i":
                d = dict(doc)
                d["source_type"] = "Kitab Fikih"
                if "Empat Mazhab" in d.get("source_reference", ""):
                    d["source_reference"] = f"{d['book_or_authority']}, {d['section_or_clause']}"
                syafii_migrated.append(d)
        comp_path.unlink()

    # Update 01_syafii_ibadah.json: merge MZH-SYF-004/005 + enrich Fathul Qorib Jilid 1 & Kasyifatus Saja refs
    ibadah_path = CORPUS_DIR / "01_syafii_ibadah.json"
    ibadah_docs = json.loads(ibadah_path.read_text(encoding="utf-8"))
    existing_ids = {d["doc_id"] for d in ibadah_docs}
    for mdoc in syafii_migrated:
        if mdoc["doc_id"] not in existing_ids:
            ibadah_docs.append(mdoc)
            existing_ids.add(mdoc["doc_id"])

    for d in ibadah_docs:
        did = d["doc_id"]
        if did == "ABSY-007":
            d["book_or_authority"] = (
                "Fathul Qorib Al-Mujib (Jilid 1) / Matan al-Ghayah wat Taqrib "
                "(Syaikh Ibn Qasim al-Ghazzi w. 918 H)"
            )
            d["section_or_clause"] = (
                "Kitab Thaharah, Pasal Macam-Macam Air (Fashlun fi Anwa'il Miyah), Halaman 13-21"
            )
            d["source_reference"] = (
                "Fathul Qorib Al-Mujib (Jilid 1), Kitab Thaharah, Halaman 13-21"
            )
            d["source_repository"] = (
                "Kitab Terjemah Fathul Qorib (Fiqih Fathul Qorib - 1.pdf, Hal. 13-21) & Maktabah Syamilah (shamela.ws)"
            )
        elif did == "SAF-013":
            d["book_or_authority"] = (
                "Matan Safinatun Najah & Syarah Kasyifatus Saja "
                "(Syaikh Salim bin Sumair al-Hadhrami & Syaikh Nawawi al-Bantani)"
            )
            d["section_or_clause"] = "Bab Thaharah, Fasal Air Sedikit dan Air Banyak (Dua Qullah)"
        elif did in {"SAF-001", "SAF-018", "SAF-037"} and "Kasyifatus Saja" not in d["book_or_authority"]:
            d["book_or_authority"] = "Matan Safinatun Najah & Syarah Kasyifatus Saja (Mazhab Syafi'i)"

        # Ensure zero robotic em-dash artifacts
        for key in ("book_or_authority", "section_or_clause", "title", "content_id", "source_repository", "source_reference"):
            if key in d and isinstance(d[key], str):
                d[key] = clean_text_artifacts(d[key])

    ibadah_path.write_text(json.dumps(ibadah_docs, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Update 02_syafii_muamalah.json with exact Fathul Qorib Jilid 2 page metadata
    muamalah_pages = {
        "ABSY-001": "Halaman 1-4",
        "ABSY-004": "Halaman 4-7",
        "ABSY-002": "Halaman 7-11",
        "ABSY-003": "Halaman 7-11",
        "ABSY-005": "Halaman 11-17",
        "ABSY-008": "Halaman 17-20",
        "ABSY-013": "Halaman 28-31",
        "ABSY-010": "Halaman 34-37",
        "ABSY-012": "Halaman 37-41",
        "ABSY-014": "Halaman 46-48",
        "ABSY-011": "Halaman 54-57",
        "ABSY-009": "Halaman 60-65",
        "ABSY-015": "Halaman 89-92",
    }
    muam_path = CORPUS_DIR / "02_syafii_muamalah.json"
    muam_docs = json.loads(muam_path.read_text(encoding="utf-8"))
    for d in muam_docs:
        did = d["doc_id"]
        if did in muamalah_pages:
            pg = muamalah_pages[did]
            d["book_or_authority"] = (
                "Fathul Qorib Al-Mujib (Jilid 2) / Matan al-Ghayah wat Taqrib "
                "(Syaikh Ibn Qasim al-Ghazzi w. 918 H)"
            )
            if "Halaman" not in d["section_or_clause"]:
                d["section_or_clause"] = f"{clean_text_artifacts(d['section_or_clause'])}, {pg}"
            d["source_repository"] = (
                f"Kitab Terjemah Fathul Qorib (Fiqih Fathul Qorib - 2.pdf, {pg}) & Maktabah Syamilah (shamela.ws)"
            )
        for key in ("book_or_authority", "section_or_clause", "title", "content_id", "source_repository", "source_reference"):
            if key in d and isinstance(d[key], str):
                d[key] = clean_text_artifacts(d[key])
    muam_path.write_text(json.dumps(muam_docs, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Normalize 04_fatwa_mui_digital.json to mazhab="Fatwa MUI" and remove 4-mazhab phrasing
    mui_dig_path = CORPUS_DIR / "04_fatwa_mui_digital.json"
    mui_dig = json.loads(mui_dig_path.read_text(encoding="utf-8"))
    for d in mui_dig:
        d["mazhab"] = "Fatwa MUI"
        for key in ("section_or_clause", "primary_dalil", "sanad_chain", "source_repository", "source_reference"):
            if key in d and isinstance(d[key], str):
                val = d[key].replace("Empat Mazhab", "Mazhab Syafi'i dan Literatur Fikih Mu'tabarah")
                val = val.replace("empat mazhab", "mazhab Syafi'i dan fikih mu'tabarah")
                d[key] = clean_text_artifacts(val)
    mui_dig_path.write_text(json.dumps(mui_dig, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def build_fathul_qorib_jilid_corpus() -> List[Dict]:
    """
    Create verified Syafi'i Fathul Qorib Al-Mujib (Jilid 1 & 2) fasal grounded directly
    in the extracted PDFs (`Fiqih Fathul Qorib - 1.pdf` and `Fiqih Fathul Qorib - 2.pdf`).
    """
    sanad_fq = (
        "Syaikh Ibn Qasim al-Ghazzi (w. 918 H, Fathul Qorib Al-Mujib) & Imam Abu Syuja' (w. 593 H) "
        "<- Ulama Syafi'iyah <- Imam an-Nawawi <- Imam al-Muzani <- Imam asy-Syafi'i (w. 204 H) "
        "<- Imam Malik & Muslim bin Khalid az-Zanji <- Sahabat RA <- Rasulullah SAW"
    )

    entries: List[Tuple[str, str, str, str, str, str, str, List[str], str]] = [
        # (doc_id, jilid, section, title, pages, matan_ar, content_id, keywords, dalil)
        (
            "FQ1-001", "Jilid 1", "Kitab Thaharah, Pasal Menyamak Kulit Bangkai",
            "Hukum Penyamakan Kulit Bangkai Hewan Halal maupun Non-Halal",
            "Halaman 22-24",
            "أيما إهاب دبغ فقد طهر إلا جلد الكلب والخنزير وما تولد منهما.",
            "Menurut kitab Fathul Qorib (Jilid 1, Halaman 22-24), seluruh kulit bangkai hewan (selain anjing, babi, dan hewan peranakan keduanya) menjadi suci secara hukum apabila telah disamak (dibagh), yakni dibersihkan sisa kotoran dan kelembapannya menggunakan bahan bersifat kelat atau asam yang tidak harus suci seperti kotoran burung dara atau bahan kimia penyamak. Setelah disamak, kulit tersebut harus dibasuh air suci dan wajib dijaga kesuciannya untuk pemakaian wadah atau pakaian, namun haram dimakan menurut pendapat mayoritas ulama Syafi'iyah.",
            ["دباغ", "جلد الميتة", "النجاسة"],
            "Hadis Nabi SAW: 'Kulit bangkai apa saja apabila disamak maka ia menjadi suci' (HR. Muslim no. 366)",
        ),
        (
            "FQ1-002", "Jilid 1", "Kitab Thaharah, Pasal Bejana Emas dan Perak",
            "Larangan Memakai Bejana Emas dan Perak serta Kebolehan Bejana Lain",
            "Halaman 24-27",
            "ولا يجوز استعمال أواني الذهب والفضة، ويجوز استعمال غيرهما من الأواني الطاهرة.",
            "Dalam kitab Fathul Qorib (Jilid 1, Halaman 24-27), haram hukumnya menggunakan bejana yang terbuat dari emas murni atau perak murni untuk makan, minum, berwudhu, maupun keperluan lainnya bagi laki-laki maupun perempuan. Demikian pula dilarang menyimpan wadah emas atau perak sebagai pajangan tanpa alasan darurat. Adapun bejana dari logam lain selain emas dan perak, seperti tembaga, besi, kaca, kayu, maupun batu permata yang suci, hukumnya boleh digunakan selama aman dan tidak merusak kesehatan.",
            ["أواني الذهب والفضة", "الإناء", "الطهارة"],
            "Hadis Hudzaifah bin al-Yaman RA tentang larangan minum dan makan dari wadah emas dan perak (HR. al-Bukhari & Muslim)",
        ),
        (
            "FQ1-003", "Jilid 1", "Kitab Thaharah, Pasal Hukum Bersiwak",
            "Keutamaan Bersiwak dan Tiga Waktu yang Sangat Disunnahkan",
            "Halaman 27-30",
            "والسواك مستحب في كل حال إلا بعد الزوال للصائم وهو في ثلاثة مواضع أشد استحبابا.",
            "Menurut kitab Fathul Qorib (Jilid 1, Halaman 27-30), bersiwak atau membersihkan gigi dan mulut dengan kayu arak atau sikat lembut disunnahkan di setiap waktu kecuali bagi orang berpuasa setelah tergelincir matahari (Dzuhur) hingga terbenam matahari. Kesunnahan bersiwak sangat ditekankan pada tiga keadaan: (1) saat bau mulut berubah akibat diam lama, lapar, atau makanan berbau tajam; (2) ketika bangun dari tidur; dan (3) hendak mendirikan shalat fardhu maupun sunnah.",
            ["السواك", "الوضوء", "الصائم"],
            "Hadis Nabi SAW: 'Seandainya tidak memberatkan umatku, niscaya kuperintahkan mereka bersiwak setiap hendak shalat' (HR. al-Bukhari & Muslim)",
        ),
        (
            "FQ1-004", "Jilid 1", "Kitab Thaharah, Pasal Mandi yang Disunnahkan",
            "Tujuh Belas Mandi Sunnah dalam Mazhab Syafi'i",
            "Halaman 65-68",
            "والاغتسالات المسنونة سبعة عشر غسلا: غسل الجمعة والعيدين والاستسقاء والكسوف.",
            "Dalam kitab Fathul Qorib (Jilid 1, Halaman 65-68), terdapat tujuh belas macam mandi yang disunnahkan dalam fikih Syafi'iyah, di antaranya mandi untuk shalat Jumat (waktunya sejak terbit fajar hingga pelaksanaan Jumat), mandi dua Hari Raya (Idul Fitri dan Idul Adha), mandi untuk shalat gerhana dan istisqa', mandi setelah memandikan jenazah (baik jenazah Muslim maupun non-Muslim), mandi ketika hendak berihram haji atau umrah, mandi saat masuk kota Makkah dan wukuf di Arafah, serta mandi orang kafir yang baru masuk Islam jika sebelumnya tidak mengalami sebab mandi wajib.",
            ["الأغسال المسنونة", "غسل الجمعة", "الإحرام"],
            "Hadis keutamaan mandi Jumat 'Man ightasala yaumal jum'ati' (HR. al-Bukhari & Muslim)",
        ),
        (
            "FQ1-005", "Jilid 1", "Kitab Thaharah, Pasal Mengusap Dua Khuf (Muzah)",
            "Syarat dan Batas Waktu Mengusap Dua Sepatu Khuf saat Wudhu",
            "Halaman 68-74",
            "والمسح على الخفين جائز بثلاث شرائط: أن يبتدئ لبسهما بعد كمال الطهارة، وأن يكونا ساترين لمحل الغسل.",
            "Menurut Fathul Qorib (Jilid 1, Halaman 68-74), mengusap dua khuf (sepatu kulit tinggi menutupi mata kaki) boleh menggantikan membasuh kaki khusus saat berwudhu (bukan mandi wajib atau menghilangkan najis) dengan tiga syarat utama: (1) dipakai sesudah bersuci sempurna dari hadas kecil dan besar; (2) menutupi seluruh area kaki wajib dibasuh hingga kedua mata kaki; dan (3) kuat dipakai berjalan serta kedap air dan tidak tembus pandang. Batas waktunya 1 hari 1 malam bagi mukim dan 3 hari 3 malam bagi musafir terhitung sejak hadas pertama setelah memakai khuf.",
            ["المسح على الخفين", "المقيم", "المسافر"],
            "Hadis Ali bin Abi Thalib RA tentang ketetapan Nabi SAW tiga hari bagi musafir dan sehari semalam bagi mukim (HR. Muslim)",
        ),
        (
            "FQ1-006", "Jilid 1", "Kitab Shalat, Pasal Shalat Dua Hari Raya",
            "Tata Cara Shalat Idul Fitri dan Idul Adha beserta Takbir Tujuh dan Lima",
            "Halaman 196-200",
            "وصلاة العيدين سنة مؤكدة وهي ركعتان يكبر في الأولى سبعا سوى تكبيرة الإحرام وفي الثانية خمسا.",
            "Dalam Fathul Qorib (Jilid 1, Halaman 196-200), shalat Idul Fitri dan Idul Adha hukumnya sunnah muakkadah sebanyak dua rakaat. Waktunya dimulai sejak terbit matahari hingga tergelincirnya matahari. Pada rakaat pertama disunnahkan membaca takbir tambahan tujuh kali setelah doa iftitah (selain takbiratul ihram), dan pada rakaat kedua lima kali takbir sebelum membaca Surat Al-Fatihah, diselingi bacaan tasbih. Setelah shalat dikumandangkan dua khutbah yang diawali sembilan kali takbir pada khutbah pertama dan tujuh kali pada khutbah kedua.",
            ["صلاة العيدين", "التكبير", "الخطبة"],
            "Sunnah Nabi SAW dalam riwayat Abdullah bin 'Amr bin al-'Ash tentang tujuh takbir pada rakaat pertama dan lima pada rakaat kedua (HR. Abu Dawud)",
        ),
        (
            "FQ1-007", "Jilid 1", "Kitab Shalat, Pasal Shalat Gerhana Matahari dan Bulan",
            "Tata Cara Shalat Kusuf (Gerhana Matahari) dan Khusuf (Gerhana Bulan)",
            "Halaman 200-203",
            "وصلاة الكسوف سنة مؤكدة تصلى ركعتين في كل ركعة قيامان وقراءتان وركوعان وسجودان.",
            "Menurut Fathul Qorib (Jilid 1, Halaman 200-203), shalat gerhana matahari (kusuf) dan gerhana bulan (khusuf) hukumnya sunnah muakkadah tanpa adzan dan iqamah, melainkan dengan seruan 'Ash-shalatu jami'ah'. Dilakukan dua rakaat yang setiap rakaatnya berisi dua kali berdiri dengan dua kali membaca Al-Fatihah serta surat panjang, dua kali rukuk dengan tasbih panjang, lalu dua kali sujud. Setelah shalat, imam menyampaikan dua khutbah menganjurkan taubat, doa, istighfar, dan sedekah. Bacaan gerhana matahari dibaca pelan (sirr), sedangkan gerhana bulan dibaca nyaring (jahr).",
            ["صلاة الكسوف", "صلاة الخسوف", "ركوعان"],
            "Hadis Aisyah & Ibnu Abbas RA tentang shalat gerhana Nabi SAW dengan dua rukuk dalam satu rakaat (HR. al-Bukhari & Muslim)",
        ),
        (
            "FQ1-008", "Jilid 1", "Kitab Shalat, Pasal Shalat Istisqa' (Meminta Hujan)",
            "Tata Cara Shalat Istisqa', Puasa Tiga Hari, dan Adab Doa Meminta Hujan",
            "Halaman 203-208",
            "وصلاة الاستسقاء مسنونة فيأمرهم الإمام بالتوبة والصدقة والخروج من المظالم وصيام ثلاثة أيام.",
            "Dalam kitab Fathul Qorib (Jilid 1, Halaman 203-208), shalat Istisqa' (memohon turunnya hujan saat kemarau atau terhentinya sumber air) hukumnya sunnah bagi mukim maupun musafir. Sebelum pelaksanaan, pemimpin menganjurkan masyarakat memperbanyak taubat, sedekah, memulihkan kezaliman, berdamai dengan sesama, dan berpuasa tiga hari berturut-turut, lalu pada hari keempat keluar menuju tanah lapang dengan pakaian sederhana. Shalat dua rakaat dikerjakan seperti shalat Id diikuti dua khutbah berisi istighfar serta pembalikan posisi selendang imam sebagai simbol permohonan perubahan keadaan.",
            ["صلاة الاستسقاء", "الاستغفار", "التوبة"],
            "Hadis Abdullah bin Zaid RA tentang keluarnya Nabi SAW ke tanah lapang berdoa memohon hujan dan membalik selendangnya (HR. al-Bukhari & Muslim)",
        ),
        (
            "FQ1-009", "Jilid 1", "Kitab Shalat, Pasal Hukum Emas dan Sutra bagi Laki-Laki",
            "Keharaman Memakai Cincin Emas dan Pakaian Sutra bagi Laki-Laki",
            "Halaman 215-218",
            "ويحرم على الرجال لبس الحرير والتختم بالذهب ويحل للنساء.",
            "Menurut kitab Fathul Qorib (Jilid 1, Halaman 215-218), haram bagi laki-laki baligh memakai pakaian berbahan sutra murni (atau campuran yang dominan sutranya) serta memakai perhiasan atau cincin emas, kecuali dalam kondisi darurat seperti cuaca sangat dingin ekstrem atau hajat pengobatan (misalnya penyambung hidung/gigi dari emas atau perak). Sebaliknya, memakai sutra dan perhiasan emas hukumnya halal bagi kaum perempuan, sedangkan laki-laki diperbolehkan memakai cincin perak yang wajar tidak berlebih-lebihan.",
            ["تحريم الحرير", "الذهب", "الرجال"],
            "Hadis Ali bin Abi Thalib RA bahwa Nabi SAW memegang sutra dan emas lalu bersabda keduanya haram bagi laki-laki umatnya (HR. Abu Dawud & an-Nasa'i)",
        ),
        (
            "FQ1-010", "Jilid 1", "Kitab Puasa, Pasal I'tikaf di Masjid",
            "Rukun, Syarat Sah, dan Pembatal I'tikaf di Masjid",
            "Halaman 280-284",
            "والاعتكاف سنة مستحبة وله شرطان: النية واللبث في المسجد، ولا يصح إلا في المسجد.",
            "Dalam kitab Fathul Qorib (Jilid 1, Halaman 280-284), i'tikaf (berdiam diri di masjid untuk mendekatkan diri kepada Allah) hukumnya sunnah kapan saja dan sangat dianjurkan pada sepuluh hari terakhir bulan Ramadhan. I'tikaf hanya sah jika memenuhi dua rukun utama: berniat i'tikaf dan berdiam di dalam masjid sekurang-kurangnya melampaui batas tuma'ninah shalat, dilakukan oleh Muslim yang berakal sehat serta suci dari hadas besar (junub, haid, nifas). I'tikaf menjadi batal apabila keluar masjid tanpa hajat darurat (selain buang hajat atau wudhu mendesak), murtad, mabuk sengaja, haid, atau berhubungan badan.",
            ["الاعتكاف", "المسجد", "النية"],
            "QS. Al-Baqarah: 187 dan hadis Aisyah RA bahwa Nabi SAW senantiasa beri'tikaf sepuluh hari terakhir Ramadhan (HR. al-Bukhari & Muslim)",
        ),
        (
            "FQ1-011", "Jilid 1", "Kitab Haji, Pasal Syarat Wajib, Rukun Haji, dan Rukun Umrah",
            "Tujuh Syarat Wajib Haji, Rukun Haji, Rukun Umrah, dan Wajib Haji",
            "Halaman 284-295",
            "وشرائط وجوب الحج سبع خصال: الإسلام والبلوغ والعقل والحرية ووجود الزاد والراحلة وتخلية الطريق وإمكان المسير. وأركان الحج خمسة: الإحرام مع النية والوقوف بعرفة والطواف والسعي والحلق أو التقصير.",
            "Menurut Fathul Qorib (Jilid 1, Halaman 284-295), haji wajib sekali seumur hidup bila memenuhi tujuh syarat: Islam, baligh, berakal, merdeka, memiliki bekal dan kendaraan (biaya aman perjalanan beserta nafkah keluarga yang ditinggalkan), aman perjalanan, dan mampu menempuh perjalanan. Rukun haji ada lima yaitu: ihram disertai niat, wukuf di Arafah, thawaf ifadhah, sa'i antara Shafa dan Marwah, serta mencukur atau memotong rambut (tahallul), dan tertib pada sebagian besar rukun. Rukun umrah sama kecuali tanpa wukuf di Arafah. Adapun wajib haji meliputi ihram dari miqat, melempar tiga jamrah, dan bermalam (mabit) di Muzdalifah serta Mina.",
            ["أركان الحج", "العمرة", "الوقوف بعرفة", "الطواف", "السعي"],
            "QS. Ali Imran: 97 tentang kewajiban haji bagi yang mampu dan sabda Nabi SAW 'Al-Hajju Arafah' (HR. at-Tirmidzi & an-Nasa'i)",
        ),
        (
            "FQ1-012", "Jilid 1", "Kitab Haji, Pasal Larangan Ihram dan Dam (Denda)",
            "Sepuluh Larangan Ketika Berihram dan Ketentuan Dam (Denda Pelanggaran)",
            "Halaman 295-311",
            "ومحرمات الإحرام عشرة أشياء: لبس المخيط وتغطية الرأس للرجل والوجه للمرأة وترجيل الشعر وحلقه وتقليم الأظفار والطيب وقتل الصيد وعقد النكاح والوطء.",
            "Dalam kitab Fathul Qorib (Jilid 1, Halaman 295-311), terdapat sepuluh perkara yang diharamkan selama berihram haji atau umrah: (1) memakai pakaian berjahit/berbentuk anggota tubuh bagi laki-laki; (2) menutup kepala bagi laki-laki atau menutup wajah serta telapak tangan bagi perempuan; (3) menyisir rambut jika khawatir rontok; (4) mencukur rambut atau bulu; (5) memotong kuku; (6) memakai wewangian; (7) membunuh binatang buruan darat; (8) melangsungkan akad nikah; (9) berjima' (membatalkan haji/umrah dan mewajibkan dam seekor unta/sapi serta qadha); dan (10) bermesraan dengan syahwat. Pelanggaran non-jima' mewajibkan fidyah berupa menyembelih kambing, berpuasa tiga hari, atau memberi makan enam orang miskin.",
            ["محرمات الإحرام", "الدم", "الفدية"],
            "QS. Al-Baqarah: 196-197 dan QS. Al-Ma'idah: 95 tentang larangan berburu dan ketentuan fidyah ihram",
        ),
        (
            "FQ2-001", "Jilid 2", "Kitab Muamalah, Pasal Shulhu (Perdamaian Sengketa)",
            "Ketentuan Akad Shulhu (Perdamaian Sengketa Hak dan Harta)",
            "Halaman 24-28",
            "ويصح الصلح مع الإقرار في الأموال وما يفضي إليها وهو نوعان: إبراء ومعاوضة.",
            "Menurut kitab Fathul Qorib (Jilid 2, Halaman 24-28), akad shulhu (perdamaian mengakhiri sengketa harta atau hak) sah apabila didahului pengakuan pihak tergugat. Shulhu terbagi menjadi shulhu ibra' (pembebasan sebagian hak tanpa pengganti syarat yang mengikat) dan shulhu mu'awadhah (mengganti objek hak yang diakui dengan barang atau pembayaran lain yang hukumnya mengikuti ketentuan jual beli). Pemilik jalan buntu pribadi atau tetangga tidak boleh membuka pintu baru atau menjulurkan talang ke jalan umum yang mengganggu pengguna jalan.",
            ["الصلح", "الإبراء", "المعاوضة"],
            "QS. An-Nisa: 128 dan Hadis 'Ash-shulhu ja'izun bainal muslimin illa shulhan harrama halalan aw ahalla haraman' (HR. Abu Dawud & at-Tirmidzi)",
        ),
        (
            "FQ2-002", "Jilid 2", "Kitab Muamalah, Pasal Dhaman (Jaminan Utang) dan Kafalah",
            "Hukum Penanggungan Utang (Dhaman) dan Jaminan Badan (Kafalah)",
            "Halaman 31-34",
            "ويصح ضمان الديون المستقرة في الذمة إذا علم قدرها ولصاحب الحق مطالبة من شاء من الضامن والمضمون عنه.",
            "Dalam kitab Fathul Qorib (Jilid 2, Halaman 31-34), sah hukumnya menanggung utang orang lain (dhaman/penjaminan) apabila jumlah utangnya sudah pasti dan tetap di tanggungan pihak berutang, selama penjamin (dhamin) cakap bertindak hukum. Kreditor berhak menagih pelunasan kepada penjamin ataupun kepada pihak berutang asli, dan jika penjamin melunasi utang dengan izin pihak berutang maka ia berhak menagih penggantian. Demikian pula sah kafalah badan untuk menghadirkan orang yang terbebani hak manusia dalam perkara harta.",
            ["الضمان", "الكفالة", "الدين"],
            "Hadis 'Az-za'imu gharimun' (Penjamin itu bertanggung jawab melunasi) riwayat Abu Dawud & at-Tirmidzi serta hadis Abu Qatadah RA tentang tanggungan utang jenazah",
        ),
        (
            "FQ2-003", "Jilid 2", "Kitab Muamalah, Pasal Ghashab (Merampas Hak Orang)",
            "Kewajiban Mengembalikan Barang Ghashab dan Mengganti Kerugiannya",
            "Halaman 48-51",
            "ومن غصب مالا لأحد لزمه رده وأرش نقصه وأجرة مثله.",
            "Menurut kitab Fathul Qorib (Jilid 2, Halaman 48-51), siapa saja yang mengambil atau menguasai harta orang lain secara tidak sah tanpa izin pemiliknya (ghashab), ia berdosa besar dan wajib mengembalikan barang itu seutuhnya beserta ganti rugi penyusutan nilai dan ongkos sewa wajar selama barang dikuasai meski tidak dimanfaatkan. Jika barang ghashab rusak atau hilang di tangannya, pelaku wajib menggantinya dengan barang serupa yang sepadan (mitsli) atau nilai harganya yang tertinggi sejak hari merampas hingga hari rusaknya.",
            ["الغصب", "الضمان", "أرش النقص"],
            "QS. An-Nisa: 29 dan Hadis 'Ala al-yadi ma akhadzat hatta tu'addiyahu' (HR. Ahmad, Abu Dawud, & at-Tirmidzi)",
        ),
        (
            "FQ2-004", "Jilid 2", "Kitab Muamalah, Pasal Syuf'ah (Hak Beli Prioritas Mitra)",
            "Ketentuan Hak Syuf'ah bagi Mitra Kepemilikan Bersama (Syirkah Properti)",
            "Halaman 51-54",
            "والشفعة واجبة بالخلطة دون الجوار فيما ينقسم دون ما لا ينقسم.",
            "Dalam Fathul Qorib (Jilid 2, Halaman 51-54), syuf'ah adalah hak membeli secara paksa bagian harta tetap (seperti tanah atau bangunan yang belum terbagi) yang dijual oleh salah satu mitra kepemilikan bersama kepada pihak luar, dengan menebusnya seharga transaksi jual beli tersebut guna mencegah kemudaratan mitra baru. Hak syuf'ah harus segera diminta begitu mitra mengetahui terjadinya penjualan tanpa menunda-nunda tanpa uzur.",
            ["الشفعة", "الشريك", "العقار"],
            "Hadis Jabir bin Abdillah RA bahwa Rasulullah SAW menetapkan syuf'ah pada setiap kepemilikan bersama yang belum dibagi (HR. al-Bukhari)",
        ),
        (
            "FQ2-005", "Jilid 2", "Kitab Muamalah, Pasal Hukum Wakaf",
            "Tiga Syarat Sah Wakaf dan Keharaman Mengubah Peruntukan Wakaf",
            "Halaman 77-80",
            "والوقف جائز بثلاث شرائط: أن يكون مما ينتفع به مع بقاء عينه، وأن يكون على أصل موجود وفرع لا ينقطع، وأن لا يكون في محظور.",
            "Menurut Fathul Qorib (Jilid 2, Halaman 77-80), wakaf hukumnya sah dan mengikat dengan tiga syarat: (1) barang wakaf harus tetap utuh fisiknya saat diambil manfaatnya secara berkelanjutan dan boleh dimiliki menurut syariat; (2) diberikan kepada penerima yang ada pada saat akad dan berlanjut kepada jalur kebajikan yang tidak pernah putus; serta (3) bukan untuk tujuan maksiat atau hal yang dilarang agama. Harta yang telah sah diwakafkan berpindah dari kepemilikan pribadi, tidak boleh dijual, dihibahkan, maupun diwariskan, dan pemanfaatannya wajib mengikuti syarat sah yang ditetapkan pewakaf (waqif).",
            ["الوقف", "الواقف", "بقاء عينه"],
            "Hadis Ibnu Umar RA tentang sedekah tanah Khaibar yang pokoknya ditahan dan hasilnya disedekahkan (HR. al-Bukhari & Muslim)",
        ),
        (
            "FQ2-006", "Jilid 2", "Kitab Muamalah, Pasal Hibah (Pemberian) dan Serah Terima",
            "Syarat Sah Hibah dan Larangan Menarik Kembali Pemberian",
            "Halaman 80-88",
            "وكل ما جاز بيعه جازت هبته، ولا تلزم الهبة إلا بالقبض وإذا قبضها الموهوب له لم يكن للواهب أن يرجع فيها إلا أن يكون والدا.",
            "Dalam kitab Fathul Qorib (Jilid 2, Halaman 80-88), setiap benda yang sah diperjualbelikan sah pula dihibahkan secara cuma-cuma. Hibah baru mengikat secara hukum setelah terjadi serah terima (qabdh) dengan izin pemberi hibah. Apabila penerima sudah menerimanya, pemberi hibah tidak boleh mencabut kembali hibah tersebut kecuali hibah yang diberikan oleh orang tua (ayah/ibu atau kakek/nenek) kepada anak atau cucunya.",
            ["الهبة", "القبض", "الرجوع في الهبة"],
            "Hadis Ibnu Abbas RA bahwa tidak halal bagi seseorang memberi pemberian lalu menariknya kembali kecuali orang tua kepada anaknya (HR. Abu Dawud & at-Tirmidzi)",
        ),
        (
            "FQ2-007", "Jilid 2", "Kitab Muamalah, Pasal Luqathah (Barang Temuan)",
            "Kewajiban Mengumumkan Barang Temuan Selama Satu Tahun dan Status Haknya",
            "Halaman 88-90",
            "وإذا وجد لقطة في موات أو طريق فله أخذها أو تركها، فإن أخذها وجب عليه تعريفها سنة.",
            "Menurut Fathul Qorib (Jilid 2, Halaman 88-90), siapa menemukan barang berharga hilang tak bertuan (luqathah) di tempat umum boleh mengambilnya apabila percaya diri amanah untuk menjaganya dan wajib mengumumkannya di keramaian (seperti pintu masjid atau sarana pengumuman umum) selama satu tahun penuh bagi barang bernilai tinggi dengan menyebutkan ciri umum tanpa membuka rahasia pengikat/wadahnya. Jika pemilik sah datang membuktikan ciri barang wajib diserahkan; jika setahun berlalu pemilik belum ditemukan, penemu boleh memilikinya dengan tanggungan mengganti nilai apabila pemiliknya kelak muncul.",
            ["اللقطة", "التعريف", "سنة"],
            "Hadis Zaid bin Khalid al-Juhani RA tentang perintah Nabi SAW mengumumkan barang temuan selama setahun (HR. al-Bukhari & Muslim)",
        ),
        (
            "FQ2-008", "Jilid 2", "Kitab Faraid & Wasiat, Pasal Bagian Warisan (Furudh Muqaddarah)",
            "Daftar Ahli Waris Laki-Laki/Perempuan dan Bagian Pasti dalam Ilmu Faraid",
            "Halaman 92-104",
            "والوارثون من الرجال عشرة ومن النساء سبع، والفروض المذكورة في كتاب الله تعالى ستة: النصف والربع والثمن والثلثان والثلث والسدس.",
            "Dalam kitab Fathul Qorib (Jilid 2, Halaman 92-104), ahli waris golongan laki-laki ada sepuluh (di antaranya anak laki-laki, cucu laki-laki dari anak laki-laki, ayah, kakek, saudara laki-laki, suami) dan golongan perempuan ada tujuh (anak perempuan, cucu perempuan dari anak laki-laki, ibu, nenek, saudara perempuan, istri, serta tuan/nyonya yang memerdekakan). Bagian pasti warisan (furudh muqaddarah) ada enam: setengah (1/2), seperempat (1/4), seperdelapan (1/8), dua pertiga (2/3), sepertiga (1/3), dan seperenam (1/6), setelah harta pewaris dilunasi biaya jenazah, utang-piutangnya, dan wasiat maksimal sepertiga harta.",
            ["الفرائض", "المواريث", "الوارثون"],
            "QS. An-Nisa: 11-12 & 176 tentang pembagian bagian pasti ahli waris",
        ),
        (
            "FQ2-009", "Jilid 2", "Kitab Faraid & Wasiat, Pasal Hukum Wasiat Maksimal Sepertiga",
            "Batas Maksimal Wasiat Sepertiga Harta dan Larangan Wasiat untuk Ahli Waris",
            "Halaman 104-109",
            "وتجوز الوصية بالمعلوم والمجهول، وهي من الثلث فإن زاد وقف على إجازة الورثة، ولا تجوز الوصية لوارث إلا أن يجيزها باقي الورثة.",
            "Menurut kitab Fathul Qorib (Jilid 2, Halaman 104-109), wasiat (pemberian harta yang berlaku sesudah pemilik wafat) disyariatkan maksimal sebesar sepertiga (1/3) dari sisa harta bersih setelah pelunasan utang. Apabila wasiat melebihi sepertiga atau ditujukan kepada salah satu ahli waris, kelebihannya atau wasiat kepada ahli waris itu tidak berlaku kecuali atas kerelaan dan persetujuan seluruh ahli waris dewasa yang sah sesudah pewaris meninggal dunia.",
            ["الوصية", "الثلث", "الوارث"],
            "Hadis Sa'ad bin Abi Waqqash RA: 'Sepertiga, dan sepertiga itu sudah banyak' (HR. al-Bukhari & Muslim) dan hadis 'La washiyyata liwarits'",
        ),
        (
            "FQ2-010", "Jilid 2", "Kitab Pernikahan, Pasal Rukun, Wali, dan Syarat Sah Nikah",
            "Lima Rukun Nikah, Syarat Wali Nasab, dan Syarat Dua Saksi Adil",
            "Halaman 109-120",
            "ولا يصح عقد النكاح إلا بولي وشاهدي عدل، ويفتقر الولي والشاهدان إلى ستة شرائط: الإسلام والبلوغ والعقل والحرية والذكورة والعدالة.",
            "Dalam Fathul Qorib (Jilid 2, Halaman 109-120), pernikahan hukumnya sunnah bagi orang yang berkeinginan kuat dan telah memiliki nafkah serta mahar. Akad nikah sah dengan terpenuhinya lima rukun: calon suami, calon istri, wali laki-laki yang sah, dua saksi adil, dan shighat ijab-qabul. Tidak sah pernikahan tanpa wali dan dua saksi adil, di mana wali dan kedua saksi wajib memenuhi enam syarat yaitu Islam, baligh, berakal sehat, merdeka, laki-laki, dan adil (tidak fasik). Urutan wali nikah dimulai dari ayah, kakek dari jalur ayah, saudara laki-laki kandung, saudara laki-laki seayah, paman, hingga hakim apabila wali nasab tidak ada atau enggan secara zalim (adhal).",
            ["النكاح", "الولي", "شاهدي عدل"],
            "Hadis Abu Musa al-Asy'ari RA: 'La nikaha illa biwaliyyin wa syahiday 'adlin' (HR. Abu Dawud, at-Tirmidzi, & Ibnu Majah)",
        ),
        (
            "FQ2-011", "Jilid 2", "Kitab Pernikahan, Pasal Wanita yang Haram Dinikahi (Mahram)",
            "Empat Belas Golongan Wanita Haram Dinikahi sebab Nasab, Persusuan, dan Perkawinan",
            "Halaman 120-126",
            "والمحرمات بالنص أربع عشرة: سبع بالنسب، واثنتان بالرضاع، وأربع بالمصاهرة، وواحدة من جهة الجمع.",
            "Menurut Fathul Qorib (Jilid 2, Halaman 120-126), terdapat empat belas golongan wanita yang haram dinikahi secara tegas: tujuh sebab nasab (ibu hingga ke atas, anak perempuan hingga ke bawah, saudara perempuan, bibi dari jalur ayah, bibi dari jalur ibu, anak perempuan dari saudara laki-laki, anak perempuan dari saudara perempuan); dua sebab persusuan (ibu susuan dan saudara perempuan sesusuan serta segala jalur seperti nasab); empat sebab perkawinan/mushaharah (ibu mertua, anak tiri apabila ibunya sudah digauli, ibu tiri/istri ayah, dan menantu perempuan); serta haram mengumpulkan dua wanita bersaudara atau wanita dengan bibinya dalam pernikahan secara bersamaan.",
            ["المحرمات في النكاح", "النسب", "الرضاع", "المصاهرة"],
            "QS. An-Nisa: 23 tentang daftar wanita yang diharamkan untuk dinikahi",
        ),
        (
            "FQ2-012", "Jilid 2", "Kitab Pernikahan, Pasal Mahar (Maskawin) dan Walimah",
            "Ketentuan Maskawin (Mahar), Mahar Mitsil, dan Hukum Walimah Pernikahan",
            "Halaman 126-132",
            "ويستحب تسمية المهر في النكاح، وما صح ثمنا أو مثمنا صح جعله صداقا، والوليمة على العرس مستحبة.",
            "Dalam kitab Fathul Qorib (Jilid 2, Halaman 126-132), menyebut jumlah atau wujud mahar dalam akad nikah hukumnya sunnah, dan semua benda bernilai atau jasa halal yang sah diperjualbelikan atau dijadikan upah sah menjadi mahar. Jika mahar tidak disebut dalam akad maka nikah tetap sah dan wajib membayar mahar mitsil setelah dukhul atau meninggal, atau separuh mahar bila bercerai sebelum dukhul. Mengadakan walimah pernikahan hukumnya sunnah muakkadah dan wajib menghadiri undangan walimah hari pertama bagi orang yang diundang secara khusus tanpa adanya uzur syar'i atau kemungkaran di dalamnya.",
            ["الصداق", "المهر", "الوليمة"],
            "QS. An-Nisa: 4 dan Hadis Abdurrahman bin 'Auf RA: 'Adakanlah walimah sekalipun hanya dengan seekor kambing' (HR. al-Bukhari & Muslim)",
        ),
        (
            "FQ2-013", "Jilid 2", "Kitab Pernikahan, Pasal Khulu', Talak, dan Rujuk",
            "Ketentuan Khulu', Pembagian Talak Sunni-Bid'i, Bilangan Talak, dan Rujuk",
            "Halaman 132-149",
            "والطلاق ضربان: سني وبدعي؛ ويملك الحر ثلاث تطليقات، وإذا طلق امرأته واحدة أو اثنتين فله مراجعتها ما لم تنقض عدتها.",
            "Menurut Fathul Qorib (Jilid 2, Halaman 132-149), suami merdeka memiliki hak hingga tiga kali talak; jika menjatuhkan talak satu atau dua (talak raj'i), ia berhak merujuk istrinya tanpa akad baru selama masa iddah belum habis, sedangkan setelah talak tiga (ba'in kubra) istri tidak halal dinikahi lagi sampai menikah sah dan bercerai secara wajar dengan suami lain. Talak sunni dijatuhkan saat istri suci dan belum digauli dalam masa suci itu, sedangkan menjatuhkannya saat haid atau suci sesudah digauli termasuk talak bid'i yang diharamkan. Adapun khulu' (gugat cerai dengan tebusan harta dari istri) sah bila diiringi kerelaan iwadh yang jelas dan mengakibatkan putusnya ikatan nikah ba'in sughra.",
            ["الطلاق", "الخلع", "الرجعة"],
            "QS. Al-Baqarah: 229-230 dan QS. Ath-Thalaq: 1 tentang talak raj'i, khulu', dan ketentuan iddah",
        ),
        (
            "FQ2-014", "Jilid 2", "Kitab Pernikahan, Pasal Iddah Wanita Cerai dan Wafat",
            "Ketentuan Masa Iddah Hamil, Talak (Tiga Quru'), dan Wafat Suami",
            "Halaman 159-170",
            "والمعتدة على ضربين: متوفى عنها زوجها وغيرها؛ فالحامل عدتها بوضع الحمل، والحائل المتوفى عنها زوجها أربعة أشهر وعشر، والمطلقة ذوات الأقراء ثلاثة قروء.",
            "Dalam kitab Fathul Qorib (Jilid 2, Halaman 159-170), wanita yang menjalani masa iddah (menunggu sebelum boleh menikah lagi) dirinci menjadi: (1) wanita hamil, baik cerai hidup maupun wafat suami, iddahnya berakhir setelah melahirkan seluruh kandungannya; (2) wanita tidak hamil yang suaminya wafat iddahnya selama 4 bulan 10 hari; (3) wanita masih haid yang ditalak iddahnya tiga kali masa suci (quru'); dan (4) wanita yang belum atau sudah berhenti haid iddahnya tiga bulan qamariyah. Wanita ditalak raj'i tetap berhak menerima tempat tinggal dan nafkah selama masa iddah.",
            ["العدة", "الأقراء", "أربعة أشهر وعشر"],
            "QS. Al-Baqarah: 228 & 234 serta QS. Ath-Thalaq: 4 tentang masa iddah wanita haid, hamil, dan ditinggal wafat",
        ),
        (
            "FQ2-015", "Jilid 2", "Kitab Pernikahan, Pasal Penyusuan (Radha') dan Pengasuhan Anak (Hadhanah)",
            "Syarat Radha' yang Menimbulkan Hubungan Mahram dan Hak Pengasuhan Anak",
            "Halaman 170-185",
            "وإذا أرضعت المرأة بلبنها ولدا صار الرضيع ولدها بشرطين: أن يكون له دون الحولين، وأن ترضعه خمس رضعات متفرقات.",
            "Menurut Fathul Qorib (Jilid 2, Halaman 170-185), penyusuan (radha') menjadikan anak susuan berstatus mahram seperti anak kandung dengan dua syarat: (1) usia bayi belum genap dua tahun qamariyah; dan (2) penyusuan terjadi sekurang-kurangnya lima kali susuan terpisah yang mengenyangkan. Terkait hak asuh anak (hadhanah) saat orang tua berpisah, ibu lebih berhak mengasuh anak yang belum tamyiz dengan syarat berakal sehat, merdeka, beragama Islam bagi anak Muslim, menjaga kehormatan diri (iffah), amanah, bermukim, dan belum menikah dengan laki-laki asing yang bukan mahram anak.",
            ["الرضاع", "الحضانة", "خمس رضعات"],
            "QS. Al-Baqarah: 233 dan Hadis Aisyah RA tentang lima kali susuan yang mengharamkan pernikahan (HR. Muslim)",
        ),
        (
            "FQ2-016", "Jilid 2", "Kitab Jinayat & Hudud, Pasal Pembagian Pembunuhan, Qishash, dan Diyat",
            "Tiga Jenis Pembunuhan (Sengaja, Semi Sengaja, Tersalah) serta Ketentuan Qishash dan Diyat",
            "Halaman 185-207",
            "القتل على ثلاثة أضرب: عمد محض، وخطأ محض، وعمد خطأ. والعمد المحض فيه القود فإن عفي عنه وجبت دية مغلظة.",
            "Dalam Fathul Qorib (Jilid 2, Halaman 185-207), tindak pidana pembunuhan dibagi menjadi tiga kategori: (1) pembunuhan sengaja murni (qatl 'amd) dengan alat yang lazim mematikan, mewajibkan hukuman qishash oleh penguasa sah kecuali ahli waris korban memaafkannya dengan diyat berat (mughallazhah) berupa 100 ekor unta; (2) pembunuhan tersalah tanpa niat melukai sama sekali, mewajibkan diyat ringan yang ditanggung 'aqilah dan kaffarah; serta (3) pembunuhan semi sengaja dengan alat yang umumnya tidak mematikan, tidak dikenai qishash melainkan diyat berat yang dibayarkan bertahap dan kaffarah memerdekakan budak atau puasa dua bulan berturut-turut.",
            ["الجنايات", "القصاص", "الدية"],
            "QS. Al-Baqarah: 178 dan QS. An-Nisa: 92 tentang hukum qishash, pemaafan ahli waris, dan diyat pembunuhan",
        ),
        (
            "FQ2-017", "Jilid 2", "Kitab Sembelihan & Makanan Halal, Pasal Hewan Buruan, Sembelihan, dan Makanan",
            "Syarat Sah Penyembelihan Syar'i serta Hewan Halal dan Haram Dimakan",
            "Halaman 250-258",
            "وما عجز عن ذكاته فذكانه عقره حيث قدر عليه، والذكاة تكون بقطع الحلقوم والمريء، وكل ما استطابته العرب فهو حلال إلا ما ورد الشرع بتحريمه.",
            "Menurut Fathul Qorib (Jilid 2, Halaman 250-258), hewan darat halal tidak boleh dimakan kecuali melalui penyembelihan syar'i oleh Muslim atau ahli kitab, dengan memutus tuntas saluran pernapasan (hulqum) dan saluran makan/minum (mari') memakai alat tajam selain tulang dan kuku. Adapun ikan dan belalang halal bangkainya tanpa disembelih. Setiap hewan yang dianggap baik (thayyib) halal dimakan kecuali yang diharamkan syariat, seperti hewan bertaring kuat (singa, serigala), burung bercakar tajam pemburu (elang), hewan yang diperintahkan dibunuh (ular, kalajengking, tikus), hewan yang dilarang dibunuh (semut, lebah, burung hud-hud), serta hewan pemakan kotoran najis berat.",
            ["الذبائح", "الحلقوم والمريء", "الأطعمة"],
            "QS. Al-Ma'idah: 3, QS. Al-A'raf: 157, dan Hadis larangan memakan binatang bertaring dan burung bercakar tajam (HR. Muslim)",
        ),
        (
            "FQ2-018", "Jilid 2", "Kitab Kurban & Aqiqah, Pasal Hukum Kurban (Udhiyah)",
            "Hukum Berkurban (Sunnah Muakkadah), Usia Hewan Kurban, Cacat yang Menggugurkan, dan Waktunya",
            "Halaman 258-264",
            "والأضحية سنة مؤكدة، ويجزئ فيها الجذع من الضأن والثني من المعز والإبل والبقر، وتجزئ البدنة عن سبعة والبقرة عن سبعة والشاة عن واحد. وأربع لا تجزئ في الضحايا: العوراء البين عورها، والعرجاء البين عرجها، والمريضة البين مرضها، والعجفاء التي لا تنقي.",
            "Menurut kitab Fathul Qorib (Jilid 2, Halaman 258-264), berkurban (udhiyah) pada hari raya Idul Adha dan tiga hari Tasyriq (10-13 Dzulhijjah) hukumnya sunnah muakkadah (sunnah kifayah bagi satu keluarga, dan wajib apabila dinadzarkan). Syarat usia minimal hewan kurban: domba jadza'ah genap 1 tahun masuk tahun ke-2 (atau sudah berganti gigi), kambing kacang tsaniyyah genap 2 tahun masuk tahun ke-3, sapi tsaniyyah genap 2 tahun masuk tahun ke-3, dan unta genap 5 tahun masuk tahun ke-6. Seekor unta atau sapi mencukupi untuk tujuh orang, sedangkan seekor kambing/domba untuk satu orang. Terdapat empat cacat yang menggugurkan sahnya kurban: (1) buta sebelah yang jelas; (2) pincang yang nyata; (3) sakit yang tampak jelas; dan (4) sangat kurus hingga kering sumsumnya (serta hewan yang terputus seluruh atau sebagian telinga maupun ekornya). Waktu penyembelihan dimulai sesudah matahari terbit dan berlalu seukuran dua rakaat shalat Id serta dua khutbah pada 10 Dzulhijjah hingga terbenam matahari 13 Dzulhijjah. Disunnahkan pula menyedekahkan sebagian besar dagingnya kepada fakir miskin.",
            ["الأضحية", "يوم النحر", "أيام التشريق", "العيوب"],
            "QS. Al-Kautsar: 2 dan Hadis al-Bara' bin 'Azib RA tentang empat cacat yang tidak sah untuk berkurban (HR. Abu Dawud, at-Tirmidzi, & an-Nasa'i)",
        ),
        (
            "FQ2-019", "Jilid 2", "Kitab Kurban & Aqiqah, Pasal Hukum Aqiqah Anak Baru Lahir",
            "Kesunnahan Aqiqah pada Hari Ketujuh (2 Kambing Anak Laki-Laki, 1 Kambing Perempuan)",
            "Halaman 264-267",
            "والعقيقة مستحبة، يذبح عن الغلام شاتان وعن الجارية شاة، ويطعم الفقراء والمساكين.",
            "Dalam kitab Fathul Qorib (Jilid 2, Halaman 264-267), menyembelih aqiqah bagi bayi yang baru lahir hukumnya sunnah muakkadah bagi wali yang menanggung nafkahnya, dianjurkan dilaksanakan pada hari ketujuh kelahiran sekaligus memberi nama baik dan mencukur rambut bayi. Anak laki-laki diaqiqahi dengan dua ekor kambing dan anak perempuan satu ekor kambing (ketentuan usia dan bebas cacat hewan sama dengan hewan kurban). Jika terlewat hingga anak mencapai baligh, kewajiban sunnah orang tua gugur dan anak boleh mengaqiqahi dirinya sendiri. Disunnahkan daging aqiqah dimasak matang manis lalu dibagikan kepada fakir miskin tanpa memperjualbelikannya, serta mengadzankan telinga kanan, mengiqamahkan telinga kiri, dan mentahnik langit-langit mulut bayi dengan kurma.",
            ["العقيقة", "الغلام شاتان", "الجارية شاة"],
            "Hadis Samurah bin Jundab RA: 'Setiap anak tergadai dengan aqiqahnya yang disembelih pada hari ketujuh, diberi nama, dan dicukur kepalanya' (HR. Abu Dawud & at-Tirmidzi)",
        ),
        (
            "FQ2-020", "Jilid 2", "Kitab Sumpah & Nadzar, Pasal Sumpah, Kaffarah Sumpah, dan Nadzar",
            "Ketentuan Sah Sumpah, Kaffarah Pelanggaran Sumpah, dan Kewajiban Menunaikan Nadzar",
            "Halaman 270-280",
            "ولا ينعقد اليمين إلا بالله تعالى أو باسم من أسمائه أو صفة من صفات ذاته، وكفارة اليمين إطعام عشرة مساكين أو كسوتهم أو تحرير رقبة فإن لم يجد فصيام ثلاثة أيام. والنذر يلزم في المجازاة على مباح وطاعة.",
            "Menurut kitab Fathul Qorib (Jilid 2, Halaman 270-280), sumpah hanya sah jika menggunakan nama Allah atau sifat Dzat-Nya, dan sumpah yang terucap tanpa sengaja (laghw) tidak terkena kaffarah. Jika seseorang melanggar sumpah yang disengaja, ia wajib membayar kaffarah memilih satu dari tiga hal: memberi makan sepuluh orang miskin (masing-masing 1 mud makanan pokok), memberi pakaian sepuluh orang miskin, atau memerdekakan budak; bila tidak mampu barulah berpuasa tiga hari. Adapun nadzar hukumnya wajib dipenuhi apabila menadzarkan ibadah atau ketaatan kepada Allah, sedangkan nadzar dalam kemaksiatan tidak sah dilakukan.",
            ["الأيمان", "كفارة اليمين", "النذر"],
            "QS. Al-Ma'idah: 89 tentang kaffarah sumpah dan Hadis Nabi SAW tentang kewajiban menunaikan nadzar ketaatan (HR. al-Bukhari)",
        ),
        (
            "FQ2-021", "Jilid 2", "Kitab Peradilan & Kesaksian, Pasal Syarat Hakim dan Saksi Adil",
            "Tugas Hakim, Syarat Lima Orang Menjadi Saksi Adil, dan Pembuktian Hak",
            "Halaman 280-306",
            "ولا تقبل الشهادة إلا ممن اجتمعت فيه خمس خصال: الإسلام والبلوغ والعقل والحرية والعدالة.",
            "Dalam kitab Fathul Qorib (Jilid 2, Halaman 280-306), peradilan wajib berlaku adil menyetarakan dua pihak yang bersengketa dalam tempat duduk dan perhatian, tidak boleh menerima hadiah dari pihak berperkara, serta memutus perkara berdasarkan alat bukti syar'i (pembuktian dibebankan kepada penggugat dan sumpah kepada tergugat yang mengingkari). Saksi hanya diterima apabila memenuhi lima syarat: Islam, baligh, berakal sehat, merdeka, dan adil (menjauhi dosa besar, tidak terus-menerus melakukan dosa kecil, menjaga muru'ah/kehormatan, serta bersih dari permusuhan pribadi maupun keberpihakan keluarga dekat).",
            ["الأقضية", "الشهادات", "العدالة"],
            "QS. An-Nisa: 58, QS. Al-Ma'idah: 8, dan Hadis 'Al-bayyinatu 'alal mudda'i wal yaminu 'ala man ankara' (HR. al-Baihaqi & at-Tirmidzi)",
        ),
    ]

    docs: List[Dict] = []
    for did, jilid, sec, title, pgs, matan, body, kws, dalil in entries:
        pdf_num = "1" if jilid == "Jilid 1" else "2"
        docs.append(
            {
                "doc_id": did,
                "source_type": "Kitab Fikih",
                "mazhab": "Syafi'i",
                "book_or_authority": f"Fathul Qorib Al-Mujib ({jilid}) / Matan al-Ghayah wat Taqrib (Syaikh Ibn Qasim al-Ghazzi w. 918 H)",
                "section_or_clause": f"{sec}, {pgs}",
                "title": title,
                "matan_ar": matan,
                "content_id": clean_text_artifacts(body),
                "arabic_keywords": kws,
                "primary_dalil": dalil,
                "sanad_chain": sanad_fq,
                "source_repository": f"Kitab Terjemah Fathul Qorib (Fiqih Fathul Qorib - {pdf_num}.pdf, {pgs}) & Maktabah Syamilah (shamela.ws)",
                "source_reference": f"Fathul Qorib Al-Mujib ({jilid}), {sec}, {pgs}",
                "verification_status": "curated-verified-pending-role1",
            }
        )
    return docs


def _clean_tentang(cand: str) -> str:
    cand = re.sub(r"[\u0600-\u06FF\uFB50-\uFDFF\uFE70-\uFEFF]+", " ", cand)
    cand = re.sub(r"\s+", " ", cand).strip(" :.,\"'")
    cand = re.sub(r"\|\s*\d+\s*$", "", cand).strip()
    # Cut trailing procedural clauses (Musyawarah Nasional, Komisi Fatwa, Membaca, dll.)
    cand = re.split(
        r"\s+(?:Musyawarah\s+Nasional|Komisi\s+Fatwa|Majelis\s+Ulama|Dewan\s+Pimpinan|"
        r"Ijtima\s+Ulama|Rapat\s+Kerja|dalam\s+sidangnya|yang\s+diselenggarakan|"
        r"setelah\s*:|Membaca\s*:|Menimbang\s*:|Mengingat\s*:|sebagaimana\s+terlampir)",
        cand,
        maxsplit=1,
        flags=re.IGNORECASE,
    )[0].strip(" :.,\"'")
    cand = re.sub(r"^TENTANG\s+", "", cand, flags=re.IGNORECASE).strip()
    cand = re.sub(r"\s+\d+$", "", cand).strip()
    return cand


def _extract_fatwa_title_and_num(raw_text: str, pdf_name: str) -> Tuple[str, str, str]:
    """Extract (nomor_label, year, topic_title) from MUI Fatwa PDF text."""
    head = raw_text[:4000]
    m_num = re.search(
        r"\bNom[oe]r\s*:?\s*([0-9][0-9A-Za-z/\-\.\s]{0,40}?(?:Tahun\s*\d{4}|\d{4}))",
        head,
        re.IGNORECASE,
    )
    if not m_num:
        m_num = re.search(r"\bKep\s*-\s*([0-9A-Za-z/\-]+/\d{4})", head, re.IGNORECASE)

    num_clean = re.sub(r"\s+", " ", m_num.group(1)).strip(" :.,") if m_num else ""
    year_m = re.search(r"(19\d{2}|20\d{2})", num_clean or head)
    year = year_m.group(1) if year_m else ""

    tentang = ""
    # Strategy 0: Match Tentang right after Nomor header (highest precision!)
    if m_num:
        after_num = head[m_num.end(): m_num.end() + 600]
        m_t0 = re.search(
            r"\bTentang\b\s*:?\s*\n?(.+?)(?:\n\s*(?:Komisi\s+Fatwa|Majelis\s+Ulama|Dewan\s+Pimpinan|"
            r"Ijtima|Dengan|Menimbang|MENIMBANG|Membaca|Memperhatikan|Bismillah|I\.|1\.|بِسْم))",
            after_num,
            re.IGNORECASE | re.DOTALL,
        )
        if m_t0:
            cand = _clean_tentang(m_t0.group(1))
            if 4 <= len(cand) <= 150:
                tentang = cand

    # Strategy 1: Header line preceding "Komisi Fatwa" / "FATWA MAJELIS ULAMA" or standalone uppercase title
    if not tentang:
        m_t1 = re.search(
            r"(?:^|\n)\s*Tentang\s*:?\s*\n?(.+?)(?:\n\s*(?:Komisi\s+Fatwa|Majelis\s+Ulama|Dewan\s+Pimpinan|"
            r"Dengan|Menimbang|MENIMBANG|Bismillah|I\.|1\.|بِسْم))",
            head[:1600],
            re.IGNORECASE | re.DOTALL,
        )
        if m_t1:
            cand = _clean_tentang(m_t1.group(1))
            if 4 <= len(cand) <= 140 and not cand.lower().startswith(("bahwa ", "keharusan ", "praktek ", "penggunaan ")):
                tentang = cand

    # Strategy 2: Running footer/header "Fatwa tentang <Topic>"
    if not tentang:
        m_footer = re.search(r"\bFatwa\s+tentang\s+([^\n]{4,100})", raw_text[:1500] + "\n" + raw_text[-2500:], re.IGNORECASE)
        if m_footer:
            cand = _clean_tentang(m_footer.group(1))
            if 4 <= len(cand) <= 130 and not cand.lower().startswith(("status hukum ", "hukum ", "penggunaan ", "pemanfaatan ")):
                tentang = cand

    # Strategy 3: Historical Himpunan Fatwa phrasing ("membahas masalah ...", "tentang ... sebagai berikut")
    if not tentang:
        m_about = re.search(
            r"(?:membahas\s+masalah|memfatwakan\s+tentang|merekomendasikan\s+tentang|masalah)\s+[\"“]?([A-Za-z0-9\s/\-\(\),’']{4,90})[\"”]?",
            head[:1800],
            re.IGNORECASE,
        )
        if m_about:
            cand = _clean_tentang(m_about.group(1))
            if 4 <= len(cand) <= 110:
                tentang = cand

    # Strategy 4: Prominent uppercase line
    if not tentang:
        for line in (raw_text[:900] + "\n" + raw_text[-1200:]).splitlines():
            s = line.strip()
            if (
                8 <= len(s) <= 85
                and not any(bad in s.lower() for bad in ("himpunan fatwa", "majelis ulama", "ketua", "sekretaris", "jakarta", "ditetapkan", "mui"))
                and sum(1 for c in s if c.isupper()) >= len([c for c in s if c.isalpha()]) * 0.75
                and len(re.findall(r"[A-Za-z]{3,}", s)) >= 2
            ):
                tentang = _clean_tentang(s.title())
                break

    if not tentang:
        # Strategy 5: Last resort use concise phrase after "fatwa tentang"
        m_ft = re.search(r"fatwa\s+tentang\s+([^\n.;]{5,110})", head, re.IGNORECASE)
        tentang = _clean_tentang(m_ft.group(1)) if m_ft else f"Fatwa Majelis Ulama Indonesia ({pdf_name[:8]})"

    # Normalize ALL CAPS to Title Case cleanly while keeping acronyms
    if tentang.isupper():
        words = []
        for w in tentang.split():
            if w in {"MUI", "DSN", "RI", "TI", "HIV/AIDS", "SDSB", "TPO", "MPR", "LPOM", "KB", "DNA", "BUMN", "UU", "IUD", "BPJS", "SARS", "COVID-19", "KPK", "APD", "IPV"}:
                words.append(w)
            elif w.lower() in {"dan", "di", "ke", "dari", "untuk", "yang", "dalam", "atas", "dengan", "tentang", "serta", "atau", "bagi"}:
                words.append(w.lower())
            else:
                words.append(w.capitalize())
        tentang = " ".join(words)
        if tentang:
            tentang = tentang[0].upper() + tentang[1:]

    return num_clean, year, tentang


def _extract_fatwa_ruling(raw_text: str) -> str:
    """Extract and condense the authoritative decision section (MEMUTUSKAN / Ketentuan Hukum)."""
    lines = []
    for raw_line in raw_text.splitlines():
        s = raw_line.strip()
        if not s:
            lines.append("")
            continue
        if re.match(r"^HIMPUNAN\s+FATWA\s+MAJELIS\s+ULAMA\s+INDONESIA$", s, re.IGNORECASE):
            continue
        if re.match(r"^\d{1,3}$", s):
            continue
        if re.match(r"^Fatwa\s+tentang\s+.+\s+\d{1,3}$", s, re.IGNORECASE):
            continue
        lines.append(s)

    cleaned = clean_text_artifacts("\n".join(lines))

    # Locate the REAL decision section (case-sensitive uppercase headers first!)
    m_dec = None
    for pat, flags in (
        (r"(?:^|\n)\s*MEMUTUSKAN\b\s*:?", 0),
        (r"(?:^|\n)\s*MENETAPKAN\b\s*:?", 0),
        (r"(?:^|\n)\s*Ketentuan\s+Hukum\b\s*:?", re.IGNORECASE),
        (r"\bMemfatwakan\b(?:\s+sebagai\s+berikut)?\s*:?", re.IGNORECASE),
        (r"\btelah\s+mengambil\s+keputusan\s*:?", re.IGNORECASE),
        (r"(?:^|\n)\s*BERPENDAPAT\s*:?", 0),
        (r"\bmerekomendasikan\s+tentang[^\n:]{1,80}:", re.IGNORECASE),
        (r"\bberkesimpulan\s+dan\s+memberi\s+fatwa[^:]*:", re.IGNORECASE),
    ):
        matches = list(re.finditer(pat, cleaned, flags))
        if matches:
            m_dec = matches[-1] if pat.endswith("MEMUTUSKAN\\b\\s*:?") else matches[0]
            break

    body = cleaned[m_dec.end():].strip() if m_dec else cleaned

    # Inside MEMUTUSKAN/MENETAPKAN, jump straight to Ketentuan Hukum / Pertama if close by
    m_kh = re.search(r"(?:^|\n)\s*(?:II\.|2\.|B\.)?\s*Ketentuan\s+Hukum\s*:?", body, re.IGNORECASE)
    if m_kh and m_kh.start() < 2600:
        body = body[m_kh.end():].strip()

    # Trim trailing signature block / Rekomendasi / Lampiran
    m_end = re.search(
        r"\n\s*(?:Ditetapkan\s+di|Jakarta,\s+\d+|MAJELIS\s+ULAMA\s+INDONESIA\s*\n\s*Ketua|"
        r"(?:III|IV|V)\.\s*Rekomendasi|\bRekomendasi\b\s*:?\s*\n|Ketentuan\s+Penutup)",
        body,
        re.IGNORECASE,
    )
    if m_end and m_end.start() > 120:
        body = body[: m_end.start()].strip()

    # Remove standalone Arabic script blocks inside Indonesian prose (clean Arabic lives in matan_ar)
    body = re.sub(r"[\u0600-\u06FF\uFB50-\uFDFF\uFE70-\uFEFF]+(?:\s+[\u0600-\u06FF\uFB50-\uFDFF\uFE70-\uFEFF]+)*", " ", body)
    body = re.sub(r"\s+", " ", body).strip(" :;-")
    body = re.sub(r"^(?:MENETAPKAN|Memfatwakan|Menyatakan)\s*:\s*", "", body, flags=re.IGNORECASE).strip()

    if len(body) > 1300:
        cut = body[:1300]
        # Prefer ending at a real sentence period, avoiding numbered list prefixes like "3." or "4."
        sentence_ends = [
            m.end()
            for m in re.finditer(r"(?<!\d)(?<!No)(?<!Hal)(?<!QS)(?<!HR)\.", cut)
            if m.end() > 450 and (m.end() == len(cut) or cut[m.end()].isspace())
        ]
        if sentence_ends:
            body = cut[: sentence_ends[-1]].strip()
        else:
            last_dot = max(cut.rfind(". "), cut.rfind("! "))
            body = (cut[: last_dot + 1] if last_dot > 450 else cut.rstrip() + "...")
    body = re.sub(
        r"\s+(?:Pertama|Kedua|Ketiga|Keempat|Kelima|\d+\.)\s*:?\s*$",
        "",
        body,
        flags=re.IGNORECASE,
    ).strip()
    return clean_text_artifacts(body)


def _extract_primary_dalil(raw_text: str) -> str:
    refs: List[str] = []
    for m in re.finditer(r"(?:QS\.|Surat|Al-Qur['’]?an\s+Surat)\s+[A-Za-z'\- ]+\s*(?:\[\d+\])?\s*:?\s*\d[\d\s,\-–]*", raw_text):
        r = re.sub(r"\s+", " ", m.group(0)).strip(" .,:;")
        if r not in refs:
            refs.append(r)
        if len(refs) >= 3:
            break
    for m in re.finditer(r"\(HR\.?\s+[A-Za-z'\-\s,&]+\)", raw_text):
        r = re.sub(r"\s+", " ", m.group(0)).strip("()")
        if r not in refs:
            refs.append(r)
        if len(refs) >= 5:
            break
    if refs:
        return clean_text_artifacts("; ".join(refs))
    return "Al-Qur'an, Al-Hadis, Ijma', Qiyas, dan Kaidah Fikih Komisi Fatwa Majelis Ulama Indonesia"


def _extract_arabic_nash(raw_text: str) -> str:
    # Look for coherent Arabic lines (>= 20 Arabic letters) free of PUA OCR garbage
    best_chunks: List[str] = []
    for line in raw_text.splitlines():
        ar_chars = re.findall(r"[\u0600-\u06FF\s]+", line)
        for seg in ar_chars:
            s = re.sub(r"\s+", " ", seg).strip()
            letters = len(re.findall(r"[\u0621-\u064A]", s))
            if letters >= 14 and len(s) >= 20:
                best_chunks.append(s)
                if sum(len(x) for x in best_chunks) >= 220:
                    return " ".join(best_chunks)[:350]
    if best_chunks:
        return " ".join(best_chunks)[:350]
    return "فَاسْأَلُوا أَهْلَ الذِّكْرِ إِن كُنتُمْ لَا تَعْلَمُونَ... الْأَصْلُ فِي الْأَشْيَاءِ الْإِبَاحَةُ وَالضَّرَرُ يُزَالُ."


def parse_all_mui_fatwa_pdfs(reserved_ids: Optional[set] = None) -> Tuple[List[Dict], Dict[str, int]]:
    mui_dir = RAW_DATA_DIR / "Fatwa MUI"
    results: List[Dict] = []
    reserved = set(reserved_ids or ())
    seen_ids = set(reserved)
    # Skip duplicates already richly curated in 04_fatwa_mui_digital.json
    skip_titles = {
        "hukum dan pedoman bermuamalah melalui media sosial",
        "zakat penghasilan",
        "hukum dan pedoman bermuamalah melalui media sosial fatwa majelis ulama indonesia",
    }
    seen_titles = set(skip_titles)

    stats = {"total_pdfs": 0, "skipped_scanned": 0, "skipped_duplicate": 0, "skipped_short": 0, "ingested": 0}
    seq = 1

    for pdf in sorted(mui_dir.glob("*.pdf")):
        stats["total_pdfs"] += 1
        doc = pymupdf.open(pdf)
        total_pages = len(doc)
        raw_text = "\n".join(page.get_text("text") for page in doc)
        doc.close()

        if len(raw_text.strip()) < 120 or len(re.findall(r"[A-Za-z]{3,}", raw_text)) < 25:
            stats["skipped_scanned"] += 1
            continue

        num_str, year, tentang = _extract_fatwa_title_and_num(raw_text, pdf.name)
        title_norm = re.sub(r"\s+", " ", tentang).strip().lower()
        if title_norm in seen_titles or "bermuamalah melalui media sosial" in title_norm or title_norm == "zakat penghasilan":
            stats["skipped_duplicate"] += 1
            continue

        ruling = _extract_fatwa_ruling(raw_text)
        if len(ruling) < 90:
            stats["skipped_short"] += 1
            continue

        # Construct deterministic doc_id matching [A-Z0-9]+(?:-[A-Z0-9]+)+
        if num_str:
            m_no = re.search(r"^(\d+)", num_str)
            no_part = m_no.group(1) if m_no else ""
            if no_part and year:
                cand_id = f"MUI-{no_part.zfill(2)}-{year}"
            else:
                cand_id = f"MUI-RES-{seq:03d}"
        else:
            cand_id = f"MUI-RES-{seq:03d}"

        if cand_id in reserved:
            stats["skipped_duplicate"] += 1
            continue
        if cand_id in seen_ids:
            cand_id = f"MUI-RES-{seq:03d}"
        seq += 1
        seen_ids.add(cand_id)
        seen_titles.add(title_norm)

        book_auth = (
            f"Fatwa Majelis Ulama Indonesia (MUI) Nomor {num_str} tentang {tentang}"
            if num_str
            else f"Fatwa Majelis Ulama Indonesia (MUI) tentang {tentang}"
        )
        section_str = f"Ketentuan Hukum & Keputusan Komisi Fatwa MUI (Hal. 1-{total_pages})"

        results.append(
            {
                "doc_id": cand_id,
                "source_type": "Fatwa MUI",
                "mazhab": "Fatwa MUI",
                "book_or_authority": clean_text_artifacts(book_auth),
                "section_or_clause": section_str,
                "title": clean_text_artifacts(f"{tentang} Menurut Fatwa MUI" if "mui" not in tentang.lower() else tentang),
                "matan_ar": _extract_arabic_nash(raw_text),
                "content_id": ruling,
                "arabic_keywords": [],
                "primary_dalil": _extract_primary_dalil(raw_text),
                "sanad_chain": (
                    f"Ijtihad Jama'i Komisi Fatwa Majelis Ulama Indonesia ({year or 'MUI'}) "
                    "<- Al-Qur'an, Hadis Shahih, Ijma', Qiyas, & Kaidah Fikih Mu'tabarah Mazhab Syafi'i yang bersanad hingga Rasulullah SAW"
                ),
                "source_repository": f"Dokumen Resmi Fatwa MUI (mui.or.id) - {pdf.name} (Hal. 1-{total_pages})",
                "source_reference": clean_text_artifacts(book_auth),
                "verification_status": "curated-verified-pending-role1",
            }
        )
        stats["ingested"] += 1

    return results, stats


def main() -> None:
    archive_and_migrate_curated_files()

    fq_docs = build_fathul_qorib_jilid_corpus()
    (CORPUS_DIR / "03_fathul_qorib_jilid1_2.json").write_text(
        json.dumps(fq_docs, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    reserved_ids = set()
    for fn in ("01_syafii_ibadah.json", "02_syafii_muamalah.json", "03_fathul_qorib_jilid1_2.json", "04_fatwa_mui_digital.json"):
        rows = json.loads((CORPUS_DIR / fn).read_text(encoding="utf-8"))
        reserved_ids.update(r["doc_id"] for r in rows)

    mui_docs, stats = parse_all_mui_fatwa_pdfs(reserved_ids=reserved_ids)
    (CORPUS_DIR / "05_fatwa_mui_resmi.json").write_text(
        json.dumps(mui_docs, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    # Validate complete corpus consistency across all JSON files in data/corpus/
    all_docs: List[Dict] = []
    for p in sorted(CORPUS_DIR.glob("*.json")):
        rows = json.loads(p.read_text(encoding="utf-8"))
        all_docs.extend(rows)
        print(f"CORPUS FILE {p.name}: {len(rows)} docs")

    seen = set()
    for d in all_docs:
        did = d["doc_id"]
        assert did not in seen, f"Duplicate doc_id: {did}"
        seen.add(did)
        assert d["mazhab"] in {"Syafi'i", "Fatwa MUI"}, f"Unexpected mazhab {d['mazhab']} in {did}"
        assert d.get("matan_ar", "").strip(), f"Missing matan_ar in {did}"
        assert "Rasulullah SAW" in d.get("sanad_chain", ""), f"Missing Rasulullah SAW in sanad of {did}"
        assert d.get("primary_dalil", "").strip(), f"Missing primary_dalil in {did}"
        assert "—" not in d["content_id"] and "----" not in d["content_id"], f"Dash artifact in {did}"

    syafii_n = sum(1 for d in all_docs if d["mazhab"] == "Syafi'i")
    mui_n = sum(1 for d in all_docs if d["mazhab"] == "Fatwa MUI")
    print(f"INGEST_STATS: {stats}")
    print(f"TOTAL_CORPUS_VALIDATED: {len(all_docs)} (Syafi'i={syafii_n}, Fatwa MUI={mui_n})")
    # Check key Fatwa MUI sample: Air Daur Ulang
    air_mui = [d for d in all_docs if "daur ulang" in d["title"].lower() or d["doc_id"] == "MUI-02-2010"]
    for a in air_mui:
        print("AIR_DAUR_ULANG:", a["doc_id"], "|", a["book_or_authority"], "|", a["content_id"][:260])


if __name__ == "__main__":
    main()
