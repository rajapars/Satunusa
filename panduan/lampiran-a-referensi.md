# Lampiran A: Referensi Cepat

Lampiran ini **dibuat otomatis** dari dokumentasi yang sama dengan hover dan autocomplete di editor, jadi isinya selalu
cocok dengan bahasanya. Notasi: `b?` berarti `b` boleh dihilangkan, dan `nilai...` berarti jumlahnya bebas.
Untuk penjelasan dengan contoh, buka pelajaran yang bersangkutan.


## Kata kunci

| Kata kunci | Fungsinya |
|---|---|
| `jika` | Menjalankan blok hanya bila kondisinya `Benar`. `lain jika` dan `lain` bersifat opsional. Satu perintah boleh ditulis di baris yang sama: `jika x > 5: cetak("besar")`. |
| `lain` | Blok yang dijalankan bila semua kondisi `jika` / `lain jika` sebelumnya salah. `lain jika kondisi:` menambahkan kondisi lain. |
| `selama` | Mengulang blok selama kondisinya `Benar`. `hentikan` untuk keluar, `lanjutkan` untuk melompat ke putaran berikutnya. |
| `untuk` | Mengulang blok untuk setiap unsur daftar, huruf teks, atau kunci kamus. `rentang(n)` menghasilkan angka 0 sampai n-1. |
| `dalam` | Dipakai di perulangan `untuk`, dan sebagai operator keanggotaan: `x dalam daftar` bernilai `Benar` bila x ada di dalam daftar, teks, atau kamus (kunci). |
| `hentikan` | Keluar dari perulangan `selama` atau `untuk` yang sedang berjalan. |
| `lanjutkan` | Melompat ke putaran berikutnya pada perulangan yang sedang berjalan. |
| `lewati` | Tidak melakukan apa-apa. Dipakai untuk mengisi blok yang sengaja dikosongkan. |
| `fungsi` | Mendefinisikan fungsi. Di dalam kelas, parameter pertama (biasanya `diri`) menerima objeknya. Variabel yang diisi di dalam fungsi bersifat lokal. |
| `kembalikan` | Mengakhiri fungsi dan mengembalikan nilai. Tanpa nilai, hasilnya `Kosong`. |
| `global` | Di dalam fungsi, membuat pengisian `nama` mengubah variabel tingkat atas (bukan membuat variabel lokal). Tulis di awal fungsi. |
| `nonlocal` | Di dalam fungsi bersarang, membuat pengisian `nama` mengubah variabel milik fungsi pembungkus. Tulis di awal fungsi. |
| `impor` | Memuat modul bawaan (`matematika`, `acak`, `waktu`, `berkas`) atau berkas `.satu` di folder yang sama. Akses isinya dengan `modul.nama`. |
| `dari` | Mengambil nama tertentu dari modul agar bisa dipakai langsung tanpa awalan modul. |
| `sebagai` | Memberi nama lain pada `impor`, atau menyimpan kesalahan yang tertangkap di `tangkap`. |
| `coba` | Menjalankan blok dan menangkap kesalahan yang terjadi saat program berjalan. Harus diikuti `tangkap` atau `akhirnya`. |
| `tangkap` | Blok yang dijalankan bila `coba` mengalami kesalahan dengan jenis tersebut. Tanpa jenis, menangkap semua kesalahan dan harus yang terakhir. `galat.pesan`, `galat.jenis`, dan `galat.baris` berisi rinciannya. |
| `akhirnya` | Blok yang selalu dijalankan setelah `coba`, ada kesalahan atau tidak, bahkan saat keluar lewat `kembalikan`, `hentikan`, atau `lanjutkan`. |
| `lempar` | Membuat kesalahan sendiri. Tanpa nilai (hanya di dalam `tangkap`), melempar ulang kesalahan yang sedang ditangani. |
| `dan` | Benar bila kedua sisi benar. Sisi kanan tidak dihitung bila sisi kiri sudah salah. |
| `atau` | Benar bila salah satu sisi benar. Sisi kanan tidak dihitung bila sisi kiri sudah benar. |
| `bukan` | Membalik kebenaran: `bukan Benar` adalah `Salah`. |
| `Benar` | Nilai logika benar. |
| `Salah` | Nilai logika salah. |
| `Kosong` | Nilai "tidak ada": hasil fungsi tanpa `kembalikan`, atau nilai yang belum ada. |
| `kelas` | Mendefinisikan kelas. Method `awal` dipanggil saat objek dibuat. `kelas` hanya dianggap kata kunci di awal `kelas Nama`, jadi `kelas = 10` tetap variabel biasa. |

## Fungsi bawaan

