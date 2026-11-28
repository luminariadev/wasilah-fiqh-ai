# Design System & Slicing Specification — Kane AI Tutor

Dokumen ini mendefinisikan panduan visual, *design tokens*, arsitektur responsif (*mobile-first* ke *desktop*), serta spesifikasi komponen hasil slicing dari desain aplikasi **Kane AI Tutor**.

---

## 1. Arah Visual & Karakter Desain (Visual Direction)
- **Gaya Utama:** *Soft Pastel Glassmorphism* & *Aurora Mesh Gradient*.
- **Nuansa:** Ramah, modern, bersih, dan menenangkan dengan permukaan kartu putih semi-transparan (*frosted glass*), sudut membulat lembut (*large border-radius*), serta aksen warna ungu elektrik untuk interaksi AI.
- **Hierarki Kedalaman:** Menggunakan kombinasi *backdrop blur*, border putih halus (`rgba(255, 255, 255, 0.85)`), dan *ambient shadow* bernuansa ungu muda agar kartu terasa melayang di atas kanvas gradien pastel.

---

## 2. Design Tokens

### 2.1 Palet Warna (Color Palette)

| Kategori | Token | Nilai HEX / RGBA | Penggunaan |
| :--- | :--- | :--- | :--- |
| **Background Aurora** | `--bg-base` | `#F4F5FB` | Warna dasar kanvas |
| | `--aura-blue` | `#CFE5FF` | Pendaran gradien sudut kanan atas |
| | `--aura-lavender` | `#E3DCFF` | Pendaran gradien sudut kiri atas & bawah |
| | `--aura-peach` | `#FCECE3` | Pendaran gradien hangat di tengah-kiri |
| **Surface / Card** | `--surface-glass` | `rgba(255, 255, 255, 0.82)` | Kartu konten utama & widget |
| | `--surface-solid` | `#FFFFFF` | Input box, gelembung chat AI, bottom nav |
| | `--surface-border` | `rgba(255, 255, 255, 0.90)` | Garis tepi halus kartu glass |
| **Brand & AI Accent** | `--primary-start` | `#A47EFB` | Awal gradien tombol utama, chat user, FAB |
| | `--primary-end` | `#7B52F8` | Akhir gradien tombol utama & progress bar |
| | `--primary-soft` | `#EFEAFE` | Latar ikon aktif & track progress bar |
| **Semantic Categories** | `--cat-speaking` | `#8B5CF6` / bg `#EFEAFF` | Kategori *Speaking* (Ungu) |
| | `--cat-listening` | `#34C77B` / bg `#E7F9EF` | Kategori *Listening* (Hijau) |
| | `--cat-reading` | `#F5A623` / bg `#FEF5E5` | Kategori *Reading* (Kuning/Amber) |
| | `--cat-writing` | `#4A9FF5` / bg `#E8F3FE` | Kategori *Writing* (Biru) |
| **Tipografi** | `--text-primary` | `#161824` | Judul, angka progres, teks utama |
| | `--text-secondary` | `#6B7280` | Subjudul, label durasi, deskripsi singkat |
| | `--text-muted` | `#9CA3AF` | Placeholder input & label kecil |

### 2.2 Tipografi (Typography)
- **Font Family:** `'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif`
- **Skala Tipografi:**
  - `Hero Title` (AI Tutor): `24px` (Mobile) / `30px` (Desktop) — `Bold (700)`, line-height `1.25`
  - `Section Heading`: `16px` – `18px` — `Bold (700)`
  - `Card Title`: `14px` – `15px` — `SemiBold (600)`
  - `Body / Chat`: `13.5px` – `14.5px` — `Regular (400)` / `Medium (500)`, line-height `1.5`
  - `Caption / Label`: `11.5px` – `12.5px` — `Medium (500)`

### 2.3 Radius, Shadow & Blur
- **Border Radius:**
  - Kartu besar (Daily Goals, Composer Container): `24px` (`rounded-3xl`)
  - Kartu sedang (Quick Practice, Course Card, Chat Bubble): `20px` (`rounded-2xl`)
  - Tombol ikon & Navigasi Pill: `9999px` (`rounded-full`)
- **Elevation / Shadow:**
  - Soft Card Shadow: `0 10px 30px -8px rgba(96, 82, 168, 0.08)`
  - Floating Nav Shadow: `0 14px 36px -6px rgba(88, 72, 160, 0.14)`
  - Primary Purple Glow (FAB & Send Button): `0 10px 24px -4px rgba(132, 92, 246, 0.45)`
- **Backdrop Filter:** `blur(18px)` pada kartu kaca dan sidebar desktop.

---

## 3. Arsitektur Responsif (Mobile-First -> Desktop)

Tampilan dirancang *mobile-first* agar 100% setia pada proporsi ponsel pada referensi, kemudian beradaptasi menjadi *workspace* web modern pada layar besar tanpa terasa sekadar "melebar".

