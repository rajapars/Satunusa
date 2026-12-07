# Pelajaran 6: Perulangan

**Yang akan kamu pelajari:** mengulang perintah dengan `selama` dan `untuk`, memakai `rentang`, serta mengendalikan
perulangan dengan `hentikan` dan `lanjutkan`.
**Perkiraan waktu:** 60 menit

## Mengapa perulangan?

Bayangkan harus mencetak angka 1 sampai 100. Menulis 100 baris `cetak` jelas melelahkan. **Perulangan** membuat
komputer mengulang blok perintah, dan ini salah satu kekuatan terbesar pemrograman.

## `selama`: mengulang selama syaratnya benar

```satunusa
i = 1
selama i <= 5:
    cetak(i)
    i += 1
```
```keluaran
1
2
3
4
5
```

Cara kerjanya: cek syarat `i <= 5`; kalau `Benar`, jalankan isinya; kembali ke atas dan cek lagi. Perulangan berhenti
saat syaratnya `Salah`. Baris `i += 1` penting: ia mengubah `i` supaya suatu saat syaratnya salah.

## `untuk` dan `rentang`: mengulang sejumlah kali

`rentang(n)` menghasilkan angka dari 0 sampai n-1. `untuk i dalam ...` mengulang isinya untuk setiap angka itu:

```satunusa
untuk i dalam rentang(5):
    cetak(i)
```
```keluaran
0
1
2
3
4
```

`rentang` bisa diberi awal, akhir (**tidak ikut**), dan langkah:

```satunusa
cetak(rentang(5))
cetak(rentang(1, 6))
cetak(rentang(0, 10, 3))
```
```keluaran
[0, 1, 2, 3, 4]
[1, 2, 3, 4, 5]
[0, 3, 6, 9]
```

## Pola penting: mengumpulkan hasil

Siapkan variabel awal sebelum perulangan, lalu ubah di dalamnya:

```satunusa
total = 0
untuk i dalam rentang(1, 11):
    total += i
cetak(f"Jumlah 1 sampai 10 = {total}")
```
```keluaran
Jumlah 1 sampai 10 = 55
```

## Mengulang huruf pada teks

```satunusa
untuk huruf dalam "Satu":
    cetak(huruf)
```
```keluaran
S
a
t
u
```

## `hentikan` dan `lanjutkan`

`hentikan` langsung keluar dari perulangan. `lanjutkan` melompat ke putaran berikutnya:

```satunusa
untuk i dalam rentang(1, 10):
    jika i == 3:
        lanjutkan
    jika i == 6:
        hentikan
    cetak(i)
```
```keluaran
1
2
4
5
```

Angka 3 dilewati (`lanjutkan`) dan perulangan berhenti saat i bernilai 6 (`hentikan`).

## Perulangan di dalam perulangan

```satunusa
untuk a dalam rentang(1, 4):
    untuk b dalam rentang(1, 4):
        cetak(f"{a} x {b} = {a * b}")
```
```keluaran
1 x 1 = 1
1 x 2 = 2
1 x 3 = 3
2 x 1 = 2
2 x 2 = 4
2 x 3 = 6
3 x 1 = 3
3 x 2 = 6
3 x 3 = 9
```

Pola bintang yang bertambah, memakai pengulangan teks dengan `*`:

```satunusa
untuk baris dalam rentang(1, 5):
    cetak("*" * baris)
```
```keluaran
*
**
***
****
```

## Mengulang sampai pengguna benar

`selama` cocok bila kamu tidak tahu berapa kali harus mengulang:

```satunusa
sandi = ""
selama sandi != "rahasia":
    sandi = masukan("Sandi: ")
cetak("Masuk!")
```
```masukan
salah
coba lagi
rahasia
```
```keluaran
Sandi: salah
Sandi: coba lagi
Sandi: rahasia
Masuk!
```

## Awas: kesalahan yang sering terjadi

**1. Perulangan tanpa akhir.** Bila syaratnya tidak pernah menjadi `Salah`, program tidak pernah selesai. Di bawah ini
`i` tidak pernah bertambah (kodenya **tidak dijalankan** di buku ini). Hentikan program yang macet dengan `Ctrl+C`:

```satunusa tidak-dijalankan
i = 1
selama i <= 5:
    cetak(i)
```

**2. Selisih satu (*off-by-one*).** Ingat `rentang(1, 5)` berisi 1, 2, 3, 4. Angka akhir **tidak ikut**. Kalau kamu
ingin sampai 5, tulis `rentang(1, 6)`.

## Latihan

**Latihan 1.** Cetak hitung mundur dari 10 sampai 1, lalu cetak `Selesai!`.

**Latihan 2.** Hitung jumlah semua bilangan **genap** dari 1 sampai 100.

**Latihan 3.** Hitung 10! (faktorial 10 = 1 x 2 x 3 x ... x 10).

**Latihan 4.** FizzBuzz: cetak angka 1 sampai 30. Untuk kelipatan 3 cetak `Fizz`, kelipatan 5 cetak `Buzz`, kelipatan keduanya `FizzBuzz`.

**Latihan 5.** Tanyakan sebuah angka N, lalu cetak tabel perkalian N dari 1 sampai 10.

**Latihan 6.** Tentukan apakah sebuah angka (misalnya 29) adalah bilangan **prima**.

**Latihan 7.** Cetak pola segitiga terbalik dari bintang: 5 bintang, lalu 4, 3, 2, 1.

**Latihan 8 (tantangan).** Permainan tebak angka: komputer menyimpan angka rahasia 7. Pemain menebak sampai benar, dan program menjawab "terlalu besar" atau "terlalu kecil".

> **Petunjuk:** untuk Latihan 6, periksa apakah ada pembagi antara 2 dan angka-1 yang membuat sisa bagi 0. Gunakan `hentikan` setelah menemukannya.

## Rangkuman

- `selama syarat:` mengulang selama syaratnya `Benar`; pastikan ada yang mengubah syaratnya.
- `untuk i dalam rentang(...)` mengulang sejumlah kali; angka akhir `rentang` tidak ikut.
- Pola mengumpulkan: siapkan variabel awal, ubah di dalam perulangan.
- `hentikan` keluar dari perulangan; `lanjutkan` melompat ke putaran berikutnya.

---

Sebelumnya: [Pelajaran 5](05-mengambil-keputusan.md) | Berikutnya: [Pelajaran 7: Daftar](07-daftar.md)
