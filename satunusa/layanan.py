"""Layanan editor Satunusa: hover (dokumentasi) dan autocomplete.

Dipakai server bahasa (satunusa/lsp.py), tetapi sengaja terpisah dari protokol supaya mudah diuji. Semua posisi
di sini dalam titik kode Python dan dimulai dari 0 (konversi ke UTF-16 dilakukan server).

Prinsip: saran harus relevan dan tidak menyesatkan.
- Kode yang sedang diketik hampir selalu belum sah, jadi baris kursor diganti sementara dengan kerangka yang aman
  agar sisa berkas tetap bisa dibaca (urai_toleran); bila tetap gagal dipakai pohon sintaks terakhir yang sah.
- Jenis nilai ditebak hanya bila pasti (literal, kelas, impor, hasil method yang jenisnya diketahui). Bila tidak
  pasti, setelah titik ditawarkan gabungan semua method yang mungkin, bukan satu jenis yang keliru.
- Tidak ada saran di dalam komentar dan teks biasa, atau saat memberi nama baru (fungsi, kelas, variabel perulangan).
"""
import os
import re

from . import parser as P
from .analisis import Penganalisis, info_di_berkas
from .dokumentasi import (BAWAAN_DOK, KATA_KUNCI_DOK, KESALAHAN_DOK, KONTEKSTUAL_DOK, METHOD_DOK,
                          METHOD_KHUSUS_DOK, MODUL_DOK, URUTAN_JENIS)
from .interpreter import BAWAAN, MODUL_BAWAAN
from .kesalahan import JENIS_KESALAHAN
from .lexer import KesalahanSintaks, tokenisasi

# CompletionItemKind (LSP)
METODE, FUNGSI, FIELD, VARIABEL, KELAS, MODUL, PROPERTI, KATA_KUNCI_K, KONSTANTA = 2, 3, 5, 6, 7, 9, 10, 14, 21

KATA_PERNYATAAN = ("jika", "lain", "selama", "untuk", "fungsi", "kelas", "kembalikan", "hentikan", "lanjutkan",
                   "lewati", "coba", "tangkap", "akhirnya", "lempar", "impor", "dari", "global", "nonlocal")
KATA_EKSPRESI = ("dan", "atau", "bukan", "dalam")
KONSTANTA_BAHASA = ("Benar", "Salah", "Kosong")
ATRIBUT_KESALAHAN = {
    "pesan": "Pesan kesalahan (teks).",
    "jenis": "Nama jenis kesalahan (teks), misalnya `\"KesalahanNol\"`.",
    "baris": "Nomor baris tempat kesalahan terjadi.",
}
# kerangka aman untuk menggantikan baris kursor yang belum selesai diketik
_BLOK_AMAN = {"jika": "jika Benar:", "lain": "lain:", "selama": "selama Benar:", "untuk": "untuk _i dalam []:",
              "fungsi": "fungsi _f():", "kelas": "kelas _K:", "coba": "coba:", "tangkap": "tangkap:",
              "akhirnya": "akhirnya:"}


def kata_char(c):
    return c.isalnum() or c == "_"


def blok(kode):
    return f"```satunusa\n{kode}\n```"


def dok_modul(modul, nama):
    """(tanda, penjelasan, jenis_hasil) untuk anggota modul bawaan; None bila tidak ada. Entri _ringkas bukan anggota."""
    return None if nama == "_ringkas" else MODUL_DOK.get(modul, {}).get(nama)


def item(label, jenis, detail=None, dok=None, urut="5"):
    hasil = {"label": label, "kind": jenis, "sortText": urut + label}
    if detail:
        hasil["detail"] = detail
    if dok:
        hasil["documentation"] = {"kind": "markdown", "value": dok}
    return hasil


# ----------------------------------------------------------------------------
# Pemindai konteks dan parser toleran
# ----------------------------------------------------------------------------

def konteks_baris(awalan):
    """Posisi di akhir `awalan` berada di: "kode", "kode_f" (di dalam { } teks f), "teks", atau "komentar"."""
    tumpukan = [("kode",)]
    i, n = 0, len(awalan)
    while i < n:
        c = awalan[i]
        atas = tumpukan[-1]
        if atas[0] in ("kode", "ekspresi"):
            if c == "#" and len(tumpukan) == 1:
                return "komentar"
            if c in "\"'":
                sebelum = awalan[i - 1] if i > 0 else ""
                sebelum2 = awalan[i - 2] if i > 1 else ""
                tumpukan.append(("teks", c, sebelum == "f" and not kata_char(sebelum2)))
                i += 1
                continue
            if atas[0] == "ekspresi":
                if c == "{":
                    tumpukan[-1] = ("ekspresi", atas[1] + 1)
                elif c == "}":
                    if atas[1] == 0:
                        tumpukan.pop()
                    else:
                        tumpukan[-1] = ("ekspresi", atas[1] - 1)
            i += 1
        else:
            _, kutip, adalah_f = atas
            if c == "\\":
                i += 2
            elif c == kutip:
                tumpukan.pop()
                i += 1
            elif adalah_f and c == "{":
                if i + 1 < n and awalan[i + 1] == "{":
                    i += 2
                else:
                    tumpukan.append(("ekspresi", 0))
                    i += 1
            elif adalah_f and c == "}" and i + 1 < n and awalan[i + 1] == "}":
                i += 2
            else:
                i += 1
    atas = tumpukan[-1]
    return {"teks": "teks", "ekspresi": "kode_f"}.get(atas[0], "kode")


