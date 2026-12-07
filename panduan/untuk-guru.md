# Panduan untuk Guru

Dokumen ini membantu Anda memakai panduan belajar Satunusa di kelas.

## Gambaran

Panduan terdiri atas persiapan, 14 pelajaran, dan 3 lampiran. Jumlah waktu bab-bab (di luar proyek akhir) sekitar
**12.2 jam pelajaran** bila dikerjakan sesuai perkiraan; kelas dengan siswa yang baru mengenal komputer biasanya perlu
lebih lama pada Pelajaran 6 (perulangan), 7 (daftar), dan 10 (fungsi). Struktur setiap bab sama:

1. tujuan dan perkiraan waktu,
2. penjelasan dengan contoh yang **sudah dijalankan** (keluarannya tampil persis seperti di layar siswa),
3. bagian **Awas: kesalahan yang sering terjadi** berisi pesan error sungguhan,
4. latihan bertingkat (yang terakhir biasanya tantangan),
5. rangkuman dan tautan ke bab berikutnya.

## Rencana pertemuan

| Bab | Perkiraan waktu |
|---|---|
| [0. Persiapan](00-persiapan.md) | 20 menit |
| [1. Halo, Dunia](01-halo-dunia.md) | 30 menit |
| [2. Variabel dan Jenis Nilai](02-variabel-dan-jenis-nilai.md) | 40 menit |
| [3. Berhitung dan Teks f](03-berhitung-dan-teks-f.md) | 45 menit |
| [4. Masukan dari Pengguna](04-masukan-dari-pengguna.md) | 40 menit |
| [5. Mengambil Keputusan](05-mengambil-keputusan.md) | 50 menit |
| [6. Perulangan](06-perulangan.md) | 60 menit |
| [7. Daftar](07-daftar.md) | 60 menit |
| [8. Teks](08-teks.md) | 50 menit |
| [9. Kamus](09-kamus.md) | 50 menit |
| [10. Fungsi](10-fungsi.md) | 70 menit |
| [11. Menangani Kesalahan](11-kesalahan.md) | 70 menit |
| [12. Modul dan Berkas](12-modul-dan-berkas.md) | 70 menit |
| [13. Kelas dan Objek](13-kelas-dan-objek.md) | 80 menit |
| [14. Proyek Akhir](14-proyek-akhir.md) | 2 sampai 4 pertemuan |

Pertemuan 1 cukup untuk Persiapan dan Pelajaran 1. Pelajaran 2 dan 3 bisa digabung bila kelasnya cepat.

## Persiapan sebelum mengajar

- **Coba sendiri di komputer yang akan dipakai siswa.** Panduan memerlukan Python 3.9 atau lebih baru dan perintah
  `satunusa` (atau `python3 -m satunusa`). Bab Persiapan menjelaskan langkahnya; sebaiknya Anda menjalankannya sekali dari awal.
- **Editor.** Siswa bisa memakai editor teks apa pun. Berkas ekstensi VS Code (`satunusa-0.3.0.vsix`, di folder `editor/`)
  menambahkan pewarnaan, deteksi kesalahan, saran perbaikan, hover, dan autocomplete. Catatan jujur: pembuat ekstensi
  telah menguji logikanya dengan protokol sungguhan, tetapi belum pernah menjalankannya di VS Code asli; coba di satu
  komputer lebih dulu sebelum dipasang ke seluruh kelas.
- **Siapkan folder kerja** per siswa, dan biasakan menyimpan berkas dengan akhiran `.satu`.

## Pola mengajar yang disarankan

- **Tebak dulu, jalankan kemudian.** Sebelum menjalankan sebuah contoh, minta siswa menebak keluarannya. Selisih antara tebakan dan hasil
  adalah tempat belajar terjadi.
- **Ketik sendiri, jangan salin.** Mengetik melatih mata menangkap detail seperti titik dua dan indentasi.
- **Ajarkan membaca pesan error sejak hari pertama.** Pesan Satunusa dalam bahasa Indonesia dan sering menyertakan saran;
  biasakan siswa membacanya dulu sebelum bertanya. [Lampiran C](lampiran-c-pesan-error.md) adalah teman sehari-hari.
