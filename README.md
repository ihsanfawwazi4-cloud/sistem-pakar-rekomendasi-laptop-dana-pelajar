# LaptopAdvisor — Sistem Pakar Rekomendasi Pemilihan Laptop

> **Tugas Mata Kuliah Sistem Pakar — Perancangan & Implementasi Aplikasi Sistem Pakar (Tanpa Laporan Terpisah)**

---

## 1. Judul, Deskripsi & Identitas

- **Nama Aplikasi**: LaptopAdvisor (`sistem-pakar-rekomendasi-laptop`)
- **Domain Sistem Pakar**: Rekomendasi Pemilihan Laptop sesuai Kebutuhan Aktivitas, Mobilitas, dan Anggaran
- **Metode Inferensi**: Forward Chaining + Certainty Factor (CF)
- **Identitas Pembuat**:
  - **Nama**: `[muhammad ihsan fawwazi]`
  - **NIM**: `[241011403237]`
  - **Kelas / Mata Kuliah**: `[05TPLP012 / kecerdasan buatan]`

### Ringkasan Fungsi
**LaptopAdvisor** membantu calon pembeli atau mahasiswa menentukan kategori dan spesifikasi laptop paling sesuai secara objektif dan terjelaskan. Pengguna memilih fakta kondisi (anggaran, beban kerja utama, serta preferensi mobilitas/layar/upgrade) beserta tingkat keyakinannya. Mesin inferensi kemudian melakukan penalaran maju (*Forward Chaining*) dua tahap untuk membentuk profil kebutuhan teknis antara (`P01`–`P06`) sebelum menyimpulkan rekomendasi kategori laptop (`R01`–`R07`) berperingkat berdasarkan nilai *Certainty Factor* (CF), lengkap dengan *Explanation Facility*.

### Struktur Direktori
```text
sistem-pakar-rekomendasi-laptop/
├── README.md                  # Dokumentasi teknis utama
├── requirements.txt           # Catatan dependensi (Python Standard Library)
├── knowledge_base/
│   └── rules.json             # Basis pengetahuan: fakta, profil antara, rekomendasi, dan 38 aturan IF-THEN
├── engine/
│   ├── __init__.py
│   └── inference_engine.py    # Mesin inferensi Forward Chaining + Certainty Factor & Explanation Facility
├── app/
│   ├── __init__.py
│   ├── main.py                # Server Web HTTP + REST API (/api/knowledge-base, /api/recommend) & mode CLI
│   └── static/
│       ├── index.html         # Antarmuka Web interaktif
│       ├── styles.css         # Desain tata letak & kartu hasil
│       └── app.js             # Logika form, preset cepat, dan tampilan jejak aturan
└── tests/
    ├── test_cases.json        # 10 skenario uji terstruktur (TC-01 s.d. TC-10)
    └── test_engine.py         # Pengujian otomatis mesin inferensi dan API web
```

---

## 2. Teknologi & Cara Menjalankan

### Prasyarat Lingkungan
- **Python**: Versi **3.10 atau lebih baru** (diuji pada Python `3.11.9`).
- **Dependensi Eksternal**: **Tidak ada**. Seluruh server web, mesin inferensi, dan unit test dibangun murni menggunakan **Python Standard Library** (`http.server`, `json`, `pathlib`, `unittest`, `argparse`), sementara antarmuka web menggunakan HTML5, CSS3, dan Vanilla JavaScript.

### Langkah Menjalankan Aplikasi Web
1. Buka terminal (PowerShell / Command Prompt / Bash) dan masuk ke direktori proyek:
   ```powershell
   cd C:\Users\LENOVO\.gemini\antigravity\scratch\sistem-pakar-rekomendasi-laptop
   ```
2. *(Opsional)* Periksa versi Python:
   ```powershell
   python --version
   ```
3. Jalankan web server sistem pakar:
   ```powershell
   python -m app.main
   ```
   *(Anda juga dapat menentukan port khusus, misalnya `python -m app.main --port 8080`.)*
4. Buka peramban (browser) dan akses alamat berikut:
   ```text
   http://127.0.0.1:8000
   ```

### Menjalankan Mode CLI (Opsional)
Selain antarmuka web, aplikasi juga menyediakan mode terminal interaktif:
```powershell
python -m app.main --cli
```

