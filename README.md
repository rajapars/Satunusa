# Satunusa

Bahasa pemrograman edukasi berbahasa Indonesia dengan syntax ala Python.

## Memakai

```
pip install -e .          # sekali saja, di folder proyek ini
satunusa contoh/halo.satu # jalankan file
satunusa                  # mode interaktif
satunusa --periksa file.satu  # periksa tanpa menjalankan (kode keluar 1 bila ada error)
python -m satunusa file.satu   # alternatif tanpa pip install
```

Uji: `python -m unittest discover -s tests`

## Belajar dan mengajar

Folder [`panduan/`](panduan/README.md) berisi **panduan belajar berurutan untuk siswa** (persiapan, 14 pelajaran, proyek akhir,
dan tiga lampiran), serta [panduan untuk guru](panduan/untuk-guru.md). Semua contoh di dalamnya dijalankan sungguhan oleh
program Satunusa, dan padanan Python di Lampiran B diperiksa agar keluarannya identik:

```
python panduan/alat_panduan.py periksa   # periksa semua contoh; kode keluar 1 bila ada yang tidak cocok
python panduan/alat_panduan.py isi       # tulis ulang blok keluaran dari hasil menjalankan (setelah mengubah contoh)
python panduan/buat_lampiran_a.py        # buat ulang Lampiran A dari satunusa/dokumentasi.py
```

## Editor: VS Code dan pemeriksaan tanpa menjalankan

`satunusa --periksa program.satu` memeriksa file tanpa menjalankannya: kesalahan penulisan, nama yang belum
didefinisikan (dengan saran `Maksud kamu ...?`), jumlah argumen yang salah, modul yang tidak ada, `x += 1` pada
variabel luar tanpa `global`, dan pembagian dengan nol literal. Pesannya sama persis dengan pesan saat program
dijalankan, dan hanya hal yang pasti salah yang ditandai. Kode keluar 1 bila ada error.

