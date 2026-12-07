"""Alat untuk panduan belajar Satunusa: contoh kodenya dijalankan sungguhan, bukan sekadar ditulis.

Konvensi blok kode di berkas Markdown:

    ```satunusa              program yang dijalankan; wajib diikuti blok keluaran atau galat
    ```masukan               (opsional) baris ketikan pengguna untuk program di atasnya, satu per baris
    ```keluaran              keluaran yang diharapkan, persis seperti tampil di terminal
    ```galat                 pesan error lengkap yang diharapkan (program harus gagal)
    ```python                (opsional, setelah keluaran) padanan Python; keluarannya harus sama persis
    ```satunusa tidak-dijalankan   potongan kode: hanya diperiksa penulisannya (sintaks), tidak dijalankan
    ```satunusa berkas:nama.satu   berkas bantu (misalnya modul) yang tersedia untuk contoh sesudahnya

Pakai:
    python panduan/alat_panduan.py periksa     # laporkan keluaran yang tidak cocok
    python panduan/alat_panduan.py isi         # tulis ulang blok keluaran/galat dari hasil menjalankan
"""
import contextlib
import io
import os
import sys
import tempfile
from dataclasses import dataclass, field
from unittest import mock

FOLDER = os.path.dirname(os.path.abspath(__file__))
FOLDER_SISWA = "/home/siswa/proyek"  # jalur yang tampil di buku untuk folder tempat program dijalankan
AKAR = os.path.dirname(FOLDER)
if AKAR not in sys.path:
    sys.path.insert(0, AKAR)

from satunusa import cli  # noqa: E402


@dataclass
class Blok:
    bahasa: str
    info: list
    isi: str
    mulai: int   # indeks baris pembuka (mulai dari 0)
    akhir: int   # indeks baris penutup


@dataclass
class Contoh:
    baris: int                       # nomor baris (mulai dari 1) tempat blok program dimulai
    program: str
    mode: str                        # "jalan", "galat", atau "sintaks"
    berkas_bantu: dict = field(default_factory=dict)
    masukan: list = field(default_factory=list)
    blok_hasil: object = None
    blok_python: object = None
    nama_berkas: object = None       # bila blok ini sendiri adalah berkas bantu


def urai_blok(teks):
    garis = teks.split("\n")
    hasil, i = [], 0
    while i < len(garis):
        if garis[i].startswith("```"):
            info = garis[i][3:].strip().split()
            j = i + 1
            while j < len(garis) and garis[j].rstrip() != "```":
                j += 1
            isi = "\n".join(garis[i + 1:j])
            hasil.append(Blok(info[0] if info else "", info[1:], isi, i, j))
            i = j + 1
        else:
            i += 1
    return hasil


def _bersebelahan(garis, a, b):
    return all(not g.strip() for g in garis[a.akhir + 1:b.mulai])


def kumpulkan_contoh(teks):
    garis = teks.split("\n")
    blok = urai_blok(teks)
    berkas, hasil, i = {}, [], 0
    while i < len(blok):
        b = blok[i]
        if b.bahasa != "satunusa":
            i += 1
            continue
        nama_berkas = next((t[len("berkas:"):] for t in b.info if t.startswith("berkas:")), None)
        if nama_berkas or "tidak-dijalankan" in b.info:
            if nama_berkas:
                berkas[nama_berkas] = b.isi
            hasil.append(Contoh(b.mulai + 1, b.isi, "sintaks", dict(berkas), nama_berkas=nama_berkas))
            i += 1
            continue
        j, terakhir, masukan = i + 1, b, []
        if j < len(blok) and blok[j].bahasa == "masukan" and _bersebelahan(garis, terakhir, blok[j]):
            masukan = blok[j].isi.split("\n") if blok[j].isi != "" else []
            terakhir, j = blok[j], j + 1
        blok_hasil = None
        if j < len(blok) and blok[j].bahasa in ("keluaran", "galat") and _bersebelahan(garis, terakhir, blok[j]):
            blok_hasil, terakhir, j = blok[j], blok[j], j + 1
        blok_python = None
        if blok_hasil is not None and j < len(blok) and blok[j].bahasa == "python" and _bersebelahan(garis, terakhir, blok[j]):
            blok_python, j = blok[j], j + 1
        mode = "galat" if blok_hasil is not None and blok_hasil.bahasa == "galat" else "jalan"
        hasil.append(Contoh(b.mulai + 1, b.isi, mode, dict(berkas), masukan, blok_hasil, blok_python))
        i = j
    return hasil


def _input_palsu(masukan):
    antrean = list(masukan)

    def input_(prompt=""):
        if not antrean:
            raise EOFError
        baris = antrean.pop(0)
        print(prompt + baris)  # meniru terminal: ketikan pengguna ikut terlihat
        return baris
    return input_


