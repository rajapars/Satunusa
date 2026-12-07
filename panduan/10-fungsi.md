# Pelajaran 10: Fungsi

**Yang akan kamu pelajari:** membuat fungsi sendiri, memberi parameter, mengembalikan hasil, memahami variabel lokal dan
`global`, serta `nonlocal` dan rekursi.
**Perkiraan waktu:** 70 menit

## Fungsi: perintah yang kamu beri nama

Kamu sudah memakai fungsi bawaan seperti `cetak` dan `rentang`. Sekarang kamu membuat sendiri dengan `fungsi`. Fungsi
ditulis **sekali** lalu bisa dipakai **berkali-kali**:

```satunusa
fungsi sapa(nama):
    cetak(f"Halo, {nama}!")

sapa("Budi")
sapa("Ani")
```
```keluaran
Halo, Budi!
Halo, Ani!
```

`nama` disebut **parameter**: nilai yang diberikan saat fungsi dipanggil. Isi fungsi menjorok, dan barisnya
diakhiri titik dua, seperti `jika`. Menulis fungsi saja belum menjalankannya; ia berjalan saat **dipanggil**.

## `kembalikan`: memberi hasil

Banyak fungsi menghitung sesuatu dan **mengembalikan** hasilnya dengan `kembalikan`. Hasil itu bisa disimpan atau
dipakai langsung:

```satunusa
fungsi kuadrat(x):
    kembalikan x * x

hasil = kuadrat(7)
cetak(hasil)
cetak(kuadrat(3) + kuadrat(4))
```
```keluaran
49
25
```

`kembalikan` juga **mengakhiri** fungsi saat itu juga. Fungsi dengan banyak parameter dan keputusan:

```satunusa
fungsi terbesar(a, b):
    jika a > b:
        kembalikan a
    kembalikan b

cetak(terbesar(4, 9), terbesar(12, 3))
```
```keluaran
9 12
```

Fungsi yang mengembalikan `Benar`/`Salah` cocok dipakai di `jika`:

```satunusa
fungsi genap(n):
    kembalikan n % 2 == 0

untuk i dalam rentang(1, 6):
    jika genap(i):
        cetak(f"{i} genap")
```
```keluaran
2 genap
4 genap
```

Fungsi yang tidak punya `kembalikan` menghasilkan `Kosong`:

```satunusa
fungsi sapa(nama):
    cetak(f"Halo, {nama}!")

hasil = sapa("Budi")
cetak(hasil)
```
```keluaran
Halo, Budi!
Kosong
```

## Variabel lokal

Variabel yang diisi di dalam fungsi bersifat **lokal**: hanya hidup di dalam fungsi itu, dan tidak mengubah variabel
bernama sama di luar:

```satunusa
x = 10

fungsi ubah():
    x = 99
    cetak("di dalam:", x)

ubah()
cetak("di luar:", x)
```
```keluaran
di dalam: 99
di luar: 10
```

Membaca variabel dari luar fungsi boleh. Yang tidak otomatis adalah **mengubahnya**.

## `global`: mengubah variabel di luar fungsi

Kalau kamu memang ingin fungsi mengubah variabel di luarnya, nyatakan dengan `global` di awal fungsi:

```satunusa
hitung = 0

fungsi tambah_satu():
    global hitung
    hitung += 1

tambah_satu()
tambah_satu()
cetak(hitung)
```
```keluaran
2
```

Tanpa `global`, `hitung += 1` di dalam fungsi ditolak, dan pesan errornya langsung memberi tahu jalan keluarnya:

```satunusa
hitung = 0

fungsi tambah_satu():
    hitung += 1

tambah_satu()
```
```galat
Kesalahan saat program berjalan [KesalahanNama] di program.satu, baris 4:
        hitung += 1
Variabel 'hitung' berada di luar fungsi, jadi tidak bisa diubah dengan '+=' dari dalam fungsi. Jika memang ingin mengubahnya, tulis 'global hitung' di awal fungsi
```

Pemakaian `global` sebaiknya dibatasi. Biasanya lebih rapi bila fungsi **menerima parameter** dan **mengembalikan hasil**.

## `nonlocal` dan fungsi di dalam fungsi

