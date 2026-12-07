# Lampiran B: Menuju Python

Satunusa sengaja dirancang mirip Python. Hampir semua yang kamu pelajari berlaku di Python, dengan kata kunci bahasa Inggris.
Lampiran ini menunjukkan program yang sama dalam dua bahasa. **Keluaran kedua program identik**, dan hal itu diperiksa
mesin setiap kali buku ini diuji.

Untuk menjalankan Python, simpan kodenya di berkas berakhiran `.py` dan jalankan dengan `python3 nama.py`.

## 1. Mencetak dan teks f

```satunusa
nama = "Budi"
umur = 15
cetak(f"{nama} berumur {umur + 1} tahun depan")
```
```keluaran
Budi berumur 16 tahun depan
```
```python
nama = "Budi"
umur = 15
print(f"{nama} berumur {umur + 1} tahun depan")
```

## 2. Keputusan

```satunusa
nilai = 82
jika nilai >= 90:
    cetak("A")
lain jika nilai >= 80:
    cetak("B")
lain:
    cetak("C")
```
```keluaran
B
```
```python
nilai = 82
if nilai >= 90:
    print("A")
elif nilai >= 80:
    print("B")
else:
    print("C")
```

## 3. Perulangan

```satunusa
total = 0
untuk i dalam rentang(1, 6):
    total += i
cetak(total)
selama total > 10:
    total -= 4
cetak(total)
```
```keluaran
15
7
```
```python
total = 0
for i in range(1, 6):
    total += i
print(total)
while total > 10:
    total -= 4
print(total)
```

## 4. Daftar

Perbedaan besar pertama: Satunusa memakai **method** (`daftar.panjang()`) di tempat Python memakai **fungsi** (`len(daftar)`).

```satunusa
angka = [3, 1, 2]
angka.tambah(5)
angka.urutkan()
cetak(angka, angka.panjang())
```
```keluaran
[1, 2, 3, 5] 4
```
```python
angka = [3, 1, 2]
angka.append(5)
angka.sort()
print(angka, len(angka))
```

## 5. Teks

```satunusa
kata = "Satunusa"
cetak(kata.huruf_besar(), kata.panjang(), kata.ganti("a", "o"))
```
```keluaran
SATUNUSA 8 Sotunuso
```
```python
kata = "Satunusa"
print(kata.upper(), len(kata), kata.replace("a", "o"))
```

## 6. Kamus

```satunusa
nilai = {"ipa": 90, "seni": 75}
nilai["mtk"] = 85
untuk mapel dalam nilai:
    cetak(mapel, nilai[mapel])
cetak(nilai.ambil("bahasa", 0))
```
```keluaran
ipa 90
seni 75
mtk 85
0
```
```python
nilai = {"ipa": 90, "seni": 75}
nilai["mtk"] = 85
for mapel in nilai:
    print(mapel, nilai[mapel])
print(nilai.get("bahasa", 0))
```

## 7. Fungsi

```satunusa
fungsi luas(p, l):
    kembalikan p * l

cetak(luas(3, 4))
```
```keluaran
12
```
```python
def luas(p, l):
    return p * l

print(luas(3, 4))
```

## 8. Penanganan kesalahan

```satunusa
coba:
    cetak(10 / 0)
tangkap KesalahanNol:
    cetak("Tidak bisa dibagi nol")
akhirnya:
    cetak("selesai")
```
```keluaran
Tidak bisa dibagi nol
selesai
```
```python
try:
    print(10 / 0)
except ZeroDivisionError:
    print("Tidak bisa dibagi nol")
finally:
    print("selesai")
```

## 9. Kelas

```satunusa
kelas Siswa:
    fungsi awal(diri, nama):
        diri.nama = nama

    fungsi sapa(diri):
        cetak(f"Halo, aku {diri.nama}")

Siswa("Budi").sapa()
```
```keluaran
Halo, aku Budi
```
```python
class Siswa:
    def __init__(self, nama):
        self.nama = nama

    def sapa(self):
        print(f"Halo, aku {self.nama}")

Siswa("Budi").sapa()
```

## Tabel padanan kata kunci

| Satunusa | Python | | Satunusa | Python |
|---|---|---|---|---|
| `jika` | `if` | | `coba` | `try` |
| `lain jika` | `elif` | | `tangkap` | `except` |
| `lain` | `else` | | `akhirnya` | `finally` |
| `selama` | `while` | | `lempar` | `raise` |
| `untuk` | `for` | | `kelas` | `class` |
| `dalam` | `in` | | `diri` | `self` (kebiasaan) |
| `hentikan` | `break` | | `awal` | `__init__` |
| `lanjutkan` | `continue` | | `ke_teks` | `__str__` |
| `lewati` | `pass` | | `impor` | `import` |
| `fungsi` | `def` | | `dari ... impor` | `from ... import` |
| `kembalikan` | `return` | | `sebagai` | `as` |
| `dan`, `atau`, `bukan` | `and`, `or`, `not` | | `Benar`, `Salah`, `Kosong` | `True`, `False`, `None` |

