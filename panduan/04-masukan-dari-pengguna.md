# Pelajaran 4: Masukan dari Pengguna

**Yang akan kamu pelajari:** membuat program yang bertanya, dan mengubah ketikan (yang selalu berupa teks) menjadi angka.
**Perkiraan waktu:** 40 menit

## Bertanya dengan `masukan`

`masukan("pertanyaan")` menampilkan pertanyaan, menunggu pengguna mengetik, lalu mengembalikan apa yang diketik.
Simpan hasilnya di variabel:

```satunusa
nama = masukan("Siapa namamu? ")
cetak(f"Halo, {nama}!")
```
```masukan
Budi
```
```keluaran
Siapa namamu? Budi
Halo, Budi!
```

Di buku ini, kotak **Masukan** menunjukkan apa yang diketik pengguna. Pada keluaran, tulisan setelah pertanyaan
(`Budi`) adalah ketikan pengguna. Beri spasi di akhir pertanyaan supaya ketikan tidak menempel.

## Masukan selalu berupa teks

Ini jebakan yang sangat umum. Walaupun pengguna mengetik angka, yang diterima program adalah **teks**. Menjumlahkan
dua teks hanya **menyambungnya**:

```satunusa
a = masukan("Angka pertama: ")
b = masukan("Angka kedua: ")
cetak(a + b)
```
```masukan
12
3
```
```keluaran
Angka pertama: 12
Angka kedua: 3
123
```

Hasilnya `123`, bukan 15: kedua teks disambung, bukan dijumlahkan.

## Mengubah teks menjadi angka

Gunakan `bulat()` untuk bilangan bulat dan `desimal()` untuk bilangan berkoma:

```satunusa
a = bulat(masukan("Angka pertama: "))
b = bulat(masukan("Angka kedua: "))
cetak(f"Jumlahnya {a + b}")
```
```masukan
12
3
```
```keluaran
Angka pertama: 12
Angka kedua: 3
Jumlahnya 15
```

```satunusa
tinggi = desimal(masukan("Tinggi badan (meter): "))
cetak(f"Tinggimu {tinggi * 100} cm")
```
```masukan
1.65
```
```keluaran
Tinggi badan (meter): 1.65
Tinggimu 165.0 cm
```

Kebalikannya, `teks()` mengubah angka menjadi teks:

```satunusa
umur = 15
kalimat = "Umurku " + teks(umur)
cetak(kalimat)
```
```keluaran
Umurku 15
```

(Dengan teks f seperti di Pelajaran 3, kamu tidak perlu repot mengubahnya sendiri.)

## Contoh: menghitung luas lingkaran

```satunusa
jari_jari = desimal(masukan("Jari-jari lingkaran: "))
luas = 3.14 * jari_jari * jari_jari
cetak(f"Luasnya {luas.bulatkan(2)}")
```
```masukan
7
```
```keluaran
Jari-jari lingkaran: 7
Luasnya 153.86
```

## Awas: kesalahan yang sering terjadi

**1. Mengubah teks yang bukan angka.** Bila pengguna mengetik sesuatu yang tidak bisa menjadi angka, program berhenti:

```satunusa
umur = bulat(masukan("Umur: "))
cetak(f"Tahun depan kamu {umur + 1} tahun")
```
```masukan
lima belas
```
```galat
Kesalahan saat program berjalan [KesalahanNilai] di program.satu, baris 1:
    umur = bulat(masukan("Umur: "))
Tidak bisa mengubah "lima belas" menjadi bilangan bulat
```

Di Pelajaran 11 kamu akan belajar menangani masalah seperti ini supaya program tidak berhenti begitu saja.

**2. Lupa mengubah jenisnya.** Kalau programmu menghitung hal-hal aneh seperti `123` padahal seharusnya 15, periksa
apakah masukannya masih berupa teks.

## Latihan

**Latihan 1.** Buat program yang menanyakan namamu lalu menyapa: `Halo, <nama>! Selamat belajar.`

**Latihan 2.** Tanyakan tahun lahirmu, lalu cetak usiamu pada tahun 2030.

**Latihan 3.** Tanyakan dua nilai (boleh berkoma), lalu cetak rata-ratanya.

**Latihan 4.** Tanyakan jumlah menit, lalu cetak berapa jam dan berapa menit sisanya (misalnya 135 menit menjadi 2 jam 15 menit).

**Latihan 5.** Tanyakan alas dan tinggi segitiga, lalu cetak luasnya.

**Latihan 6.** Tanyakan harga satu barang dan jumlah yang dibeli, lalu cetak totalnya.

**Latihan 7 (tantangan).** Tanyakan sebuah angka, lalu cetak angka itu, dikali 2, dan dikuadratkan dalam satu kalimat.

> **Petunjuk:** untuk Latihan 4, pakai `//` dan `%`. Ingat mengubah masukan dengan `bulat()` dulu.

## Rangkuman

- `masukan("pertanyaan")` membaca ketikan pengguna dan **selalu mengembalikan teks**.
- `bulat()` dan `desimal()` mengubah teks menjadi angka; `teks()` mengubah angka menjadi teks.
- Mengubah teks yang bukan angka menghasilkan `KesalahanNilai`.

---

Sebelumnya: [Pelajaran 3](03-berhitung-dan-teks-f.md) | Berikutnya: [Pelajaran 5: Mengambil Keputusan](05-mengambil-keputusan.md)