### Menjalankan Pengujian Otomatis
Untuk memverifikasi seluruh rumus CF, skenario `tests/test_cases.json`, dan endpoint HTTP API:
```powershell
python -m unittest discover -s tests -v
```

---

## 3. Basis Pengetahuan (Knowledge Base)

Basis pengetahuan disimpan terpisah dalam berkas [`knowledge_base/rules.json`](knowledge_base/rules.json).

### Sumber Rujukan
1. Shortliffe, E. H., & Buchanan, B. G. (1975). *A model of inexact reasoning in medicine*. Mathematical Biosciences, 23(3–4), 351–379.
2. Giarratano, J. C., & Riley, G. D. (2005). *Expert Systems: Principles and Programming* (4th ed.). Course Technology.
3. Standar spesifikasi perangkat keras laptop modern (arsitektur Intel Core / AMD Ryzen / Apple Silicon, NVIDIA GeForce RTX, standar cakupan warna sRGB / DCI-P3, dan kapasitas RAM/VRAM untuk beban kerja produktivitas, pengembangan perangkat lunak, kreator konten, serta AI lokal).

### A. Daftar Fakta Masukan (`G01`–`G18`)

| Kode | Kategori | Nama Fakta / Kriteria | Keterangan |
| :--- | :--- | :--- | :--- |
| `G01` | Anggaran | Anggaran Ekonomis (< Rp 8 juta) | Dana maksimal di bawah Rp 8.000.000 |
| `G02` | Anggaran | Anggaran Menengah (Rp 8 – 15 juta) | Rentang Rp 8.000.000 – Rp 15.000.000 |
| `G03` | Anggaran | Anggaran Tinggi (Rp 15 – 25 juta) | Rentang Rp 15.000.000 – Rp 25.000.000 |
| `G04` | Anggaran | Anggaran Flagship (> Rp 25 juta) | Dana kelas profesional / flagship |
| `G05` | Aktivitas | Office, Browsing, dan Kuliah Umum | Dokumen, spreadsheet, presentasi, video call |
| `G06` | Aktivitas | Pemrograman Web, Mobile, atau Backend | IDE, Docker, emulator, kompilasi, database lokal |
| `G07` | Aktivitas | Data Science, AI, atau Machine Learning | Olah dataset besar, pelatihan model ML/DL lokal |
| `G08` | Aktivitas | Desain Grafis 2D, UI/UX, atau Photo Editing | Figma, Photoshop, Illustrator, Lightroom |
| `G09` | Aktivitas | Video Editing 4K, Rendering 3D, atau Animasi | Premiere Pro, DaVinci Resolve, Blender |
| `G10` | Aktivitas | Gaming AAA atau Esports Kompetitif | Game modern FPS tinggi & GPU diskrit |
| `G11` | Preferensi | Mobilitas Tinggi (Ringan < 1.5 kg) | Sering dibawa kuliah/kerja/bepergian |
| `G12` | Preferensi | Daya Tahan Baterai Lama (> 8 jam) | Pemakaian seharian tanpa sering mengisi daya |
| `G13` | Preferensi | Pemakaian Dominan di Meja | Bobot tidak masalah (desktop replacement) |
| `G14` | Preferensi | Layar Akurat Warna (100% sRGB / OLED) | Prioritas reproduksi warna akurat |
| `G15` | Preferensi | Layar Refresh Rate Tinggi (>= 120Hz) | Gerakan mulus untuk gaming atau scrolling cepat |
| `G16` | Preferensi | Butuh Upgrade RAM / Storage | Slot SO-DIMM / M.2 tambahan |
| `G17` | Preferensi | Preferensi Ekosistem macOS / Operasi Senyap | Ekosistem Apple atau tanpa suara kipas bising |
| `G18` | Preferensi | Butuh Port Lengkap Tanpa Dongle | HDMI, USB-A, LAN / SD Card bawaan |

### B. Fakta Antara / Profil Teknis (`P01`–`P06`)

