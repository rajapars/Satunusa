# Satunusa untuk VS Code

Pewarnaan sintaks, snippet, **garis merah langsung**, **perbaikan cepat**, **hover** (dokumentasi), dan
**autocomplete** untuk **Satunusa** (berkas `.satu`).
Pesan di editor sama persis dengan pesan interpreter, jadi yang Anda lihat sebelum menjalankan program adalah
yang akan Anda lihat bila programnya dijalankan.

## Pemasangan

Pewarnaan sintaks dan snippet langsung bekerja. Garis merah dan perbaikan cepat butuh **Python 3.9+** dan paket
Satunusa:

1. **Siapkan Satunusa.** Di folder proyek jalankan `pip install -e .`. Alternatif tanpa pip: isi pengaturan
   `satunusa.jalurProyek` dengan folder proyek (folder yang berisi folder `satunusa`).
2. **Pasang ekstensi.** Salin folder `vscode-satunusa` ini ke folder ekstensi VS Code dengan nama
   `satunusa.satunusa-0.3.0`, lalu mulai ulang VS Code:
   - Linux / macOS: `~/.vscode/extensions/satunusa.satunusa-0.3.0/`
   - Windows: `%USERPROFILE%\.vscode\extensions\satunusa.satunusa-0.3.0\`

   Atau pakai berkas `.vsix`: jalankan `python editor/bungkus_vsix.py` dari folder proyek, lalu di VS Code
   buka *Extensions* > menu `...` > *Install from VSIX...* dan pilih `editor/satunusa-0.3.0.vsix`
   (alternatif resmi: `npx @vscode/vsce package` di dalam folder ini).
3. Buka berkas `.satu`. Jika server gagal berjalan, muncul satu peringatan berisi penyebabnya, dan
   pewarnaan sintaks tetap aktif. Rincian ada di panel *Output* > **Satunusa**.

Jika ekstensi dijalankan dari repositori proyek (misalnya lewat *Run Extension* atau disalin dari
`editor/vscode-satunusa`), folder proyek dicari otomatis dua tingkat di atasnya.

## Yang diperiksa (tanpa menjalankan program)

Prinsipnya: **lebih baik melewatkan masalah daripada menuduh kode yang benar.** Hanya hal yang pasti salah yang
ditandai.

| Garis | Contoh |
|---|---|
| Merah: kesalahan penulisan | `jika x` tanpa `:`, `=` di dalam kondisi, indentasi tidak sejajar, tanda kurung belum ditutup |
| Merah: nama belum didefinisikan | `cetak(namma)` dengan saran `Maksud kamu 'nama'?`; lupa `impor matematika`; memakai `panjang(x)` yang sekarang berupa method |
| Merah: ubah variabel luar | `n += 1` di dalam fungsi tanpa `global n` atau `nonlocal n` |
| Merah: jumlah argumen | `bagi(1)` untuk `fungsi bagi(a, b)`; `Hewan()` untuk kelas yang `awal`-nya butuh argumen (hanya bila fungsi atau kelasnya didefinisikan sekali) |
| Merah: modul | `impor bentk` yang tidak ada, atau `dari matematika impor akr` yang tidak ada di modulnya |
| Merah: `tangkap` | nama yang bukan jenis kesalahan, atau salah ketik seperti `KesalahanNll` |
| Kuning: peringatan | pembagian dengan nol literal, misalnya `x / 0` |

Yang **tidak** diperiksa (baru ketahuan saat program berjalan): pemakaian variabel sebelum diberi nilai, kecocokan
tipe nilai (`"a" + 1`), method pada objek (`objek.metode(...)`), dan hanya kesalahan penulisan pertama yang
ditampilkan karena parser berhenti di sana. Modul dicari di folder berkas itu dan folder dalam variabel
lingkungan `SATUNUSA_PATH`, sama seperti saat program dijalankan.

## Perbaikan cepat

Klik lampu kuning atau tekan `Ctrl+.` pada garis merah:

| Masalah | Perbaikan |
|---|---|
| nama salah ketik | Ganti dengan `'nama'` |
| `:` terlupa (meski ada komentar di akhir baris) | Tambahkan `':'` |
| `jika x = 1:` | Ganti `'='` dengan `'=='` |
| lupa mengimpor modul bawaan | Tambahkan `'impor waktu'` di awal program |
| `n += 1` pada variabel luar | Tambahkan `'global n'` atau `'nonlocal n'` di awal fungsi |
| nama modul atau isi modul salah ketik | Ganti dengan nama yang benar |

## Hover dan autocomplete

**Hover** (arahkan kursor ke sebuah kata) menampilkan dokumentasi dalam bahasa Indonesia:

| Kata di bawah kursor | Yang tampil |
|---|---|
| kata kunci (`jika`, `coba`, `lempar`, ...) | bentuk penulisan dan penjelasannya |
| fungsi bawaan, jenis kesalahan, modul bawaan | tanda fungsi (signature), penjelasan, dan jenis hasil |
| method setelah titik (`daftar.tambah`) | tanda method untuk jenis nilai penerimanya (daftar, teks, kamus, angka), atau semua kemungkinan bila jenisnya tidak pasti |
| isi modul (`matematika.akar`, atau fungsi di berkas `.satu` sendiri) | tanda dan penjelasan |
| fungsi, kelas, dan variabel buatan sendiri | tanda, baris definisi, method kelas, dan jenis nilai bila pasti |
| parameter (juga di baris `fungsi`), `diri`, kesalahan yang tertangkap, hasil impor | asal dan artinya |
| method khusus (`awal`, `tambah`, `ke_teks`, ...) di dalam kelas | apa yang diaturnya |

**Autocomplete** muncul saat mengetik dan setelah titik:

- **Setelah titik:** isi modul; method menurut jenis nilai (literal, variabel, hasil method yang jenisnya diketahui);
  isi kelas (`diri.` dan objek: method, atribut yang diisi lewat `diri.x = ...`, variabel kelas, termasuk milik
  kelas induk); atau `pesan`, `jenis`, `baris` pada kesalahan. Bila jenis nilai **tidak bisa dipastikan**, semua
  method yang mungkin ditawarkan lengkap dengan jenisnya, bukan satu jenis yang keliru.
- **Nama:** variabel, fungsi, kelas, dan parameter yang terlihat di posisi itu (menurut indentasi), lalu fungsi dan
  jenis kesalahan bawaan, lalu kata kunci yang sesuai (kata kunci pernyataan di awal baris; `dan`, `atau`, `bukan`,
  `dalam` di tengah ekspresi).
- **Khusus:** nama modul setelah `impor` / `dari` (termasuk berkas `.satu` di folder yang sama), isi modul setelah
  `dari modul impor`, jenis kesalahan setelah `tangkap` (termasuk kelas buatan sendiri), `dalam` setelah `untuk x`,
  dan `sebagai` pada tempatnya.
- **Tidak muncul** di dalam komentar atau teks biasa, dan saat memberi nama baru (setelah `fungsi`, `kelas`,
  `untuk`, atau `sebagai`). Di dalam `{ }` pada teks f saran tetap muncul.

Saran tetap bekerja saat kode belum selesai diketik: baris yang sedang ditulis diganti kerangka aman sementara,
dan bila berkasnya terlalu rusak dipakai pohon sintaks terakhir yang sah. Batasannya: jenis nilai hanya ditebak
bila pasti (tidak lewat hasil fungsi buatan sendiri atau atribut objek yang tidak dikenal), dan beberapa baris rusak
sekaligus (misalnya kurung belum ditutup di atas kursor) dapat mengurangi nama yang ditawarkan. Belum ada bantuan
tanda tangan saat mengetik argumen, lompat ke definisi, ganti nama, maupun daftar simbol.

## Pengaturan

| Pengaturan | Isi |
|---|---|
| `satunusa.aktifkanServer` | `true` (bawaan). `false` mematikan garis merah dan perbaikan cepat |
| `satunusa.python` | Perintah atau jalur Python. Kosong: `python3` (Windows: `python`) |
| `satunusa.jalurProyek` | Folder proyek Satunusa. Kosongkan bila sudah `pip install` |

`satunusa.python` dan `satunusa.jalurProyek` hanya bisa diatur di pengaturan pengguna (bukan di ruang kerja), dan
server hanya dijalankan di ruang kerja yang **dipercaya**, karena ia menjalankan Python. Perintah
*Satunusa: Mulai ulang server bahasa* (Command Palette) memulai ulang server setelah pengaturan diubah.

## Jika tidak jalan

| Gejala | Penyebab dan jalan keluar |
|---|---|
| Peringatan "tidak bisa menjalankan python3" | Python tidak ada di PATH. Isi `satunusa.python` (Windows: coba `python` atau `py`) |
| Panel Output menyebut `No module named satunusa` | Jalankan `pip install -e .` di folder proyek, atau isi `satunusa.jalurProyek` |
| Setelah titik muncul banyak method dari jenis berbeda | Jenis nilainya belum bisa dipastikan (variabel diberi nilai berjenis berbeda, hasil fungsi buatan sendiri, atau parameter), jadi semua kemungkinan ditampilkan beserta jenisnya |
| Garis merah tidak muncul padahal server berjalan | Berkas harus berekstensi `.satu` agar dikenali sebagai bahasa Satunusa (lihat pojok kanan bawah VS Code) |
| Modul ditandai "tidak ditemukan" padahal ada | Berkas harus satu folder dengan program, atau folder-nya ada di `SATUNUSA_PATH` |

Tanpa VS Code, pemeriksaan yang sama tersedia di terminal: `satunusa --periksa program.satu` (kode keluar 1 bila
ada error). Server juga bisa dijalankan langsung dengan `satunusa --lsp` atau `satunusa-lsp`, jadi editor lain
yang mendukung LSP bisa memakainya.

## Fitur editor lain

- **Pewarnaan sintaks** untuk kata kunci, `fungsi` dan `kelas`, nama method khusus (`awal`, `ke_teks`, `tambah`, ...),
  `diri`, `Benar` / `Salah` / `Kosong`, fungsi bawaan, jenis kesalahan, impor, angka, komentar, teks, dan
  **teks f** (ekspresi di dalam `{ }` ikut diwarnai, termasuk teks bersarang). `kelas` hanya diwarnai sebagai kata
  kunci bila diikuti nama kelas, jadi `kelas = 10` tetap variabel.
- **Pengaturan bahasa:** komentar `#` (Ctrl+/), pasangan kurung dan kutip otomatis, indentasi otomatis setelah baris
  yang berakhir `:`, dan *folding* berdasarkan indentasi.