def _kandidat_pengganti(teks):
    indentasi = teks[:len(teks) - len(teks.lstrip())]
    kata_pertama = (teks.split() or [""])[0].rstrip(":")
    hasil = []
    header = kata_pertama in _BLOK_AMAN
    if header:
        # header yang belum selesai: pertahankan nama dan parameternya. Bentuk satu baris (": lewati") dicoba juga
        # karena di akhir berkas tidak ada isi blok di bawah header, dan blok kosong tidak sah.
        asli = teks.rstrip()
        hasil += [asli + " lewati"] if asli.endswith(":") else [asli + ":", asli + ": lewati"]
    hasil.append(indentasi + "lewati")
    if header:
        aman = indentasi + _BLOK_AMAN[kata_pertama]
        hasil += [aman, aman + " lewati"]
    hasil.append("")
    return hasil


def urai_toleran(kode, baris0, maksimum=8):
    """Pohon sintaks berkas walau ada baris yang belum sah (sedang diketik). None bila tetap gagal.

    Baris kursor dicoba diganti kerangka aman lebih dulu, lalu baris yang dilaporkan error; penggantian hanya
    diterima bila membuat kemajuan (program menjadi sah, atau error pindah ke baris yang lebih bawah). Jumlah
    baris tidak berubah, sehingga nomor baris tetap cocok dengan teks asli.
    """
    baris = kode.split("\n")

    def coba(daftar):
        try:
            return P.urai("\n".join(daftar)), None
        except KesalahanSintaks as e:
            return None, e

    program, galat = coba(baris)
    sudah, antrean = set(), [baris0]
    for _ in range(maksimum):
        if program is not None:
            return program
        target = antrean.pop(0) if antrean else galat.baris - 1
        if target in sudah or not 0 <= target < len(baris):
            if antrean:
                continue
            return None
        sudah.add(target)
        pilihan = None
        for pengganti in _kandidat_pengganti(baris[target]):
            uji = baris[:target] + [pengganti] + baris[target + 1:]
            prog, gal = coba(uji)
            if prog is not None:
                pilihan = (uji, prog, gal)  # yang membuat program sah selalu diutamakan
                break
            if gal.baris > galat.baris and (pilihan is None or gal.baris > pilihan[2].baris):
                pilihan = (uji, prog, gal)
        if pilihan is not None:
            baris, program, galat = pilihan
    return program


def parse_reseptor(awalan, baris0):
    """Ekspresi (rantai titik/panggilan/indeks) yang berakhir tepat di akhir `awalan`, atau None."""
    teks = awalan.rstrip()
    for i, c in enumerate(teks):
        if not (c.isalnum() or c in "_\"'([{"):
            continue
        if i > 0 and kata_char(teks[i - 1]) and kata_char(c):
            continue  # di tengah sebuah kata
        try:
            parser = P.Parser(tokenisasi(teks[i:], baris0 + 1, i))
            node = parser.ekspr_pascafiks()
        except KesalahanSintaks:
            continue
        if parser.sekarang.jenis in ("NEWLINE", "EOF"):
            return node
    return None


# ----------------------------------------------------------------------------
# Layanan
# ----------------------------------------------------------------------------

