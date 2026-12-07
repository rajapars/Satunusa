# Pelajaran 12: Modul dan Berkas

**Yang akan kamu pelajari:** memakai pustaka bawaan (`matematika`, `acak`, `waktu`, `berkas`), membaca dan menulis
berkas, serta membagi programmu ke dalam modul sendiri.
**Perkiraan waktu:** 70 menit

## Modul: kumpulan fungsi siap pakai

**Modul** adalah kumpulan fungsi dan nilai yang bisa kamu pakai dengan `impor`. Setelah diimpor, isinya diakses dengan
tanda titik: `modul.nama`.

## `matematika`

```satunusa
impor matematika

cetak(matematika.akar(16))
cetak(matematika.pi.bulatkan(4))
cetak(matematika.lantai(2.7), matematika.langit(2.1))
cetak(matematika.fpb(12, 18), matematika.kpk(4, 6))
cetak(matematika.faktorial(5))
```
```keluaran
4.0
3.1416
2 3
6 12
120
```

`lantai` membulatkan ke bawah, `langit` ke atas, `fpb` adalah faktor persekutuan terbesar, dan `kpk` kelipatan
persekutuan terkecil. Ada juga `sin`, `cos`, `tan`, `log`, dan konstanta `e`.

## Mengambil sebagian saja, atau memberi nama lain

```satunusa
dari matematika impor akar, faktorial
impor matematika sebagai mat

cetak(akar(25), faktorial(5), mat.pi.bulatkan(2))
```
```keluaran
5.0 120 3.14
```

`dari modul impor nama` membuat `nama` bisa dipakai tanpa awalan; `sebagai` memberi nama lain yang lebih pendek.

## `acak`

Modul `acak` menghasilkan angka dan pilihan acak. Hasilnya **berbeda tiap kali dijalankan**, jadi di bawah ini yang
dicetak hanyalah pemeriksaan bahwa hasilnya wajar:

```satunusa
impor acak

dadu = acak.bulat(1, 6)
jika dadu >= 1 dan dadu <= 6:
    cetak("Dadu valid")
```
```keluaran
Dadu valid
```

Contoh lain (hasilnya bervariasi, kodenya tidak dijalankan di buku ini):

```satunusa tidak-dijalankan
impor acak

buah = ["apel", "jeruk", "mangga"]
cetak(acak.pilih(buah))
acak.kocok(buah)
cetak(acak.pecahan())
```

## `waktu`

Menghitung selisih hari dan mengetahui nama hari dari sebuah tanggal (format `"TTTT-BB-HH"`):

```satunusa
impor waktu

cetak(waktu.selisih_hari("2026-01-01", "2026-12-25"))
cetak(waktu.nama_hari("2026-08-17"))
```
```keluaran
358
Senin
```

Fungsi lain bergantung pada jam komputermu, sehingga hasilnya selalu berubah:

```satunusa tidak-dijalankan
impor waktu

sekarang = waktu.sekarang()
cetak(f"Hari ini {sekarang["nama_hari"]}, {sekarang["hari"]} {sekarang["nama_bulan"]}")
cetak(waktu.tanggal(), waktu.jam())
waktu.tidur(2)
```

## `berkas`: menyimpan data di komputer

Variabel hilang saat program selesai. Berkas menyimpan data **permanen**. Modul `berkas` bekerja dengan berkas teks
di folder tempat kamu menjalankan program:

```satunusa
impor berkas

berkas.tulis("catatan.txt", "baris satu\n")
berkas.tambah("catatan.txt", "baris dua\n")
untuk baris dalam berkas.baca_baris("catatan.txt"):
    cetak("-", baris)
cetak(berkas.ada("catatan.txt"))
berkas.hapus("catatan.txt")
cetak(berkas.ada("catatan.txt"))
```
```keluaran
- baris satu
- baris dua
Benar
Salah
```

`tulis` menimpa isi lama, `tambah` menambah di akhir, `baca` mengambil seluruh isi sebagai satu teks, dan `baca_baris`
mengambilnya sebagai daftar baris. Hati-hati: `hapus` menghapus berkas **sungguhan** di komputermu.

