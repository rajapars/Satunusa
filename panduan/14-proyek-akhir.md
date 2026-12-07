# Pelajaran 14: Proyek Akhir

**Yang akan kamu lakukan:** membuat satu program utuh yang memakai semua yang sudah kamu pelajari, dari rencana sampai
dipresentasikan.
**Perkiraan waktu:** 2 sampai 4 pertemuan (mengerjakan sendiri atau berpasangan)

## Contoh lengkap: buku nilai siswa

Sebelum memilih proyekmu, pelajari program ini. Ia memakai fungsi, kamus, daftar, `coba`/`tangkap`, `lempar`, dan teks f. Baca
pelan-pelan dan tebak apa yang dilakukan setiap bagian sebelum melihat keluarannya.

```satunusa
fungsi baca_nilai(pesan):
    selama Benar:
        coba:
            nilai = bulat(masukan(pesan))
            jika nilai < 0 atau nilai > 100:
                lempar KesalahanNilai("Nilai harus antara 0 dan 100")
            kembalikan nilai
        tangkap KesalahanNilai sebagai galat:
            cetak("Masukan tidak valid:", galat)

fungsi predikat(nilai):
    jika nilai >= 90:
        kembalikan "A"
    lain jika nilai >= 75:
        kembalikan "B"
    lain jika nilai >= 60:
        kembalikan "C"
    kembalikan "D"

buku = {}
jumlah_siswa = bulat(masukan("Berapa siswa? "))
untuk i dalam rentang(jumlah_siswa):
    nama = masukan(f"Nama siswa {i + 1}: ")
    buku[nama] = baca_nilai(f"Nilai {nama}: ")

cetak("--- Rapor ---")
untuk nama dalam buku:
    cetak(f"{nama}: {buku[nama]} ({predikat(buku[nama])})")

semua = buku.nilai()
cetak(f"Rata-rata: {(semua.jumlah() / semua.panjang()).bulatkan(1)}")
cetak(f"Tertinggi: {maksimum(semua)}, terendah: {minimum(semua)}")
```
```masukan
3
Budi
80
Ani
seratus
150
95
Citra
70
```
```keluaran
Berapa siswa? 3
Nama siswa 1: Budi
Nilai Budi: 80
Nama siswa 2: Ani
Nilai Ani: seratus
Masukan tidak valid: Tidak bisa mengubah "seratus" menjadi bilangan bulat
Nilai Ani: 150
Masukan tidak valid: Nilai harus antara 0 dan 100
Nilai Ani: 95
Nama siswa 3: Citra
Nilai Citra: 70
--- Rapor ---
Budi: 80 (B)
Ani: 95 (A)
Citra: 70 (C)
Rata-rata: 81.7
Tertinggi: 95, terendah: 70
```

Perhatikan beberapa hal:

- `baca_nilai` terus bertanya sampai masukannya sah. Nilai `seratus` ditolak oleh `bulat`, dan `150` ditolak oleh `lempar` buatan kita.
- Setiap fungsi mengerjakan **satu hal**: membaca nilai, menentukan predikat. Program utamanya tinggal menyusun mereka.
- Kamus `buku` menyimpan nama sebagai kunci dan nilai sebagai isinya, sehingga mudah diulang dan dihitung.

## Pilih proyekmu

Pilih salah satu, atau usulkan sendiri kepada gurumu. Semuanya bisa dikerjakan dengan isi Pelajaran 1 sampai 13.

| Proyek | Gagasan | Fitur yang cocok dipakai |
|---|---|---|
| **Tebak angka** | Komputer memilih angka rahasia, pemain menebak dengan petunjuk "terlalu besar/kecil" dan jumlah percobaan dicatat. | `acak`, `selama`, `coba`, berkas untuk rekor |
| **Kasir toko** | Daftar harga barang, pembeli memasukkan barang dan jumlah, program mencetak struk dan total. | kamus, fungsi, teks f, `coba` |
| **Kuis pilihan ganda** | Beberapa pertanyaan dengan pilihan, skor dihitung di akhir, urutan soal diacak. | daftar berisi kamus, `acak.kocok`, fungsi |
| **Daftar tugas** | Menambah, menghapus, dan menandai tugas selesai; daftarnya tersimpan di berkas. | `berkas`, daftar, menu dengan `selama` |
| **Simulasi ATM** | Rekening dengan setor, tarik, dan cek saldo; saldo kurang melempar kesalahan sendiri. | `kelas`, kesalahan buatan sendiri |
| **Perpustakaan mini** | Buku bisa dipinjam dan dikembalikan; setiap buku punya status. | `kelas`, daftar objek, kamus |

Contoh kerangka untuk **Tebak angka** (kode ini belum dijalankan di buku ini karena memakai angka acak dan `masukan`):

