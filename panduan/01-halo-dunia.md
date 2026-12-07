# Pelajaran 1: Halo, Dunia

**Yang akan kamu pelajari:** mencetak teks dan angka dengan `cetak`, menulis komentar, dan melihat kesalahan pertamamu.
**Perkiraan waktu:** 30 menit

## Perintah `cetak`

`cetak` menampilkan sesuatu di layar. Apa yang ingin dicetak ditulis di dalam tanda kurung. **Teks** harus diapit tanda
kutip:

```satunusa
cetak("Halo, dunia!")
cetak("Aku sedang belajar Satunusa.")
```
```keluaran
Halo, dunia!
Aku sedang belajar Satunusa.
```

Perhatikan: setiap `cetak` memulai **baris baru**, dan program dijalankan **dari atas ke bawah**.

## Teks dan angka itu berbeda

Teks ditulis dengan tanda kutip. Angka ditulis tanpa tanda kutip, dan komputer bisa menghitungnya:

```satunusa
cetak(2 + 3)
cetak("2 + 3")
```
```keluaran
5
2 + 3
```

Baris pertama dihitung (hasilnya 5). Baris kedua hanya teks biasa, jadi dicetak apa adanya.

## Mencetak beberapa nilai sekaligus

Pisahkan dengan koma. Satunusa menaruh satu spasi di antara nilai-nilainya:

```satunusa
cetak("Umurku", 15, "tahun")
cetak("Nilai ujian:", 90)
```
```keluaran
Umurku 15 tahun
Nilai ujian: 90
```

## Baris baru dan tanda kutip di dalam teks

Tulis `\n` di dalam teks untuk pindah baris. Kalau teks mengandung tanda kutip ganda, bungkus teksnya dengan tanda
kutip tunggal (atau sebaliknya):

```satunusa
cetak("Baris satu\nBaris dua")
cetak('Dia berkata "halo" kepadaku')
```
```keluaran
Baris satu
Baris dua
Dia berkata "halo" kepadaku
```

## Komentar

Komentar adalah catatan untuk manusia yang **tidak dibaca komputer**. Awali dengan `#`:

```satunusa
# Ini komentar: komputer mengabaikannya
cetak("Halo")  # komentar juga boleh di akhir baris
```
```keluaran
Halo
```

Biasakan menulis komentar untuk menjelaskan **mengapa** kamu menulis sesuatu, supaya kamu (dan temanmu) paham ketika
membacanya lagi minggu depan.

## Awas: kesalahan yang sering terjadi

**1. Tanda kutip tidak ditutup.** Setiap kutip pembuka harus punya kutip penutup:

```satunusa
cetak("Halo)
```
```galat
Kesalahan penulisan (sintaks) di program.satu, baris 1:
    cetak("Halo)
          ^
Teks diawali " tetapi tidak ditutup dengan "
```

**2. Salah ketik nama perintah.** Satunusa membedakan huruf dan menolak nama yang tidak dikenal, tetapi ia membantu
dengan saran:

```satunusa
cetek("Halo")
```
```galat
Kesalahan saat program berjalan [KesalahanNama] di program.satu, baris 1:
    cetek("Halo")
Nama 'cetek' belum didefinisikan. Maksud kamu 'cetak'?
```

## Latihan

**Latihan 1.** Cetak namamu di baris pertama dan nama sekolahmu di baris kedua.

**Latihan 2.** Cetak sebuah kotak dari tanda bintang, 5 baris, dengan satu `cetak` untuk setiap baris. Baris pertamanya:

```satunusa tidak-dijalankan
cetak("*****")
```

**Latihan 3.** Tulis puisi pendek 4 baris buatanmu sendiri dan cetak.

**Latihan 4.** Cetak hasil `7 * 6` dan hasil `100 / 8`. Beri keterangan di depan masing-masing, misalnya `"7 kali 6 ="`.

**Latihan 5 (tantangan).** Cetak tiga baris berbeda hanya dengan **satu** `cetak`.

> **Petunjuk:** untuk Latihan 4, pisahkan keterangan dan hitungannya dengan koma di dalam satu `cetak`. Untuk Latihan 5, pakai `\n`.

## Rangkuman

- `cetak(...)` menampilkan nilai di layar; beberapa nilai dipisah koma.
- Teks diapit tanda kutip; angka tidak, dan angka bisa dihitung.
- `\n` pindah baris; `#` memulai komentar.
- Pesan error menyebut baris tempat masalah; bacalah dengan teliti.

---

Sebelumnya: [Persiapan](00-persiapan.md) | Berikutnya: [Pelajaran 2: Variabel dan Jenis Nilai](02-variabel-dan-jenis-nilai.md)
