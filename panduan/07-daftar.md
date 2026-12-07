# Pelajaran 7: Daftar

**Yang akan kamu pelajari:** menyimpan banyak nilai dalam satu daftar, mengambil dan mengubah isinya, serta method daftar.
**Perkiraan waktu:** 60 menit

## Daftar: banyak nilai dalam satu variabel

**Daftar** ditulis dengan kurung siku `[ ]`, nilainya dipisah koma. Nomor urut unsur (*indeks*) dimulai dari **0**:

```satunusa
buah = ["apel", "jeruk", "mangga"]
cetak(buah)
cetak(buah[0], buah[2])
cetak(buah[-1])
cetak(buah.panjang())
```
```keluaran
["apel", "jeruk", "mangga"]
apel mangga
mangga
3
```

`buah[0]` adalah unsur pertama, `buah[2]` unsur ketiga, dan `buah[-1]` unsur **terakhir**. `panjang()` memberi
jumlah unsurnya. Unsur boleh diganti:

```satunusa
buah = ["apel", "jeruk", "mangga"]
buah[1] = "pisang"
cetak(buah)
```
```keluaran
["apel", "pisang", "mangga"]
```

## Menambah, menyisipkan, dan mengurutkan

Method daftar ditulis setelah titik. Beberapa yang paling sering dipakai:

| Method | Fungsinya |
|---|---|
| `tambah(nilai)` | menambah di akhir |
| `sisipkan(indeks, nilai)` | menyisipkan di posisi tertentu |
| `hapus(nilai)` | menghapus kemunculan pertama nilai |
| `ambil(indeks?)` | mengambil dan menghapus (bawaan: yang terakhir) |
| `urutkan()` | mengurutkan daftar itu sendiri |
| `terurut()` | daftar baru yang terurut (aslinya tetap) |
| `balik()` | membalik urutan |
| `jumlah()` | menjumlahkan semua unsur |
| `posisi(nilai)` | mencari indeks nilai |
| `hitung(nilai)` | menghitung kemunculan nilai |

```satunusa
angka = [5, 3, 8]
angka.tambah(1)
angka.sisipkan(0, 9)
cetak(angka)
angka.urutkan()
cetak(angka)
cetak(angka.jumlah(), angka.panjang())
```
```keluaran
[9, 5, 3, 8, 1]
[1, 3, 5, 8, 9]
26 5
```

```satunusa
angka = [4, 7, 4, 1]
terakhir = angka.ambil()
cetak(terakhir, angka)
cetak(angka.posisi(7), angka.hitung(4))
angka.hapus(4)
angka.balik()
cetak(angka)
```
```keluaran
1 [4, 7, 4]
1 2
[4, 7]
```

`maksimum()` dan `minimum()` mencari nilai terbesar dan terkecil:

```satunusa
nilai = [78, 92, 65, 88]
cetak(maksimum(nilai), minimum(nilai))
cetak(f"Rata-rata: {nilai.jumlah() / nilai.panjang()}")
```
```keluaran
92 65
Rata-rata: 80.75
```

## Memeriksa isi dan mengulang

`dalam` memeriksa keanggotaan. `untuk` mengulang setiap unsur:

```satunusa
buah = ["apel", "jeruk", "mangga"]
cetak("apel" dalam buah, "durian" dalam buah)
untuk b dalam buah:
    cetak(f"Aku suka {b}")
```
```keluaran
Benar Salah
Aku suka apel
Aku suka jeruk
Aku suka mangga
```

Daftar boleh berisi daftar lain (misalnya baris dan kolom sebuah tabel):

```satunusa
tabel = [[1, 2, 3], [4, 5, 6]]
cetak(tabel[1][0])
untuk baris dalam tabel:
    cetak(baris.jumlah())
```
```keluaran
4
6
15
```

## Awas: dua nama, satu daftar

Menulis `b = a` **tidak menyalin** daftar; keduanya menunjuk daftar yang sama. Pakai `salin()` untuk salinan sungguhan:

```satunusa
a = [1, 2]
b = a
b.tambah(3)
cetak(a)
c = a.salin()
c.tambah(4)
cetak(a, c)
```
```keluaran
[1, 2, 3]
[1, 2, 3] [1, 2, 3, 4]
```

## Awas: kesalahan yang sering terjadi

**1. Indeks di luar jangkauan.** Daftar berisi 3 unsur hanya punya indeks 0, 1, 2:

```satunusa
buah = ["apel", "jeruk", "mangga"]
cetak(buah[3])
```
```galat
Kesalahan saat program berjalan [KesalahanIndeks] di program.satu, baris 2:
    cetak(buah[3])
Indeks 3 di luar jangkauan: daftar ini berisi 3 unsur (indeks dimulai dari 0)
```

**2. Menghapus nilai yang tidak ada.**

```satunusa
angka = [1, 2, 3]
angka.hapus(9)
```
```galat
Kesalahan saat program berjalan [KesalahanNilai] di program.satu, baris 2:
    angka.hapus(9)
Nilai 9 tidak ada di daftar, jadi tidak bisa dihapus
```

## Latihan

**Latihan 1.** Buat daftar 5 nilai ujian, lalu cetak rata-ratanya, nilai tertinggi, dan nilai terendah.

**Latihan 2.** Cetak sebuah daftar dari belakang ke depan **tanpa** memakai `balik()`. Petunjuk: `rentang` dengan langkah negatif.

**Latihan 3.** Dari daftar `[3, 1, 3, 2, 1]`, buat daftar baru yang berisi nilai-nilainya tanpa duplikat.

**Latihan 4.** Cari **nilai terbesar kedua** dari sebuah daftar.

**Latihan 5.** Buat program daftar belanja: terus tanyakan barang sampai pengguna mengetik `selesai`, lalu cetak semua barang bernomor.

**Latihan 6.** Hitung ada berapa bilangan genap di dalam daftar `[4, 7, 10, 3, 8]`.

**Latihan 7 (tantangan).** Urutkan daftar angka **tanpa** memakai `urutkan()` atau `terurut()`.

> **Petunjuk:** untuk Latihan 3, mulai dengan daftar kosong `[]` dan tambahkan nilai hanya bila belum ada (`dalam`).

## Rangkuman

- Daftar: `[a, b, c]`; indeks mulai dari 0; `daftar[-1]` unsur terakhir; `panjang()` jumlah unsur.
- Method penting: `tambah`, `sisipkan`, `hapus`, `ambil`, `urutkan`, `terurut`, `balik`, `jumlah`, `posisi`, `hitung`, `salin`.
- `dalam` memeriksa keanggotaan; `untuk` mengulang setiap unsur.
- `b = a` tidak menyalin daftar; pakai `a.salin()`.

---

Sebelumnya: [Pelajaran 6](06-perulangan.md) | Berikutnya: [Pelajaran 8: Teks](08-teks.md)