## Membuat modulmu sendiri

Setiap berkas `.satu` otomatis bisa diimpor oleh berkas lain di folder yang sama. Misalnya, berkas `bentuk.satu`:

```satunusa berkas:bentuk.satu
PI = 3.14

fungsi luas_lingkaran(jari_jari):
    kembalikan (PI * jari_jari * jari_jari).bulatkan(2)

fungsi luas_persegi(sisi):
    kembalikan sisi * sisi
```

Lalu di berkas `utama.satu` (di folder yang sama):

```satunusa
impor bentuk

cetak(bentuk.luas_persegi(5))
cetak(bentuk.luas_lingkaran(10))
cetak(bentuk.PI)
```
```keluaran
25
314.0
3.14
```

Modul hanya dijalankan **sekali**, walau diimpor berkali-kali. Memecah program menjadi modul membuat kodenya rapi,
dan fungsi yang sudah kamu tulis bisa dipakai ulang di program lain.

## Awas: kesalahan yang sering terjadi

**1. Nama modul salah ketik** (Satunusa mencari berkas di folder yang sama dan memberi saran):

```satunusa
impor bentk
```
```galat
Kesalahan saat program berjalan [KesalahanModul] di program.satu, baris 1:
    impor bentk
Modul 'bentk' tidak ditemukan. Maksud kamu 'bentuk'? File 'bentk.satu' dicari di: /home/siswa/proyek
```

**2. Nama yang tidak ada di dalam modul:**

```satunusa
dari matematika impor akr
```
```galat
Kesalahan saat program berjalan [KesalahanModul] di program.satu, baris 1:
    dari matematika impor akr
Modul 'matematika' tidak punya 'akr'. Maksud kamu 'akar'?
```

**3. Berkas yang tidak ada:**

```satunusa
impor berkas
cetak(berkas.baca("tidak_ada.txt"))
```
```galat
Kesalahan saat program berjalan [KesalahanBerkas] di program.satu, baris 2:
    cetak(berkas.baca("tidak_ada.txt"))
Berkas atau folder "tidak_ada.txt" tidak ditemukan
```

## Latihan

**Latihan 1.** Buat program catatan harian: tanyakan satu kalimat lalu **tambahkan** ke berkas `harian.txt`. Setiap dijalankan, cetak semua isi catatan.

**Latihan 2.** Buat modul `utilitas.satu` berisi fungsi `rata_rata(daftar)` dan `terbesar(daftar)`, lalu impor dan pakai dari program lain.

**Latihan 3.** Tanyakan tanggal lahirmu (`"TTTT-BB-HH"`) dan cetak hari apa kamu lahir serta sudah berapa hari kamu hidup sampai `2026-12-31`.

**Latihan 4.** Simulasikan melempar dua dadu 10 kali dengan `acak`, dan cetak jumlah mata dadu tiap lemparan.

**Latihan 5.** Hitung luas lingkaran dengan `matematika.pi`, dan bandingkan dengan memakai 3.14.

**Latihan 6.** Simpan daftar nilai ke berkas (satu nilai per baris), lalu baca lagi dan hitung rata-ratanya.

**Latihan 7 (tantangan).** Buat permainan kuis 3 pertanyaan yang urutan pertanyaannya diacak.

> **Petunjuk:** untuk Latihan 6, `berkas.baca_baris` menghasilkan **teks**; ubah dengan `bulat` atau `desimal` sebelum menghitung. Tangkap `KesalahanBerkas` bila berkasnya belum ada.

## Rangkuman

- `impor modul` lalu `modul.nama`; `dari modul impor nama` dan `sebagai` untuk memendekkan.
- Modul bawaan: `matematika`, `acak`, `waktu`, `berkas`.
- `berkas.tulis`, `tambah`, `baca`, `baca_baris`, `ada`, `hapus` untuk menyimpan data permanen.
- Setiap berkas `.satu` adalah modul yang bisa diimpor dari folder yang sama.

---

Sebelumnya: [Pelajaran 11](11-kesalahan.md) | Berikutnya: [Pelajaran 13: Kelas dan Objek](13-kelas-dan-objek.md)
