"""Lexer untuk bahasa pemrograman edukasi berbahasa Indonesia (Satunusa).

Tugas lexer: memecah teks program menjadi daftar token, termasuk token
INDENT / DEDENT / NEWLINE supaya parser nanti bisa membaca blok berbasis
indentasi seperti Python.
"""
from dataclasses import dataclass

KATA_KUNCI = {
    "jika", "lain",                   # percabangan
    "selama", "untuk", "dalam",                 # perulangan
    "hentikan", "lanjutkan", "lewati",          # kontrol perulangan / blok kosong
    "fungsi", "kembalikan", "global", "nonlocal",
    "impor", "dari", "sebagai",                 # modul
    "coba", "tangkap", "akhirnya", "lempar",    # penanganan error                     # fungsi
    "Benar", "Salah", "Kosong",                 # nilai literal
    "dan", "atau", "bukan",                     # operator logika
}

OPERATOR_2 = {"==", "!=", "<=", ">=", "**", "//", "+=", "-=", "*=", "/="}
OPERATOR_1 = set("+-*/%<>=()[]{},:.")
KURUNG_BUKA = set("([{")
KURUNG_TUTUP = set(")]}")
ESCAPE = {"n": "\n", "t": "\t", "\\": "\\", '"': '"', "'": "'"}


@dataclass
class Token:
    jenis: str      # ANGKA, STRING, NAMA, KATA_KUNCI, OPERATOR, NEWLINE, INDENT, DEDENT, EOF
    nilai: object
    baris: int
    kolom: int

    def __repr__(self):
        return f"{self.jenis}({self.nilai!r}) @{self.baris}:{self.kolom}"


class KesalahanSintaks(Exception):
    def __init__(self, pesan, baris, kolom):
        super().__init__(f"Baris {baris}, kolom {kolom}: {pesan}")
        self.pesan, self.baris, self.kolom = pesan, baris, kolom
        self.berkas = None  # diisi bila error berasal dari file modul
        self.kode = None
        self.saran = None  # perbaikan otomatis untuk editor (kamus), bila ada


def _akhir_ekspresi(teks, awal, no):
    """Mencari '}' penutup untuk ekspresi di dalam teks f (awal = indeks sesudah '{')."""
    n, j, kedalaman = len(teks), awal, 0
    while j < n:
        c = teks[j]
        if c in "\"'":  # lewati teks di dalam ekspresi
            k = j + 1
            while k < n and teks[k] != c:
                k += 2 if teks[k] == "\\" else 1
            if k >= n:
                raise KesalahanSintaks("Teks di dalam { } tidak ditutup", no, j + 1)
            j = k + 1
            continue
        if c in "([{":
            kedalaman += 1
        elif c in ")]":
            kedalaman -= 1
        elif c == "}":
            if kedalaman == 0:
                return j
            kedalaman -= 1
        elif c == ":" and kedalaman == 0:
            raise KesalahanSintaks(
                "Format seperti {x:.2f} belum didukung di teks f. "
                "Untuk membulatkan pakai {x.bulatkan(2)}", no, j + 1)
        j += 1
    raise KesalahanSintaks("Tanda '{' di dalam teks f tidak ditutup dengan '}'", no, awal)


def _baca_teks_f(teks, mulai, no):
    """Membaca f"..." dari tanda kutip pembuka teks[mulai].

    Mengembalikan (bagian, indeks_setelah_kutip_penutup). Bagian berupa str (teks biasa)
    atau tuple (sumber_ekspresi, kolom_awal) untuk isi { }.
    """
    kutip, n = teks[mulai], len(teks)
    bagian, buf, j = [], [], mulai + 1
    while j < n and teks[j] != kutip:
        c = teks[j]
        if c == "\\" and j + 1 < n:
            buf.append(ESCAPE.get(teks[j + 1], teks[j + 1]))
            j += 2
        elif c == "{":
            if j + 1 < n and teks[j + 1] == "{":
                buf.append("{")
                j += 2
                continue
            if buf:
                bagian.append("".join(buf))
                buf = []
            akhir = _akhir_ekspresi(teks, j + 1, no)
            bagian.append((teks[j + 1:akhir], j + 2))  # kolom 1-based karakter pertama
            j = akhir + 1
        elif c == "}":
            if j + 1 < n and teks[j + 1] == "}":
                buf.append("}")
                j += 2
            else:
                raise KesalahanSintaks(
                    "Tanda '}' tunggal di dalam teks f; tulis '}}' untuk menampilkan '}'", no, j + 1)
        else:
            buf.append(c)
            j += 1
    if j >= n:
        raise KesalahanSintaks(f"Teks f diawali {kutip} tetapi tidak ditutup dengan {kutip}", no, mulai)
    if buf:
        bagian.append("".join(buf))
    return bagian, j + 1