class Layanan:
    def __init__(self, kode, baris0, kolom0, folder=None, program_cadangan=None, nama_berkas=None):
        self.baris_kode = kode.split("\n")
        self.baris0 = min(max(baris0, 0), len(self.baris_kode) - 1)
        self.teks_baris = self.baris_kode[self.baris0].rstrip("\r")
        self.kolom0 = min(max(kolom0, 0), len(self.teks_baris))
        self.awalan = self.teks_baris[:self.kolom0]
        self.nama_berkas = nama_berkas
        self.pa = Penganalisis(folder)
        program = urai_toleran(kode, self.baris0)
        self.program = program if program is not None else program_cadangan
        self.lingkup = (self.pa.lingkup_di(self.program, self.baris_kode, self.baris0)
                        if self.program is not None else self.pa.modul)

    # --- penelusuran nama dan jenis nilai ------------------------------------------------------
    def definisi(self, nama, lingkup=None):
        l = self.pa.cari(lingkup or self.lingkup, nama)
        return (l, l.ikatan[nama]) if l is not None else (None, [])

    def tipe(self, node, lingkup, kedalaman=0):
        """Jenis nilai sebuah ekspresi: ("tipe", T), ("modul", m), ("objek", DefKelas), ("kelas", DefKelas),
        ("kesalahan",), atau None bila tidak pasti."""
        if node is None or kedalaman > 6:
            return None
        if isinstance(node, P.Literal):
            nilai = node.nilai
            if isinstance(nilai, str):
                return ("tipe", "teks")
            if isinstance(nilai, (int, float)) and not isinstance(nilai, bool):
                return ("tipe", "angka")
            return None
        if isinstance(node, P.Interpolasi):
            return ("tipe", "teks")
        if isinstance(node, P.Daftar):
            return ("tipe", "daftar")
        if isinstance(node, P.Kamus):
            return ("tipe", "kamus")
        if isinstance(node, P.Nama):
            return self.tipe_nama(node.nama, lingkup, kedalaman)
        if isinstance(node, P.Panggil):
            return self.tipe_panggilan(node, lingkup)
        if isinstance(node, P.PanggilMethod):
            t = self.tipe(node.objek, lingkup, kedalaman + 1)
            dok = None
            if t is not None and t[0] == "tipe":
                dok = METHOD_DOK.get((t[1], node.nama))
            elif t is not None and t[0] == "modul" and self.pa._jalur_modul(t[1]) is None:
                dok = dok_modul(t[1], node.nama)
            if dok and dok[2] in URUTAN_JENIS:
                return ("tipe", dok[2])
        return None

    @staticmethod
    def sama_tipe(a, b):
        return b is not None and len(a) == len(b) and all(x is y or (isinstance(x, str) and x == y) for x, y in zip(a, b))

    def tipe_nama(self, nama, lingkup, kedalaman):
        l, daftar = self.definisi(nama, lingkup)
        if l is None:
            return ("modul", nama) if nama in MODUL_BAWAAN else None  # lupa impor: isi modulnya tetap berguna
        hasil = [self.tipe_ikatan(l, nama, d, kedalaman) for d in daftar]
        if hasil[0] is not None and all(self.sama_tipe(hasil[0], h) for h in hasil[1:]):
            return hasil[0]
        return None

    def tipe_ikatan(self, l, nama, d, kedalaman):
        if isinstance(d, tuple):
            if d[0] == "tetapan":
                return self.tipe(d[1], l, kedalaman + 1)
            if d[0] == "impor_modul":
                return ("modul", d[1])
            if d[0] == "tangkap":
                if len(d[1].jenis) == 1:
                    _, calon = self.definisi(d[1].jenis[0], l)
                    if len(calon) == 1 and isinstance(calon[0], P.DefKelas):
                        return ("objek", calon[0])
                return ("kesalahan",)
            return None
        if d == "param":
            if l.kelas_pemilik is not None and l.node.param and l.node.param[0] == nama:
                return ("objek", l.kelas_pemilik)
            return None
        if isinstance(d, P.DefKelas):
            return ("kelas", d)
        return None

    def tipe_panggilan(self, node, lingkup):
        if not isinstance(node.fungsi, P.Nama):
            return None
        nama = node.fungsi.nama
        l, daftar = self.definisi(nama, lingkup)
        if l is not None:
            return ("objek", daftar[0]) if len(daftar) == 1 and isinstance(daftar[0], P.DefKelas) else None
        if nama in JENIS_KESALAHAN:
            return ("kesalahan",)
        dok = BAWAAN_DOK.get(nama)
        return ("tipe", dok[2]) if dok and dok[2] in URUTAN_JENIS else None

    @staticmethod
    def nama_tipe(t):
        if t is None:
            return None
        if t[0] == "tipe":
            return t[1]
        if t[0] == "objek":
            return f"objek `{t[1].nama}`"
        if t[0] == "kelas":
            return f"kelas `{t[1].nama}`"
        if t[0] == "modul":
            return f"modul `{t[1]}`"
        return "kesalahan"

    # --- kelas buatan sendiri ---------------------------------------------------------------------------
    def rantai_kelas(self, defn):
        """(daftar kelas dari defn ke induk, apakah berakar di jenis kesalahan bawaan, apakah ada induk tak dikenal)."""
        hasil, akar_kesalahan, tak_dikenal, saat = [], False, False, defn
        for _ in range(20):
            hasil.append(saat)
            if saat.induk is None:
                break
            if not isinstance(saat.induk, P.Nama):
                tak_dikenal = True
                break
            lingkup_k = self.pa.lingkup_kelas.get(id(saat))
            induk = self.pa.definisi_tunggal(lingkup_k, saat.induk.nama) if lingkup_k is not None else None
            if isinstance(induk, P.DefKelas):
                saat = induk
                continue
            if saat.induk.nama in JENIS_KESALAHAN and (lingkup_k is None or self.pa.cari(lingkup_k, saat.induk.nama) is None):
                akar_kesalahan = True
            else:
                tak_dikenal = True
            break
        return hasil, akar_kesalahan, tak_dikenal

    def atribut_diisi(self, badan, nama_diri):
        """Nama atribut yang diisi lewat `diri.nama = ...` di dalam badan sebuah method."""
        for p in badan:
            if isinstance(p, P.Tetapkan) and isinstance(p.target, P.Atribut) \
                    and isinstance(p.target.objek, P.Nama) and p.target.objek.nama == nama_diri:
                yield p.target.nama
            for b in self.pa._anak(p):
                yield from self.atribut_diisi(b, nama_diri)

    def anggota_kelas_data(self, defn, instans):
        """(metode, atribut, variabel, akar_kesalahan): nama -> kelas pemilik (metode: (Fungsi, kelas))."""
        rantai, akar_kesalahan, _ = self.rantai_kelas(defn)
        metode, atribut, variabel = {}, {}, {}
        for k in rantai:
            for s in k.badan:
                if isinstance(s, P.Fungsi):
                    metode.setdefault(s.nama, (s, k))
                elif isinstance(s, P.Tetapkan) and isinstance(s.target, P.Nama):
                    variabel.setdefault(s.target.nama, k)
            if instans:
                for s in k.badan:
                    if isinstance(s, P.Fungsi) and s.param:
                        for nama in self.atribut_diisi(s.badan, s.param[0]):
                            atribut.setdefault(nama, k)
        return metode, atribut, variabel, akar_kesalahan

    @staticmethod
    def tanda_method(fungsi, buang_diri):
        param = fungsi.param[1:] if buang_diri and fungsi.param else fungsi.param
        return f"{fungsi.nama}({', '.join(param)})"

    # --- anggota setelah titik --------------------------------------------------------------------------------
    def anggota(self, tipe):
        if tipe is None:
            return self.anggota_umum()
        jenis = tipe[0]
        if jenis == "tipe":
            return self.anggota_tipe(tipe[1])
        if jenis == "modul":
            return self.anggota_modul(tipe[1])
        if jenis in ("objek", "kelas"):
            return self.anggota_kelas(tipe[1], jenis == "objek")
        if jenis == "kesalahan":
            return self.anggota_kesalahan()
        return []

    @staticmethod
    def anggota_tipe(jenis):
        return [item(nama, METODE, f"{jenis}.{tanda}", blok(f"{jenis}.{tanda}") + "\n" + penjelasan, "1")
                for (j, nama), (tanda, penjelasan, _) in sorted(METHOD_DOK.items()) if j == jenis]

    @staticmethod
    def anggota_kesalahan():
        return [item(nama, PROPERTI, "atribut kesalahan", dok, "1") for nama, dok in ATRIBUT_KESALAHAN.items()]

    def anggota_modul(self, nama):
        jalan = self.pa._jalur_modul(nama)
        if jalan is not None:
            info = info_di_berkas(jalan) or {}
            jenis_item = {"fungsi": FUNGSI, "kelas": KELAS, "variabel": VARIABEL}
            return [item(n, jenis_item[j], (f"{nama}.{r}" if r else f"{nama}.{n}"), f"Dari berkas `{nama}.satu`.", "1")
                    for n, (j, r) in sorted(info.items()) if not n.startswith("_")]
        dok = MODUL_DOK.get(nama)
        if dok is None:
            return []
        anggota = [(n, v) for n, v in sorted(dok.items()) if n != "_ringkas"]
        return [item(n, KONSTANTA if "(" not in tanda else FUNGSI, f"{nama}.{tanda}",
                     blok(f"{nama}.{tanda}") + "\n" + penjelasan, "1")
                for n, (tanda, penjelasan, _) in anggota]

    def anggota_kelas(self, defn, instans):
        metode, atribut, variabel, akar_kesalahan = self.anggota_kelas_data(defn, instans)
        hasil = []
        for nama, (fungsi, kelas) in sorted(metode.items()):
            if instans and nama == "awal":
                continue
            khusus = METHOD_KHUSUS_DOK.get(nama)
            tanda = self.tanda_method(fungsi, instans)
            dok = blok(f"{kelas.nama}.{tanda}") + "\n" + (khusus[1] if khusus else f"Method kelas `{kelas.nama}`.")
            hasil.append(item(nama, METODE, f"{kelas.nama}.{tanda}", dok, "1"))
        for nama, kelas in sorted(atribut.items()):
            if nama not in metode:
                hasil.append(item(nama, FIELD, f"atribut {kelas.nama}", f"Atribut objek `{kelas.nama}`.", "2"))
        for nama, kelas in sorted(variabel.items()):
            if nama not in metode and nama not in atribut:
                hasil.append(item(nama, FIELD, f"variabel kelas {kelas.nama}", f"Variabel kelas `{kelas.nama}`.", "2"))
        if akar_kesalahan:
            hasil += [h for h in self.anggota_kesalahan() if h["label"] not in {x["label"] for x in hasil}]
        return hasil

    def anggota_umum(self):
        """Jenis nilai tidak pasti: gabungan semua method bawaan yang mungkin + method kelas di berkas ini."""
        gabung = {}
        for jenis in URUTAN_JENIS:  # urutan jenis yang wajar (daftar, teks, kamus, angka), bukan abjad
            for (j, nama), (tanda, penjelasan, _) in sorted(METHOD_DOK.items()):
                if j == jenis:
                    gabung.setdefault(nama, []).append((jenis, tanda, penjelasan))
        hasil = []
        for nama, daftar in sorted(gabung.items()):
            jenis_jenis = ", ".join(j for j, _, _ in daftar)
            dok = "\n\n".join(f"**{j}**: {blok(t)}{p}" for j, t, p in daftar)
            hasil.append(item(nama, METODE, f"{daftar[0][1]}  ({jenis_jenis})", dok, "4"))
        sudah = {h["label"] for h in hasil}
        for nama, (tanda, kelas) in sorted(self.method_pengguna().items()):
            if nama not in sudah:
                hasil.append(item(nama, METODE, f"{kelas}.{tanda}", f"Method kelas `{kelas}`.", "3"))
        return hasil

    def method_pengguna(self):
        """nama -> (tanda tanpa diri, nama kelas) untuk semua method kelas di berkas (selain awal)."""
        hasil = {}

        def telusuri(badan):
            for p in badan:
                if isinstance(p, P.DefKelas):
                    for s in p.badan:
                        if isinstance(s, P.Fungsi) and s.nama != "awal":
                            hasil.setdefault(s.nama, (self.tanda_method(s, True), p.nama))
                if isinstance(p, (P.Fungsi, P.DefKelas)):
                    telusuri(p.badan)
                for b in self.pa._anak(p):
                    telusuri(b)
        if self.program is not None:
            telusuri(self.program)
        return hasil

    # --- autocomplete -----------------------------------------------------------------------------------------------
    def lengkapi(self):
        """Daftar CompletionItem (dict LSP) untuk posisi kursor."""
        konteks = konteks_baris(self.awalan)
        if konteks in ("teks", "komentar"):
            return []
        cocok = re.search(r"\.\s*(?:[^\W\d]\w*)?$", self.awalan)
        if cocok:  # setelah titik: anggota dari nilai di sebelah kiri
            node = parse_reseptor(self.awalan[:cocok.start()], self.baris0)
            return [] if node is None else self.anggota(self.tipe(node, self.lingkup))
        if konteks == "kode":
            khusus = self.konteks_khusus(self.awalan)
            if khusus is not None:
                return khusus
        return self.lengkapi_nama(self.awalan, konteks)

    def konteks_khusus(self, awalan):
        if re.search(r"\bsebagai\s+\w*$", awalan):
            return []  # memberi nama baru
        if re.match(r"^\s*(?:impor|dari)\s+\w*$", awalan):
            return self.item_modul()
        cocok = re.match(r"^\s*dari\s+(\w+)\s+impor\s+(.*)$", awalan)
        if cocok:
            bagian = cocok.group(2).split(",")[-1]
            if re.match(r"^\s*\w*$", bagian):
                return self.anggota_modul(cocok.group(1))
            return [self.item_kata("sebagai")] if re.match(r"^\s*\w+\s+\w*$", bagian) else []
        if re.match(r"^\s*dari\s+\w+\s+\w*$", awalan):
            return [self.item_kata("impor")]
        if re.match(r"^\s*impor\s+\w+\s+\w*$", awalan):
            return [self.item_kata("sebagai")]
        cocok = re.match(r"^\s*tangkap\b(.*)$", awalan)
        if cocok:
            bagian = cocok.group(1).split(",")[-1]
            if re.match(r"^\s*\w*$", bagian):
                return self.item_kesalahan()
            return [self.item_kata("sebagai")] if re.match(r"^\s*\w+\s+\w*$", bagian) else []
        if re.match(r"^\s*untuk\s+\w+\s+\w*$", awalan):
            return [self.item_kata("dalam")]
        if re.match(r"^\s*(?:untuk|fungsi|kelas)\s+\w*$", awalan) or re.match(r"^\s*fungsi\s+\w+\s*\(", awalan):
            return []  # memberi nama baru atau menulis parameter
        if re.match(r"^\s*kelas\s+\w+\s*\(\s*\w*$", awalan):
            return self.item_kelas()
        if re.match(r"^\s*(?:global|nonlocal)\s+(?:\w+\s*,\s*)*\w*$", awalan):
            return [h for h in self.item_nama_pengguna().values() if h["kind"] in (VARIABEL, FIELD)]
        return None

    @staticmethod
    def item_kata(kata):
        bentuk, penjelasan = KATA_KUNCI_DOK[kata] if kata in KATA_KUNCI_DOK else KONTEKSTUAL_DOK[kata]
        return item(kata, KATA_KUNCI_K, kata, blok(bentuk) + "\n" + penjelasan, "6")

    def item_modul(self):
        nama_berkas = set()
        for d in self.pa.dirs:
            try:
                for f in os.listdir(d):
                    if f.endswith(".satu") and re.match(r"^[^\W\d]\w*$", f[:-5]):
                        nama_berkas.add(f[:-5])
            except OSError:
                pass
        nama_berkas.discard(self.nama_berkas)
        hasil = [item(n, MODUL, "modul buatan sendiri", f"Berkas `{n}.satu`.", "2") for n in sorted(nama_berkas)]
        hasil += [item(n, MODUL, "modul bawaan", MODUL_DOK[n]["_ringkas"], "3")
                  for n in sorted(MODUL_BAWAAN) if n not in nama_berkas]
        return hasil

    def item_kesalahan(self):
        hasil = {n: item(n, KELAS, "jenis kesalahan bawaan", KESALAHAN_DOK[n][1], "3") for n in sorted(JENIS_KESALAHAN)}
        l = self.lingkup
        while l is not None:
            for nama, daftar in l.ikatan.items():
                if len(daftar) == 1 and isinstance(daftar[0], P.DefKelas) and self.pa.bukan_kesalahan(daftar[0], 0) is False:
                    hasil[nama] = item(nama, KELAS, "jenis kesalahan buatan sendiri", f"Kelas `{nama}` (turunan Kesalahan).", "1")
            l = l.induk
        return list(hasil.values())

    def item_kelas(self):
        hasil = {n: item(n, KELAS, "jenis kesalahan bawaan", KESALAHAN_DOK[n][1], "3") for n in sorted(JENIS_KESALAHAN)}
        for nama, h in self.item_nama_pengguna().items():
            if h["kind"] == KELAS:
                hasil[nama] = h
        return list(hasil.values())

    def item_ikatan(self, l, nama, daftar):
        d = daftar[-1]
        if isinstance(d, P.Fungsi):
            tanda = f"fungsi {nama}({', '.join(d.param)})"
            return item(nama, METODE if l.jenis == "kelas" else FUNGSI, tanda, blok(tanda) + f"\nDidefinisikan di baris {d.baris}.", "1")
        if isinstance(d, P.DefKelas):
            tanda = f"kelas {nama}" + (f"({d.induk.nama})" if isinstance(d.induk, P.Nama) else "")
            return item(nama, KELAS, tanda, blok(tanda) + f"\nDidefinisikan di baris {d.baris}.", "1")
        if isinstance(d, tuple) and d[0] == "impor_modul":
            return item(nama, MODUL, f"modul {d[1]}", None, "1")
        if isinstance(d, tuple) and d[0] == "impor_nama":
            return item(nama, VARIABEL, f"dari {d[1]} impor {d[2]}", None, "1")
        if d == "param":
            return item(nama, VARIABEL, "parameter", None, "0")
        detail = "variabel"
        tipe = self.nama_tipe(self.tipe_ikatan(l, nama, d, 0))
        if isinstance(d, tuple) and d[0] == "untuk":
            detail = "variabel perulangan"
        elif isinstance(d, tuple) and d[0] == "tangkap":
            detail = "kesalahan yang ditangkap"
        elif tipe:
            detail = f"variabel ({tipe})"
        return item(nama, VARIABEL, detail, None, "0")

    def item_nama_pengguna(self):
        hasil, l = {}, self.lingkup
        while l is not None:
            for nama, daftar in l.ikatan.items():
                if nama not in hasil:
                    hasil[nama] = self.item_ikatan(l, nama, daftar)
            l = l.induk
        return hasil

    def lengkapi_nama(self, awalan, konteks):
        pernyataan = konteks == "kode" and re.match(r"^\s*\w*$", awalan) is not None
        hasil = self.item_nama_pengguna()
        for nama in BAWAAN:
            if nama not in hasil:
                tanda, penjelasan, _ = BAWAAN_DOK[nama]
                hasil[nama] = item(nama, FUNGSI, tanda, blok(tanda) + "\n" + penjelasan + "\n\n*fungsi bawaan*", "3")
        for nama in sorted(JENIS_KESALAHAN):
            if nama not in hasil:
                hasil[nama] = item(nama, KELAS, "jenis kesalahan bawaan", KESALAHAN_DOK[nama][1], "3")
        for nama in KONSTANTA_BAHASA:
            hasil[nama] = self.item_kata_konstanta(nama)
        for kata in (KATA_PERNYATAAN if pernyataan else KATA_EKSPRESI):
            if kata not in hasil:
                hasil[kata] = self.item_kata(kata)
        return list(hasil.values())

    @staticmethod
    def item_kata_konstanta(nama):
        bentuk, penjelasan = KATA_KUNCI_DOK[nama]
        return item(nama, KONSTANTA, "konstanta", penjelasan, "4")

    # --- hover ----------------------------------------------------------------------------------------------------------
    def hover(self):
        """{"markdown", "awal", "akhir"} (kolom dalam titik kode) untuk kata di bawah kursor, atau None."""
        teks, n, pos = self.teks_baris, len(self.teks_baris), self.kolom0
        if pos < n and kata_char(teks[pos]):
            pass
        elif pos > 0 and kata_char(teks[pos - 1]):
            pos -= 1
        else:
            return None
        awal = pos
        while awal > 0 and kata_char(teks[awal - 1]):
            awal -= 1
        akhir = pos + 1
        while akhir < n and kata_char(teks[akhir]):
            akhir += 1
        kata = teks[awal:akhir]
        if kata[0].isdigit() or konteks_baris(teks[:awal]) in ("teks", "komentar"):
            return None
        markdown = self.hover_kata(kata, awal)
        return None if markdown is None else {"markdown": markdown, "awal": awal, "akhir": akhir}

    def hover_kata(self, kata, awal):
        sebelum = self.teks_baris[:awal].rstrip()
        if sebelum.endswith("."):
            node = parse_reseptor(sebelum[:-1], self.baris0)
            return self.hover_anggota(self.tipe(node, self.lingkup) if node is not None else None, kata)
        if kata == "kelas":
            if re.match(r"^kelas\s+[^\W\d]", self.teks_baris[awal:]) and not sebelum:
                bentuk, penjelasan = KONTEKSTUAL_DOK["kelas"]
                return blok(bentuk) + "\n" + penjelasan
        elif kata in KATA_KUNCI_DOK:
            bentuk, penjelasan = KATA_KUNCI_DOK[kata]
            return blok(bentuk) + "\n" + penjelasan
        parameter = self.hover_parameter_header(kata, awal)
        if parameter is not None:
            return parameter
        l, daftar = self.definisi(kata)
        if l is not None:
            return self.hover_ikatan(l, kata, daftar)
        if kata in BAWAAN_DOK:
            tanda, penjelasan, _ = BAWAAN_DOK[kata]
            return blok(tanda) + "\n" + penjelasan + "\n\n*fungsi bawaan*"
        if kata in JENIS_KESALAHAN:
            return (f"**{kata}** *(jenis kesalahan bawaan)*\n\n{KESALAHAN_DOK[kata][1]}\n\n"
                    "Atribut: `pesan`, `jenis`, `baris`.")
        if kata in MODUL_BAWAAN:
            return (f"**{kata}** *(modul bawaan)*\n\n{MODUL_DOK[kata]['_ringkas']}\n\n"
                    f"Tulis `impor {kata}` untuk memakainya.")
        return None

    def hover_parameter_header(self, kata, awal):
        """Hover pada nama parameter di baris `fungsi f(a, b):` (baris itu sendiri berada di luar lingkup f)."""
        cocok = re.match(r"^(\s*fungsi\s+\w+\s*)\(", self.teks_baris)
        if not cocok or awal < len(cocok.group(1)) + 1 or self.program is None:
            return None
        fungsi = self.cari_fungsi(self.program, self.baris0 + 1)
        if fungsi is None or kata not in fungsi.param:
            return None
        baru = self.pa.buat_lingkup_fungsi(self.lingkup, fungsi)
        return self.hover_ikatan(baru, kata, baru.ikatan[kata])

    def cari_fungsi(self, badan, baris):
        for p in badan:
            if isinstance(p, P.Fungsi) and p.baris == baris:
                return p
            anak = [p.badan] if isinstance(p, (P.Fungsi, P.DefKelas)) else []
            for b in anak + list(self.pa._anak(p)):
                hasil = self.cari_fungsi(b, baris)
                if hasil is not None:
                    return hasil
        return None

    def hover_ikatan(self, l, nama, daftar):
        d = daftar[-1]
        catatan = "\n\n*Nama ini diberi nilai di lebih dari satu tempat.*" if len(daftar) > 1 else ""
        if isinstance(d, P.Fungsi):
            sebutan = "Method" if l.jenis == "kelas" else "Fungsi"
            teks = blok(f"fungsi {nama}({', '.join(d.param)})") + f"\n{sebutan}, didefinisikan di baris {d.baris}."
            if l.jenis == "kelas" and nama in METHOD_KHUSUS_DOK:
                teks += "\n\n" + METHOD_KHUSUS_DOK[nama][1]
            return teks + catatan
        if isinstance(d, P.DefKelas):
            tanda = f"kelas {nama}" + (f"({d.induk.nama})" if isinstance(d.induk, P.Nama) else "")
            metode, _, variabel, akar = self.anggota_kelas_data(d, False)
            teks = blok(tanda) + f"\nKelas, didefinisikan di baris {d.baris}."
            if metode:
                teks += "\n\nMethod: " + ", ".join(f"`{m}`" for m in sorted(metode))
            if akar:
                teks += "\n\nJenis kesalahan (turunan `Kesalahan`): punya `pesan`, `jenis`, dan `baris`."
            return teks + catatan
        if d == "param":
            teks = blok(f"(parameter) {nama}")
            if l.kelas_pemilik is not None and l.node.param and l.node.param[0] == nama:
                return teks + f"\nObjek dari kelas `{l.kelas_pemilik.nama}` yang sedang memakai method ini."
            return teks + f"\nParameter fungsi `{l.node.nama}`." + catatan
        if isinstance(d, tuple) and d[0] == "impor_modul":
            return blok(f"(modul) {d[1]}") + "\n" + self.deskripsi_modul(d[1]) + catatan
        if isinstance(d, tuple) and d[0] == "impor_nama":
            return blok(f"(impor) {d[2]}") + "\n" + self.deskripsi_impor(d[1], d[2]) + catatan
        if isinstance(d, tuple) and d[0] == "tangkap":
            return (blok(f"(kesalahan) {nama}") +
                    "\nKesalahan yang tertangkap: punya `pesan`, `jenis`, dan `baris`." + catatan)
        tipe = self.nama_tipe(self.tipe_ikatan(l, nama, d, 0))
        etiket = "variabel perulangan" if isinstance(d, tuple) and d[0] == "untuk" else "variabel"
        teks = blok(f"({etiket}) {nama}")
        return teks + (f"\nJenis: {tipe}" if tipe else "") + catatan

    def deskripsi_modul(self, nama):
        jalan = self.pa._jalur_modul(nama)
        if jalan is not None:
            info = info_di_berkas(jalan) or {}
            isi = ", ".join(f"`{n}`" for n in sorted(info) if not n.startswith("_"))
            return f"Modul buatan sendiri (`{nama}.satu`)." + (f"\n\nIsi: {isi}" if isi else "")
        dok = MODUL_DOK.get(nama)
        if dok is None:
            return f"Modul `{nama}`."
        isi = ", ".join(f"`{n}`" for n in sorted(dok) if n != "_ringkas")
        return f"Modul bawaan: {dok['_ringkas']}\n\nIsi: {isi}"

    def deskripsi_impor(self, modul, nama):
        jalan = self.pa._jalur_modul(modul)
        if jalan is not None:
            info = (info_di_berkas(jalan) or {}).get(nama)
            rincian = f" ({info[1]})" if info and info[1] else ""
            return f"Diimpor dari modul buatan sendiri `{modul}`{rincian}."
        dok = dok_modul(modul, nama)
        if dok:
            return blok(f"{modul}.{dok[0]}") + "\n" + dok[1]
        return f"Diimpor dari modul `{modul}`."

    def hover_anggota(self, tipe, nama):
        if tipe is not None and tipe[0] == "tipe":
            dok = METHOD_DOK.get((tipe[1], nama))
            return blok(f"{tipe[1]}.{dok[0]}") + "\n" + dok[1] + f"\n\n*method {tipe[1]}*" if dok else None
        if tipe is not None and tipe[0] == "modul":
            jalan = self.pa._jalur_modul(tipe[1])
            if jalan is not None:
                info = (info_di_berkas(jalan) or {}).get(nama)
                if info is None:
                    return None
                return blok(f"{tipe[1]}.{info[1] or nama}") + f"\nDari modul buatan sendiri `{tipe[1]}` ({info[0]})."
            dok = dok_modul(tipe[1], nama)
            return blok(f"{tipe[1]}.{dok[0]}") + "\n" + dok[1] if dok else None
        if tipe is not None and tipe[0] in ("objek", "kelas"):
            return self.hover_anggota_kelas(tipe[1], tipe[0] == "objek", nama)
        if tipe is not None and tipe[0] == "kesalahan":
            return f"**{nama}** *(atribut kesalahan)*\n\n{ATRIBUT_KESALAHAN[nama]}" if nama in ATRIBUT_KESALAHAN else None
        # jenis tidak pasti: tampilkan semua kemungkinan
        bagian = [blok(f"{j}.{t}") + "\n" + p for (j, n), (t, p, _) in sorted(METHOD_DOK.items()) if n == nama]
        for kelas_nama, (tanda, kelas) in ((n, v) for n, v in self.method_pengguna().items() if n == nama):
            bagian.append(blok(f"{kelas}.{tanda}") + f"\nMethod kelas `{kelas}`.")
        if nama in ATRIBUT_KESALAHAN and not bagian:
            bagian.append(f"**{nama}** *(atribut kesalahan)*\n\n{ATRIBUT_KESALAHAN[nama]}")
        return "\n\n---\n\n".join(bagian) if bagian else None

    def hover_anggota_kelas(self, defn, instans, nama):
        metode, atribut, variabel, akar = self.anggota_kelas_data(defn, instans)
        if nama in metode:
            fungsi, kelas = metode[nama]
            teks = blok(f"{kelas.nama}.{self.tanda_method(fungsi, instans)}") + f"\nMethod kelas `{kelas.nama}`, didefinisikan di baris {fungsi.baris}."
            if nama in METHOD_KHUSUS_DOK:
                teks += "\n\n" + METHOD_KHUSUS_DOK[nama][1]
            return teks
        if nama in atribut:
            return f"**{nama}** *(atribut)*\n\nAtribut objek `{atribut[nama].nama}`, diisi lewat `diri.{nama} = ...`."
        if nama in variabel:
            return f"**{nama}** *(variabel kelas)*\n\nVariabel kelas `{variabel[nama].nama}`."
        if akar and nama in ATRIBUT_KESALAHAN:
            return f"**{nama}** *(atribut kesalahan)*\n\n{ATRIBUT_KESALAHAN[nama]}"
        return None
