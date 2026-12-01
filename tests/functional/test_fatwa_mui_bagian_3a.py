"""Comprehensive verification of all 120 Bagian 3A Fatwa MUI documents (11 digital/DSN-MUI + 109 pre-2010 official Fatwa MUI PDFs)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Set, Tuple
from fastapi.testclient import TestClient

from src.backend.main import create_app
from src.backend.retrieval.corpus_loader import load_corpus


ALL_120_BAGIAN_3A_CLEAR: List[Tuple[str, str]] = [
    ("MUI-24-2017", "hukum bermuamalah melalui media sosial larangan hoaks ghibah buzzer dan tabayyun digital"),
    ("DSN-116-2017", "ketentuan syariah uang elektronik e-money akad wadiah qardh dan dana float dsn mui"),
    ("DSN-117-2018", "hukum fintech lending pembiayaan peer to peer syariah dan denda tazir dsn mui"),
    ("MUI-IJTIMA-2021", "status hukum cryptocurrency mata uang kripto sebagai alat tukar atau komoditas sil'ah"),
    ("DSN-146-2021", "ketentuan syariah transaksi online shop marketplace ecommerce dsn mui 146"),
    ("DSN-112-2017", "pedoman akad ijarah sewa manfaat barang dan jasa ujrah menurut dsn mui 112"),
    ("DSN-025-2002", "ketentuan gadai syariah rahn marhun dan biaya penyimpanan mu'nah dsn mui 25"),
    ("DSN-115-2017", "ketentuan akad mudharabah shahibul mal mudharib bagi hasil usaha dsn mui 115"),
    ("DSN-114-2017", "pedoman akad syirkah kerja sama kemitraan syarik kontribusi modal dsn mui 114"),
    ("DSN-021-2001", "pedoman umum asuransi syariah takaful akad tabarru dan tijarah dsn mui 21"),
    ("MUI-03-2003", "ketentuan zakat penghasilan profesi nisab 85 gram emas kadar 2,5 persen mui 3/2003"),
    ("MUI-287-2001", "fatwa mui 287 tahun 2001 tentang pornografi dan pornoaksi aurat erotis khalwat"),
    ("MUI-05-2009", "hukum penggunaan vaksin meningitis bahan babi mencevax bagi jemaah haji atau umrah"),
    ("MUI-2002-R003", "status hukum memakan kepiting rajungan halal sepanjang tidak bahaya kesehatan"),
    ("MUI-1993-R004", "fatwa sumbangan dana sosial berhadiah sdsb ii mui dan icmi perjudian"),
    ("MUI-1983-R005", "keputusan munas mui 1983 tentang kependudukan transmigrasi kesehatan lingkungan hidup keluarga berencana iud"),
    ("MUI-1984-R008", "hukum memakan daging kodok dan membudidayakan kodok diambil manfaatnya fatwa mui 1984"),
    ("MUI-1982-R011", "hukum panti pijat sebagai sarana pengobatan mubah selama tidak melanggar syariat"),
    ("MUI-1981-R012", "hukum memindahkan jenazah yang telah dimakamkan di tanah suci ke tanah air"),
    ("MUI-042-1988", "hukum memuseumkan mayat memumifikasikan jenazah penyelidikan ilmiah wajib menguburkan mayat"),
    ("MUI-10-2005", "hukum hukuman mati dalam tindak pidana tertentu hudud qishash tazir fatwa mui"),
    ("MUI-1978-R019", "fatwa mui menghadapi sidang umum mpr 1978 menolak aliran kepercayaan masuk ketetapan"),
    ("MUI-1976-R022", "hukum penyalahgunaan narkotika obat bius berbahaya menurut fatwa mui 1976"),
    ("MUI-1981-R023", "sahnya pelabuhan udara bandara king abdul aziz jeddah sebagai miqat haji ii"),
    ("MUI-03-2005", "hukum shalat disertai terjemah bacaannya pondok itikaf ngaji lelaku tidak sah"),
    ("MUI-01-2000", "fatwa mui nomor 1 tahun 2000 tentang aborsi pengguguran janin sebelum dan sesudah nafkh al ruh"),
    ("MUI-03-2005-MUNAS", "hukum doa bersama antar umat beragama pemuka agama bergiliran serentak diamini"),
    ("MUI-1999-R028", "pedoman penggalian dana olahraga nasional pengganti tiket peduli olahraga tpo kupon berhadiah"),
    ("MUI-01-2003", "fatwa mui tentang hak cipta huquq maliyyah larangan pembajakan pelanggaran ciptaan"),
    ("MUI-1980-R032", "larangan usaha pendangkalan agama dan penyalahgunaan dalil fatwa munas mui 1980"),
    ("MUI-RES-035", "tuntunan syariah islam dalam bersikap bergaul dan merawat penderita hiv aids"),
    ("MUI-1996-R041", "ketentuan pengucapan sighat taliq talaq pada waktu upacara akad nikah tidak diperlukan lagi"),
    ("MUI-1979-R042", "hukum bayi tabung inseminasi buatan sperma ovum suami istri sah titipan rahim donor beku"),
    ("MUI-1980-R045", "waktu ibadah shalat dan puasa di daerah malam siang tidak seimbang kutub daerah mutadilah"),
    ("MUI-09-2008", "hukum sms berhadiah kuis kontes undian akumulasi sms maysir tabdzir ighra israf"),
    ("MUI-RES-047", "penetapan aliran faham islam jamaah darul hadits amirul mukminin sesat menyesatkan"),
    ("MUI-1994-R048", "ajaran aurad muhammadiyah darul arqam ustaz azhari muhammad menyimpang aqidah"),
    ("MUI-04-2009", "pakaian kerja bagi tenaga medis perempuan dokter perawat boleh membuka tangan sebatas siku"),
    ("MUI-1976-R052", "kepeloporan pejabat pembesar pemerintah dalam melaksanakan ibadah pengajian jumat di kantor"),
    ("MUI-1997-R054", "kedudukan waria dan larangan tasyabbuh laki-laki menyerupai perempuan pembubaran organisasi waria"),
    ("MUI-1982-R056", "penyakit kusta penyakit kulit bakteri bukan kutukan tuhan bisa disembuhkan dini"),
    ("MUI-1977-R057", "penulisan kitab suci al-quran dengan huruf selain arab huruf latin pembacaan tajwid"),
    ("MUI-1997-R058", "pedoman syariah reksadana syariah akad mudharabah syakhsiyyah hukmiyyah emiten dps bamui"),
    ("MUI-1993-R059", "muzakarah nasional alkohol dalam produk minuman keras golongan a b c anggur obat haram"),
    ("MUI-1979-R061", "hukum penggunaan pil anti haid penunda menstruasi untuk ibadah haji dan puasa ramadhan"),
    ("MUI-06-2005", "kriteria maslahat maqashid al-syariah dharuriyyat al-khams tidak bertentangan dengan nash ijtihad jamai"),
    ("MUI-06-2000", "fatwa mui tentang hak asasi manusia ham universal keseimbangan hak kewajiban pasal 16 18"),
    ("MUI-1982-R066", "mentasharufkan dana zakat fakir miskin bersifat produktif dan sabilillah untuk maslahah ammah"),
    ("MUI-01-2005", "fatwa munas mui tentang perlindungan hak kekayaan intelektual hki huquq maliyyah pembajakan"),
    ("MUI-05-2005", "hukum penempelan photo foto gambar pada mushaf al-quran menjaga kemuliaan al-quran"),
    ("MUI-1976-R074", "penyembelihan hewan secara mekanis sistem pemingsanan modernisasi ihsan sah halal"),
    ("MUI-1984-R077", "pendayagunaan tanah warisan relatif sempit tidak dipecah koperatif atau dijual ke ahli waris tetangga"),
    ("MUI-1983-R078", "hukum aliran ingkar sunnah menolak hadis nabi saw sesat di luar islam"),
    ("MUI-07-2005", "fatwa mui tentang pluralisme liberalisme dan sekularisme agama eksklusif aqidah inklusif sosial"),
    ("MUI-01-2001", "hukum ibadah haji bagi narapidana istithaah biaya membiayai orang lain menghajikan"),
    ("MUI-1979-R084", "keputusan komisi fatwa mui 1979 hukum vasektomi dan tubektomi pemandulan haram"),
    ("MUI-04-2007", "fatwa mui tentang aliran al-qiyadah al-islamiyah ahmad moshaddeq syahadat nabi baru sesat murtad"),
    ("MUI-1981-R087", "ketentuan iddah wafat wanita ditinggal mati suami dilarang keluar rumah malam hari meski haji"),
    ("MUI-1979-R089", "ketentuan istithaah ibadah haji kemampuan jasmaniah ruhaniah perbekalan nafkah keluarga jual sawah"),
    ("MUI-1979-R091", "anjuran pembacaan doa daf'ul bala pada bulan suci ramadhan setelah shalat dan qunut witir"),
    ("MUI-1988-R092", "hukum memerankan nabi rasul dan cahaya nur muhammad divisualisasikan dalam film haram"),
    ("MUI-1981-R093", "hukum mengikuti upacara perayaan natal bersama bagi umat islam haram menghindari syubhat"),
    ("MUI-1980-R094", "hukum operasi perubahan ganti kelamin dan penyempurnaan kelamin khuntsa banci"),
    ("MUI-08-2000", "fatwa munas mui tentang bias jender memahami kesetaraan jender sesuai ajaran islam"),
    ("MUI-1991-R096", "keharaman sumbangan dana sosial berhadiah sdsb i perjudian mudarat dan bantahan saham bmi"),
    ("MUI-02-2000", "penggunaan organ tubuh manusia ari-ari plasenta dan air seni urin untuk obat dan kosmetika"),
    ("MUI-2003-R100", "keputusan ijtima ulama mui 2003 tentang terorisme jihad amaliyah istisyhad dan bom bunuh diri"),
    ("MUI-1983-R101", "hukum nyanyian melagukan ayat suci al-quran ikut tajwid dan menyanyikan terjemahan al-quran"),
    ("MUI-01-2001-B104", "pedoman pelaporan hasil audit pemotongan hewan laporan tertulis stunning maksimal 40 volt"),
    ("MUI-03-2000", "fatwa mui tentang kloning manusia haram dan kloning hewan tumbuhan mubah untuk kemaslahatan"),
    ("MUI-01-2004", "fatwa mui nomor 1 tahun 2004 tentang bunga bank interest faidah riba nasiah haram"),
    ("MUI-1996-R109", "pemberian zakat untuk beasiswa pendidikan termasuk ashnaf fi sabilillah hukumnya sah berprestasi"),
    ("MUI-04-2003", "fatwa mui nomor 4 tahun 2003 tentang standardisasi fatwa halal khamr 1 persen bakso sertu"),
    ("MUI-1995-R113", "muzakarah nasional ulama tadzkirah bandung penanggulangan penularan hiv aids kondom darurat donor darah"),
    ("MUI-1984-R114", "rekomendasi rakernas mui 1984 perbedaan pokok faham syiah imamah maksum khulafa rasyidin ahlus sunnah"),
    ("MUI-1996-R119", "ketentuan prosedur pernikahan mengacu uu perkawinan 1/1974 rukun nikah tidak mencari dalil ringan"),
    ("MUI-1979-R124", "wasiat menghibahkan donor kornea mata setelah wafat disetujui ahli waris dan ahli bedah"),
    ("MUI-05-2005-MUNAS", "fatwa mui tentang kewarisan beda agama muslim nonmuslim tidak saling mewarisi hibah wasiat hadiah"),
    ("MUI-1984-R127", "kewajiban ibadah haji hanya sekali seumur hidup memberi kesempatan yang belum berhaji dan amal jariyah"),
    ("MUI-08-2005", "pencabutan hak milik pribadi tanah untuk kepentingan umum musyawarah ganti rugi tsamanul mitsli"),
    ("MUI-2002-R131", "fatwa mui tentang wakaf uang tunai waqf al-nuqud surat berharga hukumnya jawaz"),
    ("MUI-1987-R136", "hukum pengambilan dan penggunaan transplantasi katup jantung jenazah izin wasiat dan ahli waris"),
    ("MUI-1983-R138", "pembacaan al-quran dengan qiraat sabah ilmu qiraat pembaca berijazah ahli qiraat"),
    ("MUI-35-1997", "fatwa mui tentang keharaman nikah mutah kawin kontrak pelaku dihadapkan ke pengadilan"),
    ("MUI-05-2000", "pelaksanaan shalat jumat dua gelombang di tempat sama tidak sah meski uzur syari wajib dzuhur"),
    ("MUI-12-2009", "standar sertifikasi penyembelihan halal rph stunning sementara dan haram penggelonggongan hewan"),
    ("MUI-1982-R150", "intensifikasi pelaksanaan zakat jasa gaji pegawai infaq shadaqah delapan ashnaf oleh ulil amri"),
    ("MUI-04-2003-B151", "penggunaan dana zakat untuk istitsmar investasi modal bergulir takhir syarat izin pemerintah"),
    ("MUI-1980-R152", "penetapan awal ramadhan syawal idul fitri dan dzulhijjah idul adha perbedaan mathla 1980"),
    ("MUI-1983-R155", "keabsahan shalat makmum di lantai atas masjid bertingkat terpisah dengan satu imam"),
    ("MUI-1980-R161", "sahnya jeddah sebagai miqat haji jamaah indonesia lewat laut udara ke mekah atau bir ali madinah"),
    ("MUI-1997-R162", "kesesatan ajaran pengakuan didampingi mendapat wahyu dari malaikat jibril lia aminuddin"),
    ("MUI-2001-R165", "fatwa mui tentang kehalalan produk penyedap rasa msg pt ajinomoto yang menggunakan mameno"),
    ("MUI-04-2004", "kewarisan saudara kandung laki-laki atau sebapak bersama anak perempuan tunggal mendapat sisa ashabah"),
    ("MUI-1981-R168", "fatwa komisi fatwa mui tentang talak tiga sekaligus peran pengadilan agama uu perkawinan 1/1974"),
    ("MUI-07-2000", "fatwa mui tentang pengiriman tenaga kerja wanita tkw ke luar negeri syarat mahram atau niswah tsiqah"),
    ("MUI-2004-R170", "pengurusan jenazah tajhiz al-janaiz dalam keadaan darurat bencana tsunami kubur massal shalat ghaib"),
    ("MUI-04-2005", "fatwa munas vii mui 2005 tentang perkawinan beda agama dan wanita ahlu kitab haram tidak sah"),
    ("MUI-2000-R176", "penetapan beberapa produk halal olahan hasil audit lppom mui tahun 2000"),
    ("MUI-02-2004", "fatwa mui nomor 2 tahun 2004 tentang penetapan awal ramadhan syawal dzulhijjah rukyah hisab pemerintah"),
    ("MUI-02-2003", "fatwa mui tentang penyerangan amerika serikat dan sekutunya terhadap irak agresi kejahatan perang"),
    ("MUI-1980-R179", "makanan dan minuman yang jelas bercampur barang haram najis atau diragukan uji laboratorium"),
    ("MUI-1976-R180", "anjuran pola hidup sederhana melarang hidup mewah berlebih-lebihan mencari harta haram"),
    ("MUI-1983-R183", "fatwa komisi fatwa mui hukum memakan daging kelinci hukumnya halal"),
    ("MUI-2000-R185", "keharaman risywah suap uang pelicin money politic ghulul korupsi dan hadiah gratifikasi pejabat"),
    ("MUI-1980-R186", "fatwa munas ii mui 1980 tentang perkawinan campuran muslim nonmuslim dan wanita ahlu kitab haram"),
    ("MUI-1980-R187", "fatwa munas ii mui 1980 dan rakernas 1984 tentang jemaat ahmadiyah qadiyah sesat di luar islam"),
    ("MUI-07-2009", "tata cara shalat bagi penyandang stoma ostomate kantung stoma daim al-hadats wudhu masuk waktu"),
    ("MUI-11-2007", "fatwa mui nomor 11 tahun 2007 tentang pengawetan jenazah untuk kepentingan penelitian medis kedokteran"),
    ("MUI-02-2005", "fatwa mui nomor 2 tahun 2005 tentang perdukunan kahanah dan peramalan irafah ramalan zodiak haram"),
    ("MUI-1981-R196", "kewajiban mabit bermalam di mina pada ibadah haji kecuali uzur syari menurut fatwa mui 1981"),
    ("MUI-1984-R198", "fatwa mui tentang hukum adopsi pengangkatan anak tidak boleh putus nasab dan adopsi oleh wna"),
    ("MUI-1996-R199", "pengukuhan miqat makani bandara king abdul aziz jeddah dan bir ali bagi jamaah haji indonesia 1996"),
    ("MUI-10-2008", "fatwa mui nomor 10 tahun 2008 tentang nikah di bawah tangan nikah siri sah syarat haram madharrat"),
    ("MUI-11-2009", "fatwa mui nomor 11 tahun 2009 tentang hukum alkohol dari industri khamr vs non khamr petrokimia"),
    ("MUI-2005-R205", "hukum penggunaan vaksin polio oral opv darurat bagi balita sebelum ada vaksin halal"),
    ("MUI-11-2005", "fatwa munas vii mui nomor 11 tahun 2005 tentang aliran ahmadiyah qadiyaniyah lahoriyah sesat murtad"),
    ("MUI-1981-R208", "kewajiban mabit di muzdalifah dan wukuf di arafah pada ibadah haji fatwa mui 1981"),
    ("MUI-2002-R210", "hukum penggunaan vaksin polio khusus ipv bagi anak penderita immunocompromise menurut mui"),
    ("MUI-09-2005", "fatwa mui nomor 9 tahun 2005 tentang hukum wanita menjadi imam shalat jamaah laki-laki haram"),
]

BAGIAN_3A_AWAM_AND_ABBREV_CASES: List[Tuple[str, Set[str]]] = [
    ("hoaks medsos buzzer", {"MUI-24-2017"}),
    ("e-money ovo gopay syariah", {"DSN-116-2017"}),
    ("pinjol fintech p2p syariah", {"DSN-117-2018"}),
    ("kripto bitcoin crypto", {"MUI-IJTIMA-2021"}),
    ("belanja online olshop cod", {"DSN-146-2021"}),
    ("sewa ijarah ujrah", {"DSN-112-2017", "ABSY-009"}),
    ("gadai pegadaian syariah rahn", {"DSN-025-2002", "ABSY-008"}),
    ("bagi hasil mudharabah", {"DSN-115-2017", "ABSY-011"}),
    ("kongsi kemitraan syirkah", {"DSN-114-2017", "ABSY-010"}),
    ("asuransi syariah bpjs", {"DSN-021-2001"}),
    ("zakat gaji profesi", {"MUI-03-2003", "MUI-1982-R150"}),
    ("pornografi bokep pakaian ketat", {"MUI-287-2001"}),
    ("vaksin meningitis umroh", {"MUI-05-2009"}),
    ("makan kepiting rajungan halal ga", {"MUI-2002-R003"}),
    ("undian sdsb judi", {"MUI-1993-R004", "MUI-1991-R096"}),
    ("kb iud spiral transmigrasi", {"MUI-1983-R005"}),
    ("makan daging kodok swike", {"MUI-1984-R008", "MUI-04-2003"}),
    ("panti pijat refleksi plus", {"MUI-1982-R011"}),
    ("pindah kuburan mayat dibongkar", {"MUI-1981-R012", "FQ1-033", "FQ1-039", "SAF-037"}),
    ("mumifikasi mayat diawetkan di museum", {"MUI-042-1988"}),
    ("hukuman mati koruptor bandar narkoba", {"MUI-10-2005", "MUI-53-2014"}),
    ("hukuman mati koruptor pidana", {"MUI-10-2005"}),
    ("aliran kepercayaan di mpr 1978", {"MUI-1978-R019"}),
    ("narkoba sabu ganja", {"MUI-1976-R022"}),
    ("miqat bandara jeddah umroh", {"MUI-1981-R023", "MUI-1980-R161", "MUI-1996-R199"}),
    ("sholat bahasa indonesia terjemahan", {"MUI-03-2005"}),
    ("aborsi gugurin kandungan", {"MUI-01-2000", "MUI-1983-R005"}),
    ("doa bersama beda agama", {"MUI-03-2005-MUNAS"}),
    ("kupon tpo olahraga berhadiah", {"MUI-1999-R028"}),
    ("bajak buku film hak cipta", {"MUI-01-2003", "MUI-01-2005"}),
    ("pendangkalan agama pelintir dalil", {"MUI-1980-R032"}),
    ("jenguk rawat odha hiv aids", {"MUI-RES-035", "MUI-1995-R113"}),
    ("baca sighat taklik talak nikah", {"MUI-1996-R041"}),
    ("bayi tabung sperma donor", {"MUI-1979-R042"}),
    ("puasa sholat daerah kutub utara", {"MUI-1980-R045"}),
    ("kuis sms berhadiah undian", {"MUI-09-2008"}),
    ("islam jamaah darul hadits ldii", {"MUI-RES-047"}),
    ("darul arqam aurad muhammadiyah", {"MUI-1994-R048"}),
    ("baju perawat dokter muslimah buka lengan", {"MUI-04-2009"}),
    ("pejabat pelopor ibadah jumatan di kantor", {"MUI-1976-R052"}),
    ("waria bencong berdandan wanita", {"MUI-1997-R054"}),
    ("penyakit kusta lepra kutukan", {"MUI-1982-R056"}),
    ("nulis quran pakai huruf latin", {"MUI-1977-R057"}),
    ("reksadana syariah halal ga", {"MUI-1997-R058"}),
    ("miras anggur obat kolesom arak", {"MUI-1993-R059", "MUI-11-2009", "MUI-10-2018"}),
    ("obat penunda haid pas haji puasa", {"MUI-1979-R061"}),
    ("kriteria maslahat maqashid", {"MUI-06-2005"}),
    ("pandangan islam soal ham asasi manusia", {"MUI-06-2000"}),
    ("dana zakat buat modal usaha produktif", {"MUI-1982-R066", "MUI-04-2003-B151"}),
    ("hki hak paten merek pembajakan", {"MUI-01-2005", "MUI-01-2003"}),
    ("tempel foto di al quran mushaf", {"MUI-05-2005"}),
    ("potong sapi mesin pemingsanan rph", {"MUI-1976-R074", "MUI-12-2009", "MUI-04-2003"}),
    ("tanah warisan sempit dibagi atau dikelola bareng", {"MUI-1984-R077"}),
    ("ingkar sunnah nolak hadis", {"MUI-1983-R078"}),
    ("paham pluralisme liberalisme sekularisme", {"MUI-07-2005"}),
    ("narapidana di penjara wajib badal haji ga", {"MUI-01-2001"}),
    ("vasektomi tubektomi steril kb permanen", {"MUI-1979-R084", "MUI-1983-R005"}),
    ("al qiyadah ahmad moshaddeq nabi baru", {"MUI-04-2007"}),
    ("istri masa iddah wafat keluar rumah malam", {"MUI-1981-R087", "FQ2-029"}),
    ("istithaah jual sawah buat ongkos haji", {"MUI-1979-R089"}),
    ("doa tolak bala daf'ul bala ramadhan", {"MUI-1979-R091"}),
    ("film memerankan nabi muhammad atau cahaya", {"MUI-1988-R092"}),
    ("ikut natalan bersama di kantor", {"MUI-1981-R093"}),
    ("operasi ganti kelamin transgender khuntsa", {"MUI-1980-R094"}),
    ("kesetaraan gender bias jender islam", {"MUI-08-2000"}),
    ("donasi donor kornea mata mayat", {"MUI-1979-R124"}),
    ("terorisme bom bunuh diri vs jihad", {"MUI-2003-R100"}),
    ("nyanyi lagu pakai ayat al quran atau terjemahannya", {"MUI-1983-R101"}),
    ("audit penyembelihan stunning 40 volt", {"MUI-01-2001-B104"}),
    ("kloning manusia vs hewan tumbuhan", {"MUI-03-2000"}),
    ("bunga bank konvensional riba kpr", {"MUI-01-2004"}),
    ("zakat buat beasiswa kuliah pelajar miskin", {"MUI-1996-R109"}),
    ("bakso bakmi bakpao sertu cuci bekas babi", {"MUI-04-2003"}),
    ("pencegahan hiv aids pakai kondom suami istri", {"MUI-1995-R113", "MUI-RES-035"}),
    ("perbedaan syiah dan ahlus sunnah aswaja", {"MUI-1984-R114"}),
    ("prosedur nikah ikut uu perkawinan", {"MUI-1996-R119"}),
    ("ahli waris beda agama muslim nonmuslim", {"FQ2-008", "FQ2-042", "MUI-05-2005-MUNAS"}),
    ("wajib haji sekali seumur hidup atau berkali kali", {"MUI-1984-R127", "FQ1-011"}),
    ("penggusuran gusur tanah pribadi utk jalan tol umum", {"MUI-08-2005"}),
    ("wakaf duit tunai cash waqf", {"MUI-2002-R131", "FQ2-005"}),
    ("donor transplantasi katup jantung orang meninggal", {"MUI-1987-R136"}),
    ("baca al quran qiraat sabah 7 imam", {"MUI-1983-R138"}),
    ("nikah mutah kawin kontrak", {"MUI-35-1997", "FQ2-010"}),
    ("shalat jumat dua kloter gelombang kantor", {"MUI-05-2000"}),
    ("sapi gelonggongan hukum sembelih rph", {"MUI-12-2009"}),
    ("investasi dana zakat buat modal bergulir", {"MUI-04-2003-B151", "MUI-1982-R066"}),
    ("penentuan 1 ramadhan idul fitri ikut pemerintah hisab rukyat", {"MUI-02-2004", "MUI-1980-R152"}),
    ("makmum shalat di lantai 2 masjid terpisah imam", {"FQ1-031", "SAF-028", "MUI-1983-R155"}),
    ("lia eden malaikat jibril", {"MUI-1997-R162"}),
    ("msg micin ajinomoto halal ga", {"MUI-2001-R165"}),
    ("bagian waris saudara laki-laki bersama 1 anak perempuan", {"MUI-04-2004", "FQ2-008"}),
    ("ucapin talak tiga langsung sekaligus", {"MUI-1981-R168", "FQ2-013"}),
    ("tkw kerja luar negeri tanpa mahram", {"MUI-07-2000"}),
    ("kubur massal jenazah korban tsunami gempa bumi", {"MUI-2004-R170"}),
    ("nikah beda agama wanita ahli kitab", {"MUI-04-2005", "MUI-1980-R186"}),
    ("sertifikasi produk lppom mui", {"MUI-2000-R176"}),
    ("agresi perang amerika serikat ke irak", {"MUI-02-2003"}),
    ("makanan syubhat kecampur najis uji lab", {"MUI-1980-R179"}),
    ("hidup sederhana gak boros pamer mewah", {"MUI-1976-R180"}),
    ("sate kelinci makan daging kelinci halal ga", {"MUI-1983-R183"}),
    ("suap uang pelicin money politic korupsi gratifikasi", {"MUI-2000-R185"}),
    ("aliran ahmadiyah sesat murtad", {"MUI-11-2005", "MUI-1980-R187"}),
    ("shalat pakai kantong stoma ostomate najis", {"MUI-07-2009"}),
    ("awetkan mayat formalin buat praktikum mahasiswa kedokteran", {"MUI-11-2007"}),
    ("dukun ramalan zodiak kahanah", {"MUI-02-2005"}),
    ("mabit di mina muzdalifah wukuf arafah haji", {"MUI-1981-R196", "MUI-1981-R208", "FQ1-011"}),
    ("adopsi anak angkat putus nasab wna", {"MUI-1984-R198"}),
    ("nikah siri di bawah tangan gak dicatat kua", {"MUI-10-2008"}),
    ("parfum alkohol kosmetik obat petrokimia najis ga", {"MUI-11-2009"}),
    ("vaksin polio tetes opv ipv balita", {"MUI-2005-R205", "MUI-2002-R210"}),
    ("perempuan jadi imam sholat jamaah ada cowoknya", {"MUI-09-2005", "FQ1-036"}),
    ("kpr bank", {"MUI-01-2004"}),
    ("hki", {"MUI-01-2005", "MUI-01-2003"}),
    ("stoma", {"MUI-07-2009"}),
    ("tkw", {"MUI-07-2000"}),
    ("ham", {"MUI-06-2000"}),
    ("sertu babi", {"MUI-04-2003"}),
    ("bakso bakmi", {"MUI-04-2003"}),
    ("nikah siri", {"MUI-10-2008"}),
    ("kawin kontrak", {"MUI-35-1997"}),
    ("idul adha mathla", {"MUI-02-2004", "MUI-1980-R152"}),
    ("ari ari urin kosmetik", {"MUI-02-2000"}),
    ("katup jantung", {"MUI-1987-R136"}),
    ("kornea mata", {"MUI-1979-R124"}),
    ("zakat beasiswa", {"MUI-1996-R109"}),
    ("zakat istitsmar", {"MUI-04-2003-B151"}),
    ("sdsb", {"MUI-1991-R096", "MUI-1993-R004"}),
    ("tpo olahraga", {"MUI-1999-R028"}),
    ("khuntsa", {"MUI-1980-R094"}),
    ("vasektomi", {"MUI-1979-R084", "MUI-1983-R005"}),
    ("tubektomi", {"MUI-1979-R084", "MUI-1983-R005"}),
    ("reksadana syariah", {"MUI-1997-R058"}),
    ("bom bunuh diri", {"MUI-2003-R100"}),
    ("qiraat sabah", {"MUI-1983-R138"}),
    ("ajinomoto", {"MUI-2001-R165"}),
    ("risywah", {"MUI-2000-R185"}),
    ("kahanah", {"MUI-02-2005"}),
]


def test_all_120_bagian_3a_fatwa_mui_corpus_hygiene_and_retrieval(tmp_path: Path) -> None:
    app = create_app(db_path=tmp_path / "hitl_mui3a.db")
    client = TestClient(app)

    corpus_items = client.get("/corpus/list").json()
    list_by_id: Dict[str, Dict] = {item["doc_id"]: item for item in corpus_items}
    full_docs, _ = load_corpus()
    by_id: Dict[str, Dict] = {item["doc_id"]: item for item in full_docs}

    # Verify all 120 Bagian 3A documents exist and meet publication-grade text hygiene
    assert len(ALL_120_BAGIAN_3A_CLEAR) == 120
    for did, _ in ALL_120_BAGIAN_3A_CLEAR:
        assert did in list_by_id, f"Missing Bagian 3A doc in /corpus/list: {did}"
        assert did in by_id, f"Missing Bagian 3A doc in corpus: {did}"
        doc = by_id[did]
        cid = doc["content_id"]
        title = doc["title"]
        assert "—" not in cid and "--" not in cid, f"Dash artifact in {did}"
        assert "Mejelis" not in title and not title.startswith("Keputusan "), f"Title defect in {did}: {title}"
        assert "\n" not in cid and "\n" not in title, f"Raw newline in {did}"
        assert not re.search(r"\bttd\b", cid, re.I), f"Signature leakage in {did}"
        assert not re.search(r"\(\s*[,.:;]*\s*\)|\{\s*[,.:;]*\s*\}", cid), f"Empty paren in {did}"
        assert len(cid) >= 160, f"Truncated text ({len(cid)} chars) in {did}"

    # Verify verified multi-page / Lampiran / year repairs directly against source PDFs
    assert "Syakhsiyyah Hukmiyyah" in by_id["MUI-1997-R058"]["content_id"]
    assert "Mudharabah" in by_id["MUI-1997-R058"]["content_id"]
    assert "Dewan Pengawas Syariah" in by_id["MUI-1997-R058"]["content_id"]
    assert "Keluarga Berencana" in by_id["MUI-1983-R005"]["content_id"]
    assert "IUD" in by_id["MUI-1983-R005"]["content_id"]
    assert "kondom" in by_id["MUI-1995-R113"]["content_id"].lower()
    assert "fi sabilillah" in by_id["MUI-1996-R109"]["content_id"].lower()
    assert "beasiswa" in by_id["MUI-1996-R109"]["content_id"].lower()
    assert "sertu" in by_id["MUI-04-2003"]["content_id"].lower()
    assert "bakso" in by_id["MUI-04-2003"]["content_id"].lower()
    assert "ihlak an-nafs" in by_id["MUI-2003-R100"]["content_id"]
    assert "Islam Jama'ah" in by_id["MUI-RES-047"]["content_id"]
    assert "2007" in by_id["MUI-11-2007"]["sanad_chain"]
    assert "2002" in by_id["MUI-2002-R131"]["sanad_chain"]
    assert "2005" in by_id["MUI-2005-R205"]["sanad_chain"]

    failures: List[str] = []
    for target_id, query in ALL_120_BAGIAN_3A_CLEAR:
        resp = client.post(
            "/ask",
            json={"query": query, "mazhab_filter": "Fatwa MUI", "mode": "hybrid", "top_k": 3},
        )
        assert resp.status_code == 200
        body = resp.json()
        cited = [c["doc_id"] for c in body.get("citations", [])]
        if body["status"] != "grounded" or not cited or cited[0] != target_id or body["confidence_score"] < 0.55:
            failures.append(
                f"clear {target_id}: status={body['status']} score={body['confidence_score']} cited={cited} q={query!r}"
            )

    for query, expected_ids in BAGIAN_3A_AWAM_AND_ABBREV_CASES:
        resp = client.post(
            "/ask",
            json={"query": query, "mazhab_filter": "Semua", "mode": "hybrid", "top_k": 3},
        )
        assert resp.status_code == 200
        body = resp.json()
        cited = [c["doc_id"] for c in body.get("citations", [])]
        if body["status"] != "grounded" or not any(c in expected_ids for c in cited) or body["confidence_score"] < 0.50:
            failures.append(
                f"awam {query!r}: status={body['status']} score={body['confidence_score']} cited={cited} exp={sorted(expected_ids)}"
            )

    # Weak incidental Syafi'i mentions must never precede primary Fatwa MUI answers
    for mui_first_q, must_first_id in [
        ("kripto bitcoin crypto", "MUI-IJTIMA-2021"),
        ("makan daging kodok swike", "MUI-1984-R008"),
        ("baca al quran qiraat sabah 7 imam", "MUI-1983-R138"),
    ]:
        resp = client.post(
            "/ask",
            json={"query": mui_first_q, "mazhab_filter": "Semua", "mode": "hybrid", "top_k": 3},
        )
        assert resp.status_code == 200
        cited = [c["doc_id"] for c in resp.json().get("citations", [])]
        assert cited and cited[0] == must_first_id, f"{mui_first_q!r}: expected {must_first_id} first, got {cited}"

    assert not failures, "\n".join(failures)