| Tanda | Fungsinya |
|---|---|
| `cetak(nilai...)` | Mencetak nilai-nilai yang dipisah spasi, lalu pindah baris. |
| `masukan(pesan?)` | Menampilkan pesan lalu membaca satu baris ketikan pengguna sebagai teks. Pakai `bulat(...)` atau `desimal(...)` untuk mengubahnya menjadi angka. |
| `rentang(akhir) atau rentang(awal, akhir, langkah?)` | Membuat daftar bilangan bulat: `rentang(3)` adalah `[0, 1, 2]`, `rentang(1, 4)` adalah `[1, 2, 3]`, dan `rentang(0, 10, 2)` melompat dua-dua. |
| `teks(nilai)` | Mengubah nilai apa pun menjadi teks: `teks(5)` adalah `"5"`. |
| `bulat(nilai)` | Mengubah teks atau angka menjadi bilangan bulat: `bulat("12")` adalah 12, `bulat(3.9)` adalah 3. Gagal dengan `KesalahanNilai` bila tidak bisa diubah. |
| `desimal(nilai)` | Mengubah teks atau angka menjadi bilangan desimal: `desimal("2.5")` adalah 2.5. Gagal dengan `KesalahanNilai` bila tidak bisa diubah. |
| `maksimum(a, b...)` | Nilai terbesar dari argumen, atau dari satu daftar: `maksimum([3, 9, 4])`. |
| `minimum(a, b...)` | Nilai terkecil dari argumen, atau dari satu daftar. |
| `jenis(nilai)` | Nama jenis nilai: `angka`, `teks`, `daftar`, `kamus`, `Benar/Salah`, `Kosong`, `fungsi`, `modul`, `kelas`, atau nama kelas bila nilainya objek. |
| `adalah(objek, jenis)` | Memeriksa jenis: `adalah(k, Hewan)` benar bila `k` objek `Hewan` (termasuk turunannya). `adalah(5, "angka")` membandingkan dengan nama jenis. |

## Method daftar

| Tanda | Fungsinya |
|---|---|
| `.panjang()` | Jumlah unsur dalam daftar. |
| `.tambah(nilai)` | Menambahkan nilai di akhir daftar. Daftar itu sendiri yang berubah. |
| `.sisipkan(indeks, nilai)` | Menyisipkan nilai pada posisi indeks. |
| `.hapus(nilai)` | Menghapus kemunculan pertama nilai. Gagal (`KesalahanNilai`) bila tidak ada. |
| `.ambil(indeks?)` | Mengambil sekaligus menghapus unsur pada indeks (bawaan: yang terakhir), lalu mengembalikannya. |
| `.urutkan()` | Mengurutkan daftar itu sendiri dari kecil ke besar. Hasilnya `Kosong`. |
| `.terurut()` | Daftar baru yang sudah terurut; daftar asli tidak berubah. |
| `.balik()` | Membalik urutan daftar itu sendiri. |
| `.jumlah()` | Jumlah semua unsur (harus angka semua). |
| `.posisi(nilai)` | Indeks kemunculan pertama nilai. Gagal (`KesalahanNilai`) bila tidak ada. |
| `.hitung(nilai)` | Berapa kali nilai muncul di daftar. |
| `.salin()` | Salinan daftar. |

## Method teks

| Tanda | Fungsinya |
|---|---|
| `.panjang()` | Jumlah huruf dalam teks. |
| `.huruf_besar()` | Teks baru dengan semua huruf kapital. |
| `.huruf_kecil()` | Teks baru dengan semua huruf kecil. |
| `.hapus_spasi()` | Teks baru tanpa spasi di awal dan akhir. |
| `.pisah(pemisah?)` | Memecah teks menjadi daftar. Tanpa pemisah: memecah di spasi (spasi berurutan dihitung satu). |
| `.gabung(daftar)` | Menggabungkan daftar teks dengan teks ini sebagai pemisah: `", ".gabung(["a", "b"])` adalah `"a, b"`. |
| `.ganti(lama, baru)` | Teks baru dengan setiap `lama` diganti `baru`. |
| `.mulai_dengan(awalan)` | `Benar` bila teks diawali `awalan`. |
| `.akhir_dengan(akhiran)` | `Benar` bila teks diakhiri `akhiran`. |
| `.hitung(bagian)` | Berapa kali `bagian` muncul di teks. |

## Method kamus

| Tanda | Fungsinya |
|---|---|
| `.panjang()` | Jumlah pasangan kunci-nilai. |
| `.kunci()` | Daftar semua kunci. |
| `.nilai()` | Daftar semua nilai. |
| `.ambil(kunci, bawaan?)` | Nilai untuk kunci, atau `bawaan` (bawaan: `Kosong`) bila kuncinya tidak ada. |
| `.hapus(kunci)` | Menghapus kunci dan mengembalikan nilainya. Gagal (`KesalahanKunci`) bila tidak ada. |

