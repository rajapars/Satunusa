# Pelajaran 9: Kamus

**Yang akan kamu pelajari:** menyimpan pasangan **kunci dan nilai** dalam kamus, serta pola menghitung dan mengelompokkan.
**Perkiraan waktu:** 50 menit

## Kamus: mencari lewat nama, bukan nomor

Daftar mencari lewat nomor urut. **Kamus** mencari lewat **kunci** yang kamu tentukan sendiri, seperti kamus
sungguhan: kata (kunci) menuju artinya (nilai). Kamus ditulis dengan kurung kurawal `{ }`:

```satunusa
siswa = {"nama": "Budi", "umur": 15, "tingkat": 9}
cetak(siswa)
cetak(siswa["nama"])
```
```keluaran
{"nama": "Budi", "umur": 15, "tingkat": 9}
Budi
```

Mengubah dan menambah unsur memakai bentuk yang sama:

```satunusa
siswa = {"nama": "Budi", "umur": 15}
siswa["umur"] = 16
siswa["hobi"] = "membaca"
cetak(siswa)
```
```keluaran
{"nama": "Budi", "umur": 16, "hobi": "membaca"}
```

## Method kamus

| Method | Fungsinya |
|---|---|
| `panjang()` | jumlah pasangan |
| `kunci()` | daftar semua kunci |
| `nilai()` | daftar semua nilai |
| `ambil(kunci, bawaan?)` | nilai untuk kunci, atau `bawaan` bila tidak ada |
| `hapus(kunci)` | menghapus kunci dan mengembalikan nilainya |

```satunusa
rapor = {"matematika": 85, "ipa": 90}
cetak("ipa" dalam rapor, "seni" dalam rapor)
cetak(rapor.ambil("seni", 0))
rapor["seni"] = 75
cetak(rapor.kunci())
cetak(rapor.nilai())
cetak(rapor.panjang())
```
```keluaran
Benar Salah
0
["matematika", "ipa", "seni"]
[85, 90, 75]
3
```

`dalam` memeriksa **kunci**. `ambil` aman dipakai karena tidak menimbulkan kesalahan bila kuncinya tidak ada.

## Mengulang kamus

`untuk` pada kamus mengulang **kunci**-nya:

```satunusa
rapor = {"matematika": 85, "ipa": 90, "seni": 75}
total = 0
untuk mapel dalam rapor:
    cetak(f"{mapel}: {rapor[mapel]}")
    total += rapor[mapel]
cetak(f"Rata-rata: {(total / rapor.panjang()).bulatkan(1)}")
```
```keluaran
matematika: 85
ipa: 90
seni: 75
Rata-rata: 83.3
```

## Pola menghitung

Kamus cocok untuk menghitung berapa kali sesuatu muncul. Cukup `ambil(kata, 0)` untuk mulai dari nol:

```satunusa
kata_kata = "apel jeruk apel pisang jeruk apel".pisah()
hitungan = {}
untuk kata dalam kata_kata:
    hitungan[kata] = hitungan.ambil(kata, 0) + 1
cetak(hitungan)
```
```keluaran
{"apel": 3, "jeruk": 2, "pisang": 1}
```

## Data bersarang: daftar berisi kamus

Kombinasi daftar dan kamus bisa menyimpan data yang rumit, seperti tabel siswa:

```satunusa
siswa = [{"nama": "Budi", "nilai": 80}, {"nama": "Ani", "nilai": 95}]
untuk s dalam siswa:
    nama = s["nama"]
    nilai = s["nilai"]
    cetak(f"{nama}: {nilai}")
```
```keluaran
Budi: 80
Ani: 95
```

## Awas: kesalahan yang sering terjadi

**Mengambil kunci yang tidak ada.**

```satunusa
siswa = {"nama": "Budi"}
cetak(siswa["alamat"])
```
```galat
Kesalahan saat program berjalan [KesalahanKunci] di program.satu, baris 2:
    cetak(siswa["alamat"])
Kunci "alamat" tidak ada di kamus
```

Bila kamu tidak yakin kuncinya ada, periksa dulu dengan `dalam`, atau pakai `ambil("alamat", "tidak diketahui")`.

## Latihan

**Latihan 1.** Buat kamus buku kontak (nama menjadi nomor telepon) berisi 3 orang. Tanyakan nama, lalu cetak nomornya, atau `Tidak ditemukan` bila tidak ada.

**Latihan 2.** Hitung **frekuensi tiap huruf** dalam sebuah kata dan cetak hasilnya.

**Latihan 3.** Buat kamus stok barang (nama barang menjadi jumlah). Kurangi stok saat ada pembelian, dan beri peringatan bila stok tidak cukup.

**Latihan 4.** Buat kamus terjemahan kecil (Indonesia ke Inggris, misalnya 5 kata) dan terjemahkan sebuah kalimat kata demi kata.

**Latihan 5.** Dari daftar nilai `[90, 70, 85, 60, 95, 75]`, hitung berapa siswa yang mendapat A (90 ke atas), B (75 sampai 89), dan C (di bawah 75), simpan di kamus.

**Latihan 6 (tantangan).** Cari kata yang **paling sering muncul** dalam sebuah kalimat.

> **Petunjuk:** untuk Latihan 2, gunakan pola menghitung: `hitungan[huruf] = hitungan.ambil(huruf, 0) + 1`.

## Rangkuman

- Kamus: `{kunci: nilai}`; ambil dengan `kamus[kunci]`, ubah atau tambah dengan `kamus[kunci] = nilai`.
- `untuk k dalam kamus` mengulang kunci; `dalam` memeriksa kunci.
- `ambil(kunci, bawaan)` aman bila kunci mungkin tidak ada; `hapus(kunci)` menghapus.
- Pola menghitung: `hitungan[x] = hitungan.ambil(x, 0) + 1`.

---

Sebelumnya: [Pelajaran 8](08-teks.md) | Berikutnya: [Pelajaran 10: Fungsi](10-fungsi.md)