- **Snippet:** ketik `jika`, `jikalain`, `selama`, `untuk`, `untukrentang`, `fungsi`, `kelas`, `kelasturunan`,
  `kelaskesalahan`, `coba`, `cobaakhirnya`, `lempar`, `impor`, `dari`, `cetak`, atau `cetakf`, lalu Tab.

## Mengubah warna

Tema VS Code mewarnai berdasarkan nama *scope*. Untuk menimpa warna tertentu, tambahkan ke `settings.json`:

```json
"editor.tokenColorCustomizations": {
  "textMateRules": [
    { "scope": "support.function.magic.satunusa", "settings": { "foreground": "#c586c0" } },
    { "scope": "support.class.exception.satunusa", "settings": { "foreground": "#f14c4c" } }
  ]
}
```

| Scope | Isi |
|---|---|
| `keyword.control.satunusa` | `jika lain selama untuk kembalikan coba tangkap lempar ...` |
| `keyword.control.import.satunusa` | `impor dari` |
| `keyword.operator.logical.satunusa` | `dan atau bukan dalam` |
| `storage.type.function.satunusa`, `storage.type.class.satunusa` | `fungsi`, `kelas` |
| `storage.modifier.satunusa` | `global nonlocal` |
| `entity.name.function.satunusa`, `entity.name.type.class.satunusa` | nama fungsi dan kelas yang didefinisikan |
| `support.function.magic.satunusa` | method khusus: `awal ke_teks tambah sama ...` |
| `support.function.builtin.satunusa` | `cetak masukan rentang ...` |
| `support.class.exception.satunusa` | `Kesalahan`, `KesalahanNol`, ... |
| `variable.language.self.satunusa` | `diri` |
| `constant.language.satunusa` | `Benar Salah Kosong` |
| `string.quoted.*.interpolated.satunusa`, `meta.interpolation.satunusa` | teks f dan isi `{ }`-nya |

## Memperbarui tata bahasa

`syntaxes/satunusa.tmLanguage.json` **dihasilkan otomatis** dari definisi bahasa (kata kunci di
`satunusa/lexer.py`, fungsi bawaan dan method khusus di `satunusa/interpreter.py`, jenis kesalahan di
`satunusa/kesalahan.py`). Setelah bahasanya berubah, jalankan dari folder proyek:

```
python editor/buat_tata_bahasa.py
```

Tes `tests/test_tata_bahasa.py` gagal bila berkas itu tidak sinkron dengan bahasanya, atau bila ada kata kunci baru
yang belum dikelompokkan di `editor/buat_tata_bahasa.py`.