def tokenisasi(kode: str, baris_awal: int = 1, kolom_offset: int = 0) -> list[Token]:
    tokens: list[Token] = []
    tumpukan = [0]   # tumpukan level indentasi
    kurung = 0       # kedalaman kurung; baru baris di dalam kurung diabaikan

    for no, teks in enumerate(kode.split("\n"), start=baris_awal):
        teks = teks.rstrip("\r")
        n = len(teks)
        i = 0

        # --- 1. Indentasi (hanya di awal pernyataan, bukan di dalam kurung) ---
        if kurung == 0:
            while i < n and teks[i] == " ":
                i += 1
            if i < n and teks[i] == "\t":
                raise KesalahanSintaks("Gunakan spasi untuk indentasi, bukan tab", no, i + 1)
            if i == n or teks[i] == "#":
                continue  # baris kosong atau hanya komentar
            if i > tumpukan[-1]:
                tumpukan.append(i)
                tokens.append(Token("INDENT", None, no, 1))
            else:
                while i < tumpukan[-1]:
                    tumpukan.pop()
                    tokens.append(Token("DEDENT", None, no, 1))
                if i != tumpukan[-1]:
                    raise KesalahanSintaks(
                        "Indentasi tidak sejajar dengan blok manapun di atasnya", no, i + 1)

        # --- 2. Token di dalam baris ---
        while i < n:
            c = teks[i]
            kol = i + 1 + kolom_offset

            if c == " ":
                i += 1
            elif c == "\t":
                raise KesalahanSintaks("Gunakan spasi, bukan tab", no, kol)
            elif c == "#":
                break
            elif c.isdigit():
                j = i
                while j < n and teks[j].isdigit():
                    j += 1
                if j + 1 < n and teks[j] == "." and teks[j + 1].isdigit():
                    j += 1
                    while j < n and teks[j].isdigit():
                        j += 1
                    tokens.append(Token("ANGKA", float(teks[i:j]), no, kol))
                else:
                    tokens.append(Token("ANGKA", int(teks[i:j]), no, kol))
                i = j
            elif c.isalpha() or c == "_":
                j = i
                while j < n and (teks[j].isalnum() or teks[j] == "_"):
                    j += 1
                kata = teks[i:j]
                if kata == "f" and j < n and teks[j] in "\"'":  # teks f: f"Halo {nama}"
                    bagian, i = _baca_teks_f(teks, j, no)
                    tokens.append(Token("FSTRING", bagian, no, kol))
                else:
                    jenis = "KATA_KUNCI" if kata in KATA_KUNCI else "NAMA"
                    tokens.append(Token(jenis, kata, no, kol))
                    i = j
            elif c in "\"'":
                j, buf = i + 1, []
                while j < n and teks[j] != c:
                    if teks[j] == "\\" and j + 1 < n:
                        buf.append(ESCAPE.get(teks[j + 1], teks[j + 1]))
                        j += 2
                    else:
                        buf.append(teks[j])
                        j += 1
                if j >= n:
                    raise KesalahanSintaks(
                        f"Teks diawali {c} tetapi tidak ditutup dengan {c}", no, kol)
                tokens.append(Token("STRING", "".join(buf), no, kol))
                i = j + 1
            elif teks[i:i + 2] in OPERATOR_2:
                tokens.append(Token("OPERATOR", teks[i:i + 2], no, kol))
                i += 2
            elif c in OPERATOR_1:
                if c in KURUNG_BUKA:
                    kurung += 1
                elif c in KURUNG_TUTUP:
                    kurung -= 1
                    if kurung < 0:
                        raise KesalahanSintaks(f"Tanda '{c}' tidak punya pasangan pembuka", no, kol)
                tokens.append(Token("OPERATOR", c, no, kol))
                i += 1
            else:
                raise KesalahanSintaks(f"Karakter '{c}' tidak dikenali", no, kol)

        # --- 3. Akhir baris -> NEWLINE (kecuali masih di dalam kurung) ---
        if kurung == 0 and tokens and tokens[-1].jenis not in ("NEWLINE", "INDENT", "DEDENT"):
            tokens.append(Token("NEWLINE", None, no, n + 1 + kolom_offset))

    if kurung > 0:
        raise KesalahanSintaks("Ada tanda kurung yang belum ditutup", (baris_awal + len(kode.split("\n")) - 1), 1)

    akhir = (baris_awal + len(kode.split("\n")) - 1)
    while len(tumpukan) > 1:
        tumpukan.pop()
        tokens.append(Token("DEDENT", None, akhir, 1))
    tokens.append(Token("EOF", None, akhir, 1))
    return tokens


if __name__ == "__main__":
    contoh = '''# Program contoh
fungsi sapa(nama):
    jika nama == "Budi":
        cetak("Halo, Budi!")
    lain jika nama == "Ani":
        cetak("Halo, Ani!")
    lain:
        cetak("Halo,", nama)

untuk i dalam rentang(3):
    sapa("Budi")
x = 3.14 * 2
aktif = Benar dan bukan Salah
'''
    for t in tokenisasi(contoh):
        print(t)

    print("\n--- Uji pesan error ---")
    for salah in ['cetak("halo)', "jika x:\n    a = 1\n  b = 2", "x = 5 @ 2"]:
        try:
            tokenisasi(salah)
        except KesalahanSintaks as e:
            print(e)