## Method angka (bulat dan desimal)

| Tanda | Fungsinya |
|---|---|
| `.mutlak()` | Nilai mutlak: `(-5).mutlak()` adalah 5. |
| `.bulatkan(digit?)` | Membulatkan ke bilangan bulat, atau ke sejumlah digit desimal: `3.14159.bulatkan(2)` adalah 3.14. |

## Modul `matematika`

Fungsi dan konstanta matematika.

| Tanda | Fungsinya |
|---|---|
| `matematika.pi` | Nilai π (3.14159...). |
| `matematika.e` | Bilangan Euler (2.71828...). |
| `matematika.akar(x)` | Akar kuadrat. Gagal (`KesalahanNilai`) untuk angka negatif. |
| `matematika.lantai(x)` | Pembulatan ke bawah: `lantai(2.7)` adalah 2. |
| `matematika.langit(x)` | Pembulatan ke atas: `langit(2.1)` adalah 3. |
| `matematika.sin(x)` | Sinus (x dalam radian). |
| `matematika.cos(x)` | Kosinus (x dalam radian). |
| `matematika.tan(x)` | Tangen (x dalam radian). |
| `matematika.log(x, basis?)` | Logaritma natural, atau berbasis `basis` bila diberikan. x harus positif. |
| `matematika.faktorial(n)` | n! untuk bilangan bulat tidak negatif (maksimal 5000). |
| `matematika.fpb(a, b)` | Faktor persekutuan terbesar dua bilangan bulat. |
| `matematika.kpk(a, b)` | Kelipatan persekutuan terkecil dua bilangan bulat. |

## Modul `acak`

Bilangan dan pilihan acak.

| Tanda | Fungsinya |
|---|---|
| `acak.bulat(a, b)` | Bilangan bulat acak dari a sampai b (keduanya ikut). |
| `acak.pecahan()` | Bilangan desimal acak antara 0 dan 1. |
| `acak.pilih(x)` | Satu unsur acak dari daftar, atau satu huruf acak dari teks. |
| `acak.kocok(daftar)` | Mengacak urutan daftar itu sendiri. |
| `acak.benih(n)` | Menetapkan benih supaya urutan acak bisa diulang persis. |

## Modul `waktu`

Tanggal, jam, dan jeda.

| Tanda | Fungsinya |
|---|---|
| `waktu.sekarang()` | Kamus berisi `tahun`, `bulan`, `hari`, `jam`, `menit`, `detik`, `nama_hari`, `nama_bulan`. |
| `waktu.tanggal()` | Tanggal hari ini sebagai teks `"TTTT-BB-HH"`. |
| `waktu.jam()` | Jam sekarang sebagai teks `"JJ:MM:DD"`. |
| `waktu.stempel()` | Detik sejak 1970 (desimal), berguna untuk mengukur lama proses. |
| `waktu.tidur(detik)` | Menunggu sejumlah detik (0 sampai 3600). |
| `waktu.selisih_hari(awal, akhir)` | Jumlah hari dari tanggal `awal` ke `akhir` (teks `"TTTT-BB-HH"`); negatif bila mundur. |
| `waktu.nama_hari(tanggal)` | Nama hari (`Senin` sampai `Minggu`) untuk tanggal `"TTTT-BB-HH"`. |

## Modul `berkas`

Membaca dan menulis berkas teks (UTF-8) dari folder kerja.

| Tanda | Fungsinya |
|---|---|
| `berkas.baca(nama)` | Seluruh isi berkas sebagai teks. Gagal dengan `KesalahanBerkas` bila tidak ada. |
| `berkas.baca_baris(nama)` | Isi berkas sebagai daftar baris (tanpa tanda baris baru). |
| `berkas.tulis(nama, isi)` | Menulis `isi` ke berkas (menimpa isi lama). |
| `berkas.tambah(nama, isi)` | Menambahkan `isi` di akhir berkas (dibuat bila belum ada). |
| `berkas.ada(nama)` | `Benar` bila berkas atau folder itu ada. |
| `berkas.hapus(nama)` | Menghapus berkas. |
| `berkas.daftar(folder?)` | Daftar nama isi folder (bawaan: folder kerja), terurut. |

## Method khusus untuk kelas

Tulis method dengan nama ini di dalam `kelas` untuk mengatur perilaku objekmu (lihat Pelajaran 13).

