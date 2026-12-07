"""Runner dan REPL Satunusa.

    satunusa halo.satu      -> menjalankan file
    satunusa                -> mode interaktif (REPL)
"""
import argparse
import os
import sys

from . import __version__
from .analisis import format_temuan, periksa
from .interpreter import Interpreter, KesalahanJalan
from .lexer import KesalahanSintaks
from .parser import urai

GALAT = (KesalahanSintaks, KesalahanJalan)


def laporkan(e, kode, nama_file):
    """Mencetak error beserta baris kode yang bermasalah."""
    if e.berkas:  # error berasal dari file modul yang diimpor
        kode, nama_file = e.kode, e.berkas
    if isinstance(e, KesalahanSintaks):
        jenis, kolom = "Kesalahan penulisan (sintaks)", e.kolom
    else:
        jenis = "Program melempar kesalahan" if e.dilempar else "Kesalahan saat program berjalan"
        jenis += f" [{e.jenis}]"
        kolom = None
    baris_kode = (kode or "").split("\n")
    print(f"\n{jenis} di {nama_file}, baris {e.baris}:", file=sys.stderr)
    if kode and 1 <= e.baris <= len(baris_kode):
        print(f"    {baris_kode[e.baris - 1]}", file=sys.stderr)
        if kolom:
            print("    " + " " * (kolom - 1) + "^", file=sys.stderr)
    print(e.pesan, file=sys.stderr)


def jalankan_file(path):
    try:
        with open(path, encoding="utf-8") as f:
            kode = f.read()
    except FileNotFoundError:
        print(f"File '{path}' tidak ditemukan.", file=sys.stderr)
        return 1
    except OSError as e:
        print(f"File '{path}' tidak bisa dibaca: {e.strerror}", file=sys.stderr)
        return 1
    try:
        Interpreter(jalur=[os.path.dirname(os.path.abspath(path))]).jalankan(urai(kode))
    except GALAT as e:
        laporkan(e, kode, path)
        return 1
    except KeyboardInterrupt:
        print("\nProgram dihentikan.", file=sys.stderr)
        return 130
    return 0


def periksa_file(path):
    """Memeriksa file tanpa menjalankannya; kode keluar 1 bila ada error (peringatan tidak dihitung)."""
    try:
        with open(path, encoding="utf-8") as f:
            kode = f.read()
    except FileNotFoundError:
        print(f"File '{path}' tidak ditemukan.", file=sys.stderr)
        return 1
    except OSError as e:
        print(f"File '{path}' tidak bisa dibaca: {e.strerror}", file=sys.stderr)
        return 1
    temuan = periksa(kode, folder=os.path.dirname(os.path.abspath(path)))
    for t in temuan:
        print(format_temuan(t, path))
    if not temuan:
        print(f"{path}: tidak ada masalah yang ditemukan")
    return 1 if any(t.tingkat == "error" for t in temuan) else 0


def repl():
    print(f"Satunusa {__version__} - ketik 'keluar' untuk berhenti.")
    interpreter = Interpreter()
    while True:
        try:
            baris = input("satunusa> ")
        except EOFError:
            print()
            break
        except KeyboardInterrupt:
            print()
            continue
        if baris.strip() in ("keluar", "keluar()"):
            break
        if not baris.strip():
            continue
        kode = baris
        kata_pertama = baris.split()[0].rstrip(":")  # "coba:" -> "coba"
        if baris.rstrip().endswith(":") or kata_pertama in ("jika", "selama", "untuk", "fungsi", "coba"):
            # perintah bersusun: lanjut sampai baris kosong (supaya "lain" bisa ditulis sesudahnya)
            try:
                while True:
                    lanjut = input("      ... ")
                    if not lanjut.strip():
                        break
                    kode += "\n" + lanjut
            except (EOFError, KeyboardInterrupt):
                print()
                continue
        try:
            interpreter.jalankan(urai(kode), repl=True)
        except GALAT as e:
            laporkan(e, kode, "<interaktif>")
        except KeyboardInterrupt:
            print("\nDihentikan.")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="satunusa",
                                 description="Satunusa: bahasa pemrograman berbahasa Indonesia")
    ap.add_argument("file", nargs="?",
                    help="file program berekstensi .satu (kosongkan untuk mode interaktif)")
    ap.add_argument("--versi", action="version", version=f"Satunusa {__version__}")
    ap.add_argument("--periksa", action="store_true",
                    help="periksa file tanpa menjalankannya (kesalahan penulisan, nama salah, argumen salah, ...)")
    ap.add_argument("--lsp", action="store_true", help="jalankan server bahasa (LSP) lewat stdio untuk editor")
    args = ap.parse_args(argv)
    if args.lsp:
        from .lsp import main as main_lsp
        return main_lsp()
    if args.periksa:
        if not args.file:
            ap.error("--periksa membutuhkan nama file")
        return periksa_file(args.file)
    if args.file:
        return jalankan_file(args.file)
    repl()
    return 0


if __name__ == "__main__":
    sys.exit(main())
