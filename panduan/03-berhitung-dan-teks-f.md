# Pelajaran 3: Berhitung dan Teks f

**Yang akan kamu pelajari:** operator hitung, urutan operasi, pembulatan, dan `f"..."` untuk menyisipkan nilai ke dalam
teks.
**Perkiraan waktu:** 45 menit

## Operator hitung

| Operator | Arti | Contoh | Hasil |
|---|---|---|---|
| `+` | tambah | `7 + 2` | 9 |
| `-` | kurang | `7 - 2` | 5 |
| `*` | kali | `7 * 2` | 14 |
| `/` | bagi | `7 / 2` | 3.5 |
| `//` | bagi, dibulatkan ke bawah | `7 // 2` | 3 |
| `%` | sisa bagi | `7 % 2` | 1 |
| `**` | pangkat | `7 ** 2` | 49 |

```satunusa
cetak(7 + 2, 7 - 2, 7 * 2, 7 / 2)
cetak(7 // 2, 7 % 2, 7 ** 2)
```
```keluaran
9 5 14 3.5
3 1 49
```

Perhatikan `/` selalu menghasilkan angka desimal, bahkan bila hasilnya bulat:

```satunusa
cetak(10 / 5)
cetak(10 // 5)
```
```keluaran
2.0
2
```

Operator `%` (sisa bagi) sangat berguna. Misalnya, bilangan genap punya sisa 0 bila dibagi 2:

```satunusa
cetak(10 % 2, 7 % 2)
```
```keluaran
0 1
```

## Urutan operasi

Seperti di matematika: pangkat dulu, lalu kali dan bagi, lalu tambah dan kurang. Gunakan tanda kurung untuk
mengatur urutan:

```satunusa
cetak(2 + 3 * 4)
cetak((2 + 3) * 4)
```
```keluaran
14
20
```

## Pembulatan

Angka punya *method* (perintah yang ditulis setelah titik). `bulatkan` membulatkan, `mutlak` mengambil nilai tanpa
tanda minus:

```satunusa
pi = 3.14159
cetak(pi.bulatkan(2), pi.bulatkan())
selisih = 3 - 8
cetak(selisih.mutlak())
```
```keluaran
3.14 3
5
```

## Mengubah variabel dengan singkat

Bentuk `skor += 5` artinya `skor = skor + 5`. Ada juga `-=`, `*=`, dan `/=`:

```satunusa
skor = 10
skor += 5
skor -= 2
skor *= 3
cetak(skor)
```
```keluaran
39
```

## Teks f: menyisipkan nilai ke dalam teks

Awali teks dengan huruf `f` tepat di depan tanda kutip, lalu tulis nilai atau hitungan di dalam kurung kurawal `{ }`:

```satunusa
nama = "Budi"
umur = 15
cetak(f"{nama} berumur {umur} tahun.")
cetak(f"Tahun depan umurnya {umur + 1}.")
cetak(f"Namanya dalam huruf kapital: {nama.huruf_besar()}")
```
```keluaran
Budi berumur 15 tahun.
Tahun depan umurnya 16.
Namanya dalam huruf kapital: BUDI
```

Di dalam `{ }` kamu boleh menulis hitungan apa saja. Teks f jauh lebih rapi daripada menyambung teks dengan `+`.

Dua hal lain yang berguna pada teks: menyambung dengan `+` dan mengulang dengan `*`:

```satunusa
cetak("Halo, " + "Budi")
cetak("ha" * 3)
```
```keluaran
Halo, Budi
hahaha
```

## Awas: kesalahan yang sering terjadi

**1. Membagi dengan nol.** Tidak ada hasilnya, jadi komputer berhenti dan memberi tahu:

```satunusa
x = 10
cetak(x / 0)
```
```galat
Kesalahan saat program berjalan [KesalahanNol] di program.satu, baris 2:
    cetak(x / 0)
Tidak bisa membagi dengan nol
```

**2. Menyambung teks dengan angka memakai `+`.** Satunusa tidak otomatis mengubah angka menjadi teks, tetapi pesan
errornya memberi jalan keluar, yaitu teks f:

```satunusa
umur = 15
cetak("Umurku " + umur)
```
```galat
Kesalahan saat program berjalan [KesalahanTipe] di program.satu, baris 2:
    cetak("Umurku " + umur)
Tidak bisa menjumlahkan teks dan angka dengan '+'. Cara termudah: pakai teks f, misalnya f"Umur {umur}". Atau ubah dengan teks(...) / bulat(...) / desimal(...)
```

## Latihan

**Latihan 1.** Sebuah persegi panjang berukuran 12 kali 5. Hitung dan cetak **luas** dan **kelilingnya** dengan teks f.

**Latihan 2.** Ubah suhu 36.6 derajat Celsius ke Fahrenheit dengan rumus `F = C * 9 / 5 + 32`.

**Latihan 3.** Cetak rata-rata tiga nilai (80, 85, 90), **dibulatkan ke 1 angka di belakang koma**.

**Latihan 4.** Kamu membeli 3 buku seharga 12500 per buku, dan mendapat diskon 10 persen untuk total belanja. Cetak total yang harus dibayar.

**Latihan 5.** Ubah 5000 detik menjadi jam, menit, dan detik.

**Latihan 6.** *Tebak dulu, lalu cek:* berapa hasil `2 + 3 * 4 ** 2 % 5`?

> **Petunjuk:** untuk Latihan 5, jam = `5000 // 3600`. Sisa detiknya = `5000 % 3600`. Ulangi cara yang sama untuk menit.

## Rangkuman

- Operator: `+ - * / // % **`. `/` selalu desimal; `//` membulatkan ke bawah; `%` memberi sisa.
- Tanda kurung mengatur urutan operasi.
- `x += 1` adalah singkatan dari `x = x + 1`.
- Teks f, `f"... {nilai} ..."`, menyisipkan nilai atau hitungan ke dalam teks.
- Membagi dengan nol dan menyambung teks dengan angka memakai `+` adalah kesalahan.

---

Sebelumnya: [Pelajaran 2](02-variabel-dan-jenis-nilai.md) | Berikutnya: [Pelajaran 4: Masukan dari Pengguna](04-masukan-dari-pengguna.md)