Fungsi boleh ditulis di dalam fungsi lain. `nonlocal` dipakai bila fungsi dalam ingin mengubah variabel milik fungsi di
luarnya (bukan variabel tingkat atas). Contohnya penghitung yang mengingat jumlahnya sendiri:

```satunusa
fungsi buat_penghitung():
    jumlah = 0

    fungsi naik():
        nonlocal jumlah
        jumlah += 1
        kembalikan jumlah

    kembalikan naik

penghitung = buat_penghitung()
cetak(penghitung(), penghitung(), penghitung())
```
```keluaran
1 2 3
```

## Rekursi: fungsi yang memanggil dirinya

Sebuah fungsi boleh memanggil dirinya sendiri, asalkan ada **kondisi berhenti**. Faktorial `n!` = `n x (n-1)!`, dan
`1! = 1`:

```satunusa
fungsi faktorial(n):
    jika n <= 1:
        kembalikan 1
    kembalikan n * faktorial(n - 1)

cetak(faktorial(5))
```
```keluaran
120
```

Tanpa kondisi berhenti, rekursi tidak pernah selesai dan Satunusa menghentikannya dengan `KesalahanRekursi`.

Buktinya, fungsi berikut memanggil dirinya terus tanpa berhenti:

```satunusa
fungsi hitung_terus(n):
    kembalikan hitung_terus(n + 1)

hitung_terus(1)
```
```galat
Kesalahan saat program berjalan [KesalahanRekursi] di program.satu, baris 2:
        kembalikan hitung_terus(n + 1)
Pemanggilan fungsi bersarang terlalu dalam (lebih dari 400). Apakah ada rekursi yang tidak pernah berhenti?
```

## Awas: kesalahan yang sering terjadi

**Jumlah argumen salah.** Fungsi `kuadrat` meminta satu argumen:

```satunusa
fungsi kuadrat(x):
    kembalikan x * x

cetak(kuadrat(1, 2))
```
```galat
Kesalahan saat program berjalan [KesalahanTipe] di program.satu, baris 4:
    cetak(kuadrat(1, 2))
Fungsi 'kuadrat' membutuhkan 1 argumen, tetapi diberi 2
```

## Latihan

**Latihan 1.** Tulis fungsi `luas_persegi_panjang(panjang, lebar)` yang **mengembalikan** luasnya, lalu panggil beberapa kali.

**Latihan 2.** Tulis fungsi `terbesar_dari_tiga(a, b, c)` tanpa memakai `maksimum`.

**Latihan 3.** Tulis fungsi `adalah_prima(n)` yang mengembalikan `Benar` atau `Salah`, lalu cetak semua bilangan prima di bawah 50.

**Latihan 4.** Tulis fungsi `hitung_vokal(kalimat)` yang mengembalikan jumlah huruf vokalnya.

**Latihan 5.** Tulis fungsi `jumlah_sampai(n)` secara **rekursif** yang menghitung 1 + 2 + ... + n.

**Latihan 6.** Tulis fungsi `ke_fahrenheit(celsius)` dan `ke_celsius(fahrenheit)`, lalu periksa bahwa mengubah bolak-balik memberi nilai awal.

**Latihan 7.** Tulis fungsi `genap_saja(daftar)` yang mengembalikan **daftar baru** berisi bilangan genap dari daftar masukan.

**Latihan 8 (tantangan).** Tulis fungsi `buat_pengali(k)` yang mengembalikan fungsi lain yang mengalikan angka dengan `k`.

> **Petunjuk:** untuk Latihan 3, pakai hasil Latihan di Pelajaran 6 (cek pembagi) di dalam fungsi, dan `kembalikan Salah` begitu menemukan pembagi.

## Rangkuman

- `fungsi nama(parameter):` mendefinisikan fungsi; memanggilnya dengan `nama(argumen)`.
- `kembalikan nilai` memberi hasil dan mengakhiri fungsi; tanpa itu hasilnya `Kosong`.
- Variabel yang diisi di dalam fungsi bersifat **lokal**; `global` dan `nonlocal` mengizinkan fungsi mengubah variabel di luarnya.
- Rekursi butuh **kondisi berhenti**.
- Pecah program besar menjadi fungsi-fungsi kecil yang masing-masing mengerjakan satu hal.

---

Sebelumnya: [Pelajaran 9](09-kamus.md) | Berikutnya: [Pelajaran 11: Menangani Kesalahan](11-kesalahan.md)
