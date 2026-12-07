# Pelajaran 11: Menangani Kesalahan

**Yang akan kamu pelajari:** mengenali jenis-jenis kesalahan, dan membuat program yang tetap berjalan dengan `coba`,
`tangkap`, `akhirnya`, serta `lempar`.
**Perkiraan waktu:** 70 menit

## Jenis-jenis kesalahan

Setiap kesalahan saat program berjalan punya **jenis**. Jenis itu tertulis di dalam tanda kurung siku pada pesan error
yang sudah sering kamu lihat, misalnya `[KesalahanNama]`:

| Jenis | Terjadi saat |
|---|---|
| `KesalahanNol` | membagi dengan nol |
| `KesalahanTipe` | jenis nilai tidak cocok, atau jumlah argumen salah |
| `KesalahanNilai` | nilainya tidak masuk akal, misalnya `bulat("abc")` |
| `KesalahanNama` | nama variabel atau method tidak ditemukan |
| `KesalahanIndeks` | indeks daftar di luar jangkauan |
| `KesalahanKunci` | kunci tidak ada di kamus |
| `KesalahanModul` | modul tidak ditemukan |
| `KesalahanBerkas` | berkas tidak ditemukan atau tidak bisa dibaca |
| `KesalahanRekursi` | pemanggilan fungsi bersarang terlalu dalam |
| `KesalahanMasukan` | `masukan` kehabisan ketikan |
| `Kesalahan` | induk semua jenis di atas |

Selain itu ada **kesalahan penulisan** (sintaks), yang ditemukan *sebelum* program berjalan sehingga tidak bisa
ditangkap.

## `coba` dan `tangkap`

Taruh kode yang mungkin gagal di blok `coba`. Bila terjadi kesalahan, program **langsung pindah** ke blok `tangkap`
dan **terus berjalan**, bukan berhenti:

```satunusa
coba:
    angka = bulat("abc")
    cetak("berhasil:", angka)
tangkap:
    cetak("Maaf, itu bukan angka")
cetak("Program tetap lanjut")
```
```keluaran
Maaf, itu bukan angka
Program tetap lanjut
```

Perhatikan `cetak("berhasil:", angka)` tidak pernah dijalankan: begitu `bulat("abc")` gagal, sisa blok `coba` dilewati.

## Membaca kesalahan yang tertangkap

`tangkap sebagai galat` menyimpan kesalahannya di variabel. `galat` bisa dicetak, dan punya `pesan`, `jenis`, dan `baris`:

```satunusa
coba:
    cetak(10 / 0)
tangkap sebagai galat:
    cetak("Terjadi kesalahan:", galat)
    cetak("Jenisnya:", galat.jenis, "di baris", galat.baris)
```
```keluaran
Terjadi kesalahan: Tidak bisa membagi dengan nol
Jenisnya: KesalahanNol di baris 2
```

## Menangkap jenis tertentu

Sebut jenisnya setelah `tangkap` supaya tiap masalah ditangani dengan tepat. Boleh ada beberapa `tangkap`; yang
pertama cocok dijalankan:

```satunusa
fungsi bagi(a, b):
    coba:
        kembalikan a / b
    tangkap KesalahanNol:
        cetak("Tidak bisa membagi dengan nol")
    tangkap KesalahanTipe:
        cetak("Hanya angka yang bisa dibagi")
    kembalikan Kosong

cetak(bagi(10, 2))
bagi(1, 0)
bagi("a", 2)
```
```keluaran
5.0
Tidak bisa membagi dengan nol
Hanya angka yang bisa dibagi
```

`tangkap` **tanpa jenis** menangkap semua kesalahan, jadi letakkan paling akhir. Kalau tidak, Satunusa memberi tahu:

```satunusa
coba:
    cetak(1)
tangkap:
    cetak("apa saja")
tangkap KesalahanNol:
    cetak("tidak akan pernah sampai sini")
```
```galat
Kesalahan penulisan (sintaks) di program.satu, baris 5:
    tangkap KesalahanNol:
    ^
Blok 'tangkap' ini tidak akan pernah dijalankan karena 'tangkap' sebelumnya sudah menangkap semua jenis kesalahan. Taruh 'tangkap' tanpa jenis di paling akhir
```

## Pola yang sangat berguna: mengulang sampai masukannya benar

