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
            "FQ1-009", "Jilid 1", "Kitab Shalat, Pasal Hukum Pakaian, Sutra, Emas, dan Cincin Laki-Laki",
            "Keharaman Memakai Cincin Emas, Pakaian Sutra, dan Batas Cincin Perak bagi Laki-Laki",
            "Halaman 213-215",
            "ويحرم على الرجال لبس الحرير والتختم بالذهب ويحل للنساء، ويستحب للرجل التختم بالفضة.",
            "Menurut kitab Fathul Qorib (Jilid 1, Halaman 213-215), haram hukumnya bagi laki-laki memakai pakaian berbahan sutra murni (maupun campuran yang dominan sutra berdasarkan timbangannya) serta haram memakai cincin atau perhiasan emas sedikit maupun banyak dalam kondisi longgar, kecuali darurat pengobatan (seperti penyambung hidung atau gigi dari emas). Sebaliknya, sutra dan emas halal bagi perempuan. Adapun bagi laki-laki disunnahkan memakai cincin perak selama kadar dan jumlahnya wajar menurut adat setempat ('urf) dan tidak menyerupai perhiasan perempuan, serta yang paling utama dipakai pada jari kelingking tangan kanan.",
            ["تحريم الحرير", "الذهب", "التختم بالفضة", "الرجال"],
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
        (
            "FQ1-013", "Jilid 1", "Kitab Thaharah, Pasal Istinja' dan Adab Buang Hajat",
            "Kewajiban Istinja' dengan Air atau Tiga Batu serta Adab Buang Hajat",
            "Halaman 43-47",
            "والاستنجاء واجب من البول والغائط، والأفضل أن يستنجي بالأحجار ثم يتبعها بالماء.",
            "Menurut kitab Fathul Qorib (Jilid 1, Halaman 43-47), istinja' (bersuci setelah buang air kecil atau buang air besar) hukumnya wajib dilakukan dengan air atau dengan batu/benda keras suci bukan makanan atau barang terhormat, minimal tiga kali usapan hingga bersih. Yang paling utama adalah mengusap dengan tiga batu lebih dahulu lalu menyusul dengan membasuh air. Jika memilih salah satu saja maka memakai air lebih utama karena menghilangkan bentuk najis sekaligus bekasnya. Orang yang buang hajat di tempat terbuka wajib menjauhi menghadap maupun membelakangi kiblat kecuali di ruangan WC tertutup atau berpenutup setinggi dua pertiga dzira' dalam jarak maksimal tiga dzira', serta dilarang buang air di air tenang, bawah pohon berbuah, jalan umum, tempat berteduh, atau liang tanah.",
            ["الاستنجاء", "قضاء الحاجة", "الأحجار", "الماء"],
            "Hadis Anas bin Malik RA dan hadis Salman al-Farisi RA tentang larangan menghadap kiblat dan kewajiban bersuci minimal tiga batu saat istinja' (HR. al-Bukhari & Muslim)",
        ),
        (
            "FQ1-014", "Jilid 1", "Kitab Thaharah, Pasal Perkara yang Membatalkan Wudhu",
            "Lima Pembatal Wudhu termasuk Sentuhan Kulit Lawan Jenis Non-Mahram",
            "Halaman 48-55",
            "والذي ينقض الوضوء خمسة أشياء: ما خرج من السبيلين، والنوم على غير هيئة المتمكن، وزوال العقل بسكر أو مرض، ولمس الرجل المرأة الأجنبية من غير حائل، ومس فرج الآدمي بباطن الكف.",
            "Dalam kitab Fathul Qorib (Jilid 1, Halaman 48-55), perkara yang membatalkan wudhu ada lima: (1) keluarnya sesuatu dari jalan depan (qubul) atau belakang (dubur) dalam keadaan hidup selain air mani; (2) tidur dalam posisi pantat tidak menempel mantap pada tempat duduknya; (3) hilang kesadaran akal sebab mabuk, pingsan, gila, atau sakit ayan; (4) bersentuhannya kulit laki-laki dan kulit perempuan lain bukan mahram yang sama-sama telah mencapai usia bersyahwat menurut 'urf secara langsung tanpa penghalang (kain/pemisah); dan (5) menyentuh kemaluan manusia atau lingkar dubur (menurut qaul jadid) memakai telapak tangan atau jari bagian dalam.",
            ["نواقض الوضوء", "لمس المرأة الأجنبية", "مس الفرج"],
            "QS. An-Nisa: 43 / QS. Al-Ma'idah: 6 tentang menyentuh perempuan (aw lamastumun nisa') serta hadis Ali dan Shafwan bin Assal RA tentang batalnya wudhu",
        ),
        (
            "FQ1-015", "Jilid 1", "Kitab Thaharah, Pasal Tato, Bagian Tubuh Wajib Basuh saat Wudhu & Mandi",
            "Hukum Tato Saat Wudhu dan Mandi Wajib (Kewajiban Menghilangkan atau Dima'fu)",
            "Halaman 63-64",
            "وإذا كان على جسده وشم يمنع وصول الماء إلى البشرة وجب إزالته إن لم يخش ضررا، فإن شق أو خيف الضرر عفي عنه.",
            "Menurut kitab Fathul Qorib (Jilid 1, Halaman 63-64), ketika berwudhu dan mandi wajib air harus sampai secara menyeluruh ke permukaan kulit luar, bagian sekitar lubang telinga, maupun lipatan badan yang tampak. Mengenai status orang bertato saat berwudhu dan mandi wajib: apabila tinta atau zat tato menghalangi sampainya air ke permukaan kulit maka wajib dihilangkan terlebih dahulu sepanjang dapat dihilangkan tanpa menimbulkan bahaya bagi tubuh atau kesehatan; namun apabila penghilangan tato tersebut tidak mungkin dilakukan atau dikhawatirkan menimbulkan bahaya medis (mudarat berat), maka keberadaannya dimaafkan (dima'fu) dan wudhu maupun mandinya dihukumi sah.",
            ["الوشم", "وصول الماء", "الوضوء", "الغسل"],
            "Hadis Nabi SAW melaknat pembuat tato dan yang meminta ditato (HR. al-Bukhari & Muslim) beserta kaidah kemudahan/dima'fu saat penghilangan membahayakan dalam fikih Syafi'iyah",
        ),
        (
            "FQ1-016", "Jilid 1", "Kitab Thaharah, Pasal Darah Haid, Nifas, dan Istihadhah",
            "Ketentuan Masa Haid, Darah Nifas Maksimal 60 Hari, Istihadhah, dan Delapan Larangan",
            "Halaman 101-116",
            "ويخرج من الفرج ثلاثة دماء: دم الحيض ودم النفاس ودم الاستحاضة. وأكثر النفاس ستون يوما وغالبه أربعون يوما، وأقله لحظة.",
            "Dalam kitab Fathul Qorib (Jilid 1, Halaman 101-116), darah yang keluar dari kemaluan wanita ada tiga macam: (1) Haid (darah alami sehat di usia minimal 9 tahun qamariyah; paling singkat 1 hari 1 malam / 24 jam, umumnya 6 atau 7 hari, paling lama 15 hari 15 malam; masa suci antara dua haid minimal 15 hari); (2) Nifas (darah yang keluar setelah melahirkan; paling singkat sekejap, umumnya 40 hari, dan paling lama 60 hari terhitung sejak bayi keluar); dan (3) Istihadhah (darah penyakit di luar hari haid dan nifas, wajib tetap shalat dan puasa dengan berwudhu tiap masuk waktu sesudah dibasuh dan disumbat). Wanita yang sedang haid maupun nifas diharamkan delapan hal: mendirikan shalat, berpuasa, membaca Al-Qur'an dengan niat tilawah, menyentuh dan membawa mushaf (termasuk terjemahnya), berdiam di masjid (muktsu), thawaf, bersetubuh, dan bersenang-senang antara pusar dan lutut, serta wajib qadha puasa namun tidak wajib qadha shalat.",
            ["الحيض", "النفاس", "الاستحاضة", "محرمات الحيض والنفاس"],
            "QS. Al-Baqarah: 222 tentang larangan mendekati istri saat haid serta istiqra' (penelitian) Imam asy-Syafi'i tentang batas haid, nifas 40-60 hari, dan kewajiban mustahadhah",
        ),
        (
            "FQ1-017", "Jilid 1", "Kitab Shalat, Pasal Perbedaan Shalat Perempuan dan Laki-Laki serta Aurat",
            "Lima Perbedaan Tata Cara Shalat Perempuan dengan Laki-Laki dan Batas Aurat",
            "Halaman 157-160",
            "والمرأة تخالف الرجل في خمسة أشياء: فالرجل يجافي مرفقيه عن جنبيه ويقل بطنه عن فخذيه ويجهر في موضع الجهر ويسبح، وعورة الرجل ما بين سرته وركبته. والمرأة تضم بعضها إلى بعض.",
            "Menurut Fathul Qorib (Jilid 1, Halaman 157-160), tata cara shalat perempuan berbeda dari laki-laki dalam lima hal: (1) laki-laki merenggangkan siku dari lambung saat rukuk dan sujud, sedangkan perempuan menghimpitkannya ke badan; (2) laki-laki menjauhkan perut dari paha saat sujud dan rukuk, sedangkan perempuan menempelkannya; (3) laki-laki mengeraskan suara pada bacaan jahr, sedangkan perempuan melirihkannya apabila ada laki-laki non-mahram di sekitarnya; (4) ketika mengingatkan imam yang keliru laki-laki membaca tasbih ('Subhanallah'), sedangkan perempuan bertepuk dengan memukulkan telapak tangan kanan ke punggung tangan kiri; dan (5) aurat laki-laki ialah antara pusar dan lutut, sedangkan seluruh badan perempuan merdeka ialah aurat saat shalat kecuali wajah dan kedua telapak tangannya.",
            ["صلاة المرأة", "العورة", "التسبيح", "التصفيق"],
            "Hadis Nabi SAW: 'Tasbih itu bagi kaum laki-laki dan tepuk tangan bagi kaum perempuan' (HR. al-Bukhari & Muslim) beserta hadis batas aurat perempuan saat shalat",
        ),
        (
            "FQ1-018", "Jilid 1", "Kitab Shalat, Pasal Waktu-Waktu Makruh untuk Shalat Sunnah",
            "Lima Waktu yang Dilarang (Makruh Tahrim) Mengerjakan Shalat Sunnah Tanpa Sebab",
            "Halaman 169-171",
            "وخمسة أوقات لا يصلى فيها إلا صلاة لها سبب: بعد صلاة الصبح حتى تطلع الشمس، وعند طلوعها حتى تتكامل وترتفع قدر رمح.",
            "Dalam kitab Fathul Qorib (Jilid 1, Halaman 169-171), terdapat lima waktu yang dimakruhkan secara tahrim (dan tidak sah) mengerjakan shalat sunnah mutlak yang tidak memiliki sebab terdahulu maupun sebab bersamaan: (1) sesudah shalat Subuh hingga matahari terbit; (2) saat matahari mulai terbit sampai naik setinggi tombak; (3) ketika matahari tepat di tengah langit (waktu istiwa') hingga condong ke barat, kecuali hari Jumat; (4) sesudah shalat Ashar hingga matahari terbenam; dan (5) saat matahari hampir terbenam hingga sempurna terbenam. Larangan tersebut dikecualikan untuk shalat qadha wajib, tahiyatul masjid, shalat gerhana, dan seluruh shalat di tanah haram Makkah.",
            ["أوقات الكراهة", "صلاة لها سبب", "الاستواء"],
            "Hadis Uqbah bin Amir dan Abu Sa'id al-Khudri RA tentang larangan shalat pada lima waktu tersebut kecuali shalat yang mempunyai sebab (HR. al-Bukhari & Muslim)",
        ),
        (
            "FQ1-019", "Jilid 1", "Kitab Shalat, Pasal Tata Cara Shalat Khauf (Dalam Kondisi Terancam)",
            "Tiga Bentuk Shalat Khauf dalam Keadaan Perang atau Bahaya Serangan Musuh",
            "Halaman 208-213",
            "وصلاة الخوف على ثلاثة أضرب: أن يكون العدو في غير جهة القبلة، وأن يكون في جهة القبلة، وأن يكون في شدة الخوف التحام الحرب.",
            "Menurut kitab Fathul Qorib (Jilid 1, Halaman 208-213), shalat khauf (shalat dalam situasi terancam musuh) memiliki tiga pola utama dalam fikih Syafi'i: (1) apabila musuh tidak di arah kiblat dan jumlah sedikit, pasukan dibagi dua kelompok bergantian menjaga dan shalat satu rakaat bersama imam seperti shalat Nabi di Dzatir Riqa'; (2) apabila musuh berada di arah kiblat dalam medan terbuka, imam membuat dua shaf dan sujud bergantian seperti shalat 'Asfan; dan (3) dalam kondisi perang berkecamuk (syiddatul khauf), masing-masing prajurit shalat semampunya berjalan kaki atau berkendara tanpa syarat menghadap kiblat dan dimaafkan banyaknya gerakan menangkis musuh.",
            ["صلاة الخوف", "ذات الرقاع", "عسفان", "شدة الخوف"],
            "QS. An-Nisa: 101-102 dan QS. Al-Baqarah: 239 tentang keringanan shalat khauf sambil berjalan kaki atau berkendara saat berkecamuk perang",
        ),
        (
            "FQ1-020", "Jilid 1", "Kitab Zakat, Pasal Nishab Emas, Perak, dan Perhiasan Gelang/Begel yang Diharamkan",
            "Nishab Zakat Emas dan Perak serta Keharaman Perhiasan Gelang dan Begel bagi Laki-Laki",
            "Halaman 243-245",
            "ونصاب الذهب عشرون مثقالا وفيه ربع العشر، ونصاب الفضة مائتا درهم وفيه ربع العشر خمسة دراهم، وتجب الزكاة في الحلي المحرم كالسوار والخلخال للرجل والخنثى.",
            "Menurut kitab Fathul Qorib (Jilid 1, Halaman 243-245), nishab zakat emas ialah 20 mitsqal (sekitar 77,58 gram menurut takaran kitab syuruh Jombang / sekitar 85 gram menurut konversi resmi modern) dan nishab zakat perak ialah 200 dirham (sekitar 543,35 gram), dengan kadar wajib zakat 2,5% (seperempat puluh) sesudah genap setahun (haul). Perhiasan emas atau perak yang halal dipakai (seperti perhiasan perempuan yang tidak berlebihan/israf dan cincin perak laki-laki sesuai 'urf) tidak wajib dizakati; sebaliknya perhiasan yang diharamkan syara' untuk dipakai, secara tegas kitab menyebutkan seperti perhiasan berupa gelang (tangan) maupun begel (gelang kaki atau gelang tangan yang biasa dipakai) bagi laki-laki dan khuntsa hukum memakainya adalah haram dan tetap wajib dizakati apabila mencapai nishab dan haul.",
            ["نصاب الذهب والفضة", "الحلي المحرم", "السوار", "الخلخال", "الرجال"],
            "Hadis riwayat Muslim: 'Perak yang kurang dari lima uqiyah tidak wajib dizakati' serta kaidah fikih Syafi'iyah tentang haramnya gelang (siwar), begel/gelang kaki (khalkhal), dan perhiasan wanita bagi laki-laki",
        ),
        (
            "FQ1-021", "Jilid 1", "Kitab Zakat, Pasal Nishab Hewan Ternak (Unta, Sapi, Kambing) & Khulthah",
            "Ketentuan Nishab Zakat Unta, Sapi, Kambing, dan Harta Perserikatan (Khulthah)",
            "Halaman 233-242",
            "وأول نصاب الإبل خمس وفيها شاة، وأول نصاب البقر ثلاثون وفيها تبيع، وأول نصاب الغنم أربعون وفيها شاة جذعة من الضأن أو ثنية من المعز.",
            "Dalam kitab Fathul Qorib (Jilid 1, Halaman 233-242), syarat wajib zakat hewan ternak yang digembalakan bebas setahun penuh (sa'imah) meliputi: (1) Unta, nishab pertama 5 ekor wajib zakat 1 kambing, 25 ekor wajib unta bintu makhadh (usia 1 tahun), 36 ekor unta bintu labun (2 tahun), 46 ekor hiqqah (3 tahun), 61 ekor jadza'ah (4 tahun); (2) Sapi, nishab pertama 30 ekor wajib 1 ekor tabi' (1 tahun masuk 2), dan 40 ekor wajib 1 musinnah (2 tahun masuk 3); (3) Kambing/domba, nishab pertama 40 ekor wajib 1 domba umur 1 tahun atau kambing kacang umur 2 tahun, lalu 121 ekor wajib 2 kambing, dan 201 ekor wajib 3 kambing. Dua mitra yang menyatukan kandang, gembala, pejantan, tempat minum, dan pemerah (khulthah) dihitung zakatnya seperti harta satu pemilik.",
            ["زكاة النعم", "نصاب الإبل", "نصاب البقر", "نصاب الغنم", "الخلطة"],
            "Hadis Abu Bakar ash-Shiddiq RA tentang surat ketetapan Rasulullah SAW mengenai kadar wajib zakat unta, sapi, kambing, dan harta perserikatan (HR. al-Bukhari)",
        ),
        (
            "FQ1-022", "Jilid 1", "Kitab Zakat, Pasal Zakat Tanaman, Buah-Buahan, Perdagangan, & Rikaz",
            "Nishab Zakat Pertanian (5 Wasaq, 5%-10%), Harta Dagangan (Tijarah), Tambang, dan Rikaz",
            "Halaman 246-251",
            "ونصاب الزروع والثمار خمسة أوسق... إن سقيت بماء السماء ففيها العشر وإن سقيت بدولاب أو نضح فنصف العشر، وعروض التجارة تقوم عند آخر الحول وتزكى ربع العشر، وفي الركاز الخمس.",
            "Menurut kitab Fathul Qorib (Jilid 1, Halaman 246-251), hasil tanaman makanan pokok (beras, padi, jagung, gandum) serta buah kering kurma dan anggur wajib dizakati jika mencapai 5 wasaq (1.600 kati Baghdad; sekitar 815,7 kg beras putih menurut Syekh Ma'sum Jombang). Kadar zakatnya 10% apabila diairi air hujan atau irigasi tanpa biaya, dan 5% apabila memakai biaya pengairan atau pompa diesel. Harta perdagangan (tijarah) dihitung nilai modal plus laba di akhir tahun (haul); bila mencapai nishab emas/perak wajib dikeluarkan 2,5%. Hasil tambang emas-perak langsung dizakati 2,5% tanpa menunggu haul, sedangkan harta temuan jahiliyah (rikaz) zakatnya 20% (seperlima).",
            ["زكاة الزروع", "عروض التجارة", "المعادن", "الركاز"],
            "Hadis Nabi SAW tentang batas nishab lima wasaq (HR. al-Bukhari & Muslim) dan kadar sepersepuluh atau setengah sepersepuluh pada hasil pertanian serta seperlima pada harta rikaz",
        ),
        (
            "FQ1-023", "Jilid 1", "Kitab Zakat, Pasal Zakat Fitrah dan Delapan Golongan Penerima Zakat",
            "Syarat Wajib Zakat Fitrah (1 Sha' Makanan Pokok) dan Delapan Ashnaf Mustahik",
            "Halaman 252-256",
            "وتجب زكاة الفطر بثلاثة أشياء: الإسلام وبغروب الشمس من آخر يوم من شهر رمضان ووجود الفضل عن قوته وقوت عياله، وتدفع إلى الأصناف الثمانية.",
            "Dalam kitab Fathul Qorib (Jilid 1, Halaman 252-256), zakat fitrah wajib ditunaikan bagi setiap Muslim yang hidup saat matahari terbenam akhir Ramadhan dan memiliki kelebihan harta di atas kebutuhan pangan diri serta keluarga pada malam dan hari raya Idul Fitri, sebesar 1 sha' (4 mud, sekitar 2,5-2,75 kg bahan makanan pokok daerah setempat, seperti beras; mayoritas ulama Syafi'iyah mewajibkan berupa bahan makanan pokok sebelum shalat Id dan makruh menundanya hingga matahari terbenam hari raya). Seluruh zakat wajib disalurkan hanya kepada delapan golongan (ashnaf) sesuai QS. At-Taubah: 60 yaitu: fakir, miskin, amil zakat, muallaf, riqab (pembebasan budak), gharimin (orang terlilit utang), fi sabilillah, dan ibnu sabil (musafir kehabisan bekal).",
            ["زكاة الفطر", "الأصناف الثمانية", "المستحقون"],
            "QS. At-Taubah: 60 tentang delapan golongan penerima zakat dan Hadis Ibnu Umar RA bahwa Rasulullah SAW mewajibkan zakat fitrah satu sha' kurma atau gandum (HR. al-Bukhari & Muslim)",
        ),
        (
            "FQ1-024", "Jilid 1", "Kitab Puasa, Pasal Hari Haram Puasa, Kafarat Jima' Ramadhan, & Qadha",
            "Lima Hari Haram Berpuasa, Kafarat Bersetubuh Siang Ramadhan, dan Fidyah Lansia/Hamil",
            "Halaman 272-279",
            "ويحرم صيام خمسة أيام: العيدان وأيام التشريق الثلاثة، ويكره تحريما صوم يوم الشك، ومن وطئ في نهار رمضان فعليه القضاء والكفارة.",
            "Menurut Fathul Qorib (Jilid 1, Halaman 272-279), haram berpuasa pada lima hari: Hari Raya Idul Fitri, Hari Raya Idul Adha, dan tiga hari Tasyriq (11, 12, 13 Dzulhijjah), serta makruh tahrim berpuasa pada hari Syak (30 Sya'ban) tanpa kebiasaan sunnah atau qadha. Siapa sengaja membatalkan puasa Ramadhan dengan bersetubuh (jima') di siang hari wajib mengqadha puasa dan membayar kafarat berat berupa memerdekakan budak mukmin, atau berpuasa dua bulan berturut-turut, atau memberi makan 60 orang miskin masing-masing 1 mud. Adapun lansia lemah membayar fidyah 1 mud makanan pokok per hari, musafir atau orang sakit berat mengqadha, sedangkan wanita hamil atau menyusui jika hanya khawatir terhadap janin/bayinya wajib qadha sekaligus membayar fidyah 1 mud.",
            ["الأيام المحرمة", "يوم الشك", "كفارة الجماع", "الفدية"],
            "Hadis larangan puasa dua hari raya dan hari Tasyriq serta hadis Abu Hurairah RA tentang kafarat orang yang bersetubuh di siang Ramadhan (HR. al-Bukhari & Muslim)",
        ),
        (
            "FQ2-022", "Jilid 2", "Kitab Muamalah, Pasal Hajr (Larangan Membelanjakan Harta)",
            "Enam Golongan Terhalang Tasharruf Harta (Hajr): Anak Kecil, Orang Gila, Safih, Muflis, Sakit Parah",
            "Halaman 20-24",
            "والحجر على ستة: الصبي والمجنون والسفيه والمفلس والمريض المخوف عليه والعبد الذي لم يؤذن له في التجارة.",
            "Dalam kitab Fathul Qorib (Jilid 2, Halaman 20-24), terdapat enam golongan yang dibatasi kewenangannya dalam membelanjakan harta (mahjur 'alaih): anak kecil belum baligh, orang gila, orang dungu boros (safih), orang pailit (muflis) yang utangnya melebihi hartanya demi melindungi hak kreditur, orang sakit parah mengkhawatirkan kematian pada harta melebihi sepertiga demi hak ahli waris, serta hamba sahaya tanpa izin tuannya. Transaksi harta anak kecil, orang gila, dan safih tidak sah tanpa wali, sedangkan muflis tidak sah membelanjakan aset benda fisiknya meski akad nikah atau talaknya tetap sah.",
            ["الحجر", "السفيه", "المفلس", "تصرف المريض"],
            "QS. An-Nisa: 5-6 tentang larangan menyerahkan harta kepada orang yang belum sempurna akalnya (sufaha') dan ketetapan Rasulullah SAW dalam kasus pailitnya Mu'adz bin Jabal RA",
        ),
        (
            "FQ2-023", "Jilid 2", "Kitab Muamalah, Pasal Iqrar (Pengakuan Hak Allah & Hak Adami)",
            "Syarat Sah Pengakuan (Iqrar), Perbedaan Hak Allah dan Hak Manusia, serta Istitsna'",
            "Halaman 41-46",
            "والمقر به ضربان: حق الله تعالى وحق الآدمي؛ فحق الله يصح الرجوع عنه، وحق الآدمي لا يصح الرجوع عنه، ويفتقر صحة الإقرار إلى البلوغ والعقل والاختيار.",
            "Menurut kitab Fathul Qorib (Jilid 2, Halaman 41-46), iqrar (pengakuan seseorang atas kewajiban hak terhadap dirinya) sah apabila memenuhi syarat baligh, berakal sehat, suka rela tanpa paksaan, dan cakap mengelola harta (rusydu) bila menyangkut harta. Pengakuan terkait hak Allah (seperti had zina atau pencurian) sah dicabut kembali dengan menyarankan penutupan aib, sedangkan pengakuan hak sesama manusia (utang, ghashab, qadzaf) tidak dapat ditarik kembali. Pengecualian (istitsna') sah jika bersambung ucapan langsung dan tidak menghabiskan seluruh jumlah yang diakui.",
            ["الإقرار", "حق الله", "حق الآدمي", "الاستثناء"],
            "QS. An-Nisa: 135 tentang menegakkan keadilan meski atas pengakuan diri sendiri serta hadis Ma'iz bin Malik dan al-Ghamidiyyah tentang kebolehan mencabut pengakuan had",
        ),
        (
            "FQ2-024", "Jilid 2", "Kitab Muamalah, Pasal Musaqah, Mukhabarah, Ji'alah, & Ihyaul Mawat",
            "Hukum Bagi Hasil Kebun/Sawah (Musaqah & Mukhabarah), Sayembara (Ji'alah), & Membuka Lahan Mati",
            "Halaman 57-68",
            "والمساقاة جائزة على النخل والكرم، والجعالة جائزة فيجوز أن يشترط في رد الضالة عوضا معلوما، وإحياء الموات جائز بشرطين.",
            "Dalam Fathul Qorib (Jilid 2, Halaman 57-68), akad bagi hasil perawatan kebun (musaqah) pada pohon kurma dan anggur sah bila ditentukan jangka waktu serta persentase hasil panen yang jelas. Bagi hasil garap sawah dengan benih dari pemilik (muzara'ah) atau dari penggarap (mukhabarah) dibolehkan dalam tarjih Imam an-Nawawi jika mengikuti kebutuhan masyarakat atau menyertai musaqah. Akad sayembara berhadiah (ji'alah) sah untuk imbalan jelas bagi siapa yang menyelesaikan tugas seperti menemukan barang hilang. Adapun membuka tanah mati tak bertuan (ihyaul mawat) menjadi hak milik penuh oleh Muslim atas lahan kosong tanpa kepemilikan orang lain selama digarap nyata untuk bertani atau bermukim.",
            ["المساقاة", "المخابرة", "الجعالة", "إحياء الموات"],
            "Hadis perjanjian kebun Khaibar bagi hasil dengan Rasulullah SAW (HR. al-Bukhari & Muslim) dan hadis 'Barangsiapa menghidupkan tanah mati maka tanah itu miliknya' (HR. al-Bukhari & Abu Dawud)",
        ),
        (
            "FQ2-025", "Jilid 2", "Kitab Muamalah, Pasal Laqith (Anak Terlantar) & Wadi'ah (Barang Titipan)",
            "Kewajiban Fardhu Kifayah Mengasuh Anak Temuan (Laqith) dan Amanah Barang Titipan (Wadi'ah)",
            "Halaman 85-91",
            "وإذا وجد لقيط بقارعة الطريق فأخذه وتربيته وكفالته واجب على الكفاية، والوديعة أمانة لا يضمنها المودع إلا بالتعدي.",
            "Menurut Fathul Qorib (Jilid 2, Halaman 85-91), menolong dan merawat anak terlantar tanpa pengasuh (laqith) hukumnya fardhu kifayah (dan fardhu 'ain bila hanya satu orang mengetahuinya) dengan wajib mengangkat saksi serta menafkahi anak dari harta yang ditemukan bersamanya atau dari kas negara (baitul mal). Sementara wadi'ah (barang titipan) bersifat amanah di tangan penerima titipan; pengemban wajib menyimpannya di tempat aman yang pantas dan tidak menanggung ganti rugi bila rusak tanpa kelalaian, namun wajib mengganti jika lalai menjaga atau menunda pengembalian saat diminta pemiliknya.",
            ["اللقيط", "الوديعة", "الأمانة", "الضمان"],
            "QS. Al-Ma'idah: 2 tentang tolong-menolong dalam kebaikan dan Hadis 'Tunaikanlah amanah kepada orang yang mempercayaimu' (HR. Abu Dawud & at-Tirmidzi)",
        ),
        (
            "FQ2-026", "Jilid 2", "Kitab Pernikahan, Pasal Hukum Melihat Lawan Jenis, Batas Khitbah, & Pergaulan Non-Mahram",
            "Tujuh Hukum Memandang Lawan Jenis Non-Mahram, Batas Khitbah, dan Larangan Pacaran/Khalwat",
            "Halaman 111-114",
            "ونظر الرجل إلى المرأة على سبعة أضرب: أحدها نظره إلى أجنبية لغير حاجة فغير جائز، والرابع النظر لأجل النكاح فيجوز إلى الوجه والكفين.",
            "Dalam kitab Fathul Qorib (Jilid 2, Halaman 111-114), hukum memandang lawan jenis dirinci menjadi tujuh bagian: (1) Laki-laki dilarang (haram) memandang perempuan lain yang bukan mahram tanpa hajat syar'i, sekalipun ia sudah tua renta atau tidak berkeinginan jima' — yang sekaligus menjadi dasar larangan pergaulan bebas atau berpacaran disertai khalwat (berdua-duaan tanpa ikatan nikah), memandang dengan syahwat, dan sentuhan kulit non-mahram; (2) Memandang istri diperbolehkan; (3) Memandang kerabat mahram boleh selain bagian antara pusar dan lutut tanpa syahwat; (4) Ketika serius hendak meminang/khitbah untuk menikah, laki-laki hanya boleh melihat wajah dan kedua telapak tangan calon istri guna mengenal rupa dan kecukupan fisiknya tanpa berdua-duaan (khalwat); serta (5-7) Memandang seperlunya saat pengobatan medis didampingi mahram, kesaksian hakim, atau transaksi darurat.",
            ["النظر إلى الأجنبية", "الخطبة", "الخلوة", "العورة"],
            "QS. An-Nur: 30-31 tentang perintah menundukkan pandangan dan menjaga kemaluan serta Hadis Jabir & al-Mughirah RA tentang kebolehan sekadar melihat wajah saat meminang/khitbah (HR. at-Tirmidzi & Abu Dawud)",
        ),
        (
            "FQ2-027", "Jilid 2", "Kitab Pernikahan, Pasal Giliran Istri (Qasam) dan Penanganan Istri Nusyuz",
            "Kewajiban Berlaku Adil dalam Giliran Bermalam (Qasam) dan Tahapan Menasihati Istri Nusyuz",
            "Halaman 132-138",
            "والتسوية في القسم بين الزوجات واجبة، وإذا خاف نشوز المرأة وعظها فإن أبت هجرها وضربها غير مبرح، ويسقط بالنشوز قسمها ونفقتها.",
            "Menurut Fathul Qorib (Jilid 2, Halaman 132-138), suami wajib berlaku adil meratakan pembagian giliran bermalam (qasam) dan tempat tinggal terpisah bagi para istrinya, dan bagi istri yang baru dinikahi ia mendapat hak istimewa 7 malam bila perawan atau 3 malam bila janda. Jika istri membangkang keluar dari ketaatan yang halal (nusyuz), suami wajib menasihatinya lebih dahulu dengan kata-kata yang menyadarkan; bila berulang dan membandel suami boleh memisah ranjang (hajr) serta memberi teguran fisik ringan tidak melukai/membahayakan (tidak pada wajah), dan nusyuz tersebut menggugurkan hak giliran bermalam serta nafkahnya selama masih nusyuz.",
            ["القسم", "النشوز", "الوعظ", "الهجر"],
            "QS. An-Nisa: 34 tentang tahapan menasihati istri nusyuz, memisah ranjang, hingga pengajaran terukur, serta QS. An-Nisa: 3 tentang keadilan di antara istri",
        ),
        (
            "FQ2-028", "Jilid 2", "Kitab Pernikahan, Pasal Sumpah Ila', Zhihar, dan Sumpah Li'an",
            "Ketentuan Sumpah Ila' Menjauhi Istri, Kafarat Zhihar, dan Sumpah Li'an Tuduhan Zina Suami",
            "Halaman 149-158",
            "وإذا حلف أن لا يطأ زوجته مطلقا أو فوق أربعة أشهر فهو مول، ومن ظاهر بأن قال أنت علي كظهر أمي لزمته كفارة الظهار، ومن رمى زوجته بالزنا فعليه حد القذف إلا أن يقيم البينة أو يلاعن.",
            "Dalam kitab Fathul Qorib (Jilid 2, Halaman 149-158), dijelaskan tiga hukum keretakan rumah tangga khusus: (1) Sumpah Ila' (suami bersumpah tidak menggauli istri selamanya atau lebih dari 4 bulan); istri boleh menunggu 4 bulan lalu menuntut suami memilih kembali berjima' (sambil membayar kafarat sumpah) atau menjatuhkan talak; (2) Zhihar (suami menyerupakan istri dengan punggung ibunya yang haram dinikahi); haram berjima' sampai suami membayar kafarat berat (memerdekakan budak, atau puasa 2 bulan berturut-turut, atau memberi makan 60 orang miskin); dan (3) Li'an (suami menuduh istri berzina tanpa empat saksi); suami wajib menjalani had qadzaf 80 cambuk kecuali bersumpah li'an 5 kali di depan hakim yang memutus pernikahan untuk selamanya.",
            ["الإيلاء", "الظهار", "اللعان", "الكفارة"],
            "QS. Al-Baqarah: 226-227 (Ila'), QS. Al-Mujadilah: 2-4 (Zhihar), dan QS. An-Nur: 6-9 (Sumpah Li'an suami istri)",
        ),
        (
            "FQ2-029", "Jilid 2", "Kitab Pernikahan, Pasal Nafkah Iddah, Ihdad Berkabung, Istibra', & Nafkah Kerabat",
            "Kewajiban Nafkah Masa Iddah, Hukum Ihdad 4 Bulan 10 Hari, Istibra', & Nafkah Orang Tua/Anak",
            "Halaman 164-179",
            "وللمعتدة الرجعية السكنى والنفقة، وللبائن السكنى دون النفقة إلا أن تكون حاملا، وعلى المتوفى عنها زوجها الإحداد، ونفقة الوالدين والأولاد واجبة.",
            "Menurut Fathul Qorib (Jilid 2, Halaman 164-179), istri yang ditalak raj'i berhak penuh atas tempat tinggal dan nafkah selama iddah, sedangkan istri talak ba'in hanya mendapat tempat tinggal kecuali sedang hamil maka tetap berhak mendapat nafkah sampai melahirkan. Istri yang suaminya wafat wajib ber-ihdad (meninggalkan perhiasan, pakaian mencolok, dan wangi-wangian serta tinggal di rumah selama masa iddah 4 bulan 10 hari; sementara berkabung atas wafat kerabat selain suami maksimal 3 hari). Bab nafkah juga mewajibkan anak yang mampu menafkahi orang tua yang fakir dan lumpuh/gila, serta orang tua menafkahi anak yang fakir dan belum mampu mencari nafkah.",
            ["النفقة", "الإحداد", "الاستبراء", "نفقة الأقارب"],
            "QS. Ath-Thalaq: 6-7 dan Hadis Ummu 'Athiyah & Zainab binti Jahsy RA tentang ihdad istri yang wafat suaminya selama empat bulan sepuluh hari (HR. al-Bukhari & Muslim)",
        ),
        (
            "FQ2-030", "Jilid 2", "Kitab Hudud, Pasal Hukuman (Had) Perbuatan Zina dan Liwath",
            "Ketentuan Had Zina Muhshan (Rajam), Ghairu Muhshan (100 Cambuk + Pengasingan), & Liwath",
            "Halaman 207-210",
            "والزاني على ضربين: محصن فحده الرجم، وغير محصن فحده مائة جلدة وتغريب عام، وحكم اللواط كحكم الزنا في المذهب.",
            "Dalam Fathul Qorib (Jilid 2, Halaman 207-210), perbuatan zina (persetubuhan di luar ikatan pernikahan atau kepemilikan sah) termasuk dosa besar dengan hukuman tegas oleh penguasa sah (imam): (1) Pezina muhshan (baligh, berakal, merdeka, dan sudah pernah bersenggama dalam pernikahan yang sah) dikenai hukuman rajam; (2) Pezina ghairu muhshan (belum menikah sah) dikenai had 100 kali cambukan dan diasingkan selama 1 tahun ke tempat berjarak qashar shalat; dan (3) Pelaku liwath/sodomi disamakan hukum had-nya dengan zina, sedangkan bermesraan selain persetubuhan di luar nikah (seperti pergaulan bebas/mukadimah zina) dikenai sanksi peringatan (ta'zir) di bawah batas had paling rendah.",
            ["حد الزنا", "الرجم", "الجلد", "اللواط", "التعزير"],
            "QS. An-Nur: 2, QS. Al-Isra: 32 ('Janganlah kamu mendekati zina'), serta Hadis 'Ubadah bin ash-Shamit RA tentang hukuman perjaka/gadis dan janda/duda yang berzina (HR. Muslim)",
        ),
        (
            "FQ2-031", "Jilid 2", "Kitab Hudud, Pasal Qadzaf (Menuduh Zina Orang Baik-Baik)",
            "Syarat Had Qadzaf 80 Cambuk bagi Penuduh Zina Tanpa Empat Saksi Adil",
            "Halaman 210-212",
            "وإذا قذف غيره بالزنا فعليه حد القذف ثمانون جلدة بثمانية شرائط وتثبت كرامة المحصن.",
            "Menurut kitab Fathul Qorib (Jilid 2, Halaman 210-212), siapa saja menuduh orang lain berzina tanpa menghadirkan empat orang saksi laki-laki adil yang menyaksikan langsung kejadian (qadzaf), dikenai hukuman had 80 kali cambuk oleh penguasa jika memenuhi tiga syarat penuduh (baligh, berakal, bukan ayah/ibu korban) dan lima syarat korban tertuduh (Islam, baligh, berakal, merdeka, serta terjaga kehormatannya/iffah dari zina). Hukuman qadzaf gugur apabila penuduh mendatangkan empat saksi, mendapat pemaafan korban, atau suami melakukan sumpah li'an.",
            ["حد القذف", "ثمانون جلدة", "العفة"],
            "QS. An-Nur: 4 tentang hukuman delapan puluh cambukan bagi penuduh wanita baik-baik tanpa empat saksi",
        ),
        (
            "FQ2-032", "Jilid 2", "Kitab Hudud, Pasal Larangan Khamr dan Had Minuman Memabukkan",
            "Keharaman Khamr dan Minuman Memabukkan beserta Had 40-80 Cambukan",
            "Halaman 212-214",
            "ومن شرب خمرا أو شرابا مسكرا يحد أربعين جلدة، ويجوز للإمام أن يبلغ به ثمانين تعزيرا.",
            "Dalam kitab Fathul Qorib (Jilid 2, Halaman 212-214), haram mutlak meminum khamr (arak perasan anggur) dan segala jenis minuman keras atau zat memabukkan dari bahan apa pun dalam jumlah sedikit maupun banyak. Pelaku peminum minuman memabukkan yang terbukti lewat kesaksian dua orang laki-laki adil atau pengakuan sukarela dijatuhi had 40 kali cambukan bagi orang merdeka (20 bagi hamba), dan penguasa berhak menambahkannya menjadi 80 kali cambukan sebagai ta'zir pencegah kemungkaran. Namun sekadar bau mulut atau muntah tanpa bukti saksi maupun pengakuan tidak langsung menjatuhkan hukuman had.",
            ["حد الخمر", "المسكر", "أربعين جلدة"],
            "QS. Al-Ma'idah: 90-91 tentang keharaman khamr serta ketetapan Nabi SAW mencambuk peminum khamr 40 kali dan Umar bin Khaththab RA menjadi 80 kali (HR. Muslim)",
        ),
        (
            "FQ2-033", "Jilid 2", "Kitab Hudud, Pasal Pencurian (Sariqah) dan Pembegalan (Hirabah)",
            "Syarat Potong Tangan Pencuri Harta Bernilai 1/4 Dinar dan Hukuman Pembegal (Hirabah)",
            "Halaman 214-220",
            "وتقطع يد السارق بستة شرائط: أن يكون بالغا عاقلا وأن يسرق نصابا قيمته ربع دينار من حرز مثله، وقطاع الطرق على أربعة أقسام.",
            "Menurut kitab Fathul Qorib (Jilid 2, Halaman 214-220), pencuri dikenai hukuman potong tangan kanan oleh hakim hanya bila memenuhi enam syarat ketat: baligh, berakal, tidak terpaksa, mengambil secara diam-diam barang halal senilai minimal 1/4 dinar emas murni, dari tempat penyimpanan wajarnya (hirz), serta pencuri tidak memiliki hak milik atau syubhat kepemilikan atas harta itu (mencuri milik orang tua atau anak tidak kena potong tangan). Sedangkan pembegalan bersenjata di jalanan (hirabah) dirinci empat tingkat: bila membunuh tanpa merampas harta maka dihukum mati; bila membunuh sekaligus merampas nishab maka dihukum mati dan disalib sesudah dishalati; bila sekadar merampas harta minimal nishab tanpa membunuh maka dipotong silang tangan kanan dan kaki kiri; dan bila hanya menakut-nakuti maka dipenjara dan dita'zir.",
            ["السرقة", "الحرابة", "قطع اليد", "النصاب"],
            "QS. Al-Ma'idah: 33 & 38 tentang hukuman perampok/pembegal (hirabah) dan had pencurian harta dari tempat penyimpanan sepadan",
        ),
        (
            "FQ2-034", "Jilid 2", "Kitab Hudud, Pasal Bela Diri (Shiyal), Bughat, Murtad, & Meninggalkan Shalat",
            "Hak Membela Diri dari Penyerang, Penanganan Bughat, Hukum Murtad, dan Orang Meninggalkan Shalat",
            "Halaman 220-228",
            "ومن قصد بأذى في نفسه أو ماله أو حريمه فقاتل عن ذلك وقتل فلا ضمان عليه، والمرتد يستتاب فإن تاب وإلا قتل.",
            "Dalam Fathul Qorib (Jilid 2, Halaman 220-228), seorang Muslim berhak membela nyawa, kehormatan keluarga, maupun hartanya dari penyerang zalim (sha'il) secara bertahap dari cara paling ringan; bila penyerang tewas karena pembelaan diri yang sepadan maka pembela bebas dari qishash maupun diyat. Adapun orang keluar dari Islam (murtad melalui keyakinan, ucapan, atau perbuatan kufur) wajib dinasihati bertaubat mengucap syahadat dalam tempo yang ditetapkan penguasa; jika wafat tanpa bertaubat jenazahnya tidak dishalati. Sementara orang meninggalkan shalat fardhu karena mengingkari kewajibannya dihukumi murtad, sedangkan jika meninggalkannya karena malas tetap Muslim namun wajib diminta taubat dan qadha.",
            ["دفع الصائل", "البغاة", "الردة", "تارك الصلاة"],
            "QS. Al-Baqarah: 217, QS. Al-Hujurat: 9, dan Hadis Abdullah bin Mas'ud serta Sa'id bin Zaid RA tentang hak membela diri dan kehormatan jiwa, harta, dan agama",
        ),
        (
            "FQ2-035", "Jilid 2", "Kitab Jihad, Pasal Hukum Jihad, Ghanimah, Fai', dan Perpajakan (Jizyah)",
            "Kewajiban Jihad Difaiyah-Thalabiyah, Pembagian Harta Rampasan (Ghanimah & Fai'), & Perlindungan Dzimmi",
            "Halaman 229-249",
            "والجهاد فرض كفاية عند أمن البلاد، فإذا دخل الكفار بلدا صار الجهاد فرض عين، وتقسم الغنيمة خمسا لذي القربى واليتامى وأربعة أخماس للغانمين.",
            "Menurut kitab Fathul Qorib (Jilid 2, Halaman 229-249), membela negeri dari agresi musuh apabila wilayah Muslim dimasuki penyerang hukumnya fardhu 'ain atas penduduk setempat, sedangkan ekspedisi mempertahankan perbatasan berhukum fardhu kifayah. Harta ghanimah (rampasan perang resmi melalui pertempuran) setelah disisihkan salab dibagi lima: seperlima untuk kemaslahatan umum umat Islam, anak yatim, fakir miskin, dan ibnu sabil (QS. Al-Anfal: 41), sedangkan empat perlima bagi prajurit yang hadir di medan. Harta fai' yang diperoleh secara damai disalurkan bagi maslahat negara, sementara non-Muslim dzimmi yang hidup damai di bawah perjanjian negara wajib dilindungi nyawa dan hartanya dengan pembayaran pajak jizyah.",
            ["الجهاد", "الغنيمة", "الفيء", "الجزية"],
            "QS. Al-Anfal: 41 dan QS. Al-Hasyr: 7 tentang pembagian harta ghanimah, fai', dan perlindungan warga kafir dzimmi yang berdamai",
        ),
        (
            "FQ2-036", "Jilid 2", "Kitab Perlombaan, Pasal Hukum Perlombaan (Musabaqah) dan Hadiah Tanpa Unsur Judi",
            "Kebolehan Lomba Ketangkasan serta Syarat Hadiah Lomba (Muhallil) Bebas Judi (Maisir)",
            "Halaman 267-269",
            "وتصح المسابقة على الدواب والمناضلة بالنشاب إذا كانت المسافة وصفة المناضلة معلومتين، وإن أخرجا معا العوض لم يجز إلا أن يدخلا بينهما محللا.",
            "Dalam kitab Fathul Qorib (Jilid 2, Halaman 267-269), perlombaan ketangkasan atau memanah dengan sasaran dan aturan yang jelas hukumnya sah. Terkait hadiah perlombaan ('iwadh): sah jika hadiah disediakan oleh sponsor/pihak ketiga atau hanya salah satu peserta saja (bila lawannya menang boleh mengambilnya); namun haram (tergolong judi/maisir) apabila dua peserta sama-sama menyetorkan uang taruhan untuk diambil pemenangnya, kecuali terdapat pihak ketiga (muhallil) yang sepadan kemampuannya ikut berlomba tanpa ikut menyetor taruhan tetapi berhak menang mengambil hadiah jika berhasil mengalahkan kedua peserta tersebut.",
            ["المسابقة", "المناضلة", "المحلل", "العوض"],
            "Hadis Abu Hurairah RA tentang tidak adanya imbalan lomba kecuali pada pacuan atau memanah serta hadis larangan perjudian tanpa muhallil (HR. Abu Dawud & at-Tirmidzi)",
        ),
        (
            "FQ2-037", "Jilid 2", "Kitab Peradilan, Pasal Pembagian Harta Bersama (Qismah), Gugatan, Sumpah, & Bukti",
            "Tata Cara Pembagian Harta Berserikat (Qismah), Beban Pembuktian Penggugat, & Sumpah Tergugat",
            "Halaman 293-311",
            "والقسمة بين الشركاء على ثلاثة أضرب: قسمة بالأجزاء والأقدار وقسمة بالتعديل وقسمة بالرد، والبينة على المدعي واليمين على من أنكر.",
            "Menurut kitab Fathul Qorib (Jilid 2, Halaman 293-311), pembagian aset milik bersama (qismah) oleh juru bagi (qasim) sah melalui penimbangan/penakaran langsung untuk harta sejenis, penaksiran nilai setara pada properti berbeda letak, atau penambahan imbangan kompensasi (radd) atas persetujuan bersama. Dalam persidangan sengketa perdata, pihak penggugat wajib mendatangkan alat bukti (dua saksi laki-laki adil, atau satu saksi laki-laki + dua saksi perempuan / sumpah penggugat pada sengketa harta), sedangkan pihak tergugat yang membantah hanya dibebani sumpah.",
            ["القسمة", "البينة على المدعي", "اليمين", "الدعاوى"],
            "Hadis Ibnu Abbas RA: 'Al-bayyinatu 'alal mudda'i wal yaminu 'ala man ankara' (Bukti bagi penggugat dan sumpah bagi yang mengingkari) (HR. al-Baihaqi & at-Tirmidzi)",
        ),
        (
            "FQ2-038", "Jilid 2", "Kitab Pembebasan Budak, Pasal 'Itq, Waris Wala', Tadbir, Kitabah, & Ummul Walad",
            "Keutamaan Memerdekakan Budak ('Itq), Hak Waris Wala', Akad Tadbir, Kitabah, dan Ummul Walad",
            "Halaman 312-328",
            "ويصح العتق من كل مالك جائز التصرف، والولاء من حقوق العتق، وإذا قال لعبده إذا مت فأنت حر فهو مدبر، والمكاتبة مستحبة إذا سألها العبد وفيه كسب وأمانة.",
            "Dalam kitab Fathul Qorib (Jilid 2, Halaman 312-328), Islam sangat mendorong pemerdekaan budak ('itq) baik melalui ucapan sharih, sindiran dengan niat, penguasaan kerabat dekat, maupun pemerdekaan bersyarat pasca wafat (tadbir dari maksimal 1/3 harta). Akad kitabah (perjanjian cicilan tebusan kemerdekaan diri budak yang mampu bekerja dan amanah) disunnahkan dipenuhi dengan kewajiban tuan mengurangi sebagian cicilan sebagai bantuan. Siapa memiliki hamba perempuan yang melahirkan anak dari hubungannya berstatus ummul walad: haram diperjualbelikan atau dihibahkan dan otomatis merdeka penuh saat tuannya wafat.",
            ["العتق", "الولاء", "التدبير", "الكتابة", "أمهات الأولاد"],
            "QS. An-Nur: 33 tentang perintah melayani akad kitabah bila budak memiliki kebaikan dan Hadis Ibnu Abbas RA tentang kemerdekaan ummul walad sepeninggal tuannya (HR. Ibnu Majah)",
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


# Verified title & year overrides for historical Himpunan Fatwa MUI PDFs (1975-2013)
# whose scanned headers/body lack modern "Nomor X Tahun Y / Tentang <Judul>" markup.
MUI_SPECIAL_TITLES_BY_HASH: Dict[str, Tuple[str, str, str]] = {
    "05a34f2c": ("", "2002", "Status Hukum Memakan Kepiting"),
    "066739b5": ("", "1993", "Sumbangan Dana Sosial Berhadiah (SDSB) II"),
    "0b172eac": ("", "1983", "Kependudukan, Kesehatan dan Pembangunan (Lingkungan Hidup)"),
    "0f68463e": ("", "1984", "Hukum Memakan dan Membudidayakan Kodok"),
    "10e692c6": ("", "1982", "Hukum Panti Pijat"),
    "11e72863": ("042/sk/A.M/2/1988", "1988", "Hukum Memuseumkan Mayat"),
    "16f70fbb": ("", "1978", "Fatwa Menghadapi Sidang Umum MPR 1978"),
    "199a5d67": ("", "1976", "Penyalahgunaan Narkotika"),
    "19d8fb51": ("", "1981", "Sahnya Jeddah dan Bandara King Abdul Aziz sebagai Miqat Haji (II)"),
    "1b1d7c59": ("", "2013", "Rekayasa Genetika dan Produknya"),
    "1dc3cc18": ("", "1999", "Pedoman Penggalian Dana untuk Peningkatan Kualitas Olahraga Nasional (TPO)"),
    "22a31ab0": ("", "1980", "Larangan Usaha Pendangkalan Agama dan Penyalahgunaan Dalil"),
    "26f84e85": ("", "", "Tuntunan Syari'ah Islam dalam Bersikap, Bergaul dan Merawat Penderita HIV/AIDS"),
    "32add5b3": ("7/1989", "1989", "Pengucapan Sighat Ta'liq Talaq pada Waktu Upacara Akad Nikah"),
    "33d45497": ("", "1979", "Hukum Bayi Tabung (Inseminasi Buatan)"),
    "3aaa3f53": ("", "1980", "Waktu Ibadah Shalat dan Puasa di Daerah yang Malam dan Siangnya Tidak Seimbang"),
    "3b11f334": ("", "", "Penetapan Aliran Faham Islam Jama'ah"),
    "3d405262": ("", "1994", "Ajaran Aurad Muhammadiyah Darul Arqam"),
    "439fbbc6": ("", "1976", "Kepeloporan Pejabat dalam Melaksanakan Ibadah"),
    "449af354": ("", "1997", "Kedudukan Waria dan Larangan Tasyabbuh (Laki-Laki Menyerupai Perempuan)"),
    "473bc1be": ("", "1997", "Pedoman Syariah Reksadana Syariah"),
    "4915f550": ("", "1993", "Hukum Alkohol dalam Produk Minuman"),
    "4c742463": ("", "1979", "Hukum Penggunaan Pil Anti Haid untuk Ibadah Haji dan Puasa Ramadhan"),
    "580c6b7f": ("", "1976", "Penyembelihan Hewan Secara Mekanis (Pemingsanan)"),
    "5b4cde8c": ("", "1984", "Pendayagunaan Tanah Warisan"),
    "5cdb1328": ("", "1983", "Hukum Aliran Ingkar Sunnah"),
    "665697d6": ("", "1977", "Hukum Vasektomi dan Tubektomi"),
    "6912ea05": ("", "1981", "Ketentuan Iddah Wafat bagi Wanita Ditinggal Mati Suami"),
    "69aa8c5a": ("", "1979", "Ketentuan Istitha'ah dalam Melaksanakan Ibadah Haji"),
    "6c4917cb": ("", "1979", "Anjuran Pembacaan Doa Daf'ul Bala pada Bulan Ramadhan"),
    "6d56b44c": ("", "1981", "Hukum Mengikuti Perayaan Natal Bersama"),
    "70abdc0a": ("", "1980", "Hukum Operasi Perubahan dan Penyempurnaan Kelamin (Khuntsa)"),
    "7787bafa": ("", "1991", "Keharaman Sumbangan Dana Sosial Berhadiah (SDSB) I"),
    "7c28eaa2": ("", "1983", "Nyanyian dengan Menggunakan Ayat-Ayat Suci Al-Qur'an"),
    "8681428a": ("", "1996", "Pemberian Zakat untuk Beasiswa"),
    "8b5645b9": ("", "1995", "Penanggulangan Penularan HIV/AIDS"),
    "8b5d3e23": ("", "1984", "Rekomendasi Terkait Faham Syi'ah"),
    "8f38d64a": ("", "1996", "Ketentuan Prosedur Pernikahan"),
    "9a4fd5c6": ("", "1984", "Kewajiban Ibadah Haji Hanya Sekali Seumur Hidup"),
    "a3a1a4cc": ("", "1987", "Pengambilan dan Penggunaan Katup Jantung"),
    "a5575fdd": ("", "1983", "Pembacaan Al-Qur'an dengan Qira'at Sab'ah"),
    "a88a409e": ("35/IM/X/1997", "1997", "Keharaman Nikah Mut'ah"),
    "b389ca24": ("", "1982", "Intensifikasi Pelaksanaan Zakat, Infaq dan Shadaqah"),
    "b630f92c": ("", "1980", "Penetapan Awal Ramadhan, Awal Syawal (Idul Fitri), dan Dzulhijjah"),
    "b8d43650": ("", "1983", "Keabsahan Shalat Makmum di Lantai Atas Masjid yang Terpisah dengan Imam"),
    "c2614032": ("", "1980", "Sahnya Jeddah sebagai Miqat Haji Jama'ah Indonesia (I)"),
    "c26f10d6": ("", "1997", "Kesesatan Ajaran Pengakuan Didampingi Malaikat Jibril (Lia Aminuddin)"),
    "c5b9b730": ("", "2001", "Kehalalan Produk Penyedap Rasa (MSG) PT. Ajinomoto"),
    "c81183a8": ("", "2004", "Pengurusan Jenazah (Tajhiz al-Jana'iz) dalam Keadaan Darurat Bencana"),
    "cf0fa26a": ("", "2000", "Penetapan Beberapa Produk Halal LP-POM MUI"),
    "d2811423": ("", "1980", "Makanan dan Minuman yang Bercampur dengan Najis"),
    "d2b15985": ("", "1976", "Anjuran Pola Hidup Sederhana"),
    "d8f096c4": ("", "2000", "Keharaman Risywah (Suap), Ghulul (Korupsi), dan Hadiah kepada Pejabat"),
    "df4c1a0b": ("", "1980", "Fatwa Mengenai Jema'at Ahmadiyah Qadiyah"),
    "e22903ba": ("", "", "Pengawetan Jenazah untuk Kepentingan Penelitian Medis"),
    "e85d6260": ("", "1981", "Kewajiban Mabit di Mina pada Ibadah Haji"),
    "e976124a": ("", "1984", "Hukum Adopsi (Pengangkatan Anak)"),
    "ea7aa348": ("", "1996", "Miqat Makani Jama'ah Haji Indonesia"),
    "f57ed0e9": ("", "", "Penggunaan Vaksin Polio Oral (OPV)"),
    "f9eb9986": ("", "1981", "Kewajiban Mabit di Muzdalifah dan Wukuf di Arafah"),
    "faf14ecf": ("", "2002", "Penggunaan Vaksin Polio Khusus (IPV)"),
}

_NON_TITLE_FRAGMENTS = (
    "komisi fatwa",
    "dewan pimpinan",
    "bidang ibadah",
    "bidang sosial",
    "bidang pom",
    "bidang aqidah",
    "musyawarah nasional",
    "menimbang",
    "mengingat",
    "memperhatikan",
    "memutuskan",
    "menetapkan",
    "tambahan penjelasan",
    "himpunan fatwa",
    "majelis ulama",
    "jakarta",
    "ketua",
    "sekretaris",
    "hal tersebut",
    "tersebut",
    "status",
    "kesehatan",
    "antara lain",
)


def _clean_tentang(cand: str) -> str:
    cand = re.sub(r"[\u0600-\u06FF\uFB50-\uFDFF\uFE70-\uFEFF\uE000-\uF8FF]+", " ", cand)
    cand = re.sub(r"\s+", " ", cand).strip(" :.,\"'|=•-")
    cand = re.sub(r"\|\s*\d+\s*$", "", cand).strip()
    cand = re.sub(r"\bMAMENO\b", "", cand, flags=re.IGNORECASE).strip()
    # Cut trailing procedural clauses (Musyawarah Nasional, Komisi Fatwa, Membaca, dll.)
    cand = re.split(
        r"\s+(?:Musyawarah\s+Nasional|Komisi\s+Fatwa|Majelis\s+Ulama|Dewan\s+Pimpinan|"
        r"Ijtima\s+Ulama|Rapat\s+Kerja|dalam\s+sidangnya|yang\s+diselenggarakan|"
        r"setelah\s*:|Membaca\s*:|Menimbang\s*:|Mengingat\s*:|sebagaimana\s+terlampir)",
        cand,
        maxsplit=1,
        flags=re.IGNORECASE,
    )[0].strip(" :.,\"'")
    cand = re.sub(r"^(?:TENTANG\s+)+", "", cand, flags=re.IGNORECASE).strip()
    cand = re.sub(r"\s+\d+$", "", cand).strip()
    return cand


def _is_bad_title_candidate(cand: str) -> bool:
    low = cand.strip().lower()
    if len(low) < 5 or low in {"status", "kesehatan", "tersebut", "hal tersebut", "antara lain"}:
        return True
    if any(low == frag or low.startswith(frag) for frag in _NON_TITLE_FRAGMENTS):
        return True
    if "," in low and low.endswith("setelah"):
        return True
    return False


def _extract_fatwa_title_and_num(raw_text: str, pdf_name: str) -> Tuple[str, str, str]:
    """Extract (nomor_label, year, topic_title) from MUI Fatwa PDF text."""
    prefix = pdf_name[:8].lower()
    if prefix in MUI_SPECIAL_TITLES_BY_HASH:
        return MUI_SPECIAL_TITLES_BY_HASH[prefix]

    head = raw_text[:4000]
    m_num = re.search(
        r"\bNom[oe]r\s*:?\s*([0-9][0-9A-Za-z/\-\.\s]{0,40}?(?:Tahun\s*\d{4}|\d{4}))",
        head,
        re.IGNORECASE,
    )
    if not m_num:
        m_num = re.search(r"\bKep\s*-\s*([0-9A-Za-z/\-]+/\d{4})", head, re.IGNORECASE)

    num_clean = re.sub(r"\s+", " ", m_num.group(1)).strip(" :.,") if m_num else ""

    # Extract publication/decision year carefully (prefer Nomor/Ditetapkan/Jakarta/tanggal over historical refs)
    year = ""
    if num_clean:
        ym = re.search(r"(19[7-9]\d|20[0-2]\d)", num_clean)
        if ym:
            year = ym.group(1)
    if not year:
        ym_det = re.search(
            r"(?:Ditetapkan|Jakarta|Tanggal|Tahun)\b[^\n]{0,45}?(19[7-9]\d|20[0-2]\d)",
            raw_text[-1800:] + "\n" + head,
            re.IGNORECASE,
        )
        if ym_det:
            year = ym_det.group(1)
    if not year:
        ym_any = re.search(r"(19[7-9]\d|20[0-2]\d)", head + "\n" + raw_text[-1500:])
        if ym_any:
            year = ym_any.group(1)

    tentang = ""
    # Strategy 0: Match Tentang right after Nomor header (highest precision!)
    if m_num:
        after_num = head[m_num.end(): m_num.end() + 700]
        m_t0 = re.search(
            r"\bTentang\b\s*:?\s*\n?(.+?)(?:\n\s*(?:Komisi\s+Fatwa|Majelis\s+Ulama|Dewan\s+Pimpinan|"
            r"Ijtima|Dengan|Menimbang|MENIMBANG|Membaca|Memperhatikan|Bismillah|I\.|1\.|بِسْم))",
            after_num,
            re.IGNORECASE | re.DOTALL,
        )
        if m_t0:
            cand = _clean_tentang(m_t0.group(1))
            if not _is_bad_title_candidate(cand) and len(cand) <= 165:
                tentang = cand

    # Strategy 1: Combine multi-line standalone ALL-CAPS title in header/footer
    if not tentang:
        caps_buf: List[str] = []
        skip_caps = (
            "HIMPUNAN FATWA", "MAJELIS ULAMA", "DEWAN PIMPINAN", "KOMISI FATWA",
            "BIDANG ", "MEMUTUSKAN", "MENETAPKAN", "MENGINGAT", "MENIMBANG",
            "MEMPERHATIKAN", "MENDENGAR", "TAMBAHAN PENJELASAN", "NOMOR", "TENTANG",
        )
        for line in (raw_text[:1200] + "\n" + raw_text[-1500:]).splitlines():
            s = clean_text_artifacts(line).strip()
            letters = [c for c in s if c.isalpha()]
            if (
                4 <= len(s) <= 85
                and len(letters) >= 4
                and sum(1 for c in letters if c.isupper()) >= len(letters) * 0.85
                and not any(bad in s.upper() for bad in skip_caps)
                and not re.match(r"^(?:PROF|DRS|K\.?H\.|DR\.|H\.)\b", s.upper())
            ):
                caps_buf.append(s)
            elif caps_buf:
                break
        if caps_buf:
            cand = _clean_tentang(" ".join(caps_buf))
            if not _is_bad_title_candidate(cand):
                tentang = cand.title()

    # Strategy 2: Strict "Tentang" inside explicit FATWA heading block
    if not tentang:
        m_t1 = re.search(
            r"(?:^|\n)\s*Tentang\s*:?\s*\n?(.+?)(?:\n\s*(?:Dengan|Menimbang|MENIMBANG|Membaca|I\.|1\.))",
            head[:1600],
            re.IGNORECASE | re.DOTALL,
        )
        if m_t1:
            cand = _clean_tentang(m_t1.group(1))
            if not _is_bad_title_candidate(cand) and 4 <= len(cand) <= 140:
                tentang = cand

    # Strategy 3: Running footer/header "Fatwa tentang <Topic>"
    if not tentang:
        m_footer = re.search(r"\bFatwa\s+tentang\s+([^\n]{6,110})", raw_text[:1500] + "\n" + raw_text[-2500:], re.IGNORECASE)
        if m_footer:
            cand = _clean_tentang(m_footer.group(1))
            if not _is_bad_title_candidate(cand) and len(cand) <= 135:
                tentang = cand

    if not tentang:
        tentang = f"Fatwa Majelis Ulama Indonesia ({pdf_name[:8]})"

    # Normalize ALL CAPS cleanly while keeping acronyms
    if tentang.isupper() or sum(1 for c in tentang if c.isupper()) > len([c for c in tentang if c.isalpha()]) * 0.7:
        words = []
        acronyms = {"MUI", "DSN", "RI", "TI", "HIV/AIDS", "SDSB", "TPO", "MPR", "LPOM", "KB", "DNA", "BUMN", "UU", "IUD", "BPJS", "SARS", "COVID-19", "KPK", "APD", "IPV", "MSG", "HKI", "TKW", "OPV", "PMK", "SII"}
        minor = {"dan", "di", "ke", "dari", "untuk", "yang", "dalam", "atas", "dengan", "tentang", "serta", "atau", "bagi"}
        for w in tentang.split():
            up = w.upper()
            if up in acronyms:
                words.append(up)
            elif w.lower() in minor:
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
        if re.match(r"^Fatwa\s+(?:MUI\s+)?tentang\s+.{5,120}\|\s*\d{1,3}$", s, re.IGNORECASE):
            continue
        if re.match(r"^Fatwa\s+tentang\s+.+\s+\d{1,3}$", s, re.IGNORECASE):
            continue
        lines.append(s)

    cleaned = clean_text_artifacts("\n".join(lines))

    # Locate the REAL decision section (prefer last MEMUTUSKAN to skip cited past fatwas, then MENETAPKAN / Memfatwakan)
    m_dec = None
    for pat, flags in (
        (r"(?:^|\n)\s*MEMUTUSKAN\b\s*:?", 0),
        (r"(?:^|\n)\s*MENETAPKAN\b\s*:?", 0),
        (r"(?:^|\n)\s*Ketentuan\s+Hukum\b\s*:?", re.IGNORECASE),
        (r"\bMemfatwakan\b(?:\s+sebagai\s+berikut|\s+tentang[^\n:]{0,60})?\s*:?", re.IGNORECASE),
        (r"\btelah\s+mengambil\s+keputusan\s*:?", re.IGNORECASE),
        (r"(?:^|\n)\s*BERPENDAPAT\s*:?", 0),
        (r"\bmerekomendasikan\s+tentang[^\n:]{1,80}:", re.IGNORECASE),
        (r"\bberkesimpulan\s+dan\s+memberi\s+fatwa[^:]*:", re.IGNORECASE),
    ):
        matches = list(re.finditer(pat, cleaned, flags))
        if matches:
            m_dec = matches[-1] if "MEMUTUSKAN" in pat else matches[0]
            break

    body = cleaned[m_dec.end():].strip() if m_dec else cleaned

    # Inside MEMUTUSKAN/MENETAPKAN, jump straight past Pertama:Ketentuan Umum into Kedua:Ketentuan Hukum when present!
    # Require colon or line end so inline prose like "ketentuan hukum yang berlaku" or "ketentuan hukum Islam" never triggers a jump.
    m_kh = re.search(
        r"(?:^|\n)\s*(?:(?:Kedua|Ketiga|II|2|B)[\.\s:]+)?Ketentuan\s+Hukum\s*(?::|\n|$)",
        body,
        re.IGNORECASE,
    )
    if m_kh and m_kh.start() < 4200:
        body = body[m_kh.end():].strip()

    # Trim trailing signature block / Rekomendasi / Ketentuan Penutup
    m_end = re.search(
        r"\n\s*(?:Ditetapkan\s*(?:di\s*)?:|Jakarta,\s+\d+|MAJELIS\s+ULAMA\s+INDONESIA\s*\n\s*Ketua|"
        r"(?:Kedua|Ketiga|Keempat|II|III|IV|V)[\.\s:]+(?:Rekomendasi|Ketentuan\s+Penutup)\b|\bRekomendasi\b\s*:?\s*\n|Ketentuan\s+Penutup)",
        body,
        re.IGNORECASE,
    )
    if m_end and m_end.start() > 140:
        body = body[: m_end.start()].strip()

    # Remove standalone PUA / Arabic glyph runs inside Indonesian prose (clean Arabic lives in matan_ar)
    body = re.sub(r"[\u0600-\u06FF\uFB50-\uFDFF\uFE70-\uFEFF\uE000-\uF8FF]+(?:\s+[\u0600-\u06FF\uFB50-\uFDFF\uFE70-\uFEFF\uE000-\uF8FF]+)*", " ", body)
    # Strip repeated running page headers like "Fatwa Tentang Bedah Plastik | 10 Komisi Fatwa Majelis Ulama Indonesia"
    body = re.sub(
        r"(?:Fatwa\s+Tentang[^\n|]{3,90}\|\s*\d+\s*Komisi\s+Fatwa\s+Majelis\s+Ulama\s+Indonesia|Komisi\s+Fatwa\s+Majelis\s+Ulama\s+Indonesia\s+\d+|BIDANG\s+(?:SOSIAL\s+DAN\s+BUDAYA|POM\s+DAN\s+IPTEK|IBADAH|AQIDAH\s+DAN\s+ALIRAN\s+KEAGAMAAN))",
        " ",
        body,
        flags=re.IGNORECASE,
    )
    body = re.sub(r"\s+", " ", body).strip(" :;-")
    body = re.sub(
        r"^(?:Mengingat|Mendengar|Memperhatikan)\s*:?\s*(?:\d+\..*?)?(?=\n\s*\d+\.\s+Mendukung|\n\s*1\.\s+Menyatakan|\Z)",
        "",
        body,
        flags=re.IGNORECASE | re.DOTALL,
    ).strip()
    body = re.sub(r"^(?:MENETAPKAN|Memfatwakan|Menyatakan)\s*:\s*", "", body, flags=re.IGNORECASE).strip()

    # Preserve complete multi-point decisions up to 2400 chars (critical for Fatwa 287/2001 pts 1-9, 11/2020 Bedah Plastik, etc.)
    if len(body) > 2400:
        cut = body[:2400]
        sentence_ends = [
            m.end()
            for m in re.finditer(r"(?<!\d)(?<!No)(?<!Hal)(?<!QS)(?<!HR)\.", cut)
            if m.end() > 750 and (m.end() == len(cut) or cut[m.end()].isspace())
        ]
        if sentence_ends:
            body = cut[: sentence_ends[-1]].strip()
        else:
            last_dot = max(cut.rfind(". "), cut.rfind("! "))
            body = (cut[: last_dot + 1] if last_dot > 750 else cut.rstrip() + "...")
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


def build_scanned_mui_2022_2023_docs() -> List[Dict]:
    """
    Transcribe verified rulings from the 4 official scanned 2022-2023 Fatwa MUI PDFs
    directly inspected in `data/raw_pdfs/Data/Fatwa MUI/`.
    """
    sanad_22_23 = (
        "Ijtihad Jama'i Komisi Fatwa Majelis Ulama Indonesia (2022-2023) "
        "<- Al-Qur'an, Hadis Shahih, Ijma', Qiyas, & Kaidah Fikih Mu'tabarah Mazhab Syafi'i yang bersanad hingga Rasulullah SAW"
    )
    items = [
        (
            "MUI-32-2022",
            "Fatwa Majelis Ulama Indonesia (MUI) Nomor 32 Tahun 2022 tentang Hukum dan Panduan Pelaksanaan Ibadah Kurban Saat Kondisi Wabah Penyakit Mulut dan Kuku (PMK)",
            "Hukum dan Panduan Pelaksanaan Ibadah Kurban Saat Wabah Penyakit Mulut dan Kuku (PMK) Menurut Fatwa MUI",
            "Ketentuan Umum & Ketentuan Hukum Kurban Saat Wabah PMK (Hal. 1-14)",
            "فَصَلِّ لِرَبِّكَ وَانْحَرْ",
            "Berdasarkan Fatwa MUI Nomor 32 Tahun 2022 tentang Hukum dan Panduan Pelaksanaan Ibadah Kurban Saat Kondisi Wabah Penyakit Mulut dan Kuku (PMK): (1) Hewan ternak yang terkena PMK dengan gejala klinis kategori ringan (seperti lepuh ringan pada celah kuku, lesu, tidak nafsu makan, dan keluar air liur berlebih namun tidak pincang atau sangat kurus) hukumnya sah dijadikan hewan kurban; (2) Hewan terkena PMK gejala klinis kategori berat (lepuh kuku hingga terlepas, menyebabkan pincang atau tidak bisa berjalan serta sangat kurus atau mengurangi kualitas daging secara berat) hukumnya tidak sah dijadikan hewan kurban; (3) Hewan bergejala PMK berat yang sembuh dalam rentang waktu kurban (10-13 Dzulhijjah) hukumnya sah berkurban, sedangkan jika sembuh sesudah 13 Dzulhijjah berstatus sedekah daging biasa; dan (4) Penandaan ear tag pada telinga atau cap identitas vaksinasi tidak menghalangi keabsahan hewan kurban.",
            "QS. Al-Kautsar: 1-3; QS. Al-Hajj: 34; Hadis empat cacat hewan yang tidak sah dikurbankan (HR. Abu Dawud, at-Tirmidzi, & an-Nasa'i)",
            "278e7d4256301b9ddffbe5a9d0b443b1-lampiran.pdf (Hal. 1-14)",
        ),
        (
            "MUI-21-2023",
            "Fatwa Majelis Ulama Indonesia (MUI) Nomor 21 Tahun 2023 tentang Hukum dan Pedoman Penanganan Mushaf Al-Qur'an yang Rusak dan/atau Tidak Layak Guna",
            "Hukum dan Pedoman Penanganan Mushaf Al-Qur'an yang Rusak Menurut Fatwa MUI",
            "Ketentuan Hukum Penanganan Mushaf Rusak atau Tidak Layak Guna (Hal. 1-7)",
            "إِنَّهُ لَقُرْآنٌ كَرِيمٌ فِي كِتَابٍ مَكْنُونٍ لَا يَمَسُّهُ إِلَّا الْمُطَهَّرُونَ",
            "Berdasarkan Fatwa MUI Nomor 21 Tahun 2023, memuliakan mushaf Al-Qur'an hukumnya wajib termasuk apabila mushaf telah rusak, salah cetak, sobek, tidak terbaca, atau berupa plat cetakan. Mushaf yang rusak atau tidak layak guna haram dinistakan atau direndahkan dalam bentuk apa pun seperti diinjak, dijadikan pembungkus barang, kardus, petasan, maupun terompet. Mushaf rusak boleh dimusnahkan atau didaur ulang dengan tetap menjaga kemuliaannya: pemusnahan dilakukan dengan membakar hingga habis lalu abunya dipendam di tanah suci atau dilarutkan ke air mengalir agar tidak terinjak, atau mencacah dan menghilangkan seluruh tulisan huruf ayat sucinya sebelum didaur ulang.",
            "QS. Al-Waqi'ah: 77-80; QS. Al-Hijr: 9; Ibnu Hajar al-Haitami Tuhfatul Muhtaj & Imam an-Nawawi At-Tibyan fi Adabi Hamalatil Qur'an",
            "2a920d283d6bc1c197a2fa4205ac928b-lampiran.pdf (Hal. 1-7)",
        ),
        (
            "MUI-38-2023",
            "Fatwa Majelis Ulama Indonesia (MUI) Nomor 38 Tahun 2023 tentang Hukum Wanita Menjadi Khatib dalam Rangkaian Shalat Jumat",
            "Hukum Wanita Menjadi Khatib dalam Rangkaian Shalat Jumat Menurut Fatwa MUI",
            "Ketentuan Hukum Wanita Menjadi Khatib Shalat Jumat (Hal. 1-6)",
            "يَا أَيُّهَا الَّذِينَ آمَنُوا إِذَا نُودِيَ لِلصَّلَاةِ مِنْ يَوْمِ الْجُمُعَةِ فَاسْعَوْا إِلَى ذِكْرِ اللَّهِ",
            "Berdasarkan Fatwa MUI Nomor 38 Tahun 2023 (ditetapkan 13 Juni 2023): (1) Shalat Jumat hukumnya wajib atas Muslim laki-laki dan boleh diikuti perempuan; (2) Khotbah Jumat merupakan rukun sah shalat Jumat dan termasuk ibadah mahdhah yang wajib mengikuti syarat syariat bahwa khatib harus dilakukan oleh laki-laki; (3) Khotbah Jumat yang disampaikan oleh seorang wanita di hadapan jamaah laki-laki hukum khotbahnya tidak sah, sehingga rangkaian shalat Jumat yang khotbahnya dilakukan oleh wanita tersebut juga tidak sah; dan (4) Meyakini wanita boleh menjadi khatib Jumat di hadapan jamaah laki-laki merupakan keyakinan keliru yang wajib diluruskan serta diiringi taubat.",
            "QS. Al-Jumu'ah: 9; QS. An-Nisa: 34; Kitab al-Umm Imam asy-Syafi'i (1/103); Al-Wasith Imam al-Ghazali (2/55); Ijma' ulama",
            "98cf38b4fd64e5a044b6d89745875948-lampiran.pdf (Hal. 1-6)",
        ),
        (
            "MUI-KEP38-2022",
            "Keputusan Dewan Pimpinan Majelis Ulama Indonesia (MUI) Nomor Kep-38/DP-MUI/III/2022 tentang Panduan Penyelenggaraan Ibadah Ramadan dan Idul Fitri 1443 H",
            "Panduan Ibadah Ramadan, Masker Shalat, Vaksin, Tes Swab, dan Ta'jil Zakat Menurut MUI",
            "Ketentuan Panduan Ibadah Ramadan dan Idul Fitri 1443 H (Hal. 1-6)",
            "يَا أَيُّهَا الَّذِينَ آمَنُوا كُتِبَ عَلَيْكُمُ الصِّيَامُ كَمَا كُتِبَ عَلَى الَّذِينَ مِن قَبْلِكُمْ",
            "Berdasarkan Keputusan Dewan Pimpinan MUI Nomor Kep-38/DP-MUI/III/2022 tentang Panduan Penyelenggaraan Ibadah Ramadan dan Idul Fitri: (1) Penentuan awal Ramadhan dan Syawal mengikuti hasil sidang itsbat pemerintah sesuai Fatwa MUI No. 2/2004; (2) Pelaksanaan ibadah berjamaah kembali ke hukum asal ('azimah) merapatkan shaf, shalat Jumat, tarawih, dan tadarus; (3) Tes swab hidung atau mulut maupun vaksinasi halal saat berpuasa tidak membatalkan puasa; (4) Memakai masker saat shalat berjamaah guna mencegah penularan penyakit hukumnya boleh dan tidak makruh; dan (5) Zakat fitrah boleh ditunaikan dan disalurkan sejak awal Ramadhan dan zakat maal boleh disegerakan sebelum akhir haul (ta'jil az-zakah) bila telah mencapai nishab agar lebih optimal.",
            "QS. Al-Baqarah: 183-184; Al-Majmu' Imam an-Nawawi (6/126-127, 2/5); Fatwa MUI No. 2/2004, No. 13/2021, No. 23/2021",
            "d2ece6d79d5dec74bf925d76d1f158e1-lampiran.pdf (Hal. 1-6)",
        ),
    ]
    out: List[Dict] = []
    for did, book, title, sec, ar, content, dalil, repo in items:
        out.append(
            {
                "doc_id": did,
                "source_type": "Fatwa MUI",
                "mazhab": "Fatwa MUI",
                "book_or_authority": book,
                "section_or_clause": sec,
                "title": title,
                "matan_ar": ar,
                "content_id": clean_text_artifacts(content),
                "arabic_keywords": [],
                "primary_dalil": dalil,
                "sanad_chain": sanad_22_23,
                "source_repository": f"Dokumen Resmi Fatwa MUI (mui.or.id) - {repo}",
                "source_reference": book,
                "verification_status": "curated-verified-pending-role1",
            }
        )
    return out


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

    scanned_docs = build_scanned_mui_2022_2023_docs()
    for sd in scanned_docs:
        seen_ids.add(sd["doc_id"])
        seen_titles.add(sd["title"].lower())
        results.append(sd)

    stats = {
        "total_pdfs": 0,
        "skipped_scanned_ocr": len(scanned_docs),
        "skipped_duplicate": 0,
        "skipped_short": 0,
        "ingested_from_pdf": 0,
        "total_mui_resmi": len(scanned_docs),
    }
    seq = 1

    for pdf in sorted(mui_dir.glob("*.pdf")):
        stats["total_pdfs"] += 1
        doc = pymupdf.open(pdf)
        total_pages = len(doc)
        raw_text = "\n".join(page.get_text("text") for page in doc)
        doc.close()

        if len(raw_text.strip()) < 120 or len(re.findall(r"[A-Za-z]{3,}", raw_text)) < 25:
            # Already handled by verified scanned_docs for the 4 image-only 2022-2023 PDFs
            continue

        num_str, year, tentang = _extract_fatwa_title_and_num(raw_text, pdf.name)
        title_norm = re.sub(r"\s+", " ", tentang).strip().lower()
        if title_norm in seen_titles or "bermuamalah melalui media sosial" in title_norm or title_norm == "zakat penghasilan":
            stats["skipped_duplicate"] += 1
            continue

        ruling = _extract_fatwa_ruling(raw_text)
        # Fallback if strict header slicing left a short or mid-sentence fragment on historical PDFs
        if len(ruling) < 90 or (ruling and ruling[0].islower()):
            cleaned_full = clean_text_artifacts(re.sub(r"[\u0600-\u06FF\uFB50-\uFDFF\uFE70-\uFEFF]+", " ", raw_text))
            cleaned_full = re.sub(r"^(?:\d{1,3}\s+|HIMPUNAN\s+FATWA\s+MAJELIS\s+ULAMA\s+INDONESIA\s*)+", "", cleaned_full, flags=re.IGNORECASE).strip()
            ruling = clean_text_artifacts(cleaned_full[:2000].strip())
        if len(ruling) < 70:
            stats["skipped_short"] += 1
            continue

        # Construct deterministic unique doc_id matching ^[A-Z0-9]+(?:-[A-Z0-9]+)+$
        if num_str:
            m_no = re.search(r"^(\d+)", num_str)
            no_part = m_no.group(1) if m_no else ""
            if no_part and year:
                cand_id = f"MUI-{no_part.zfill(2)}-{year}"
            elif year:
                cand_id = f"MUI-{year}-R{seq:03d}"
            else:
                cand_id = f"MUI-RES-{seq:03d}"
        else:
            cand_id = f"MUI-{year}-R{seq:03d}" if year else f"MUI-RES-{seq:03d}"

        if cand_id in reserved:
            stats["skipped_duplicate"] += 1
            continue
        if cand_id in seen_ids:
            if "MUNAS" in num_str.upper():
                cand_id = f"{cand_id}-MUNAS"
            else:
                cand_id = f"{cand_id}-B{seq:02d}"
            while cand_id in seen_ids:
                seq += 1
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

        if cand_id == "MUI-1997-R054" or pdf.name.startswith("449af354"):
            ruling = (
                ruling.rstrip(".")
                + ". Dalam pertimbangan syar'i fatwa ini ditegaskan hadis shahih riwayat al-Bukhari bahwa Rasulullah SAW melaknat laki-laki yang berpenampilan atau bertingkah laku menyerupai perempuan (tasyabbuh) termasuk mengenakan pakaian serta perhiasan khusus wanita, dan sebaliknya melaknat perempuan yang menyerupai laki-laki."
            )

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
        stats["ingested_from_pdf"] += 1
        stats["total_mui_resmi"] += 1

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
    # Spot check key contemporary documents
    for spot_id in ("FQ1-009", "FQ1-020", "FQ1-015", "FQ1-016", "FQ2-026", "MUI-287-2001", "MUI-11-2020", "MUI-38-2023"):
        found = [d for d in all_docs if d["doc_id"] == spot_id]
        if found:
            x = found[0]
            print(f"SPOT {x['doc_id']} | {x['title']} | len={len(x['content_id'])}")


if __name__ == "__main__":
    main()