```satunusa tidak-dijalankan
impor acak

rahasia = acak.bulat(1, 100)
percobaan = 0
selama Benar:
    coba:
        tebakan = bulat(masukan("Tebakanmu: "))
    tangkap KesalahanNilai:
        cetak("Ketik angka bulat ya.")
        lanjutkan
    percobaan += 1
    jika tebakan < rahasia:
        cetak("Terlalu kecil")
    lain jika tebakan > rahasia:
        cetak("Terlalu besar")
    lain:
        cetak(f"Benar! Kamu butuh {percobaan} percobaan")
        hentikan
```

Ini baru permulaan. Tambahkan batas percobaan, pilihan main lagi, atau rekor terbaik yang disimpan di berkas.

## Tahapan kerja

1. **Rencanakan.** Tulis dengan bahasa sehari-hari apa yang akan dilakukan programmu, dan contoh satu jalannya program dari awal sampai akhir.
2. **Pecah jadi bagian kecil.** Catat fungsi apa saja yang kamu butuhkan dan apa masukan serta hasil tiap fungsi.
3. **Bangun sedikit-sedikit.** Tulis satu fungsi, uji, baru lanjut. Jangan menulis 100 baris sebelum menjalankan apa pun.
4. **Uji dengan masukan yang aneh.** Coba kosong, huruf, angka negatif, angka sangat besar. Tambahkan `coba`/`tangkap` untuk yang bisa terjadi.
5. **Periksa dengan alat.** Jalankan `satunusa --periksa programmu.satu` untuk menemukan kesalahan penulisan.
6. **Rapikan.** Beri nama yang jelas, tambahkan komentar pada bagian yang tidak langsung jelas, hapus kode yang tidak terpakai.
7. **Presentasikan.** Jelaskan tujuan programmu, tunjukkan satu jalannya program, dan ceritakan satu kesalahan yang paling sulit kamu temukan.

## Kalau programmu tidak jalan

Telusuri dengan urutan ini:

1. **Baca pesan errornya dari atas ke bawah.** Pesan menyebut jenis kesalahan, nomor baris, dan sering kali saran perbaikan.
2. **Lihat baris yang disebut**, dan juga baris tepat di atasnya (tanda kurung atau titik dua yang lupa sering menyebabkan error di baris berikutnya).
3. **Cetak nilai variabel** di dekat tempat error dengan `cetak`, lalu bandingkan dengan yang kamu kira.
4. **Kecilkan masalahnya.** Salin bagian yang bermasalah ke berkas baru dan buang yang tidak ada hubungannya.
5. Baru setelah itu, tanya temanmu atau gurumu, sambil membawa pesan error dan programnya. Katakan apa yang sudah kamu coba.

Daftar pesan error beserta penyebab dan cara memperbaikinya ada di [Lampiran C](lampiran-c-pesan-error.md).

## Penilaian

| Aspek | Yang dilihat |
|---|---|
| **Berjalan** | Programnya berjalan dan melakukan yang dijanjikan. |
| **Ketahanan** | Masukan yang salah tidak membuat program rusak; kesalahan ditangani dengan `coba`/`tangkap` atau pemeriksaan. |
| **Struktur** | Dipecah menjadi fungsi (atau kelas) yang masing-masing mengerjakan satu hal. |
| **Keterbacaan** | Nama jelas, komentar seperlunya, indentasi rapi. |
| **Pemahaman** | Kamu bisa menjelaskan cara kerja programmu dan mengubahnya bila diminta. |

## Kalau sudah selesai

Beberapa tantangan lanjutan:

- Tukar programmu dengan temanmu dan coba **membuatnya error**. Perbaiki kelemahan yang ditemukan.
- Tulis ulang bagian yang berulang menjadi fungsi, atau kumpulan fungsi menjadi **modul** sendiri.
- Terjemahkan programmu ke **Python** dengan bantuan [Lampiran B](lampiran-b-menuju-python.md).

## Rangkuman

Kamu sudah mempelajari urutan lengkap: mencetak, variabel, berhitung, masukan, keputusan, perulangan, daftar, teks, kamus,
fungsi, penanganan kesalahan, modul dan berkas, hingga kelas dan objek. Ini fondasi yang sama dengan yang dipakai
bahasa pemrograman lain, jadi langkah berikutnya, termasuk belajar Python, akan terasa jauh lebih mudah.

---

Sebelumnya: [Pelajaran 13](13-kelas-dan-objek.md) | Lampiran: [A. Referensi](lampiran-a-referensi.md), [B. Menuju Python](lampiran-b-menuju-python.md), [C. Pesan Error](lampiran-c-pesan-error.md)
