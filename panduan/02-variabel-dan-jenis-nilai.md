# Pelajaran 2: Variabel dan Jenis Nilai

**Yang akan kamu pelajari:** menyimpan nilai di variabel, mengenal jenis nilai (angka, teks, Benar/Salah, Kosong), dan
aturan menamai variabel.
**Perkiraan waktu:** 40 menit

## Variabel: kotak bernama

**Variabel** adalah kotak bernama yang menyimpan sebuah nilai. Gunakan tanda `=` untuk mengisinya. Bacalah `=` sebagai
"**diisi dengan**", bukan "sama dengan".

```satunusa
nama = "Budi"
umur = 15
cetak(nama, umur)
```
```keluaran
Budi 15
```

Isi variabel bisa diganti kapan saja. Yang dipakai selalu isinya yang **terbaru**:

```satunusa
skor = 10
cetak(skor)
skor = skor + 5
cetak(skor)
```
```keluaran
10
15
```

Baris `skor = skor + 5` dibaca: "hitung dulu `skor + 5` (hasilnya 15), lalu isikan hasilnya ke `skor`."

## Jenis nilai

Setiap nilai punya **jenis**. Fungsi `jenis()` memberi tahu jenisnya:

| Jenis | Contoh | Keterangan |
|---|---|---|
| angka | `7`, `3.14` | bilangan bulat dan desimal |
| teks | `"halo"` | diapit tanda kutip |
| Benar/Salah | `Benar`, `Salah` | nilai logika; huruf pertamanya **kapital** |
| Kosong | `Kosong` | artinya "belum ada nilai" |

```satunusa
cetak(jenis(7), jenis(3.14), jenis("halo"), jenis(Benar), jenis(Kosong))
```
```keluaran
angka angka teks Benar/Salah Kosong
```

Angka `7` dan teks `"7"` **berbeda**. Yang pertama bisa dihitung, yang kedua hanya deretan huruf:

```satunusa
cetak(jenis(7), jenis("7"))
```
```keluaran
angka teks
```

## Aturan menamai variabel

- Boleh berisi huruf, angka, dan garis bawah `_`: `nama_depan`, `x2`, `skor_akhir`.
- **Tidak boleh** diawali angka (`2x` salah) dan tidak boleh mengandung spasi (`nama depan` salah).
- Huruf besar dan kecil dibedakan: `nama` dan `Nama` adalah dua variabel berbeda.
- Tidak boleh memakai **kata kunci** milik bahasa (`jika`, `selama`, `fungsi`, ...).
- Pilih nama yang menjelaskan isinya: `umur_siswa` lebih baik daripada `x`.

Kata `kelas` istimewa: ia hanya menjadi kata kunci di bentuk `kelas Nama:` (kamu akan bertemu di Pelajaran 13), jadi
`kelas = 10` untuk menyimpan kelasmu di sekolah tetap boleh:

```satunusa
kelas = 10
cetak("Aku kelas", kelas)
```
```keluaran
Aku kelas 10
```

## Menukar dua variabel

Perlu variabel perantara supaya isinya tidak hilang:

```satunusa
a = 1
b = 2
sementara = a
a = b
b = sementara
cetak(a, b)
```
```keluaran
2 1
```

## Awas: kesalahan yang sering terjadi

**1. Salah ketik nama variabel.** Komputer tidak menebak maksudmu, tetapi Satunusa memberi saran:

```satunusa
umur = 15
cetak(umurr)
```
```galat
Kesalahan saat program berjalan [KesalahanNama] di program.satu, baris 2:
    cetak(umurr)
Nama 'umurr' belum didefinisikan. Maksud kamu 'umur'?
```

**2. Nama variabel yang tidak sah.**

```satunusa
nama depan = "Budi"
```
```galat
Kesalahan penulisan (sintaks) di program.satu, baris 1:
    nama depan = "Budi"
         ^
Ada 'depan' yang tidak diharapkan di akhir pernyataan
```

Satunusa membaca `nama` sebagai satu variabel, lalu bingung melihat kata `depan` setelahnya. Pakai garis bawah:
`nama_depan`.

## Latihan

**Latihan 1.** Buat variabel `nama`, `tingkat`, dan `hobi`, lalu cetak satu kalimat yang memuat ketiganya.

**Latihan 2.** *Tebak dulu, lalu cek:* apa keluaran program berikut? Jalankan untuk memeriksa tebakanmu.

```satunusa tidak-dijalankan
x = 5
y = x
x = 10
cetak(x, y)
```

**Latihan 3.** Buat variabel `a`, `b`, `c` berisi 1, 2, 3. Putar isinya supaya `a` berisi 2, `b` berisi 3, dan `c` berisi 1.

**Latihan 4.** Tulis 5 nama variabel yang **sah** dan 5 yang **tidak sah**, lalu jelaskan alasannya.

**Latihan 5.** Gunakan `jenis()` untuk memeriksa jenis dari `100`, `"100"`, `2.5`, `Salah`, dan `Kosong`. Tebak dulu sebelum menjalankan.

> **Petunjuk:** untuk Latihan 3, kamu butuh satu variabel perantara.

## Rangkuman

- Variabel menyimpan nilai: `nama = "Budi"`. Tanda `=` berarti "diisi dengan".
- Jenis nilai: angka, teks, `Benar`/`Salah`, `Kosong`. Periksa dengan `jenis()`.
- Nama variabel: huruf, angka, `_`; tidak diawali angka; huruf besar-kecil dibedakan; bukan kata kunci.

---

Sebelumnya: [Pelajaran 1](01-halo-dunia.md) | Berikutnya: [Pelajaran 3: Berhitung dan Teks f](03-berhitung-dan-teks-f.md)