def jalankan(program, berkas_bantu=None, masukan=()):
    """Menjalankan program persis seperti `satunusa program.satu` di terminal. Mengembalikan (stdout, stderr)."""
    keluar, galat = io.StringIO(), io.StringIO()
    asal = os.getcwd()
    with tempfile.TemporaryDirectory() as d:
        for nama, isi in (berkas_bantu or {}).items():
            with open(os.path.join(d, nama), "w", encoding="utf-8") as f:
                f.write(isi + "\n")
        with open(os.path.join(d, "program.satu"), "w", encoding="utf-8") as f:
            f.write(program + "\n")
        os.chdir(d)
        try:
            with mock.patch("builtins.input", _input_palsu(masukan)), \
                    contextlib.redirect_stdout(keluar), contextlib.redirect_stderr(galat):
                cli.jalankan_file("program.satu")
        finally:
            os.chdir(asal)
        # jalur folder sementara diganti jalur yang wajar supaya keluaran stabil dan tampak seperti folder siswa
        for jalur in {d, os.path.realpath(d)}:
            keluar_teks, galat_teks = keluar.getvalue().replace(jalur, FOLDER_SISWA), galat.getvalue().replace(jalur, FOLDER_SISWA)
            keluar, galat = io.StringIO(keluar_teks), io.StringIO(galat_teks)
    return keluar.getvalue(), galat.getvalue()


def jalankan_python(program, masukan=()):
    keluar = io.StringIO()
    with mock.patch("builtins.input", _input_palsu(masukan)), contextlib.redirect_stdout(keluar):
        exec(compile(program, "<python>", "exec"), {"__name__": "__main__"})
    return keluar.getvalue()


def hasil_nyata(contoh):
    """(teks yang seharusnya ada di blok hasil, masalah atau None) setelah menjalankan contoh."""
    keluar, galat = jalankan(contoh.program, contoh.berkas_bantu, contoh.masukan)
    if contoh.mode == "galat":
        if not galat.strip():
            return None, "program ini seharusnya gagal tetapi berjalan normal"
        return galat.lstrip("\n").rstrip(), None
    if galat.strip():
        return None, "program ini gagal:\n" + galat.strip()
    return keluar.rstrip("\n"), None


def isi_ulang(teks):
    """Teks dengan blok keluaran/galat ditulis ulang dari hasil menjalankan. Mengembalikan (teks_baru, masalah)."""
    garis = teks.split("\n")
    masalah, perubahan = [], []
    for c in kumpulkan_contoh(teks):
        if c.mode == "sintaks":
            continue
        if c.blok_hasil is None:
            masalah.append((c.baris, "tidak ada blok keluaran/galat setelah program ini"))
            continue
        nyata, galat = hasil_nyata(c)
        if galat:
            masalah.append((c.baris, galat))
            continue
        if c.blok_python is not None and c.mode == "jalan":
            # padanan Python ditulis tangan, jadi tidak diisi otomatis: keluarannya harus sama persis dengan Satunusa
            try:
                dari_python = jalankan_python(c.blok_python.isi, c.masukan).rstrip("\n")
            except Exception as e:  # noqa: BLE001 - kesalahan apa pun di padanan Python adalah masalah buku
                masalah.append((c.blok_python.mulai + 1, f"padanan Python gagal dijalankan: {type(e).__name__}: {e}"))
            else:
                if dari_python != nyata:
                    masalah.append((c.blok_python.mulai + 1, "keluaran padanan Python berbeda dari Satunusa:\n"
                                    f"--- Satunusa ---\n{nyata}\n--- Python ---\n{dari_python}"))
        perubahan.append((c.blok_hasil, nyata))
    for blok, nyata in sorted(perubahan, key=lambda p: p[0].mulai, reverse=True):
        garis[blok.mulai + 1:blok.akhir] = nyata.split("\n") if nyata != "" else []
    return "\n".join(garis), masalah


def berkas_markdown():
    return sorted(os.path.join(FOLDER, f) for f in os.listdir(FOLDER) if f.endswith(".md"))


def main(argumen=None):
    argumen = argumen if argumen is not None else sys.argv[1:]
    perintah = argumen[0] if argumen else "periksa"
    berkas = argumen[1:] or berkas_markdown()
    ada_masalah = False
    for jalur in berkas:
        with open(jalur, encoding="utf-8") as f:
            asli = f.read()
        baru, masalah = isi_ulang(asli)
        nama = os.path.basename(jalur)
        for baris, pesan in masalah:
            ada_masalah = True
            print(f"{nama}:{baris}: MASALAH {pesan}")
        if baru != asli:
            if perintah == "isi":
                with open(jalur, "w", encoding="utf-8") as f:
                    f.write(baru)
                print(f"{nama}: blok keluaran diperbarui")
            else:
                ada_masalah = True
                print(f"{nama}: ada blok keluaran yang tidak cocok (jalankan: python panduan/alat_panduan.py isi)")
    return 1 if ada_masalah and perintah != "isi" else 0


if __name__ == "__main__":
    raise SystemExit(main())
