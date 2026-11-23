# Satunusa

Bahasa pemrograman edukasi berbahasa Indonesia dengan syntax ala Python.

## Memakai

```
pip install -e .          # sekali saja, di folder proyek ini
satunusa contoh/halo.satu # jalankan file
satunusa                  # mode interaktif
python -m satunusa file.satu   # alternatif tanpa pip install
```

Uji: `python -m unittest discover -s tests`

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

Penanganan error: kode di blok `coba` dijalankan; jika terjadi error saat program berjalan,
program tidak berhenti melainkan pindah ke blok `tangkap`. Tulis `tangkap sebagai nama` untuk
menyimpan pesan error (berupa teks) di variabel `nama`.

```
coba:
    umur = bulat(masukan("Umur: "))
tangkap sebagai galat:
    cetak(f"Gagal: {galat}")
```

`hentikan`, `lanjutkan`, dan `kembalikan` tetap bekerja di dalam `coba`/`tangkap`. Kesalahan
penulisan (sintaks) tidak bisa ditangkap karena terdeteksi sebelum program berjalan.

Satu baris: isi `jika`, `lain jika`, `lain`, `selama`, `untuk`, dan `fungsi` boleh ditulis sesudah
`:` di baris yang sama, asalkan hanya satu perintah sederhana (bukan `jika`/`selama`/`untuk`/`fungsi`
lain). Contoh: `jika x > 5: cetak("besar")`.

Variabel: `x = ...` di dalam fungsi membuat variabel lokal baru. Untuk mengubah variabel di
luar fungsi, tulis `global x` di awal fungsi. Tanpa itu, `x += 1` pada variabel luar ditolak
dengan petunjuk.

Modul: file `.satu` biasa bisa diimpor, begitu juga modul bawaan.

```
impor matematika                       # modul bawaan atau file matematika.satu
dari matematika impor akar, kpk        # ambil nama tertentu
impor acak sebagai undi                # beri nama lain
cetak(matematika.pi, akar(144), undi.bulat(1, 6))
```

File modul dicari di folder file yang mengimpor, lalu folder program utama, lalu folder dalam
variabel lingkungan `SATUNUSA_PATH`. Modul hanya dijalankan sekali. Modul bawaan:
`matematika` (`pi e akar lantai langit sin cos tan log faktorial fpb kpk`) dan
`acak` (`bulat pecahan pilih kocok benih`). Variabel `global` di dalam modul adalah milik modul itu.

Teks f: `f"Halo {nama}"`. Isi `{ }` boleh ekspresi apa pun (hitungan, pemanggilan fungsi,
method). Tulis `{{` dan `}}` untuk menampilkan kurung kurawal. Format seperti `{x:.2f}`
belum didukung; pakai `{x.bulatkan(2)}`.

Nilai: `Benar`, `Salah`, `Kosong`. Operator: `+ - * / // % **`, `== != < > <= >=`,
`dan atau bukan dalam`.

Fungsi bawaan (nilai yang berdiri sendiri): `cetak masukan rentang teks bulat desimal
maksimum minimum jenis`.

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