## Padanan fungsi dan method

| Satunusa | Python |
|---|---|
| `cetak(x)` | `print(x)` |
| `masukan("...")` | `input("...")` |
| `rentang(n)` | `range(n)` |
| `teks(x)`, `bulat(x)`, `desimal(x)` | `str(x)`, `int(x)`, `float(x)` |
| `maksimum(x)`, `minimum(x)` | `max(x)`, `min(x)` |
| `jenis(x)` | `type(x)` (hasilnya berbeda, lihat di bawah) |
| `adalah(x, K)` | `isinstance(x, K)` |
| `x.panjang()` | `len(x)` |
| `daftar.tambah(x)` | `daftar.append(x)` |
| `daftar.urutkan()`, `daftar.terurut()` | `daftar.sort()`, `sorted(daftar)` |
| `daftar.jumlah()` | `sum(daftar)` |
| `daftar.balik()` | `daftar.reverse()` |
| `daftar.sisipkan(i, x)` | `daftar.insert(i, x)` |
| `daftar.posisi(x)` | `daftar.index(x)` |
| `daftar.hapus(x)` | `daftar.remove(x)` |
| `daftar.ambil(i)` | `daftar.pop(i)` |
| `daftar.hitung(x)`, `teks.hitung(x)` | `daftar.count(x)`, `teks.count(x)` |
| `daftar.salin()` | `daftar.copy()` |
| `teks.huruf_besar()`, `teks.huruf_kecil()` | `teks.upper()`, `teks.lower()` |
| `teks.hapus_spasi()` | `teks.strip()` |
| `teks.pisah(p)`, `p.gabung(daftar)` | `teks.split(p)`, `p.join(daftar)` |
| `teks.ganti(a, b)` | `teks.replace(a, b)` |
| `teks.mulai_dengan(x)`, `teks.akhir_dengan(x)` | `teks.startswith(x)`, `teks.endswith(x)` |
| `kamus.ambil(k, bawaan)` | `kamus.get(k, bawaan)` |
| `kamus.hapus(k)` | `kamus.pop(k)` |
| `kamus.kunci()`, `kamus.nilai()` | `list(kamus.keys())`, `list(kamus.values())` |
| `x.mutlak()`, `x.bulatkan(n)` | `abs(x)`, `round(x, n)` |
| `matematika.akar(x)` | `math.sqrt(x)` |
| `matematika.lantai(x)`, `matematika.langit(x)` | `math.floor(x)`, `math.ceil(x)` |

## Padanan jenis kesalahan

| Satunusa | Python |
|---|---|
| `KesalahanNol` | `ZeroDivisionError` |
| `KesalahanTipe` | `TypeError` |
| `KesalahanNilai` | `ValueError` |
| `KesalahanNama` | `NameError` (dan `AttributeError`) |
| `KesalahanIndeks` | `IndexError` |
| `KesalahanKunci` | `KeyError` |
| `KesalahanModul` | `ImportError` |
| `KesalahanBerkas` | `FileNotFoundError` dan sejenisnya |
| `KesalahanRekursi` | `RecursionError` |
| `KesalahanMasukan` | `EOFError` |
| `Kesalahan` | `Exception` |

## Hal-hal yang berbeda atau belum ada di Satunusa

Ini yang perlu kamu waspadai ketika pindah ke Python (dan sebaliknya):

- **Python punya lebih banyak:** parameter bawaan (`def f(a, b=2)`), argumen bernama (`f(b=1)`), `*args` dan `**kwargs`, tuple
  dan himpunan (`set`), komprehensi daftar (`[x * 2 for x in data]`), `lambda`, potongan (`data[1:3]`), penugasan ganda
  (`a, b = b, a`), ekspresi kondisional (`x if k else y`), perbandingan berantai (`1 < x < 5`), `with`, `yield`, dekorator,
  `lain` pada perulangan, dan teks tiga kutip. Semuanya akan terasa seperti perluasan dari yang sudah kamu kenal.
- **`cetak` tanpa opsi tambahan.** Python punya `print(x, end="")` dan `print(a, b, sep="-")`.
- **Bukan dalam:** Satunusa menulis `bukan x dalam daftar`, Python menulis `x not in daftar`.
- **Kutip pada tampilan:** Satunusa menampilkan daftar dan kamus berisi teks dengan tanda kutip ganda (`["a", "b"]`);
  Python memakai kutip tunggal (`['a', 'b']`).
- **`jenis()`:** Satunusa menyebut `angka` untuk bilangan bulat maupun desimal; Python membedakan `int` dan `float`.
- **Penamaan method:** di Satunusa banyak operasi berbentuk method (`x.panjang()`), di Python ada yang berbentuk fungsi
  (`len(x)`) dan ada yang berbentuk method.

---

Kembali ke [daftar pelajaran](README.md)
