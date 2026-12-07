# Pelajaran 5: Mengambil Keputusan

**Yang akan kamu pelajari:** membandingkan nilai, dan membuat program memilih jalur dengan `jika`, `lain jika`, `lain`,
serta `dan`, `atau`, `bukan`.
**Perkiraan waktu:** 50 menit

## Membandingkan nilai

Perbandingan menghasilkan `Benar` atau `Salah`:

| Operator | Arti |
|---|---|
| `==` | sama dengan |
| `!=` | tidak sama dengan |
| `<`  `>` | lebih kecil, lebih besar |
| `<=`  `>=` | lebih kecil atau sama, lebih besar atau sama |

```satunusa
cetak(5 > 3, 5 == 5, 5 != 5, "a" < "b")
```
```keluaran
Benar Benar Salah Benar
```

Ingat: `=` **mengisi** variabel, sedangkan `==` **membandingkan**.

## `jika`: melakukan sesuatu bila syaratnya terpenuhi

Baris yang menjorok (*indentasi*, biasanya 4 spasi) di bawah `jika ...:` hanya dijalankan bila syaratnya `Benar`.
Jangan lupa **titik dua** di akhir baris `jika`:

```satunusa
umur = 17
jika umur >= 17:
    cetak("Boleh membuat KTP")
cetak("Program selesai")
```
```keluaran
Boleh membuat KTP
Program selesai
```

Baris `cetak("Program selesai")` tidak menjorok, jadi ia dijalankan **selalu**.

## `lain`: pilihan kalau syaratnya tidak terpenuhi

```satunusa
nilai = 65
jika nilai >= 75:
    cetak("Lulus")
lain:
    cetak("Belum lulus")
```
```keluaran
Belum lulus
```

## `lain jika`: banyak pilihan

Syarat dicek dari atas; yang pertama `Benar` dijalankan, sisanya dilewati:

```satunusa
nilai = 82
jika nilai >= 90:
    cetak("A")
lain jika nilai >= 80:
    cetak("B")
lain jika nilai >= 70:
    cetak("C")
lain:
    cetak("D")
```
```keluaran
B
```

## `dan`, `atau`, `bukan`

Gabungkan beberapa syarat:

| Ungkapan | Benar bila |
|---|---|
| `a dan b` | `a` benar **dan** `b` benar |
| `a atau b` | **salah satu** benar (atau keduanya) |
| `bukan a` | `a` salah |

```satunusa
umur = 20
punya_ktp = Benar
jika umur >= 17 dan punya_ktp:
    cetak("Boleh mendaftar")
jika umur < 17 atau bukan punya_ktp:
    cetak("Belum boleh mendaftar")
```
```keluaran
Boleh mendaftar
```

Tidak ada keluaran dari `jika` kedua karena syaratnya salah (`20 < 17` salah, dan `bukan Benar` juga salah).

## Memeriksa keanggotaan dengan `dalam`

`dalam` memeriksa apakah sesuatu ada di dalam teks (atau, nanti, daftar dan kamus):

```satunusa
kalimat = "belajar Satunusa itu seru"
jika "Satunusa" dalam kalimat:
    cetak("Ada kata Satunusa!")
```
```keluaran
Ada kata Satunusa!
```

## Keputusan di dalam keputusan

```satunusa
umur = 20
jika umur >= 17:
    jika umur < 60:
        cetak("Dewasa")
    lain:
        cetak("Lansia")
lain:
    cetak("Belum dewasa")
```
```keluaran
Dewasa
```

## Satu baris

Kalau isinya hanya satu perintah, boleh ditulis di baris yang sama:

```satunusa
x = 8
jika x > 5: cetak("besar")
lain: cetak("kecil")
```
```keluaran
besar
```

## Awas: kesalahan yang sering terjadi

**1. Memakai `=` padahal maksudnya `==`.**

```satunusa
x = 5
jika x = 5:
    cetak("lima")
```
```galat
Kesalahan penulisan (sintaks) di program.satu, baris 2:
    jika x = 5:
           ^
Untuk membandingkan nilai di 'jika' gunakan '==' (tanda '=' dipakai untuk mengisi variabel)
```

**2. Lupa titik dua.**

```satunusa
x = 5
jika x > 3
    cetak("besar")
```
```galat
Kesalahan penulisan (sintaks) di program.satu, baris 2:
    jika x > 3
              ^
Kamu lupa menulis ':' di akhir baris 'jika' (ditemukan akhir baris)
```

**3. Lupa menjorok.** Isi blok harus menjorok ke dalam:

```satunusa
jika Benar:
cetak("tidak menjorok")
```
```galat
Kesalahan penulisan (sintaks) di program.satu, baris 2:
    cetak("tidak menjorok")
    ^
Isi blok 'jika' harus diindentasi (menjorok ke dalam). Pakai 'lewati' jika memang sengaja dikosongkan
```

## Latihan

**Latihan 1.** Tanyakan sebuah angka, lalu cetak apakah angka itu **genap** atau **ganjil**.

**Latihan 2.** Tanyakan nilai ujian (0 sampai 100), lalu cetak predikatnya: A (90 ke atas), B (80 sampai 89), C (70 sampai 79), D (di bawah 70).

**Latihan 3.** Tanyakan sebuah tahun, lalu cetak apakah itu **tahun kabisat**. Aturannya: habis dibagi 4, kecuali yang habis dibagi 100, tetapi tetap kabisat bila habis dibagi 400.

**Latihan 4.** Tanyakan tiga angka dan cetak yang **terbesar**, tanpa memakai fungsi `maksimum`.

**Latihan 5.** Buat kalkulator: tanyakan dua angka dan sebuah operator (`+`, `-`, `*`, `/`), lalu cetak hasilnya. Cetak pesan bila operatornya tidak dikenal.

**Latihan 6.** Harga tiket bioskop: anak (di bawah 12 tahun) 25000, dewasa 40000, lansia (60 ke atas) 30000. Tanyakan umur, lalu cetak harganya.

> **Petunjuk:** untuk Latihan 1, ingat `%`. Untuk Latihan 3, periksa syarat yang paling khusus (habis dibagi 400) lebih dulu, atau gabungkan dengan `dan` / `atau` dan tanda kurung.

## Rangkuman

- Perbandingan: `==`, `!=`, `<`, `>`, `<=`, `>=` menghasilkan `Benar`/`Salah`.
- `jika`, `lain jika`, `lain` memilih satu jalur; isinya **menjorok**, dan barisnya diakhiri titik dua.
- `dan`, `atau`, `bukan` menggabungkan syarat; `dalam` memeriksa keanggotaan.
- Jangan tertukar: `=` mengisi, `==` membandingkan.

---

Sebelumnya: [Pelajaran 4](04-masukan-dari-pengguna.md) | Berikutnya: [Pelajaran 6: Perulangan](06-perulangan.md)