- **Rusak-kan dengan sengaja.** Setelah sebuah program jalan, minta siswa mengubah satu hal agar program error, lalu membaca
  pesannya. Siswa yang sudah pernah melihat pesan itu tidak panik ketika mendapatkannya sendiri.
- **Pemrograman berpasangan.** Satu menulis, satu membaca dan bertanya; tukar peran tiap beberapa menit.
- **Kecilkan langkah.** Terutama pada perulangan dan fungsi, tuliskan nilai variabel di papan pada tiap putaran.

## Miskonsepsi yang sering muncul

| Bab | Miskonsepsi | Cara menanganinya |
|---|---|---|
| 2 | `=` dibaca "sama dengan" seperti di matematika. | Bacalah "diisi dengan"; tunjukkan `x = x + 1`. |
| 3 | `10 / 4` dikira `2`. | Bedakan `/` (desimal) dengan `//` (pembagian bulat) lewat contoh. |
| 4 | `masukan("...") + 1` error karena hasilnya teks. | Tegaskan: **masukan selalu teks**, ubah dengan `bulat` atau `desimal`. |
| 5 | `jika x = 5` dan `jika x == 5` dianggap sama. | Tunjukkan pesan errornya, lalu bahas beda mengisi dan membandingkan. |
| 6 | `rentang(1, 5)` dikira ikut mencetak 5. | Gambar garis bilangan; angka akhir **tidak** termasuk. |
| 7 | `b = a` dikira membuat salinan daftar. | Peragakan perubahan di `b` yang tampil di `a`, lalu perkenalkan `salin()`. |
| 8 | Teks bisa diubah per huruf. | Tunjukkan error `kata[0] = "H"`; teks hanya bisa dibangun ulang. |
| 10 | `cetak` di dalam fungsi dikira sama dengan `kembalikan`. | Simpan hasil fungsi di variabel dan perlihatkan perbedaannya (`Kosong`). |
| 10 | Variabel di dalam fungsi dikira mengubah yang di luar. | Pakai contoh `x = 10` pada bab 10; baru kenalkan `global`. |
| 13 | Lupa `diri` di method atau di `diri.atribut`. | Pesan error sudah menjelaskannya; bacakan bersama. |

## Penilaian

- **Latihan tiap bab** cukup dinilai dengan melihat apakah program berjalan dan menjawab soal. Kunci jawaban tidak
  disertakan karena sering ada banyak cara yang benar; bandingkan beberapa jawaban siswa di depan kelas.
- **Proyek akhir** (Pelajaran 14) memiliki rubrik pada bab itu: berjalan, ketahanan, struktur, keterbacaan, pemahaman.
- **Menilai pemahaman**, bukan hanya hasil: minta siswa menjelaskan satu baris program, atau mengubah programnya untuk
  syarat baru, dan perhatikan apakah ia bisa melakukannya tanpa menyalin.

## Hal yang perlu Anda ketahui tentang Satunusa

Satunusa adalah bahasa pengajaran, bukan pengganti Python. Beberapa fitur Python **sengaja atau belum** ada: parameter
bawaan dan argumen bernama, tuple, `lambda`, komprehensi, potongan (`data[1:3]`), penugasan ganda, serta opsi `end`/`sep` pada
`cetak`. Daftar lengkap dan padanannya ada di [Lampiran B](lampiran-b-menuju-python.md). Bila siswa bertanya "bagaimana
caranya ...?" untuk fitur yang tidak ada, itu kesempatan baik untuk menyelesaikannya dengan cara dasar (misalnya perulangan
sebagai pengganti potongan), dan nanti membandingkannya dengan Python.

Pesan error dan seluruh keluaran contoh di buku ini dibuat oleh program Satunusa yang sama dengan yang dipakai siswa, sehingga
bila pembaruan bahasa mengubah pesan, jalankan `python panduan/alat_panduan.py periksa` untuk melihat bagian yang perlu disegarkan.

---

Kembali ke [daftar pelajaran](README.md)
