# Pelajaran 8: Teks

**Yang akan kamu pelajari:** memperlakukan teks sebagai deretan huruf, dan memakai method teks untuk memecah,
menggabung, dan mengubahnya.
**Perkiraan waktu:** 50 menit

## Teks adalah deretan huruf

Seperti daftar, teks punya indeks yang dimulai dari 0, dan bisa diulang huruf demi huruf:

```satunusa
kata = "Satunusa"
cetak(kata[0], kata[-1], kata.panjang())
untuk huruf dalam "abc":
    cetak(huruf)
```
```keluaran
S a 8
a
b
c
```

## Method teks

| Method | Fungsinya |
|---|---|
| `panjang()` | jumlah huruf |
| `huruf_besar()`, `huruf_kecil()` | mengubah huruf kapital atau kecil |
| `hapus_spasi()` | membuang spasi di awal dan akhir |
| `pisah(pemisah?)` | memecah teks menjadi daftar |
| `gabung(daftar)` | menggabung daftar teks dengan teks ini sebagai perekat |
| `ganti(lama, baru)` | mengganti bagian teks |
| `mulai_dengan(awalan)`, `akhir_dengan(akhiran)` | memeriksa awal atau akhir |
| `hitung(bagian)` | menghitung kemunculan |

Penting: method teks **tidak mengubah teks aslinya**, melainkan menghasilkan teks **baru**.

```satunusa
kalimat = "  Belajar Satunusa Itu Seru  "
bersih = kalimat.hapus_spasi()
cetak(bersih)
cetak(bersih.huruf_besar())
cetak(bersih.huruf_kecil())
cetak(bersih.panjang())
```
```keluaran
Belajar Satunusa Itu Seru
BELAJAR SATUNUSA ITU SERU
belajar satunusa itu seru
25
```

## Memecah dan menggabung

`pisah` mengubah teks menjadi daftar; `gabung` melakukan sebaliknya:

```satunusa
data = "apel,jeruk,mangga"
buah = data.pisah(",")
cetak(buah)
cetak(buah.panjang())
cetak(" - ".gabung(buah))
cetak("aku suka makan nasi".pisah())
```
```keluaran
["apel", "jeruk", "mangga"]
3
apel - jeruk - mangga
["aku", "suka", "makan", "nasi"]
```

Tanpa pemisah, `pisah()` memecah di spasi, cocok untuk memisahkan kata-kata dalam kalimat.

## Mengganti dan memeriksa

```satunusa
cetak("bola".ganti("o", "a"))
cetak("sepeda".mulai_dengan("se"), "sepeda".akhir_dengan("x"))
cetak("banana".hitung("an"))
```
```keluaran
bala
Benar Salah
2
```

## Membangun teks baru dalam perulangan

Karena teks tidak bisa diubah per huruf, kita membangun teks **baru**. Membalik sebuah kata:

```satunusa
kata = "kasur"
terbalik = ""
untuk huruf dalam kata:
    terbalik = huruf + terbalik
cetak(terbalik)
```
```keluaran
rusak
```

Memeriksa **palindrom** (kata yang sama bila dibaca dari belakang):

```satunusa
kata = "katak"
terbalik = ""
untuk huruf dalam kata:
    terbalik = huruf + terbalik
jika kata == terbalik:
    cetak(f"{kata} adalah palindrom")
lain:
    cetak(f"{kata} bukan palindrom")
```
```keluaran
katak adalah palindrom
```

Menghitung huruf vokal:

```satunusa
kalimat = "Belajar Satunusa"
jumlah_vokal = 0
untuk huruf dalam kalimat.huruf_kecil():
    jika huruf dalam "aiueo":
        jumlah_vokal += 1
cetak(f"Jumlah vokal: {jumlah_vokal}")
```
```keluaran
Jumlah vokal: 7
```

## Awas: kesalahan yang sering terjadi

**Mengubah satu huruf langsung.** Teks tidak bisa diubah per huruf:

```satunusa
kata = "halo"
kata[0] = "H"
```
```galat
Kesalahan saat program berjalan [KesalahanTipe] di program.satu, baris 2:
    kata[0] = "H"
Teks tidak bisa diubah per huruf; buat teks baru sebagai gantinya
```

Buat teks baru sebagai gantinya: `kata.ganti("h", "H")` menghasilkan teks baru, atau bangun teks baru dengan perulangan seperti contoh membalik kata di atas. (Satunusa tidak punya potongan teks seperti `kata[1:]`; untuk keperluan itu pakai perulangan.)

## Latihan

**Latihan 1.** Tanyakan sebuah kalimat, lalu cetak jumlah huruf vokal dan jumlah huruf konsonan di dalamnya (abaikan spasi).

**Latihan 2.** Tanyakan sebuah kalimat, lalu cetak **jumlah kata** di dalamnya.

**Latihan 3.** Buat **singkatan** dari sebuah nama: `"Sekolah Menengah Pertama"` menjadi `"SMP"`.

**Latihan 4.** Periksa apakah sebuah kalimat adalah palindrom, mengabaikan spasi dan huruf besar-kecil (misalnya `"Ibu Ratna antar ubi"`).

**Latihan 5.** Buat nama pengguna dari nama lengkap: huruf kecil semua, spasi diganti garis bawah (`"Budi Santoso"` menjadi `"budi_santoso"`).

**Latihan 6.** Ganti setiap huruf `a` dalam sebuah kalimat dengan tanda bintang `*` tanpa memakai `ganti`.

**Latihan 7 (tantangan).** Cetak **kata terpanjang** dari sebuah kalimat.

> **Petunjuk:** untuk Latihan 3, pecah kalimatnya dengan `pisah()`, lalu ambil huruf pertama tiap kata dengan `kata[0]` dan jadikan kapital.

## Rangkuman

- Teks punya indeks seperti daftar (`kata[0]`, `kata[-1]`) dan bisa diulang huruf demi huruf.
- Method teks menghasilkan teks **baru**; yang asli tidak berubah.
- `pisah` dan `gabung` menukar teks dengan daftar; `ganti`, `hitung`, `mulai_dengan`, `akhir_dengan` untuk mengolah.
- Teks tidak bisa diubah per huruf; bangun teks baru.

---

Sebelumnya: [Pelajaran 7](07-daftar.md) | Berikutnya: [Pelajaran 9: Kamus](09-kamus.md)
