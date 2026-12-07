"""Menghasilkan tata bahasa TextMate untuk pewarnaan sintaks Satunusa di VS Code.

Daftar kata kunci, fungsi bawaan, jenis kesalahan, dan nama method khusus diambil langsung dari
interpreter, supaya pewarnaan selalu sinkron dengan bahasanya. Jalankan dari folder proyek:

    python editor/buat_tata_bahasa.py
"""
import json
import os
import sys

AKAR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if AKAR not in sys.path:
    sys.path.insert(0, AKAR)

from satunusa.dokumentasi import METHOD_KHUSUS_DOK  # noqa: E402
from satunusa.interpreter import BAWAAN  # noqa: E402
from satunusa.kesalahan import JENIS_KESALAHAN  # noqa: E402
from satunusa.lexer import KATA_KUNCI  # noqa: E402

TUJUAN = os.path.join(AKAR, "editor", "vscode-satunusa", "syntaxes", "satunusa.tmLanguage.json")

# Setiap kata kunci bahasa harus masuk tepat satu kelompok (diperiksa oleh periksa_kelompok).
KELOMPOK_KATA_KUNCI = {
    "kontrol": {"jika", "lain", "selama", "untuk", "hentikan", "lanjutkan", "lewati", "kembalikan",
                "coba", "tangkap", "akhirnya", "lempar", "sebagai"},
    "logika": {"dan", "atau", "bukan", "dalam"},
    "impor": {"impor", "dari"},
    "pengubah": {"global", "nonlocal"},
    "fungsi": {"fungsi"},
    "konstanta": {"Benar", "Salah", "Kosong"},
}
METHOD_KHUSUS = set(METHOD_KHUSUS_DOK)  # sumber tunggal: satunusa/dokumentasi.py
IDENT = r"[^\W\d]\w*"  # huruf Unicode atau _, lalu huruf/angka/_ (sama dengan aturan lexer)


def periksa_kelompok():
    semua = set().union(*KELOMPOK_KATA_KUNCI.values())
    if semua != set(KATA_KUNCI):
        baru = sorted(set(KATA_KUNCI) - semua)
        usang = sorted(semua - set(KATA_KUNCI))
        raise ValueError(f"Kelompok kata kunci tidak sinkron dengan lexer. Belum dikelompokkan: {baru}; "
                         f"tidak ada lagi di lexer: {usang}. Perbarui KELOMPOK_KATA_KUNCI.")


def kata(daftar):
    return r"\b(?:" + "|".join(sorted(daftar)) + r")\b"


def string_biasa(kutip, nama):
    return {
        "name": f"string.quoted.{nama}.satunusa",
        "begin": kutip, "end": f"({kutip})|$",
        "beginCaptures": {"0": {"name": "punctuation.definition.string.begin.satunusa"}},
        "endCaptures": {"1": {"name": "punctuation.definition.string.end.satunusa"}},
        "patterns": [{"include": "#escape"}],
    }


def string_f(kutip, nama):
    return {
        "name": f"string.quoted.{nama}.interpolated.satunusa",
        "begin": rf"\b(f)({kutip})", "end": f"({kutip})|$",
        "beginCaptures": {"1": {"name": "storage.type.string.satunusa"},
                          "2": {"name": "punctuation.definition.string.begin.satunusa"}},
        "endCaptures": {"1": {"name": "punctuation.definition.string.end.satunusa"}},
        "patterns": [{"include": "#escape"}, {"include": "#kurawal_ganda"}, {"include": "#interpolasi"}],
    }


