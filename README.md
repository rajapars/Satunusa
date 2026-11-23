# Satunusa

Bahasa pemrograman edukasi berbahasa Indonesia dengan syntax ala Python.

## Memakai

```
pip install -e .          # sekali saja, di folder proyek ini
satunusa contoh/halo.satu # jalankan file
satunusa                  # mode interaktif
python -m satunusa file.satu   # alternatif tanpa pip install
```

Uji: `python -m unittest discover -s tests`

## Ringkasan bahasa

```
# komentar
nama = "Budi"                 # variabel
x += 1                        # += -= *= /=

jika x > 5:                   # percabangan
    cetak("besar")
lain jika x == 5:
    cetak("pas")
lain:
    cetak("kecil")

selama x < 10:                # perulangan (hentikan / lanjutkan / lewati)
    x += 1
untuk i dalam rentang(3):
    cetak(i)

fungsi kuadrat(n):            # fungsi
    kembalikan n * n

daftar = [1, 2, 3]            # daftar dan kamus
kamus = {"a": 1}
```

Nilai: `Benar`, `Salah`, `Kosong`. Operator: `+ - * / // % **`, `== != < > <= >=`,
`dan atau bukan dalam`.

Fungsi bawaan: `cetak masukan panjang rentang teks bulat desimal tambah mutlak
maksimum minimum jumlah urutkan jenis`.

## Struktur

- `satunusa/lexer.py`: teks -> token (termasuk INDENT/DEDENT)
- `satunusa/parser.py`: token -> AST (recursive descent)
- `satunusa/interpreter.py`: menjalankan AST, fungsi bawaan, pesan error
- `satunusa/cli.py`: runner file dan REPL
