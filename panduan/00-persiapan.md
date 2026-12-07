# Persiapan: Menyiapkan Satunusa

**Yang akan kamu lakukan:** memasang Satunusa, menjalankan program pertamamu, dan belajar membaca pesan error.
**Perkiraan waktu:** 20 menit

## Apa itu program?

Program adalah daftar perintah yang dijalankan komputer **satu per satu dari atas ke bawah**. **Satunusa** adalah
bahasa pemrograman yang perintahnya memakai bahasa Indonesia: `cetak`, `jika`, `selama`, `fungsi`, dan seterusnya.
Satunusa dibuat khusus untuk belajar. Kalau nanti kamu pindah ke Python, hampir semua konsep yang kamu pelajari di
sini tetap berlaku (lihat [Lampiran B](lampiran-b-menuju-python.md)).

## Menyiapkan Satunusa

1. Pasang **Python 3.9 atau lebih baru** dari python.org. Cek di terminal:

```bash
python3 --version
```

2. Di folder proyek Satunusa, jalankan perintah ini sekali saja:

```bash
pip install -e .
```

3. Cek bahwa Satunusa sudah terpasang:

```bash
satunusa --versi
```

Kalau perintah `satunusa` tidak dikenali, kamu tetap bisa menjalankan semuanya dengan `python3 -m satunusa` sebagai
gantinya.

## Menjalankan program pertamamu

Buat berkas baru bernama `halo.satu` (ekstensinya **`.satu`**) dan isi dengan satu baris ini:

```satunusa
cetak("Halo, dunia!")
```
```keluaran
Halo, dunia!
```

Jalankan dari terminal, di folder tempat berkas itu berada:

```bash
satunusa halo.satu
```

Selamat, kamu baru saja menulis dan menjalankan program! Di buku ini, kotak **Keluaran** di bawah sebuah program
adalah persis apa yang akan muncul di terminal kamu.

## Dua cara menjalankan Satunusa

| Cara | Perintah | Cocok untuk |
|---|---|---|
| Menjalankan berkas | `satunusa halo.satu` | program yang sudah kamu simpan |
| Mode interaktif | `satunusa` | mencoba satu-dua baris dengan cepat |

Di mode interaktif kamu mengetik satu baris lalu langsung melihat hasilnya. Untuk keluar, ketik `keluar`.

## Editor yang membantu

Kamu bisa menulis program di editor apa saja, tetapi **Visual Studio Code** dengan ekstensi Satunusa (ada di folder
`editor/vscode-satunusa`) sangat membantu pemula. Ia memberi:

- **warna** pada kode supaya mudah dibaca,
- **garis merah** di bawah kesalahan *sebelum* kamu menjalankan program,
- **perbaikan cepat**: klik lampu kuning atau tekan `Ctrl+.` untuk memperbaiki salah ketik,
- **hover**: arahkan kursor ke sebuah kata untuk membaca penjelasannya,
- **autocomplete**: saran saat kamu mengetik.

## Cara membaca pesan error

Pasti kamu akan membuat kesalahan. Itu normal dan **bagian dari belajar**; programmer berpengalaman pun melakukannya
setiap hari. Yang penting adalah belajar membaca pesan error. Coba program ini:

```satunusa
nama = "Budi"
cetak(namma)
```
```galat
Kesalahan saat program berjalan [KesalahanNama] di program.satu, baris 2:
    cetak(namma)
Nama 'namma' belum didefinisikan. Maksud kamu 'nama'?
```

Pesan itu terdiri dari tiga bagian:

1. **Judul:** jenis kesalahan (`KesalahanNama`), nama berkas, dan **nomor baris** tempat masalah ditemukan.
2. **Baris kodenya**, supaya kamu langsung melihat yang mana.
3. **Penjelasan**, sering lengkap dengan saran: `Maksud kamu 'nama'?`

Cara terbaik membacanya: lihat nomor barisnya, baca penjelasannya, lalu bandingkan dengan kodemu. Hampir selalu
jawabannya ada di sana.

## Memeriksa tanpa menjalankan

Perintah `satunusa --periksa` mencari kesalahan **tanpa menjalankan** programmu:

```bash
satunusa --periksa halo.satu
```

Di VS Code, hasil pemeriksaan yang sama muncul otomatis sebagai garis merah.

## Rangkuman

- Program = daftar perintah yang dijalankan dari atas ke bawah.
- Berkas Satunusa berekstensi `.satu`; jalankan dengan `satunusa nama.satu`.
- Pesan error memberi tahu **jenis**, **baris**, dan **penyebab**. Bacalah, jangan takut.

---

Berikutnya: [Pelajaran 1: Halo, Dunia](01-halo-dunia.md)