Ekstensi VS Code (`editor/vscode-satunusa/`) menampilkan pemeriksaan yang sama sebagai **garis merah langsung**
dengan **perbaikan cepat** (`Ctrl+.`), ditambah **hover** (dokumentasi bahasa Indonesia untuk kata kunci,
fungsi, method, modul, dan kode Anda sendiri), **autocomplete** yang sadar jenis nilai dan lingkup, pewarnaan sintaks,
snippet, dan indentasi otomatis. Garis merah
dijalankan oleh server bahasa (LSP) yang ada di `satunusa/lsp.py` (`satunusa --lsp`), jadi editor lain yang
mendukung LSP juga bisa memakainya. Cara pasang: salin folder ekstensi ke
`~/.vscode/extensions/satunusa.satunusa-0.3.0/` (Windows: `%USERPROFILE%\.vscode\extensions\`) dan mulai ulang
VS Code, atau pasang `editor/satunusa-0.3.0.vsix` (*Extensions* > `...` > *Install from VSIX...*). Garis merah
butuh Python dan paket Satunusa (`pip install -e .`). Rincian lengkap, pengaturan, dan penanganan masalah ada di
`editor/vscode-satunusa/README.md`.

Pewarnaan sintaksnya dihasilkan otomatis dari definisi bahasa (`python editor/buat_tata_bahasa.py`), dan tes akan
gagal bila ia tertinggal dari lexer atau interpreter.

## Ringkasan bahasa

```
# komentar
nama = "Budi"                 # variabel
x += 1                        # += -= *= /=

jika x > 5:                   # percabangan
    cetak("besar")
lain jika x == 5:
    cetak("pas")
lain:
    cetak("kecil")

selama x < 10:                # perulangan (hentikan / lanjutkan / lewati)
    x += 1
untuk i dalam rentang(3):
    cetak(i)

fungsi kuadrat(n):            # fungsi
    kembalikan n * n

hitung = 0
fungsi tambah():
    global hitung             # izinkan fungsi mengubah variabel di luarnya
    hitung += 1

daftar = [1, 2, 3]            # daftar dan kamus
kamus = {"a": 1}
daftar.tambah(4)              # method: objek.nama(...)
cetak("halo".huruf_besar(), daftar.panjang())
cetak(f"Halo {nama}, umurmu {umur + 1}")   # teks f: ekspresi di dalam { }
```

Kelas dan objek: `kelas Nama:` mendefinisikan kelas. Isinya hanya boleh method (`fungsi`),
variabel kelas (`x = ...`), dan `lewati`. Parameter pertama setiap method (biasanya `diri`)
menerima objeknya. Method `awal` dipanggil saat objek dibuat. Pewarisan memakai
`kelas Anak(Induk):` dan method induk dipanggil lewat nama kelas: `Induk.awal(diri, ...)`.

```
kelas Hewan:
    fungsi awal(diri, nama):
        diri.nama = nama
    fungsi bicara(diri):
        kembalikan "..."

kelas Kucing(Hewan):
    fungsi bicara(diri):
        kembalikan "meong"

k = Kucing("Tom")
cetak(k.nama, k.bicara())        # Tom meong
cetak(adalah(k, Hewan))          # Benar
```

Atribut objek dibuat dengan `diri.nama = ...` dan boleh juga ditulis dari luar (`k.nama = "Bo"`).
Method `ke_teks(diri)` (opsional, harus mengembalikan teks) menentukan tampilan objek di `cetak`
dan teks f; tanpa itu objek tampil sebagai `<NamaKelas>`. `adalah(objek, Kelas)` memeriksa
jenis objek (termasuk induknya). `kelas` hanya dianggap kata kunci di awal `kelas Nama`, jadi
`kelas = 10` (kelas di sekolah) tetap boleh dipakai sebagai nama variabel.

Operator khusus: kelas bisa mengatur arti operator untuk objeknya dengan menulis method
bernama tertentu. Parameter kedua (di sini `lawan`) adalah nilai di sisi lain operator.

| Operator | Method | Operator | Method |
|---|---|---|---|
| `a + b` | `tambah` | `a == b` | `sama` (dan `!=` otomatis kebalikannya) |
| `a - b` | `kurang` | `a < b` | `lebih_kecil` |
| `a * b` | `kali` | `a > b` | `lebih_besar` |
| `a / b` | `bagi` | `a <= b` | `kecil_sama` |
| `a // b` | `bagi_bulat` | `a >= b` | `besar_sama` |
| `a % b` | `sisa` | `x dalam a` | `berisi(diri, nilai)` |
| `a ** b` | `pangkat` | `-a` | `negatif(diri)` |
| `a[k]` | `ambil_item(diri, kunci)` | `a[k] = v` | `isi_item(diri, kunci, nilai)` |
| `untuk x dalam a` | `iterasi(diri)` (mengembalikan daftar) | | |

Jika objek ada di sisi kanan (`2 * a`), tulis method berakhiran `_kanan` (`kali_kanan`). Untuk
perbandingan, `a > b` otomatis memakai `b < a` bila `lebih_besar` tidak ditulis. `+=`, `*=`, dan
sejenisnya memakai method yang sama (`a += b` berarti `a = a + b`). Pengurutan (`urutkan()`,
`terurut()`), `maksimum`, `minimum`, `jumlah()`, dan pencarian di daftar (`dalam`, `posisi`,
`hapus`) ikut memakai `lebih_kecil` dan `sama` milik objek.

Penanganan error: kode di blok `coba` dijalankan; jika terjadi error saat program berjalan,
program tidak berhenti melainkan pindah ke blok `tangkap`. Tulis `tangkap sebagai nama` untuk
menyimpan error itu di variabel `nama`.

```
coba:
    umur = bulat(masukan("Umur: "))
tangkap sebagai galat:
    cetak(f"Gagal: {galat}")
```

`hentikan`, `lanjutkan`, dan `kembalikan` tetap bekerja di dalam `coba`/`tangkap`. Kesalahan
penulisan (sintaks) tidak bisa ditangkap karena terdeteksi sebelum program berjalan.

Membuat error sendiri dengan `lempar` (pesannya berupa teks), dan menjalankan kode yang harus
selalu berjalan dengan `akhirnya`:

```
fungsi cek_umur(umur):
    jika umur < 0: lempar "Umur tidak boleh negatif"
    kembalikan umur

coba:
    cek_umur(-5)
tangkap sebagai galat:
    cetak(galat)               # Umur tidak boleh negatif
    lempar                     # tanpa nilai: lempar ulang error yang sedang ditangani
akhirnya:
    cetak("selesai")           # selalu dijalankan, ada error atau tidak
```

`akhirnya` tetap jalan walau blok `coba` keluar lewat `kembalikan`, `hentikan`, `lanjutkan`, atau
error yang tidak ditangkap. `coba` boleh hanya diikuti `akhirnya` (tanpa `tangkap`). `lempar` tanpa nilai hanya boleh ditulis langsung di dalam blok `tangkap`.

Jenis kesalahan: tulis jenisnya sesudah `tangkap` untuk menangkap error tertentu saja. Boleh ada
beberapa `tangkap` (dicoba berurutan, yang pertama cocok dijalankan), dan beberapa jenis dipisah
koma. `tangkap` tanpa jenis menangkap semua dan harus yang terakhir.

```
coba:
    hasil = 10 / angka
tangkap KesalahanNol:
    cetak("Tidak bisa dibagi nol")
tangkap KesalahanTipe, KesalahanNilai sebagai galat:
    cetak(f"Masukan tidak cocok: {galat}")
tangkap sebagai galat:
    cetak(f"Error lain ({galat.jenis}): {galat.pesan}")
```

| Jenis | Terjadi saat |
|---|---|
| `KesalahanNol` | pembagian dengan nol |
| `KesalahanTipe` | jenis nilai tidak cocok (`"a" + 1`), argumen atau pemanggilan salah |
| `KesalahanNilai` | nilai tidak masuk akal (`bulat("abc")`, `akar(-1)`) |
| `KesalahanNama` | variabel, method, atau atribut tidak ditemukan |
| `KesalahanIndeks` | indeks di luar jangkauan |
| `KesalahanKunci` | kunci tidak ada di kamus |
| `KesalahanModul` | modul tidak ditemukan atau isinya tidak ada |
| `KesalahanBerkas` | berkas atau folder tidak ditemukan / tidak bisa dibaca atau ditulis |
| `KesalahanRekursi` | pemanggilan fungsi bersarang terlalu dalam |
| `KesalahanMasukan` | `masukan` kehabisan input |
| `Kesalahan` | induk semua jenis (menangkap apa saja; jenis dari `lempar "teks"`) |

Jenis kesalahan sebenarnya adalah kelas. `Kesalahan` adalah akar, dan semua jenis bawaan
(`KesalahanNol`, `KesalahanNilai`, ...) adalah turunannya, jadi `tangkap Kesalahan` menangkap apa
saja. Nilai di `tangkap sebagai galat` adalah objek kesalahan: dicetak sebagai pesannya, dengan
atribut `galat.pesan`, `galat.jenis` (nama kelasnya), dan `galat.baris`, serta cocok dengan
`adalah(galat, KesalahanNilai)`. Nama jenis juga bisa dipanggil untuk membuat kesalahan:
`lempar KesalahanNilai("pesan")` (atau `lempar KesalahanNol`, tanpa argumen). `lempar galat`
melempar ulang objek yang sudah tertangkap.

Jenis buatan sendiri: turunkan dari `Kesalahan` atau dari jenis bawaan yang paling sesuai.
`Kesalahan.awal(diri, pesan)` mengisi pesannya, dan atribut tambahan bebas ditulis sendiri.
`tangkap` memakai pewarisan: `tangkap KesalahanNilai` juga menangkap turunannya.

```
kelas KesalahanUmur(KesalahanNilai):
    fungsi awal(diri, umur):
        Kesalahan.awal(diri, f"Umur tidak valid: {umur}")
        diri.umur = umur

coba:
    lempar KesalahanUmur(-3)
tangkap KesalahanNilai sebagai galat:      # menangkap KesalahanUmur juga
    cetak(galat, galat.umur, galat.jenis)  # Umur tidak valid: -3 -3 KesalahanUmur
```

Nama jenis di `tangkap` dicari saat blok `coba` dijalankan, jadi kelas buatan sendiri dan hasil
`dari modul impor KesalahanDb` bisa dipakai. Nama yang salah ketik atau bukan jenis kesalahan
melaporkan error sebelum isi `coba` berjalan.

Satu baris: isi `jika`, `lain jika`, `lain`, `selama`, `untuk`, dan `fungsi` boleh ditulis sesudah
`:` di baris yang sama, asalkan hanya satu perintah sederhana (bukan `jika`/`selama`/`untuk`/`fungsi`
lain). Contoh: `jika x > 5: cetak("besar")`.

Variabel: `x = ...` di dalam fungsi membuat variabel lokal baru. Untuk mengubah variabel di
luar fungsi, tulis `global x` di awal fungsi. Tanpa itu, `x += 1` pada variabel luar ditolak
dengan petunjuk.

Untuk fungsi bersarang, `nonlocal x` mengubah variabel milik fungsi pembungkus (bukan variabel
tingkat atas, itu urusan `global`):

```
fungsi buat_penghitung():
    hitung = 0
    fungsi naik():
        nonlocal hitung
        hitung += 1
        kembalikan hitung
    kembalikan naik
```

Modul: file `.satu` biasa bisa diimpor, begitu juga modul bawaan.

```
impor matematika                       # modul bawaan atau file matematika.satu
dari matematika impor akar, kpk        # ambil nama tertentu
impor acak sebagai undi                # beri nama lain
cetak(matematika.pi, akar(144), undi.bulat(1, 6))
```

File modul dicari di folder file yang mengimpor, lalu folder program utama, lalu folder dalam
variabel lingkungan `SATUNUSA_PATH`. Modul hanya dijalankan sekali. Modul bawaan:
`matematika` (`pi e akar lantai langit sin cos tan log faktorial fpb kpk`),
`acak` (`bulat pecahan pilih kocok benih`),
`waktu` (`sekarang tanggal jam stempel tidur selisih_hari nama_hari`), dan
`berkas` (`baca baca_baris tulis tambah ada hapus daftar`). Nama berkas dihitung dari folder
kerja saat program dijalankan, dan akses berkas tidak dibatasi (tanpa sandbox). Variabel `global` di dalam modul adalah milik modul itu.

Teks f: `f"Halo {nama}"`. Isi `{ }` boleh ekspresi apa pun (hitungan, pemanggilan fungsi,
method). Tulis `{{` dan `}}` untuk menampilkan kurung kurawal. Format seperti `{x:.2f}`
belum didukung; pakai `{x.bulatkan(2)}`.

Nilai: `Benar`, `Salah`, `Kosong`. Operator: `+ - * / // % **`, `== != < > <= >=`,
`dan atau bukan dalam`.

Fungsi bawaan (nilai yang berdiri sendiri): `cetak masukan rentang teks bulat desimal
maksimum minimum jenis adalah`.

Method (operasi milik sebuah nilai, ditulis `nilai.nama(...)` dan boleh dirangkai):

| Jenis | Method |
|---|---|
| daftar | `panjang tambah sisipkan hapus ambil urutkan terurut balik jumlah posisi hitung salin` |
| teks | `panjang huruf_besar huruf_kecil hapus_spasi pisah gabung ganti mulai_dengan akhir_dengan hitung` |
| kamus | `panjang kunci nilai ambil hapus` |
| angka | `mutlak bulatkan` |

`urutkan()` dan `balik()` mengubah daftar itu sendiri (seperti Python); pakai `terurut()`
untuk mendapat salinan yang sudah urut.

## Struktur

- `satunusa/lexer.py`: teks -> token (termasuk INDENT/DEDENT)
- `satunusa/parser.py`: token -> AST (recursive descent)
- `satunusa/interpreter.py`: menjalankan AST, fungsi bawaan, pesan error
- `satunusa/cli.py`: runner file dan REPL
- `contoh/`: program contoh (`impor_demo.satu` memakai modul `lingkaran.satu`)
- `panduan/`: panduan belajar siswa dan guru, beserta alatnya (`alat_panduan.py`, `buat_lampiran_a.py`)
- `tests/`: tes unit, termasuk `test_panduan.py` yang menjaga panduan tetap cocok dengan bahasanya
