# Lampiran C: Memahami Pesan Error

Pesan error bukan hukuman; ia petunjuk. Setiap pesan Satunusa menyebut **jenis** kesalahan, **tempatnya** (berkas dan baris), baris
programnya, dan sering kali **saran** perbaikan. Ada dua golongan besar:

- **Kesalahan penulisan (sintaks)** ditemukan *sebelum* program berjalan, jadi tidak ada satu pun baris yang dijalankan.
- **Kesalahan saat program berjalan** terjadi di tengah program, jadi keluaran sebelumnya masih tampil. Jenis yang ini bisa ditangani dengan `coba` dan `tangkap`.

Semua contoh di bawah dijalankan sungguhan, dan pesannya persis seperti yang akan kamu lihat.

## Kesalahan penulisan (sintaks)

**Titik dua yang lupa.** Hampir semua baris yang membuka blok (`jika`, `selama`, `untuk`, `fungsi`, `kelas`, `coba`, ...) harus berakhir dengan `:`.

```satunusa
jika 1 > 0
    cetak("a")
```
```galat
Kesalahan penulisan (sintaks) di program.satu, baris 1:
    jika 1 > 0
              ^
Kamu lupa menulis ':' di akhir baris 'jika' (ditemukan akhir baris)
```

**Teks yang tidak ditutup.**

```satunusa
cetak("halo)
```
```galat
Kesalahan penulisan (sintaks) di program.satu, baris 1:
    cetak("halo)
          ^
Teks diawali " tetapi tidak ditutup dengan "
```

**Indentasi hilang.** Isi blok harus menjorok ke dalam.

```satunusa
jika Benar:
cetak("a")
```
```galat
Kesalahan penulisan (sintaks) di program.satu, baris 2:
    cetak("a")
    ^
Isi blok 'jika' harus diindentasi (menjorok ke dalam). Pakai 'lewati' jika memang sengaja dikosongkan
```

**Memakai `=` untuk membandingkan.** `=` mengisi variabel, `==` membandingkan.

```satunusa
x = 5
jika x = 5:
    cetak("lima")
```
```galat
Kesalahan penulisan (sintaks) di program.satu, baris 2:
    jika x = 5:
           ^
Untuk membandingkan nilai di 'jika' gunakan '==' (tanda '=' dipakai untuk mengisi variabel)
```

**`lain` tanpa `jika`.**

```satunusa
cetak("a")
lain:
    cetak("b")
```
```galat
Kesalahan penulisan (sintaks) di program.satu, baris 2:
    lain:
    ^
'lain' harus berada tepat setelah blok 'jika' dengan indentasi yang sama
```

## Kesalahan saat program berjalan

**`KesalahanNol`: pembagian dengan nol.** Periksa dulu penyebutnya, atau tangkap kesalahannya.

```satunusa
cetak(10 / 0)
```
```galat
Kesalahan saat program berjalan [KesalahanNol] di program.satu, baris 1:
    cetak(10 / 0)
Tidak bisa membagi dengan nol
```

**`KesalahanTipe`: jenis nilai tidak cocok.** Paling sering terjadi karena `masukan` menghasilkan teks (Pelajaran 4). Ubah dengan `bulat(...)` atau `desimal(...)`.

```satunusa
umur = "15"
cetak(umur + 1)
```
```galat
Kesalahan saat program berjalan [KesalahanTipe] di program.satu, baris 2:
    cetak(umur + 1)
Tidak bisa menjumlahkan teks dan angka dengan '+'. Cara termudah: pakai teks f, misalnya f"Umur {umur}". Atau ubah dengan teks(...) / bulat(...) / desimal(...)
```

**`KesalahanNilai`: nilainya tidak masuk akal.** Teks tidak bisa diubah menjadi angka. Minta ulang masukan dengan pola `coba` di Pelajaran 11.

```satunusa
cetak(bulat("abc"))
```
```galat
Kesalahan saat program berjalan [KesalahanNilai] di program.satu, baris 1:
    cetak(bulat("abc"))
Tidak bisa mengubah "abc" menjadi bilangan bulat
```

**`KesalahanNama`: nama tidak ditemukan.** Biasanya salah ketik, lupa mengisi variabel sebelum memakainya, atau memakai nama bahasa lain. Perhatikan saran "Maksud kamu ...?".