```satunusa
selama Benar:
    coba:
        umur = bulat(masukan("Umur: "))
        hentikan
    tangkap KesalahanNilai:
        cetak("Ketik angka bulat ya.")
cetak(f"Umurmu {umur}")
```
```masukan
lima
15
```
```keluaran
Umur: lima
Ketik angka bulat ya.
Umur: 15
Umurmu 15
```

`hentikan` hanya dijalankan bila `bulat(...)` berhasil, sehingga perulangan berakhir tepat saat masukannya sah.

## `akhirnya`: kode yang selalu dijalankan

Blok `akhirnya` dijalankan **apa pun yang terjadi**: ada kesalahan atau tidak, bahkan saat keluar lewat `kembalikan`.
Cocok untuk "bersih-bersih":

```satunusa
coba:
    cetak("Mulai menghitung")
    cetak(1 / 0)
tangkap KesalahanNol:
    cetak("Gagal menghitung")
akhirnya:
    cetak("Selesai (selalu dijalankan)")
```
```keluaran
Mulai menghitung
Gagal menghitung
Selesai (selalu dijalankan)
```

## `lempar`: membuat kesalahan sendiri

Kadang **kamu** yang perlu menyatakan bahwa ada yang salah, misalnya ketika sebuah nilai tidak masuk akal bagi
programmu. Pakai `lempar` dengan jenis kesalahan dan pesannya:

```satunusa
fungsi periksa_umur(umur):
    jika umur < 0:
        lempar KesalahanNilai("Umur tidak boleh negatif")
    kembalikan umur

coba:
    periksa_umur(-5)
tangkap KesalahanNilai sebagai galat:
    cetak("Ditolak:", galat)
```
```keluaran
Ditolak: Umur tidak boleh negatif
```

`lempar "pesan"` (hanya teks) juga boleh, dan bila `lempar` dituliskan tanpa nilai di dalam blok `tangkap`, kesalahan
yang sedang ditangani dilempar ulang.

## Jangan menyembunyikan kesalahan

Menangkap kesalahan lalu diam saja (`tangkap: lewati`) membuat masalah **tidak terlihat**, dan itu lebih berbahaya daripada
program yang berhenti. Tangkap kesalahan hanya bila kamu tahu cara menanganinya, dan beri tahu pengguna apa yang terjadi.

## Latihan

**Latihan 1.** Buat kalkulator pembagian yang aman: tanyakan dua angka, tangkap pembagian dengan nol, dan tangkap masukan yang bukan angka.

**Latihan 2.** Tulis fungsi `baca_angka(pertanyaan)` yang terus bertanya sampai pengguna mengetik bilangan bulat yang sah, lalu mengembalikannya.

**Latihan 3.** Tulis fungsi `ambil_aman(daftar, indeks)` yang mengembalikan unsurnya, atau `Kosong` bila indeksnya di luar jangkauan.

**Latihan 4.** Tulis fungsi `periksa_sandi(sandi)` yang melempar `KesalahanNilai` bila sandi kurang dari 6 huruf, lalu panggil dengan `coba` dan `tangkap`.

**Latihan 5.** Tulis fungsi `rata_rata(daftar)` yang menangani daftar kosong (yang menyebabkan pembagian dengan nol) dengan mengembalikan 0.

**Latihan 6.** Tambahkan blok `akhirnya` yang mencetak `Terima kasih` pada kalkulator di Latihan 1.

**Latihan 7 (tantangan).** Baca sebuah berkas dengan `berkas.baca`, dan tangkap `KesalahanBerkas` bila tidak ada (lihat Pelajaran 12).

> **Petunjuk:** untuk Latihan 2, gunakan pola di atas: `selama Benar:`, `coba:`, `hentikan` setelah berhasil. Di dalam fungsi, `kembalikan` juga bisa mengakhiri perulangan.

## Rangkuman

- Kesalahan saat berjalan punya jenis: `KesalahanNol`, `KesalahanTipe`, `KesalahanNilai`, `KesalahanNama`, dan lain-lain.
- `coba` menjalankan kode yang mungkin gagal; `tangkap [Jenis] [sebagai galat]` menanganinya; `akhirnya` selalu dijalankan.
- `galat` punya `pesan`, `jenis`, dan `baris`. `tangkap` tanpa jenis ditaruh paling akhir.
- `lempar Jenis("pesan")` membuat kesalahan sendiri.

---

Sebelumnya: [Pelajaran 10](10-fungsi.md) | Berikutnya: [Pelajaran 12: Modul dan Berkas](12-modul-dan-berkas.md)