| Kode | Profil Teknis Antara | Makna Domain |
| :--- | :--- | :--- |
| `P01` | Profil Komputasi Ringan & Efisien | Beban kerja cukup dengan CPU hemat daya tanpa GPU diskrit berat |
| `P02` | Profil Ultraportable | Prioritas bobot ringan dan efisiensi baterai tinggi |
| `P03` | Profil Akselerasi GPU Diskrit | Membutuhkan kartu grafis dedicated (VRAM >= 6GB) |
| `P04` | Profil Layar Profesional & Akurasi Warna | Membutuhkan panel IPS 100% sRGB atau OLED terkalibrasi |
| `P05` | Profil Multitasking & Memori Besar (>= 16GB) | Membutuhkan RAM minimal 16GB & CPU multi-core responsif |
| `P06` | Profil Workstation / Komputasi Berat | Membutuhkan pendinginan maksimal, GPU kuat, dan RAM besar |

### C. Kategori Rekomendasi Laptop (`R01`–`R07`)

| Kode | Kategori Rekomendasi | Kisaran Harga | Contoh Seri |
| :--- | :--- | :--- | :--- |
| `R01` | Laptop Pelajar & Office Ekonomis | Rp 5 – 8 juta | Lenovo IdeaPad Slim 3, ASUS Vivobook Go 14 |
| `R02` | Ultrabook Produktivitas & Bisnis Ringan | Rp 10 – 18 juta | ASUS Zenbook 14 OLED, Lenovo Yoga Slim 7 |
| `R03` | Laptop Developer & Engineering All-Rounder | Rp 11 – 20 juta | Lenovo ThinkPad E14/T14, ASUS Vivobook 14X |
| `R04` | MacBook Apple Silicon (Air / Pro M-Series) | Rp 15 – 28 juta | MacBook Air M3 (16GB), MacBook Pro 14 M4 |
| `R05` | Laptop Kreator Konten & Desain Visual | Rp 14 – 24 juta | ASUS Vivobook Pro 15 OLED, Lenovo IdeaPad Pro 5 |
| `R06` | Laptop Gaming & Esports Performa Tinggi | Rp 13 – 24 juta | Lenovo LOQ 15 / Legion Slim 5, ASUS TUF A15 |
| `R07` | Mobile Workstation / AI & 3D Heavy Compute | > Rp 25 juta | Lenovo Legion Pro 7i, ASUS ProArt P16, MacBook Pro 16 |

### D. Tabel Aturan IF-THEN (38 Aturan)

#### Tahap 1 — Pembentukan Profil Teknis Antara (`P01`–`P06`)
| ID Aturan | Premis (`IF`) | Operator | Kesimpulan (`THEN`) | `MB` | `MD` | `CF_pakar` |
| :--- | :--- | :---: | :--- | :---: | :---: | :---: |
| `R-INT-01` | `G05` | AND | `P01` | 0.90 | 0.05 | `0.85` |
| `R-INT-02` | `G11`, `G12` | AND | `P02` | 0.95 | 0.05 | `0.90` |
| `R-INT-03` | `G11`, `G12` | OR | `P02` | 0.65 | 0.05 | `0.60` |
| `R-INT-04` | `G07`, `G09`, `G10` | OR | `P03` | 0.92 | 0.04 | `0.88` |
| `R-INT-05` | `G08`, `G09`, `G14` | OR | `P04` | 0.90 | 0.05 | `0.85` |
| `R-INT-06` | `G06`, `G07`, `G09` | OR | `P05` | 0.90 | 0.05 | `0.85` |
| `R-INT-07` | `G09`, `G13` | AND | `P06` | 0.92 | 0.04 | `0.88` |
| `R-INT-08` | `G07`, `G13` | AND | `P06` | 0.88 | 0.04 | `0.84` |

