"""Membuat panduan/lampiran-a-referensi.md dari satunusa/dokumentasi.py.

Isi lampiran diambil dari sumber yang sama dengan hover dan autocomplete di editor, dan sudah diuji cocok dengan
implementasi, jadi lampiran ini tidak bisa menyimpang dari bahasanya. Jalankan ulang bila dokumentasi.py berubah:

    python panduan/buat_lampiran_a.py          # menulis berkas
    python panduan/buat_lampiran_a.py --periksa  # keluar dengan kode 1 bila berkas tidak mutakhir
"""
import os
import sys

FOLDER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(FOLDER))

from satunusa import dokumentasi as dok  # noqa: E402
from satunusa.kesalahan import JENIS_KESALAHAN  # noqa: E402

BERKAS = os.path.join(FOLDER, "lampiran-a-referensi.md")


def sel(teks):
    return teks.replace("|", "\\|").replace("\n", " ")


def tabel(judul_kolom, baris):
    keluar = ["| " + " | ".join(judul_kolom) + " |", "|" + "---|" * len(judul_kolom)]
    keluar += ["| " + " | ".join(sel(x) for x in b) + " |" for b in baris]
    return "\n".join(keluar)


def bangun():
    bagian = ["""# Lampiran A: Referensi Cepat

Lampiran ini **dibuat otomatis** dari dokumentasi yang sama dengan hover dan autocomplete di editor, jadi isinya selalu
cocok dengan bahasanya. Notasi: `b?` berarti `b` boleh dihilangkan, dan `nilai...` berarti jumlahnya bebas.
Untuk penjelasan dengan contoh, buka pelajaran yang bersangkutan.
"""]

    baris = [(f"`{n}`", pen) for n, (_bentuk, pen) in dok.KATA_KUNCI_DOK.items()]
    baris += [(f"`{n}`", pen) for n, (_bentuk, pen) in dok.KONTEKSTUAL_DOK.items()]
    bagian.append("## Kata kunci\n\n" + tabel(["Kata kunci", "Fungsinya"], baris))

    baris = [(f"`{t}`", pen) for t, pen, _ in dok.BAWAAN_DOK.values()]
    bagian.append("## Fungsi bawaan\n\n" + tabel(["Tanda", "Fungsinya"], baris))

    judul = {"daftar": "Method daftar", "teks": "Method teks", "kamus": "Method kamus", "angka": "Method angka (bulat dan desimal)"}
    for jenis in dok.URUTAN_JENIS:
        baris = [(f"`.{t}`", pen) for (j, _n), (t, pen, _h) in dok.METHOD_DOK.items() if j == jenis]
        bagian.append(f"## {judul[jenis]}\n\n" + tabel(["Tanda", "Fungsinya"], baris))

    for nama, isi in dok.MODUL_DOK.items():
        baris = []
        for kunci, entri in isi.items():
            if kunci.startswith("_"):
                continue
            t, pen, _h = entri
            baris.append((f"`{nama}.{t}`", pen))
        bagian.append(f"## Modul `{nama}`\n\n{isi['_ringkas']}\n\n" + tabel(["Tanda", "Fungsinya"], baris))

    baris = [(f"`{t}`", pen) for t, pen in dok.METHOD_KHUSUS_DOK.values()]
    bagian.append("## Method khusus untuk kelas\n\nTulis method dengan nama ini di dalam `kelas` untuk mengatur perilaku objekmu "
                  "(lihat Pelajaran 13).\n\n" + tabel(["Tanda", "Fungsinya"], baris))

    baris = [(f"`{n}`", d.capitalize() + ".") for n, d in JENIS_KESALAHAN.items()]
    bagian.append("## Jenis kesalahan\n\nContoh dan cara memperbaikinya ada di [Lampiran C](lampiran-c-pesan-error.md).\n\n"
                  + tabel(["Jenis", "Artinya"], baris))

    bagian.append("---\n\nKembali ke [daftar pelajaran](README.md)")
    return "\n\n".join(bagian) + "\n"


def main(argumen=None):
    argumen = sys.argv[1:] if argumen is None else argumen
    isi = bangun()
    if "--periksa" in argumen:
        ada = None
        if os.path.exists(BERKAS):
            with open(BERKAS, encoding="utf-8") as f:
                ada = f.read()
        if ada != isi:
            print("lampiran-a-referensi.md tidak mutakhir; jalankan: python panduan/buat_lampiran_a.py")
            return 1
        return 0
    with open(BERKAS, "w", encoding="utf-8", newline="\n") as f:
        f.write(isi)
    print("lampiran-a-referensi.md ditulis")
    return 0


if __name__ == "__main__":
    sys.exit(main())
