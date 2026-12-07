# Pelajaran 13: Kelas dan Objek

**Yang akan kamu pelajari:** membuat cetakan benda (`kelas`) dan benda-bendanya (objek), pewarisan, method khusus,
dan jenis kesalahan buatan sendiri.
**Perkiraan waktu:** 80 menit

## Kelas dan objek

Sampai sekarang data (variabel) dan perilaku (fungsi) terpisah. **Kelas** menyatukan keduanya sebagai **cetakan**. Dari
satu cetakan kamu bisa membuat banyak **objek**. Bayangkan kelas `Siswa` sebagai formulir kosong, dan tiap siswa nyata
sebagai formulir yang sudah diisi.

```satunusa
kelas Siswa:
    fungsi awal(diri, nama, nilai):
        diri.nama = nama
        diri.nilai = nilai

    fungsi perkenalan(diri):
        cetak(f"Aku {diri.nama}, nilaiku {diri.nilai}")

budi = Siswa("Budi", 80)
ani = Siswa("Ani", 95)
budi.perkenalan()
ani.perkenalan()
cetak(ani.nilai)
```
```keluaran
Aku Budi, nilaiku 80
Aku Ani, nilaiku 95
95
```

Yang baru di sini:

- `kelas Siswa:` mendefinisikan cetakannya. Nama kelas biasanya diawali huruf kapital.
- `awal` dipanggil **otomatis** setiap kali objek dibuat (`Siswa("Budi", 80)`). Ia menyiapkan data awal objek.
- `diri` adalah objek yang sedang dipakai. `diri.nama = nama` menyimpan data di **objek itu**, dan data seperti ini
  disebut **atribut**.
- Fungsi di dalam kelas disebut **method**. Parameter pertamanya selalu `diri`, tetapi saat memanggil kamu tidak
  menuliskannya: `budi.perkenalan()`.

Atribut boleh diubah kapan saja:

```satunusa
kelas Siswa:
    fungsi awal(diri, nama, nilai):
        diri.nama = nama
        diri.nilai = nilai

budi = Siswa("Budi", 80)
budi.nilai = 85
budi.nilai += 5
cetak(budi.nilai)
```
```keluaran
90
```

## Mengatur tampilan dengan `ke_teks`

Mencetak objek biasa hanya menampilkan `<NamaKelas>`. Method `ke_teks` menentukan tampilannya:

```satunusa
kelas Titik:
    fungsi awal(diri, x, y):
        diri.x = x
        diri.y = y

    fungsi ke_teks(diri):
        kembalikan f"({diri.x}, {diri.y})"

p = Titik(3, 4)
cetak(p)
cetak(f"Titiknya: {p}")
```
```keluaran
(3, 4)
Titiknya: (3, 4)
```

## Variabel milik kelas

Variabel yang ditulis langsung di dalam kelas dimiliki **kelas itu**, dibagi oleh semua objeknya. Cocok untuk menghitung
berapa objek yang sudah dibuat:

```satunusa
kelas Hewan:
    jumlah = 0

    fungsi awal(diri, nama):
        diri.nama = nama
        Hewan.jumlah += 1

a = Hewan("Kucing")
b = Hewan("Anjing")
cetak(Hewan.jumlah)
```
```keluaran
2
```

## Pewarisan: kelas turunan

Kelas baru bisa **mewarisi** kelas lain dan menambah atau mengubah perilakunya. Tulis kelas induk dalam kurung:

```satunusa
kelas Hewan:
    fungsi awal(diri, nama):
        diri.nama = nama

    fungsi bicara(diri):
        kembalikan "..."

    fungsi perkenalan(diri):
        kembalikan f"{diri.nama} berkata {diri.bicara()}"

kelas Kucing(Hewan):
    fungsi bicara(diri):
        kembalikan "meong"

kelas Anjing(Hewan):
    fungsi awal(diri, nama, trik):
        Hewan.awal(diri, nama)
        diri.trik = trik

    fungsi bicara(diri):
        kembalikan "guk guk"

hewan = [Kucing("Tom"), Anjing("Rex", "duduk")]
untuk h dalam hewan:
    cetak(h.perkenalan())
cetak(adalah(hewan[0], Hewan), adalah(hewan[0], Anjing))
```
```keluaran
Tom berkata meong
Rex berkata guk guk
Benar Salah
```

`Kucing` tidak menulis `awal` dan `perkenalan` sendiri, tetapi memakai milik `Hewan`. `Anjing` menimpa `awal` (dan
memanggil `Hewan.awal(diri, nama)` untuk tidak menulis ulang bagian yang sama) dan `bicara`. Fungsi `adalah(objek, Kelas)`
memeriksa apakah sebuah objek termasuk sebuah kelas, termasuk kelas induknya.

## Operator untuk objekmu sendiri

Method dengan nama tertentu mengatur arti operator pada objekmu. `tambah` mengatur `+`, `sama` mengatur `==`:

```satunusa
kelas Vektor:
    fungsi awal(diri, x, y):
        diri.x = x
        diri.y = y

    fungsi tambah(diri, lawan):
        kembalikan Vektor(diri.x + lawan.x, diri.y + lawan.y)

    fungsi sama(diri, lawan):
        kembalikan diri.x == lawan.x dan diri.y == lawan.y

    fungsi ke_teks(diri):
        kembalikan f"({diri.x}, {diri.y})"

a = Vektor(1, 2)
b = Vektor(3, 4)
cetak(a + b)
cetak(a == Vektor(1, 2), a == b)
```
```keluaran
(4, 6)
Benar Salah
```

Daftar lengkap nama method khusus (`kurang`, `kali`, `lebih_kecil`, dan lain-lain) ada di [Lampiran A](lampiran-a-referensi.md).

## Jenis kesalahan buatan sendiri

Kelas turunan `Kesalahan` menjadi jenis kesalahan baru yang bisa dilempar dan ditangkap seperti bawaan:

```satunusa
kelas KesalahanSaldo(Kesalahan):
    fungsi awal(diri, kurang):
        Kesalahan.awal(diri, f"Saldo kurang {kurang}")
        diri.kurang = kurang

kelas Rekening:
    fungsi awal(diri, saldo):
        diri.saldo = saldo

    fungsi tarik(diri, jumlah):
        jika jumlah > diri.saldo:
            lempar KesalahanSaldo(jumlah - diri.saldo)
        diri.saldo -= jumlah
        kembalikan diri.saldo

rek = Rekening(100)
cetak(rek.tarik(30))
coba:
    rek.tarik(200)
tangkap KesalahanSaldo sebagai galat:
    cetak(galat, "- kekurangan", galat.kurang)
```
```keluaran
70
Saldo kurang 130 - kekurangan 130
```

## Awas: kesalahan yang sering terjadi

**1. Atribut atau method yang tidak ada** (Satunusa memberi saran bila namanya mirip):

```satunusa
kelas Siswa:
    fungsi awal(diri, nama, nilai):
        diri.nama = nama
        diri.nilai = nilai

budi = Siswa("Budi", 80)
cetak(budi.nilaii)
```
```galat
Kesalahan saat program berjalan [KesalahanNama] di program.satu, baris 7:
    cetak(budi.nilaii)
Objek Siswa tidak punya atribut atau method 'nilaii'. Maksud kamu 'nilai'?
```

**2. Lupa parameter `diri`** pada method:

```satunusa
kelas Siswa:
    fungsi sapa():
        cetak("halo")
```
```galat
Kesalahan penulisan (sintaks) di program.satu, baris 2:
        fungsi sapa():
    ^
Method 'sapa' harus punya parameter pertama untuk menerima objeknya (biasanya 'diri'), misalnya: fungsi sapa(diri):
```

**3. Jumlah argumen saat membuat objek tidak cocok** dengan `awal`:

```satunusa
kelas Siswa:
    fungsi awal(diri, nama):
        diri.nama = nama

budi = Siswa()
```
```galat
Kesalahan saat program berjalan [KesalahanTipe] di program.satu, baris 5:
    budi = Siswa()
Kelas 'Siswa' membutuhkan 1 argumen untuk dibuat, tetapi diberi 0
```

## Latihan

**Latihan 1.** Buat kelas `PersegiPanjang` dengan atribut `panjang` dan `lebar`, method `luas()` dan `keliling()`, serta `ke_teks`.

**Latihan 2.** Buat kelas `Rekening` dengan method `setor(jumlah)` dan `tarik(jumlah)`. `tarik` harus melempar kesalahan bila saldonya tidak cukup.

**Latihan 3.** Buat kelas `Kendaraan` dengan method `info()`, lalu kelas turunan `Mobil` dan `Sepeda` yang menimpa `info()`.

**Latihan 4.** Tambahkan method `kurang` ke kelas `Vektor` di atas, lalu coba `a - b`.

**Latihan 5.** Buat kelas `DaftarBelanja` yang menyimpan barang dan harganya, dengan method `tambah_barang(nama, harga)` dan `total()`.

**Latihan 6.** Buat kelas `Siswa` dengan method `lulus()` yang `Benar` bila nilainya 75 ke atas. Buat daftar tiga siswa, lalu cetak yang lulus.

**Latihan 7 (tantangan).** Buat kelas `Pecahan` (pembilang dan penyebut) dengan operator `+`, `==`, dan tampilan `"1/2"`.

> **Petunjuk:** untuk Latihan 2, ikuti contoh `Rekening` di atas. Untuk Latihan 3, lihat cara `Kucing` mewarisi `Hewan`.

## Rangkuman

- `kelas Nama:` membuat cetakan; `Nama(...)` membuat objek, dan `awal` menyiapkannya.
- `diri` adalah objek yang sedang dipakai; `diri.x = ...` membuat atribut; method selalu menerima `diri` sebagai parameter pertama.
- `kelas Anak(Induk):` mewarisi; `Induk.awal(diri, ...)` memakai cetakan induknya; `adalah(objek, Kelas)` memeriksa jenis.
- `ke_teks`, `tambah`, `sama`, dan method khusus lain mengatur tampilan dan operator.
- Turunan `Kesalahan` menjadi jenis kesalahan buatan sendiri.

---

Sebelumnya: [Pelajaran 12](12-modul-dan-berkas.md) | Berikutnya: [Pelajaran 14: Proyek Akhir](14-proyek-akhir.md)