#### Tahap 2 — Penentuan Rekomendasi Kategori Laptop (`R01`–`R07`)
| ID Aturan | Premis (`IF`) | Operator | Kesimpulan (`THEN`) | `MB` | `MD` | `CF_pakar` |
| :--- | :--- | :---: | :--- | :---: | :---: | :---: |
| `R-REC-01` | `G01`, `P01` | AND | `R01` | 0.94 | 0.04 | `0.90` |
| `R-REC-02` | `G01`, `G06` | AND | `R01` | 0.72 | 0.07 | `0.65` |
| `R-REC-03` | `G02`, `P02` | AND | `R02` | 0.88 | 0.04 | `0.84` |
| `R-REC-04` | `G02`, `P01`, `P02` | AND | `R02` | 0.92 | 0.04 | `0.88` |
| `R-REC-05` | `G03`, `P02`, `P04` | AND | `R02` | 0.85 | 0.05 | `0.80` |
| `R-REC-06` | `G06`, `P05` | AND | `R03` | 0.84 | 0.04 | `0.80` |
| `R-REC-07` | `G02`, `G06`, `G16` | AND | `R03` | 0.92 | 0.04 | `0.88` |
| `R-REC-08` | `G03`, `G06`, `G18` | AND | `R03` | 0.90 | 0.05 | `0.85` |
| `R-REC-09` | `G17`, `P02` | AND | `R04` | 0.92 | 0.04 | `0.88` |
| `R-REC-10` | `G03`, `G17`, `P05` | AND | `R04` | 0.94 | 0.04 | `0.90` |
| `R-REC-11` | `G04`, `G17`, `P04` | AND | `R04` | 0.88 | 0.05 | `0.83` |
| `R-REC-12` | `P04`, `P03` | AND | `R05` | 0.85 | 0.05 | `0.80` |
| `R-REC-13` | `G08`, `P04` | AND | `R05` | 0.82 | 0.06 | `0.76` |
| `R-REC-14` | `G03`, `G09`, `P04` | AND | `R05` | 0.93 | 0.03 | `0.90` |
| `R-REC-15` | `G10`, `P03` | AND | `R06` | 0.90 | 0.04 | `0.86` |
| `R-REC-16` | `G10`, `G15`, `P03` | AND | `R06` | 0.96 | 0.02 | `0.94` |
| `R-REC-17` | `G02`, `G09`, `G16` | AND | `R06` | 0.78 | 0.06 | `0.72` |
| `R-REC-18` | `G04`, `P06` | AND | `R07` | 0.95 | 0.03 | `0.92` |
| `R-REC-19` | `G04`, `P03`, `P05` | AND | `R07` | 0.92 | 0.04 | `0.88` |
| `R-REC-20` | `G03`, `G07`, `P03` | AND | `R06` | 0.80 | 0.05 | `0.75` |
| `R-REC-21` | `G02`, `P01` | AND | `R02` | 0.75 | 0.05 | `0.70` |
| `R-REC-22` | `G01`, `G08` | AND | `R01` | 0.68 | 0.08 | `0.60` |
| `R-REC-23` | `G03`, `P01` | AND | `R02` | 0.82 | 0.04 | `0.78` |
| `R-REC-24` | `G04`, `P01` | AND | `R02` | 0.80 | 0.05 | `0.75` |

#### Aturan Penalti / Konflik Anggaran & Mobilitas (`CF_pakar < 0`)
| ID Aturan | Premis (`IF`) | Operator | Kesimpulan (`THEN`) | `MB` | `MD` | `CF_pakar` |
| :--- | :--- | :---: | :--- | :---: | :---: | :---: |
| `R-PEN-01` | `G01`, `P03` | AND | `R07` | 0.00 | 0.85 | `-0.85` |
| `R-PEN-02` | `G01`, `G10` | AND | `R06` | 0.00 | 0.75 | `-0.75` |
| `R-PEN-03` | `G01`, `G17` | AND | `R04` | 0.00 | 0.85 | `-0.85` |
| `R-PEN-04` | `G02`, `P06` | AND | `R07` | 0.00 | 0.70 | `-0.70` |
| `R-PEN-05` | `G11`, `G10` | AND | `R06` | 0.00 | 0.25 | `-0.25` |
| `R-PEN-06` | `G01`, `P04` | AND | `R05` | 0.00 | 0.60 | `-0.60` |

---

## 4. Metode Inferensi & Contoh Perhitungan