| Breakpoint | Rentang Layar | Pola Navigasi | Tata Letak Utama |
| :--- | :--- | :--- | :--- |
| **Mobile (Default)** | `< 768px` | **Floating Bottom Nav Pill** (4 ikon) + **Floating Purple AI FAB** di kanan bawah (pada Home); tombol `<` Back di Tutor & Chat. | 1 kolom vertikal penuh (`100dvh`), grid *Quick Practice* `2 × 2`, berpindah layar penuh antar **Home**, **Kane AI Tutor**, dan **Smart Chat**. |
| **Tablet** | `768px – 1023px` | Tetap menggunakan Floating Bottom Nav terpusat (`max-w-md`) atau tab header ringkas. | Kontainer terpusat (`max-w-2xl`), *Quick Practice* `2 × 2` lebih lega, *Continue Learning* `2 kolom`. |
| **Desktop** | `1024px – 1279px` | **Left Frosted Glass Sidebar** (`256px`) permanen dengan profil, menu navigasi, tombol AI Tutor, & kartu kredit. | Area kerja utama di kanan dengan *Quick Practice* `4 kolom` sejajar dan *Continue Learning* `2 kolom`. |
| **Wide Desktop** | `>= 1280px` | **Left Glass Sidebar** (`256px`) + **Split-Pane Workspace**. | Saat berada di Dashboard, **Right Companion Panel** (`390px`) menampilkan **Kane AI Tutor / Smart Chat** secara langsung berdampingan dengan progres belajar. Pengguna tetap bisa membuka mode layar penuh untuk Tutor & Chat. |

---

## 4. Breakdown Komponen per Layar

### Layar 1: Home Dashboard
1. **Top Header:** Avatar bundar pengguna (*Kane Williamson*), sapaan *"Good Morning"*, serta tombol lonceng notifikasi bundar dengan indikator titik halus.
2. **Your Daily Goals Card:**
   - Kiri: Judul *"Your Daily Goals"*, statistik *"15 / 20 min"* & *"75%"*, *horizontal progress bar* bergradien ungu, dan teks motivasi *"Small Progress every day leads to big results"*.
   - Kanan: Ilustrasi maskot robot 3D putih-hitam dengan gestur jempol (*thumbs up*).
3. **Quick Practice Grid:**
   - Header *"Quick Practice"* + tautan *"See All"*.
   - 4 Kartu interaktif: **Speaking (70%)**, **Listening (75%)**, **Reading (65%)**, **Writing (80%)**.
   - Setiap kartu memiliki ikon kategori dalam lingkaran pastel, panah diagonal (`↗`), judul & durasi, serta **SVG Circular Progress Ring** sesuai warna kategori.
4. **Continue Learning:**
   - Header *"Continue Learning"* + *"See All"*.
   - Kartu kursus horizontal: Thumbnail bundar (*French For Beginners* dengan Menara Eiffel & bendera Prancis), judul + panah kanan (`→`), subjudul *"Lesson 7 · At The Café"*, serta progress bar horizontal `80%`.
5. **Floating Bottom Navigation (Mobile):**
   - Pill putih kiri berisi 4 menu (*Home* aktif berlatar lingkaran ungu lembut, *Chat*, *Lessons*, *Profile*).
   - Tombol bundar gradien ungu terpisah di kanan dengan ikon *AI Sparkles* (`✦`) untuk membuka **Kane AI Tutor**.

### Layar 2: Kane AI Tutor
1. **Top Bar:** Tombol bundar `<` (*Back*), judul tengah *"Kane AI Tutor"*, dan tombol bundar `⋮` (*Options*).
2. **Iridescent AI Orb:** Bola 3D bercahaya multi-lapis (biru langit, putih kaca, merah muda pastel, dan lavender) dengan animasi rotasi & *breathing* lembut.
3. **Greeting Copy:** *"Hello, Kane"* (abu-abu lembut) di atas *"How Can I help you?"* (tebal gelap).
4. **Prompt Suggestion Cards (2 Kolom):**
   - *Practice Speaking* — *"Practice speaking clearly and sound more natural"*
   - *Learn Vocabulary* — *"Expand your vocabulary with new words every day"*
5. **Credit & Prompt Composer:**
   - Bar atas transparan bernuansa ungu: **"300 Credit remaining"** (kiri) dan tombol **"Upgrade"** (kanan).
   - Kartu putih input: Placeholder *"Ask anything about your learning..."*, baris alat bawah kiri (ikon *Magic Wand*, *Plus*, *Microphone*), dan tombol kirim bundar gradien ungu dengan ikon pesawat kertas di kanan.

### Layar 3: Smart Chat *(Catatan: pada gambar referensi tertulis "Smart Chart", disesuaikan menjadi "Smart Chat" agar fungsional)*
1. **Top Bar:** Tombol bundar `<`, judul *"Smart Chat"*, dan tombol menu `⋮`.
2. **Message Thread:**
   - **Gelembung AI:** Avatar bola AI kecil di kiri bawah, kartu putih membulat (`rounded-2xl rounded-bl-sm`), diikuti baris aksi di bawahnya (*Copy*, *Thumbs Up*, *Save/Add*, dan *Regenerate* di kanan).
   - **Gelembung Pengguna:** Kartu gradien ungu (`#A47EFB` → `#7B52F8`) teks putih rata kanan (`rounded-2xl rounded-br-sm`) didampingi avatar bundar pengguna.
3. **Composer:** Menggunakan komponen **Credit & Prompt Composer** yang identik dengan layar Kane AI Tutor agar konsisten.

---

## 5. Interaksi & Micro-Animations
- **AI Orb Animation:** Rotasi lambat gradien internal (`10s infinite`) + efek mengambang lembut (*floating*) agar terasa hidup.
- **Interactive Chat Engine:** Pengguna dapat mengirim pesan langsung dari *Kane AI Tutor*, mengklik kartu saran (*Practice Speaking* / *Learn Vocabulary*), atau membalas percakapan di *Smart Chat* dengan indikator mengetik (*typing dots*) dan balasan tutor bahasa otomatis.
- **Feedback Tombol:** Efek *hover lift* pada kartu, tombol *Copy* menampilkan notifikasi toast *"Copied to clipboard"*, dan tombol *Like* berpindah ke status aktif ungu.