def bangun():
    periksa_kelompok()
    k = KELOMPOK_KATA_KUNCI
    repo = {
        "komentar": {"name": "comment.line.number-sign.satunusa", "match": r"#.*$"},
        "escape": {"name": "constant.character.escape.satunusa", "match": r"\\."},
        "kurawal_ganda": {"name": "constant.character.escape.satunusa", "match": r"\{\{|\}\}"},
        "string": {"patterns": [string_biasa('"', "double"), string_biasa("'", "single")]},
        "fstring": {"patterns": [string_f('"', "double"), string_f("'", "single")]},
        "interpolasi": {
            "name": "meta.interpolation.satunusa",
            "begin": r"\{", "end": r"\}|$",
            "beginCaptures": {"0": {"name": "punctuation.section.interpolation.begin.satunusa"}},
            "endCaptures": {"0": {"name": "punctuation.section.interpolation.end.satunusa"}},
            "patterns": [{"include": "#kurung_kurawal"}, {"include": "$self"}],
        },
        "kurung_kurawal": {"begin": r"\{", "end": r"\}", "patterns": [{"include": "$self"}]},
        "definisi_kelas": {
            "match": rf"\b(kelas)\s+({IDENT})(?:\s*(\()\s*({IDENT})\s*(\)))?",
            "captures": {"1": {"name": "storage.type.class.satunusa"},
                         "2": {"name": "entity.name.type.class.satunusa"},
                         "4": {"name": "entity.other.inherited-class.satunusa"}},
        },
        "definisi_fungsi_khusus": {
            "match": rf"\b(fungsi)\s+({'|'.join(sorted(METHOD_KHUSUS))})\b",
            "captures": {"1": {"name": "storage.type.function.satunusa"},
                         "2": {"name": "support.function.magic.satunusa"}},
        },
        "definisi_fungsi": {
            "match": rf"\b(fungsi)\s+({IDENT})",
            "captures": {"1": {"name": "storage.type.function.satunusa"},
                         "2": {"name": "entity.name.function.satunusa"}},
        },
        "impor": {
            "match": rf"^(\s*)(impor|dari)\s+({IDENT})",
            "captures": {"2": {"name": "keyword.control.import.satunusa"},
                         "3": {"name": "entity.name.namespace.satunusa"}},
        },
        "konstanta": {"name": "constant.language.satunusa", "match": kata(k["konstanta"])},
        "angka": {"name": "constant.numeric.satunusa", "match": r"\b\d+(?:\.\d+)?\b"},
        "kata_kunci": {"patterns": [
            {"name": "keyword.control.satunusa", "match": kata(k["kontrol"])},
            {"name": "keyword.operator.logical.satunusa", "match": kata(k["logika"])},
            {"name": "keyword.control.import.satunusa", "match": kata(k["impor"])},
            {"name": "storage.modifier.satunusa", "match": kata(k["pengubah"])},
            {"name": "storage.type.function.satunusa", "match": kata(k["fungsi"])},
        ]},
        "diri": {"name": "variable.language.self.satunusa", "match": r"\bdiri\b"},
        "bawaan": {"name": "support.function.builtin.satunusa", "match": kata(BAWAAN)},
        "kesalahan": {"name": "support.class.exception.satunusa", "match": kata(JENIS_KESALAHAN)},
        "panggilan_anggota": {
            "match": rf"(\.)\s*({IDENT})(?=\s*\()",
            "captures": {"1": {"name": "punctuation.accessor.satunusa"},
                         "2": {"name": "entity.name.function.member.satunusa"}},
        },
        "anggota": {
            "match": rf"(\.)\s*({IDENT})",
            "captures": {"1": {"name": "punctuation.accessor.satunusa"},
                         "2": {"name": "variable.other.property.satunusa"}},
        },
        "panggilan": {"name": "entity.name.function.call.satunusa", "match": rf"\b{IDENT}(?=\s*\()"},
        "operator": {"patterns": [
            {"name": "keyword.operator.comparison.satunusa", "match": r"==|!=|<=|>=|<|>"},
            {"name": "keyword.operator.assignment.satunusa", "match": r"[+\-*/]=|="},
            {"name": "keyword.operator.arithmetic.satunusa", "match": r"\*\*|//|[+\-*/%]"},
        ]},
    }
    urutan = ["komentar", "fstring", "string", "definisi_kelas", "definisi_fungsi_khusus", "definisi_fungsi",
              "impor", "konstanta", "angka", "kata_kunci", "diri", "bawaan", "kesalahan",
              "panggilan_anggota", "anggota", "panggilan", "operator"]
    return {
        "$schema": "https://raw.githubusercontent.com/martinring/tmlanguage/master/tmlanguage.json",
        "name": "Satunusa",
        "scopeName": "source.satunusa",
        "fileTypes": ["satu"],
        "patterns": [{"include": f"#{n}"} for n in urutan],
        "repository": repo,
    }


def main():
    os.makedirs(os.path.dirname(TUJUAN), exist_ok=True)
    with open(TUJUAN, "w", encoding="utf-8") as f:
        json.dump(bangun(), f, indent=2, ensure_ascii=False)
        f.write("\n")
    print("Tata bahasa ditulis ke", os.path.relpath(TUJUAN, AKAR))


if __name__ == "__main__":
    main()