### Alur Forward Chaining + Certainty Factor
1. **Inisialisasi Working Memory**: Fakta masukan beserta tingkat keyakinan pengguna $CF_{\text{user}} \in (0, 1]$ dimasukkan ke *Working Memory*.
2. **Penelusuran Iteratif (*Fixpoint Forward Chaining*)**:
   - Mesin memindai seluruh aturan di `knowledge_base/rules.json`.
   - Untuk premis dengan operator **AND**: $CF_{\text{premis}} = \min_i CF(E_i)$ (seluruh kondisi harus ada di *Working Memory* dengan $CF > 0$).
   - Untuk premis dengan operator **OR**: $CF_{\text{premis}} = \max_i CF(E_i)$ (minimal satu kondisi terpenuhi).
   - Nilai keyakinan kontribusi aturan dihitung dengan:
     $$CF_{\text{hasil}} = CF_{\text{premis}} \times CF_{\text{pakar}}, \quad \text{dengan } CF_{\text{pakar}} = MB - MD$$
3. **Kombinasi CF Paralel** (bila beberapa aturan aktif menyimpulkan hipotesis yang sama):
   - Jika kedua nilai $\ge 0$: $CF_{\text{gab}} = CF_1 + CF_2 \times (1 - CF_1)$
   - Jika kedua nilai $< 0$: $CF_{\text{gab}} = CF_1 + CF_2 \times (1 + CF_1)$
   - Jika berbeda tanda: $CF_{\text{gab}} = \frac{CF_1 + CF_2}{1 - \min(|CF_1|, |CF_2|)}$
4. **Konvergensi**: Iterasi berhenti otomatis ketika tidak ada lagi perubahan kontribusi aturan pada *Working Memory* (untuk mencegah penghitungan ganda, tiap kesimpulan dihitung ulang dari peta kontribusi unik `rule_id -> cf_hasil`).

### Contoh Perhitungan Manual Langkah demi Langkah (Kasus `TC-03`)
Misalkan seorang pengguna memilih:
- `G02` (Anggaran Menengah Rp 8–15 jt) dengan $CF = 1.0$
- `G06` (Pemrograman Web/Mobile/Backend) dengan $CF = 1.0$
- `G16` (Butuh Upgrade RAM/Storage) dengan $CF = 0.8$

**Langkah 1 — Aturan Tahap 1 (`R-INT-06`: `IF G06 OR G07 OR G09 THEN P05`)**
- Fakta terpenuhi: `G06` ($1.0$)
- $CF_{\text{premis}} = \max(1.0) = 1.0$
- $CF_{\text{pakar}} = 0.90 - 0.05 = 0.85$
- $CF(P05) = 1.0 \times 0.85 = \mathbf{0.85}$ (dimasukkan ke *Working Memory*)

**Langkah 2 — Aturan Tahap 2 (`R-REC-06`: `IF G06 AND P05 THEN R03`)**
- Kondisi: `G06` ($1.0$) dan `P05` ($0.85$)
- $CF_{\text{premis}} = \min(1.0, 0.85) = 0.85$
- $CF_{\text{pakar}} = 0.80$
- $CF_1(R03) = 0.85 \times 0.80 = \mathbf{0.68}$

**Langkah 3 — Aturan Tahap 2 (`R-REC-07`: `IF G02 AND G06 AND G16 THEN R03`)**
- Kondisi: `G02` ($1.0$), `G06` ($1.0$), dan `G16` ($0.8$)
- $CF_{\text{premis}} = \min(1.0, 1.0, 0.8) = 0.80$
- $CF_{\text{pakar}} = 0.88$
- $CF_2(R03) = 0.80 \times 0.88 = \mathbf{0.704}$

**Langkah 4 — Kombinasi CF untuk `R03`**
Karena $CF_1 = 0.68 \ge 0$ dan $CF_2 = 0.704 \ge 0$:
$$CF_{\text{gabungan}}(R03) = 0.68 + 0.704 \times (1 - 0.68) = 0.68 + 0.22528 = \mathbf{0.90528} \approx \mathbf{0.9053}\ (\mathbf{90.53\%})$$

**Kesimpulan**: Sistem merekomendasikan **`R03` — Laptop Developer & Engineering All-Rounder** dengan tingkat kepastian **90.53%** (*Sangat Direkomendasikan*).

---

## 5. Fitur Penjelasan (Explanation Facility)

Untuk menjaga transparansi penalaran, setiap respons dari `ExpertSystemEngine.infer()` dan antarmuka Web menyajikan empat bagian penjelasan:

1. **Fakta Masukan Terpenuhi (`input_facts`)**: Menampilkan kode kriteria yang dipilih pengguna beserta bobot keyakinan masing-masing.
2. **Profil Teknis Antara (`derived_profiles`)**: Menunjukkan kesimpulan tahap 1 (`P01`–`P06`) yang terbentuk otomatis selama *Forward Chaining* beserta nilai CF dan aturan pendukungnya.
3. **Tabel Jejak Aturan Aktif (`fired_rules`)**: Merinci setiap aturan yang menyala berurutan berdasarkan iterasi (`iteration`), tahap (`stage`), kondisi yang cocok (`conditions`), nilai $CF_{\text{premis}}$, $CF_{\text{pakar}}$, $CF_{\text{hasil}}$, kesimpulan, dan alasan tekstual pakar.
4. **Penjelasan Penalti / Konflik Kriteria (`suppressed_recommendations`)**: Jika pilihan anggaran bertentangan dengan kebutuhan (misalnya anggaran `< Rp 8 juta` namun memilih `Gaming AAA`), aturan penalti (`R-PEN-*`) ditampilkan secara terbuka agar pengguna memahami mengapa kategori berharga tinggi diturunkan skornya atau tidak direkomendasikan.

---

## 6. Skenario Pengujian

Seluruh skenario uji terdokumentasi di [`tests/test_cases.json`](tests/test_cases.json) dan diverifikasi otomatis oleh [`tests/test_engine.py`](tests/test_engine.py).

| ID | Skenario & Input Fakta (`CF`) | Hasil Diharapkan | Hasil Keluaran Aplikasi | Status |
| :--- | :--- | :--- | :--- | :---: |
| `TC-01` | Mahasiswa Office Ekonomis (`G01:1.0`, `G05:1.0`, `G11:0.8`) | Top: `R01`, CF >= `0.70` | `R01` — Laptop Pelajar & Office Ekonomis (`76.5%`) | Sesuai |
| `TC-02` | Pekerja Mobile Menengah (`G02:1.0`, `G05:0.8`, `G11:1.0`, `G12:1.0`) | Top: `R02`, CF >= `0.90` | `R02` — Ultrabook Produktivitas (`95.93%`) | Sesuai |
| `TC-03` | Developer Coding & Upgrade (`G02:1.0`, `G06:1.0`, `G16:0.8`) | Top: `R03`, CF >= `0.85` | `R03` — Laptop Developer & Engineering (`90.53%`) | Sesuai |
| `TC-04` | Developer Mobile macOS (`G03:1.0`, `G06:0.8`, `G11:1.0`, `G12:1.0`, `G17:1.0`) | Top: `R04`, CF >= `0.90` | `R04` — MacBook Apple Silicon (`93.98%`) | Sesuai |
| `TC-05` | Kreator Konten Video 4K (`G03:1.0`, `G08:0.8`, `G09:1.0`, `G14:1.0`) | Top: `R05`, CF >= `0.90` | `R05` — Laptop Kreator Konten & Desain (`97.05%`) | Sesuai |
| `TC-06` | Gamer Esports 120Hz+ (`G03:1.0`, `G10:1.0`, `G15:1.0`, `G13:0.8`) | Top: `R06`, CF >= `0.90` | `R06` — Laptop Gaming & Esports (`95.8%`) | Sesuai |
| `TC-07` | AI Engineer & 3D Flagship (`G04:1.0`, `G07:1.0`, `G09:0.8`, `G13:1.0`) | Top: `R07`, CF >= `0.90` | `R07` — Mobile Workstation / AI (`96.89%`) | Sesuai |
| `TC-08` | Konflik Anggaran < 8 jt vs Gaming (`G01:1.0`, `G05:0.8`, `G10:1.0`) | Top: `R01`, penalti menekan `R06`/`R07` | `R01` (`61.2%`), `R06`/`R07` terdiskon negatif | Sesuai |
| `TC-09` | Input kurang lengkap (`G13:1.0` saja) | Status `no_match`, tidak crash | Status `no_match` + pesan panduan | Sesuai |
| `TC-10` | Input kosong `{}` / kode tidak valid | Menolak dengan `InputValidationError` | `InputValidationError` / HTTP `400` rapi | Sesuai |
"# sistem-pakar-rekomendasi-laptop-dana-pelajar" 