| Tanda | Fungsinya |
|---|---|
| `awal(diri, ...)` | Dipanggil saat objek dibuat: `Kelas(argumen)`. Pada kelas kesalahan, `Kesalahan.awal(diri, pesan)` mengisi pesannya. |
| `ke_teks(diri)` | Menentukan tampilan objek di `cetak`, teks f, dan daftar. Harus mengembalikan teks. |
| `sama(diri, lawan)` | Mengatur `a == b` (dan `a != b`). Juga dipakai `dalam`, `posisi`, dan `hapus` pada daftar. |
| `negatif(diri)` | Mengatur `-objek`. |
| `berisi(diri, nilai)` | Mengatur `nilai dalam objek`. |
| `ambil_item(diri, kunci)` | Mengatur `objek[kunci]`. |
| `isi_item(diri, kunci, nilai)` | Mengatur `objek[kunci] = nilai`. |
| `iterasi(diri)` | Mengatur `untuk x dalam objek`. Harus mengembalikan daftar, teks, atau kamus. |
| `tambah(diri, lawan)` | Mengatur `objek + lawan`. |
| `tambah_kanan(diri, lawan)` | Mengatur `lawan + objek` ketika `lawan` bukan objek yang punya `tambah` (misalnya `2 + objek`). |
| `kurang(diri, lawan)` | Mengatur `objek - lawan`. |
| `kurang_kanan(diri, lawan)` | Mengatur `lawan - objek` ketika `lawan` bukan objek yang punya `kurang` (misalnya `2 - objek`). |
| `kali(diri, lawan)` | Mengatur `objek * lawan`. |
| `kali_kanan(diri, lawan)` | Mengatur `lawan * objek` ketika `lawan` bukan objek yang punya `kali` (misalnya `2 * objek`). |
| `bagi(diri, lawan)` | Mengatur `objek / lawan`. |
| `bagi_kanan(diri, lawan)` | Mengatur `lawan / objek` ketika `lawan` bukan objek yang punya `bagi` (misalnya `2 / objek`). |
| `bagi_bulat(diri, lawan)` | Mengatur `objek // lawan`. |
| `bagi_bulat_kanan(diri, lawan)` | Mengatur `lawan // objek` ketika `lawan` bukan objek yang punya `bagi_bulat` (misalnya `2 // objek`). |
| `sisa(diri, lawan)` | Mengatur `objek % lawan`. |
| `sisa_kanan(diri, lawan)` | Mengatur `lawan % objek` ketika `lawan` bukan objek yang punya `sisa` (misalnya `2 % objek`). |
| `pangkat(diri, lawan)` | Mengatur `objek ** lawan`. |
| `pangkat_kanan(diri, lawan)` | Mengatur `lawan ** objek` ketika `lawan` bukan objek yang punya `pangkat` (misalnya `2 ** objek`). |
| `lebih_kecil(diri, lawan)` | Mengatur `objek < lawan`. Bila `<` tidak ditulis, `lawan > objek` dicoba. |
| `lebih_besar(diri, lawan)` | Mengatur `objek > lawan`. Bila `>` tidak ditulis, `lawan < objek` dicoba. |
| `kecil_sama(diri, lawan)` | Mengatur `objek <= lawan`. Bila `<=` tidak ditulis, `lawan >= objek` dicoba. |
| `besar_sama(diri, lawan)` | Mengatur `objek >= lawan`. Bila `>=` tidak ditulis, `lawan <= objek` dicoba. |

## Jenis kesalahan

Contoh dan cara memperbaikinya ada di [Lampiran C](lampiran-c-pesan-error.md).

| Jenis | Artinya |
|---|---|
| `Kesalahan` | Semua jenis kesalahan (induk dari yang lain). |
| `KesalahanNol` | Pembagian dengan nol. |
| `KesalahanTipe` | Jenis nilai tidak cocok (misalnya teks + angka) atau argumen salah. |
| `KesalahanNilai` | Nilai tidak masuk akal (misalnya bulat("abc"), akar(-1)). |
| `KesalahanNama` | Nama variabel, method, atau isi modul tidak ditemukan. |
| `KesalahanIndeks` | Indeks di luar jangkauan. |
| `KesalahanKunci` | Kunci tidak ada di kamus. |
| `KesalahanModul` | Modul tidak ditemukan atau tidak bisa diimpor. |
| `KesalahanBerkas` | Berkas atau folder tidak ditemukan / tidak bisa diakses. |
| `KesalahanRekursi` | Pemanggilan fungsi bersarang terlalu dalam. |
| `KesalahanMasukan` | Masukan dari pengguna sudah habis. |

---

Kembali ke [daftar pelajaran](README.md)