```satunusa
umur = 15
cetak(umr)
```
```galat
Kesalahan saat program berjalan [KesalahanNama] di program.satu, baris 2:
    cetak(umr)
Nama 'umr' belum didefinisikan. Maksud kamu 'umur'?
```

Kalau kamu terbiasa dengan Python, jangan heran bila tulisan seperti `print` ditolak:

```satunusa
print("halo")
```
```galat
Kesalahan saat program berjalan [KesalahanNama] di program.satu, baris 1:
    print("halo")
Nama 'print' belum didefinisikan.
```

**`KesalahanIndeks`: nomor di luar daftar.** Ingat indeks dimulai dari 0, jadi daftar berisi 3 unsur hanya punya indeks 0, 1, 2 (dan -1 sampai -3).

```satunusa
daftar = [10, 20, 30]
cetak(daftar[5])
```
```galat
Kesalahan saat program berjalan [KesalahanIndeks] di program.satu, baris 2:
    cetak(daftar[5])
Indeks 5 di luar jangkauan: daftar ini berisi 3 unsur (indeks dimulai dari 0)
```

**`KesalahanKunci`: kunci tidak ada di kamus.** Periksa dengan `dalam`, atau pakai `ambil(kunci, bawaan)`.

```satunusa
umur = {"Budi": 15}
cetak(umur["Ani"])
```
```galat
Kesalahan saat program berjalan [KesalahanKunci] di program.satu, baris 2:
    cetak(umur["Ani"])
Kunci "Ani" tidak ada di kamus
```

**`KesalahanModul`: modul tidak ditemukan.** Cek ejaannya, dan pastikan berkas `.satu` ada di folder yang sama.

```satunusa
impor matematik
```
```galat
Kesalahan saat program berjalan [KesalahanModul] di program.satu, baris 1:
    impor matematik
Modul 'matematik' tidak ditemukan. Maksud kamu 'matematika'? File 'matematik.satu' dicari di: /home/siswa/proyek
```

**`KesalahanBerkas`: berkas tidak ditemukan.** Periksa nama dan folder tempat kamu menjalankan program, atau periksa dulu dengan `berkas.ada(...)`.

```satunusa
impor berkas
cetak(berkas.baca("tidak_ada.txt"))
```
```galat
Kesalahan saat program berjalan [KesalahanBerkas] di program.satu, baris 2:
    cetak(berkas.baca("tidak_ada.txt"))
Berkas atau folder "tidak_ada.txt" tidak ditemukan
```

**`KesalahanRekursi`: fungsi memanggil dirinya tanpa henti.** Pastikan ada kondisi berhenti.

```satunusa
fungsi ulang(n):
    kembalikan ulang(n + 1)

ulang(1)
```
```galat
Kesalahan saat program berjalan [KesalahanRekursi] di program.satu, baris 2:
        kembalikan ulang(n + 1)
Pemanggilan fungsi bersarang terlalu dalam (lebih dari 400). Apakah ada rekursi yang tidak pernah berhenti?
```

**`KesalahanMasukan`: `masukan` kehabisan ketikan.** Ini terjadi bila programmu dijalankan dengan masukan yang sudah disiapkan (misalnya dari berkas) dan jumlahnya kurang dari yang diminta.

```satunusa
nama = masukan("Nama: ")
```
```galat
Kesalahan saat program berjalan [KesalahanMasukan] di program.satu, baris 1:
    nama = masukan("Nama: ")
Tidak ada masukan yang bisa dibaca (masukan sudah habis)
```

## Pesan lain yang sering muncul

| Pesan berisi... | Biasanya berarti |
|---|---|
| "Maksud kamu '...'?" | Ejaan nama mirip dengan yang sudah ada; periksa salah ketik. |
| "Method yang tersedia: ..." | Jenis nilainya tidak punya method itu; pilih dari daftar. |
| "membutuhkan N argumen, tetapi diberi M" | Jumlah argumen saat memanggil fungsi, method, atau kelas tidak cocok dengan definisinya. |
| "tidak akan pernah dijalankan" | Ada blok yang tidak mungkin tercapai, misalnya `tangkap` setelah `tangkap` tanpa jenis. |

Untuk daftar lengkap jenis kesalahan, buka [Lampiran A](lampiran-a-referensi.md#jenis-kesalahan).

---

Kembali ke [daftar pelajaran](README.md)
