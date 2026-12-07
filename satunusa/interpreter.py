"""Interpreter Satunusa: menjalankan AST hasil parser (tree-walking).

Nilai Satunusa dipetakan ke nilai Python:
    angka -> int/float, teks -> str, Benar/Salah -> bool, Kosong -> None,
    daftar -> list, kamus -> dict.

Fungsi bawaan (cetak, rentang, teks, ...) ada di BAWAAN; operasi milik daftar, teks,
kamus, dan angka ada di METHOD dan dipanggil dengan objek.nama(...).
"""
import datetime
import difflib
import math
import operator
import os
import random
import sys
import time

from .kesalahan import JENIS_KESALAHAN
from .lexer import KesalahanSintaks
from .parser import Atribut, DefKelas, Ekspresi, Fungsi, Nama, Tetapkan, urai


class KesalahanJalan(Exception):
    """Kesalahan yang terjadi ketika program sedang berjalan."""

    def __init__(self, pesan, baris, jenis="Kesalahan"):
        super().__init__(f"Baris {baris}: {pesan}")
        self.pesan, self.baris = pesan, baris
        self.jenis = jenis  # salah satu kunci JENIS_KESALAHAN
        self.berkas = None  # diisi bila error berasal dari file modul
        self.kode = None
        self.dilempar = False  # True bila error dibuat dengan 'lempar'
        self.objek = None  # objek kesalahan (dari 'lempar' atau yang sudah ditangkap)


class GalatBawaan(Exception):
    """Dipakai fungsi bawaan; interpreter menambahkan nomor barisnya."""

    def __init__(self, pesan, jenis="KesalahanNilai"):
        super().__init__(pesan)
        self.jenis = jenis


class _Hentikan(Exception):
    pass


class _Lanjutkan(Exception):
    pass


class _Kembali(Exception):
    def __init__(self, nilai):
        self.nilai = nilai


# ----------------------------------------------------------------------------
# Nilai, lingkungan, dan tampilan
# ----------------------------------------------------------------------------

class Lingkungan:
    """Tabel variabel; induk dipakai untuk mencari variabel di scope luar."""

    def __init__(self, induk=None):
        self.nilai = {}
        self.induk = induk
        self.nama_global = set()  # nama yang dideklarasikan 'global' di scope ini
        self.nonlocal_ke = {}     # nama -> scope fungsi pembungkus (dideklarasikan 'nonlocal')
        self.dasar = induk.dasar if induk is not None else self  # scope tingkat modul
        self.berkas = None  # path file, hanya diisi pada scope modul

    def semua_nama(self):
        env, nama = self, set()
        while env is not None:
            nama.update(env.nilai)
            env = env.induk
        return nama


class FungsiPengguna:
    def __init__(self, nama, param, badan, lingkungan, baris=0):
        self.nama, self.param, self.badan, self.lingkungan = nama, param, badan, lingkungan
        self.baris = baris  # baris tempat fungsi ditulis
        self.berkas = lingkungan.dasar.berkas  # file tempat fungsi ditulis (None = program utama)


class FungsiBawaan:
    def __init__(self, nama, fn):
        self.nama, self.fn = nama, fn


class Modul:
    def __init__(self, nama, ruang, berkas=None):
        self.nama, self.ruang, self.berkas = nama, ruang, berkas


class Kelas:
    """Kelas buatan pengguna. ruang berisi method dan variabel kelas."""

    def __init__(self, nama, induk=None):
        self.nama, self.induk = nama, induk
        self.ruang = {}


class Objek:
    """Objek (instans) dari sebuah Kelas; atribut menyimpan data milik objek ini."""

    def __init__(self, kelas, interp):
        self.kelas, self.interp = kelas, interp
        self.atribut = {}

    def __eq__(self, lawan):
        ada, fn = self.interp._cari_di_kelas(self.kelas, "sama")
        if ada and isinstance(fn, FungsiPengguna):
            return self.interp._panggil_terikat(fn, self, [lawan], fn.baris)
        return NotImplemented  # Python lalu mencoba sisi kanan, lalu membandingkan identitas

    def __hash__(self):
        return id(self)


class MetodeTerikat:
    """Method yang sudah terikat pada objeknya, misalnya hasil dari m = objek.method."""

    def __init__(self, objek, fungsi):
        self.objek, self.fungsi = objek, fungsi


# Operator khusus: method bernama di kelas dipasang ke mekanisme operator Python pada Objek.
# Nama method memakai akhiran _kanan untuk objek di sisi kanan (2 * objek -> kali_kanan).
NAMA_OPERATOR = {"+": "tambah", "-": "kurang", "*": "kali", "/": "bagi", "//": "bagi_bulat", "%": "sisa",
                 "**": "pangkat", "<": "lebih_kecil", ">": "lebih_besar", "<=": "kecil_sama",
                 ">=": "besar_sama"}
LAWAN_PEMBANDING = {"<": ">", ">": "<", "<=": ">=", ">=": "<="}
_DUNDER_OPERATOR = {
    "__add__": "tambah", "__radd__": "tambah_kanan", "__sub__": "kurang", "__rsub__": "kurang_kanan",
    "__mul__": "kali", "__rmul__": "kali_kanan", "__truediv__": "bagi", "__rtruediv__": "bagi_kanan",
    "__floordiv__": "bagi_bulat", "__rfloordiv__": "bagi_bulat_kanan", "__mod__": "sisa",
    "__rmod__": "sisa_kanan", "__pow__": "pangkat", "__rpow__": "pangkat_kanan",
    "__lt__": "lebih_kecil", "__gt__": "lebih_besar", "__le__": "kecil_sama", "__ge__": "besar_sama",
}


def _buat_operator(nama_method):
    def operasi(self, lawan):
        ada, fn = self.interp._cari_di_kelas(self.kelas, nama_method)
        if not (ada and isinstance(fn, FungsiPengguna)):
            return NotImplemented
        return self.interp._panggil_terikat(fn, self, [lawan], fn.baris)
    return operasi


for _dunder, _nama in _DUNDER_OPERATOR.items():
    setattr(Objek, _dunder, _buat_operator(_nama))


def nama_tipe(v):
    if isinstance(v, bool):
        return "Benar/Salah"
    if isinstance(v, (int, float)):
        return "angka"
    if isinstance(v, str):
        return "teks"
    if isinstance(v, list):
        return "daftar"
    if isinstance(v, dict):
        return "kamus"
    if v is None:
        return "Kosong"
    if isinstance(v, Objek):
        return v.kelas.nama
    if isinstance(v, Kelas):
        return "kelas"
    if isinstance(v, Modul):
        return "modul"
    return "fungsi"


def _kutip(teks):
    isi = teks.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    return f'"{isi}"'


def tampilkan(v, dalam=False):
    """Mengubah nilai menjadi teks. dalam=True: teks diberi tanda kutip (di dalam daftar/kamus)."""
    if v is True:
        return "Benar"
    if v is False:
        return "Salah"
    if v is None:
        return "Kosong"
    if isinstance(v, str):
        return _kutip(v) if dalam else v
    if isinstance(v, list):
        return "[" + ", ".join(tampilkan(x, True) for x in v) + "]"
    if isinstance(v, dict):
        return "{" + ", ".join(f"{tampilkan(k, True)}: {tampilkan(x, True)}"
                               for k, x in v.items()) + "}"
    if isinstance(v, FungsiPengguna):
        return f"<fungsi {v.nama}>"
    if isinstance(v, FungsiBawaan):
        return f"<fungsi bawaan {v.nama}>"
    if isinstance(v, Objek):
        return v.interp.teks_objek(v, dalam)
    if isinstance(v, Kelas):
        return f"<kelas {v.nama}>"
    if isinstance(v, MetodeTerikat):
        return f"<method {v.fungsi.nama} dari {v.objek.kelas.nama}>"
    if isinstance(v, Modul):
        return f"<modul {v.nama}>"
    return str(v)


# ----------------------------------------------------------------------------
# Fungsi bawaan
# ----------------------------------------------------------------------------

def _cetak(*arg):
    print(" ".join(tampilkan(a) for a in arg))


def _masukan(pesan=""):
    try:
        return input(tampilkan(pesan))
    except EOFError:
        raise GalatBawaan("Tidak ada masukan yang bisa dibaca (masukan sudah habis)", "KesalahanMasukan")


def _rentang(*arg):
    if not 1 <= len(arg) <= 3 or not all(isinstance(a, int) and not isinstance(a, bool) for a in arg):
        raise GalatBawaan("rentang() butuh 1 sampai 3 bilangan bulat: rentang(akhir), "
                          "rentang(awal, akhir), atau rentang(awal, akhir, langkah)", "KesalahanTipe")
    if len(arg) == 3 and arg[2] == 0:
        raise GalatBawaan("langkah pada rentang() tidak boleh 0", "KesalahanNilai")
    return list(range(*arg))


def _teks(x):
    return tampilkan(x)


def _bulat(x):
    if isinstance(x, (int, float, str)):
        try:
            return int(x)
        except (ValueError, OverflowError):
            pass
    raise GalatBawaan(f"Tidak bisa mengubah {tampilkan(x, True)} menjadi bilangan bulat", "KesalahanNilai")


def _desimal(x):
    if isinstance(x, (int, float, str)):
        try:
            return float(x)
        except (ValueError, OverflowError):
            pass
    raise GalatBawaan(f"Tidak bisa mengubah {tampilkan(x, True)} menjadi bilangan desimal", "KesalahanNilai")


def _kumpulan(nama, arg):
    nilai = list(arg[0]) if len(arg) == 1 and isinstance(arg[0], list) else list(arg)
    if not nilai:
        raise GalatBawaan(f"{nama}() butuh minimal satu nilai", "KesalahanNilai")
    return nilai


def _maksimum(*arg):
    try:
        return max(_kumpulan("maksimum", arg))
    except TypeError:
        raise GalatBawaan("maksimum() tidak bisa membandingkan jenis nilai yang berbeda", "KesalahanTipe")


def _minimum(*arg):
    try:
        return min(_kumpulan("minimum", arg))
    except TypeError:
        raise GalatBawaan("minimum() tidak bisa membandingkan jenis nilai yang berbeda", "KesalahanTipe")


# ----------------------------------------------------------------------------
# Method: operasi milik sebuah nilai, dipanggil dengan objek.nama(...)
# ----------------------------------------------------------------------------

METHOD = {"daftar": {}, "teks": {}, "kamus": {}, "angka": {}}


def method(jenis, nama, min_arg=0, max_arg=None):
    """Mendaftarkan method; fungsinya menerima (objek, *argumen)."""
    def hias(fn):
        METHOD[jenis][nama] = (fn, min_arg, min_arg if max_arg is None else max_arg)
        return fn
    return hias


def _cek_bulat(x, nama):
    if not isinstance(x, int) or isinstance(x, bool):
        raise GalatBawaan(f"{nama}() butuh bilangan bulat, bukan {nama_tipe(x)}", "KesalahanTipe")


def _cek_teks(x, nama):
    if not isinstance(x, str):
        raise GalatBawaan(f"{nama}() butuh teks, bukan {nama_tipe(x)}", "KesalahanTipe")


def _cek_kunci(x):
    if isinstance(x, (list, dict)):
        raise GalatBawaan("Kunci kamus tidak boleh berupa daftar atau kamus", "KesalahanTipe")


# --- daftar -----------------------------------------------------------------
@method("daftar", "panjang")
def _d_panjang(d):
    return len(d)


@method("daftar", "tambah", 1)
def _d_tambah(d, x):
    d.append(x)


@method("daftar", "sisipkan", 2)
def _d_sisipkan(d, i, x):
    _cek_bulat(i, "sisipkan")
    d.insert(i, x)


@method("daftar", "hapus", 1)
def _d_hapus(d, x):
    try:
        d.remove(x)
    except ValueError:
        raise GalatBawaan(f"Nilai {tampilkan(x, True)} tidak ada di daftar, jadi tidak bisa dihapus", "KesalahanNilai")


@method("daftar", "ambil", 0, 1)
def _d_ambil(d, i=-1):
    _cek_bulat(i, "ambil")
    if not d:
        raise GalatBawaan("Tidak bisa mengambil unsur dari daftar yang kosong", "KesalahanIndeks")
    try:
        return d.pop(i)
    except IndexError:
        raise GalatBawaan(f"Indeks {i} di luar jangkauan: daftar ini berisi {len(d)} unsur", "KesalahanIndeks")


@method("daftar", "urutkan")
def _d_urutkan(d):
    try:
        d.sort()
    except TypeError:
        raise GalatBawaan("Tidak bisa mengurutkan daftar yang berisi jenis nilai berbeda", "KesalahanTipe")


@method("daftar", "terurut")
def _d_terurut(d):
    try:
        return sorted(d)
    except TypeError:
        raise GalatBawaan("Tidak bisa mengurutkan daftar yang berisi jenis nilai berbeda", "KesalahanTipe")


@method("daftar", "balik")
def _d_balik(d):
    d.reverse()


@method("daftar", "jumlah")
def _d_jumlah(d):
    try:
        return sum(d)
    except TypeError:
        raise GalatBawaan("jumlah() hanya bisa dipakai pada daftar yang isinya angka semua", "KesalahanTipe")


@method("daftar", "posisi", 1)
def _d_posisi(d, x):
    try:
        return d.index(x)
    except ValueError:
        raise GalatBawaan(f"Nilai {tampilkan(x, True)} tidak ada di daftar", "KesalahanNilai")


@method("daftar", "hitung", 1)
def _d_hitung(d, x):
    return d.count(x)


@method("daftar", "salin")
def _d_salin(d):
    return list(d)


# --- teks -------------------------------------------------------------------
@method("teks", "panjang")
def _t_panjang(s):
    return len(s)


@method("teks", "huruf_besar")
def _t_huruf_besar(s):
    return s.upper()


@method("teks", "huruf_kecil")
def _t_huruf_kecil(s):
    return s.lower()


@method("teks", "hapus_spasi")
def _t_hapus_spasi(s):
    return s.strip()


@method("teks", "pisah", 0, 1)
def _t_pisah(s, pemisah=None):
    if pemisah is None:
        return s.split()
    _cek_teks(pemisah, "pisah")
    if pemisah == "":
        raise GalatBawaan("Pemisah pada pisah() tidak boleh teks kosong", "KesalahanNilai")
    return s.split(pemisah)


@method("teks", "gabung", 1)
def _t_gabung(s, daftar):
    if not isinstance(daftar, list) or not all(isinstance(x, str) for x in daftar):
        raise GalatBawaan("gabung() butuh daftar yang isinya teks semua "
                          "(ubah angka dengan teks(...) dulu)", "KesalahanTipe")
    return s.join(daftar)


@method("teks", "ganti", 2)
def _t_ganti(s, lama, baru):
    _cek_teks(lama, "ganti")
    _cek_teks(baru, "ganti")
    return s.replace(lama, baru)


@method("teks", "mulai_dengan", 1)
def _t_mulai_dengan(s, awalan):
    _cek_teks(awalan, "mulai_dengan")
    return s.startswith(awalan)


@method("teks", "akhir_dengan", 1)
def _t_akhir_dengan(s, akhiran):
    _cek_teks(akhiran, "akhir_dengan")
    return s.endswith(akhiran)


@method("teks", "hitung", 1)
def _t_hitung(s, bagian):
    _cek_teks(bagian, "hitung")
    return s.count(bagian)


# --- kamus ------------------------------------------------------------------
@method("kamus", "panjang")
def _k_panjang(k):
    return len(k)


@method("kamus", "kunci")
def _k_kunci(k):
    return list(k.keys())


@method("kamus", "nilai")
def _k_nilai(k):
    return list(k.values())


@method("kamus", "ambil", 1, 2)
def _k_ambil(k, kunci, bawaan=None):
    _cek_kunci(kunci)
    return k.get(kunci, bawaan)


@method("kamus", "hapus", 1)
def _k_hapus(k, kunci):
    _cek_kunci(kunci)
    try:
        return k.pop(kunci)
    except KeyError:
        raise GalatBawaan(f"Kunci {tampilkan(kunci, True)} tidak ada di kamus", "KesalahanKunci")


# --- angka ------------------------------------------------------------------
@method("angka", "mutlak")
def _a_mutlak(x):
    return abs(x)


@method("angka", "bulatkan", 0, 1)
def _a_bulatkan(x, digit=0):
    _cek_bulat(digit, "bulatkan")
    try:
        return round(x) if digit == 0 else round(x, digit)
    except (OverflowError, ValueError):
        raise GalatBawaan("Nilai ini tidak bisa dibulatkan", "KesalahanNilai")


def _adalah(objek, jenis):
    if isinstance(jenis, str):
        return nama_tipe(objek) == jenis
    if isinstance(jenis, Kelas):
        k = objek.kelas if isinstance(objek, Objek) else None
        while k is not None:
            if k is jenis:
                return True
            k = k.induk
        return False
    raise GalatBawaan("adalah() butuh kelas atau teks nama jenis di argumen kedua", "KesalahanTipe")


HINT_FUNGSI_LAMA = {
    "panjang": "daftar.panjang(), teks.panjang(), atau kamus.panjang()",
    "tambah": "daftar.tambah(nilai)",
    "urutkan": "daftar.urutkan()",
    "jumlah": "daftar.jumlah()",
    "mutlak": "angka.mutlak()",
}

BAWAAN = {
    "cetak": _cetak, "masukan": _masukan, "rentang": _rentang, "teks": _teks,
    "bulat": _bulat, "desimal": _desimal, "maksimum": _maksimum, "minimum": _minimum,
    "jenis": nama_tipe, "adalah": _adalah,
}


def _awal_kesalahan(diri, pesan=None):
    """Method awal bawaan semua kelas Kesalahan: Kesalahan.awal(diri, pesan)."""
    if not isinstance(diri, Objek):
        raise GalatBawaan("Kesalahan.awal() butuh objek di argumen pertama: Kesalahan.awal(diri, pesan)",
                          "KesalahanTipe")
    diri.atribut["pesan"] = diri.kelas.nama if pesan is None else tampilkan(pesan)

# ----------------------------------------------------------------------------
# Operator
# ----------------------------------------------------------------------------

OPERASI = {
    "+": operator.add, "-": operator.sub, "*": operator.mul, "/": operator.truediv,
    "//": operator.floordiv, "%": operator.mod, "**": operator.pow,
    "==": operator.eq, "!=": operator.ne, "<": operator.lt, ">": operator.gt,
    "<=": operator.le, ">=": operator.ge,
}
KATA_OPERASI = {
    "+": "menjumlahkan", "-": "mengurangkan", "*": "mengalikan", "/": "membagi",
    "//": "membagi (pembulatan ke bawah)", "%": "mengambil sisa bagi", "**": "memangkatkan",
}


# ----------------------------------------------------------------------------
# Modul bawaan: impor matematika, impor acak
# ----------------------------------------------------------------------------

def _angka(x, nama):
    if not isinstance(x, (int, float)) or isinstance(x, bool):
        raise GalatBawaan(f"{nama}() butuh angka, bukan {nama_tipe(x)}", "KesalahanTipe")
    return x


def _buat_matematika():
    def akar(x):
        if _angka(x, "akar") < 0:
            raise GalatBawaan("akar() tidak bisa dipakai pada angka negatif", "KesalahanNilai")
        return math.sqrt(x)

    def lantai(x):
        try:
            return math.floor(_angka(x, "lantai"))
        except (OverflowError, ValueError):
            raise GalatBawaan("lantai() tidak bisa dipakai pada nilai ini", "KesalahanNilai")

    def langit(x):
        try:
            return math.ceil(_angka(x, "langit"))
        except (OverflowError, ValueError):
            raise GalatBawaan("langit() tidak bisa dipakai pada nilai ini", "KesalahanNilai")

    def sin(x):
        return math.sin(_angka(x, "sin"))

    def cos(x):
        return math.cos(_angka(x, "cos"))

    def tan(x):
        return math.tan(_angka(x, "tan"))

    def log(x, basis=None):
        if _angka(x, "log") <= 0:
            raise GalatBawaan("log() hanya bisa dipakai pada angka positif", "KesalahanNilai")
        if basis is None:
            return math.log(x)
        if _angka(basis, "log") <= 0 or basis == 1:
            raise GalatBawaan("Basis pada log() harus positif dan bukan 1", "KesalahanNilai")
        return math.log(x, basis)

    def faktorial(n):
        _cek_bulat(n, "faktorial")
        if n < 0:
            raise GalatBawaan("faktorial() hanya bisa dipakai pada bilangan bulat tidak negatif", "KesalahanNilai")
        if n > 5000:
            raise GalatBawaan("faktorial() terlalu besar (maksimal 5000)", "KesalahanNilai")
        return math.factorial(n)

    def fpb(a, b):
        _cek_bulat(a, "fpb")
        _cek_bulat(b, "fpb")
        return math.gcd(a, b)

    def kpk(a, b):
        _cek_bulat(a, "kpk")
        _cek_bulat(b, "kpk")
        return math.lcm(a, b)

    fungsi = {"akar": akar, "lantai": lantai, "langit": langit, "sin": sin, "cos": cos,
              "tan": tan, "log": log, "faktorial": faktorial, "fpb": fpb, "kpk": kpk}
    ruang = {k: FungsiBawaan(f"matematika.{k}", f) for k, f in fungsi.items()}
    ruang["pi"], ruang["e"] = math.pi, math.e
    return ruang


def _buat_acak():
    def bulat(a, b):
        _cek_bulat(a, "bulat")
        _cek_bulat(b, "bulat")
        if a > b:
            raise GalatBawaan("acak.bulat(a, b) butuh a lebih kecil atau sama dengan b", "KesalahanNilai")
        return random.randint(a, b)

    def pecahan():
        return random.random()

    def pilih(x):
        if isinstance(x, (list, str)) and len(x) > 0:
            return random.choice(x)
        raise GalatBawaan("pilih() butuh daftar atau teks yang tidak kosong", "KesalahanNilai")

    def kocok(daftar):
        if not isinstance(daftar, list):
            raise GalatBawaan(f"kocok() butuh daftar, bukan {nama_tipe(daftar)}", "KesalahanTipe")
        random.shuffle(daftar)

    def benih(n):
        _cek_bulat(n, "benih")
        random.seed(n)

    fungsi = {"bulat": bulat, "pecahan": pecahan, "pilih": pilih, "kocok": kocok, "benih": benih}
    return {k: FungsiBawaan(f"acak.{k}", f) for k, f in fungsi.items()}


HARI_ID = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
BULAN_ID = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus",
            "September", "Oktober", "November", "Desember"]
BATAS_BACA_BERKAS = 50_000_000  # byte


def _buat_waktu():
    def _tanggal(teks, nama):
        if not isinstance(teks, str):
            raise GalatBawaan(f"{nama}() butuh tanggal berupa teks 'TTTT-BB-HH', "
                              f"bukan {nama_tipe(teks)}", "KesalahanTipe")
        try:
            return datetime.date.fromisoformat(teks)
        except ValueError:
            raise GalatBawaan(f"Tanggal {tampilkan(teks, True)} tidak valid; tulis dengan format "
                              'TTTT-BB-HH, misalnya "2026-11-24"')

    def sekarang():
        d = datetime.datetime.now()
        return {"tahun": d.year, "bulan": d.month, "hari": d.day, "jam": d.hour,
                "menit": d.minute, "detik": d.second,
                "nama_hari": HARI_ID[d.weekday()], "nama_bulan": BULAN_ID[d.month - 1]}

    def tanggal():
        return datetime.date.today().isoformat()

    def jam():
        return datetime.datetime.now().strftime("%H:%M:%S")

    def stempel():
        return time.time()

    def tidur(detik):
        if not isinstance(detik, (int, float)) or isinstance(detik, bool):
            raise GalatBawaan(f"tidur() butuh angka (jumlah detik), bukan {nama_tipe(detik)}", "KesalahanTipe")
        if not 0 <= detik <= 3600:
            raise GalatBawaan("tidur() butuh jumlah detik antara 0 dan 3600")
        time.sleep(detik)

    def selisih_hari(awal, akhir):
        return (_tanggal(akhir, "selisih_hari") - _tanggal(awal, "selisih_hari")).days

    def nama_hari(teks):
        return HARI_ID[_tanggal(teks, "nama_hari").weekday()]

    fungsi = {"sekarang": sekarang, "tanggal": tanggal, "jam": jam, "stempel": stempel,
              "tidur": tidur, "selisih_hari": selisih_hari, "nama_hari": nama_hari}
    return {k: FungsiBawaan(f"waktu.{k}", f) for k, f in fungsi.items()}


def _buat_berkas():
    def _cek_nama(nama_berkas, fn):
        if not isinstance(nama_berkas, str):
            raise GalatBawaan(f"{fn}() butuh nama berkas berupa teks, bukan {nama_tipe(nama_berkas)}",
                              "KesalahanTipe")
        if nama_berkas == "":
            raise GalatBawaan(f"{fn}() butuh nama berkas yang tidak kosong")

    def _galat_os(e, nama_berkas):
        n = tampilkan(nama_berkas, True)
        if isinstance(e, FileNotFoundError):
            pesan = f"Berkas atau folder {n} tidak ditemukan"
        elif isinstance(e, PermissionError):
            pesan = f"Tidak punya izin untuk mengakses {n}"
        elif isinstance(e, IsADirectoryError):
            pesan = f"{n} adalah folder, bukan berkas"
        elif isinstance(e, NotADirectoryError):
            pesan = f"{n} bukan folder"
        else:
            pesan = f"Tidak bisa mengakses {n}: {e.strerror}"
        return GalatBawaan(pesan, "KesalahanBerkas")

    def baca(nama_berkas):
        _cek_nama(nama_berkas, "baca")
        try:
            if os.path.getsize(nama_berkas) > BATAS_BACA_BERKAS:
                raise GalatBawaan(f"Berkas {tampilkan(nama_berkas, True)} terlalu besar untuk dibaca", "KesalahanBerkas")
            with open(nama_berkas, encoding="utf-8") as f:
                return f.read()
        except OSError as e:
            raise _galat_os(e, nama_berkas)
        except UnicodeDecodeError:
            raise GalatBawaan(f"Berkas {tampilkan(nama_berkas, True)} bukan teks UTF-8 yang valid", "KesalahanBerkas")

    def baca_baris(nama_berkas):
        return baca(nama_berkas).splitlines()

    def _tulis(nama_berkas, isi, mode, fn):
        _cek_nama(nama_berkas, fn)
        try:
            with open(nama_berkas, mode, encoding="utf-8") as f:
                f.write(tampilkan(isi))
        except OSError as e:
            raise _galat_os(e, nama_berkas)

    def tulis(nama_berkas, isi):
        _tulis(nama_berkas, isi, "w", "tulis")

    def tambah(nama_berkas, isi):
        _tulis(nama_berkas, isi, "a", "tambah")

    def ada(nama_berkas):
        _cek_nama(nama_berkas, "ada")
        return os.path.exists(nama_berkas)

    def hapus(nama_berkas):
        _cek_nama(nama_berkas, "hapus")
        try:
            os.remove(nama_berkas)
        except OSError as e:
            raise _galat_os(e, nama_berkas)

    def daftar(folder="."):
        _cek_nama(folder, "daftar")
        try:
            return sorted(os.listdir(folder))
        except OSError as e:
            raise _galat_os(e, folder)

    fungsi = {"baca": baca, "baca_baris": baca_baris, "tulis": tulis, "tambah": tambah,
              "ada": ada, "hapus": hapus, "daftar": daftar}
    return {k: FungsiBawaan(f"berkas.{k}", f) for k, f in fungsi.items()}


MODUL_BAWAAN = {"matematika": _buat_matematika, "acak": _buat_acak,
                 "waktu": _buat_waktu, "berkas": _buat_berkas}


# ----------------------------------------------------------------------------
# Interpreter
# ----------------------------------------------------------------------------

# ----------------------------------------------------------------------------
# Pesan error bersama: dipakai interpreter (saat program berjalan) dan analisis statis (di editor),
# supaya teks yang dilihat pengguna selalu sama.
# ----------------------------------------------------------------------------

def saran_nama(nama, kandidat):
    """Nama yang mungkin dimaksud (huruf besar-kecil diperiksa dulu), atau None."""
    kandidat = sorted(kandidat)
    saran = [k for k in kandidat if k.lower() == nama.lower()]
    if not saran:
        saran = difflib.get_close_matches(nama, kandidat, n=1, cutoff=0.7)
    return saran[0] if saran else None


def pesan_nama_tak_dikenal(nama, kandidat):
    pesan = f"Nama '{nama}' belum didefinisikan."
    if nama in MODUL_BAWAAN:
        return pesan + f" Apakah kamu lupa menulis 'impor {nama}' di awal program?"
    if nama in HINT_FUNGSI_LAMA:
        return pesan + f" Di Satunusa '{nama}' berupa method, tulis misalnya: {HINT_FUNGSI_LAMA[nama]}"
    saran = saran_nama(nama, kandidat)
    if saran:
        pesan += f" Maksud kamu '{saran}'?"
    return pesan


def pesan_ubah_variabel_luar(nama, op, ke_global):
    if ke_global:
        return (f"Variabel '{nama}' berada di luar fungsi, jadi tidak bisa diubah dengan "
                f"'{op}=' dari dalam fungsi. Jika memang ingin mengubahnya, "
                f"tulis 'global {nama}' di awal fungsi")
    return (f"Variabel '{nama}' milik fungsi pembungkus (bukan variabel tingkat atas), "
            f"jadi tidak bisa diubah dengan '{op}=' dari sini. Jika memang ingin mengubahnya, "
            f"tulis 'nonlocal {nama}' di awal fungsi")


def saran_anggota_modul(nama, nama_nama):
    publik = sorted(k for k in nama_nama if not k.startswith("_"))
    saran = difflib.get_close_matches(nama, publik, n=1, cutoff=0.6)
    return saran[0] if saran else None


def pesan_anggota_modul(nama_modul, nama, nama_nama):
    publik = sorted(k for k in nama_nama if not k.startswith("_"))
    pesan = f"Modul '{nama_modul}' tidak punya '{nama}'."
    saran = saran_anggota_modul(nama, nama_nama)
    if saran:
        pesan += f" Maksud kamu '{saran}'?"
    elif publik:
        pesan += " Isi modul: " + ", ".join(publik) + "."
    return pesan


def saran_modul(nama, dirs):
    kandidat = set(MODUL_BAWAAN)
    for d in dirs:
        try:
            kandidat.update(f[:-5] for f in os.listdir(d) if f.endswith(".satu"))
        except OSError:
            pass
    saran = difflib.get_close_matches(nama, sorted(kandidat), n=1, cutoff=0.6)
    return saran[0] if saran else None


def pesan_modul_tak_ada(nama, dirs):
    pesan = f"Modul '{nama}' tidak ditemukan."
    saran = saran_modul(nama, dirs)
    if saran:
        pesan += f" Maksud kamu '{saran}'?"
    else:
        pesan += " Modul bawaan: " + ", ".join(sorted(MODUL_BAWAAN)) + "."
    return pesan + f" File '{nama}.satu' dicari di: " + ", ".join(dirs)


def pesan_arity_fungsi(nama, butuh, diberi):
    return f"Fungsi '{nama}' membutuhkan {butuh} argumen, tetapi diberi {diberi}"


def pesan_arity_kelas(nama, butuh, diberi):
    return f"Kelas '{nama}' membutuhkan {butuh} argumen untuk dibuat, tetapi diberi {diberi}"


def pesan_kelas_tanpa_awal(nama, diberi):
    return f"Kelas '{nama}' tidak punya method 'awal', jadi tidak menerima argumen (diberi {diberi})"


def pesan_bukan_jenis_kesalahan(nama):
    return (f"'{nama}' bukan jenis kesalahan. Jenis kesalahan harus berupa kelas "
            "turunan Kesalahan (misalnya KesalahanNilai atau kelas buatan sendiri)")


class Interpreter:
    KEDALAMAN_MAKS = 400  # batas pemanggilan fungsi bersarang

    def __init__(self, jalur=None):
        """jalur: daftar folder tempat mencari file modul (bawaan: folder kerja)."""
        sys.setrecursionlimit(max(sys.getrecursionlimit(), 20000))
        self.bawaan_env = Lingkungan()
        for nama, fn in BAWAAN.items():
            self.bawaan_env.nilai[nama] = FungsiBawaan(nama, fn)
        self._buat_kelas_kesalahan()
        self.global_ = self.buat_modul_env()
        self.kedalaman = 0
        self.jalur = list(jalur) if jalur is not None else [os.getcwd()]
        self.jalur += [d for d in os.environ.get("SATUNUSA_PATH", "").split(os.pathsep) if d]
        self.modul_dimuat = {}   # nama modul -> Modul (setiap modul hanya dijalankan sekali)
        self.sedang_dimuat = []  # untuk mendeteksi impor melingkar
        self.sumber = {}         # path -> isi file, untuk laporan error
        self._galat_aktif = []   # error yang sedang ditangani blok 'tangkap'

    def jalankan(self, program, repl=False):
        """Menjalankan daftar pernyataan. Mode repl menampilkan nilai ekspresi (seperti Python)."""
        try:
            for p in program:
                if repl and isinstance(p, Ekspresi):
                    nilai = self.hitung(p.ekspr, self.global_)
                    if nilai is not None:
                        print(tampilkan(nilai, True))
                else:
                    self.eksekusi(p, self.global_)
        except RecursionError:
            self.kedalaman = 0
            raise KesalahanJalan("Perhitungan terlalu bersarang sehingga melewati batas kedalaman", 0, "KesalahanRekursi")

    # --- pernyataan -------------------------------------------------------
    def eksekusi(self, node, env):
        getattr(self, "_eks_" + type(node).__name__)(node, env)

    def _blok(self, badan, env):
        for p in badan:
            self.eksekusi(p, env)

    def _eks_Ekspresi(self, n, env):
        self.hitung(n.ekspr, env)

    def _eks_Tetapkan(self, n, env):
        t = n.target
        if n.op_tambahan and isinstance(t, Nama):
            self._cek_tambahan(t.nama, n.op_tambahan, env, n.baris)
        nilai = self.hitung(n.nilai, env)
        if isinstance(t, Nama):
            self._set_nama(env, t.nama, nilai)
        elif isinstance(t, Atribut):
            self._set_atribut(self.hitung(t.objek, env), t.nama, nilai, t.baris)
        else:
            objek = self.hitung(t.objek, env)
            idx = self.hitung(t.indeks, env)
            self._set_indeks(objek, idx, nilai, t.baris)

    def _set_nama(self, env, nama, nilai):
        """Mengisi variabel; 'global' menulis ke scope modul, 'nonlocal' ke fungsi pembungkus."""
        if nama in env.nama_global:
            env.dasar.nilai[nama] = nilai
        elif nama in env.nonlocal_ke:
            env.nonlocal_ke[nama].nilai[nama] = nilai
        else:
            env.nilai[nama] = nilai

    def _cek_tambahan(self, nama, op, env, baris):
        """x += 1 di dalam fungsi pada variabel luar: tolak dengan petunjuk (seperti Python)."""
        if env is env.dasar or nama in env.nilai or nama in env.nama_global or nama in env.nonlocal_ke:
            return
        e = env.induk
        while e is not None:
            if nama in e.nilai:
                if e is self.bawaan_env:
                    return
                raise KesalahanJalan(pesan_ubah_variabel_luar(nama, op, e is env.dasar), baris, "KesalahanNama")
            e = e.induk

    def _cari_nonlocal(self, nama, env):
        """Mencari scope fungsi pembungkus terdekat yang memiliki variabel 'nama' (scope modul tidak dihitung)."""
        e = env.induk
        while e is not None and e is not e.dasar:
            if nama in e.nama_global:
                return None
            if nama in e.nonlocal_ke:  # fungsi di tengah juga mendeklarasikan nonlocal: ikuti rujukannya
                return e.nonlocal_ke[nama]
            if nama in e.nilai:
                return e
            e = e.induk
        return None

    def _eks_Nonlocal(self, n, env):
        for nama in n.nama:
            if nama in env.nilai:
                raise KesalahanJalan(
                    f"Nama '{nama}' sudah dipakai di fungsi ini (sebagai parameter atau variabel "
                    f"lokal) sebelum 'nonlocal'. Tulis 'nonlocal {nama}' di baris paling awal fungsi",
                    n.baris, "KesalahanNama")
            if nama in env.nama_global:
                raise KesalahanJalan(f"Nama '{nama}' sudah dideklarasikan 'global' di fungsi ini, "
                                     "jadi tidak bisa juga 'nonlocal'", n.baris, "KesalahanNama")
            target = self._cari_nonlocal(nama, env)
            if target is None:
                raise KesalahanJalan(
                    f"Tidak ada variabel '{nama}' milik fungsi pembungkus. 'nonlocal' hanya untuk "
                    "variabel milik fungsi di luar fungsi ini; untuk variabel tingkat atas pakai 'global'",
                    n.baris, "KesalahanNama")
            env.nonlocal_ke[nama] = target

    def _eks_Global(self, n, env):
        for nama in n.nama:
            if nama in env.nilai:
                raise KesalahanJalan(
                    f"Nama '{nama}' sudah dipakai di fungsi ini (sebagai parameter atau variabel "
                    f"lokal) sebelum 'global'. Tulis 'global {nama}' di baris paling awal fungsi",
                    n.baris, "KesalahanNama")
            if nama in env.nonlocal_ke:
                raise KesalahanJalan(f"Nama '{nama}' sudah dideklarasikan 'nonlocal' di fungsi ini, "
                                     "jadi tidak bisa juga 'global'", n.baris, "KesalahanNama")
            env.nama_global.add(nama)

    def _buat_kelas_kesalahan(self):
        """Jenis kesalahan bawaan adalah kelas sungguhan dengan akar Kesalahan (bisa diwarisi)."""
        akar = Kelas("Kesalahan")
        akar.ruang["awal"] = FungsiBawaan("Kesalahan.awal", _awal_kesalahan)
        self.kelas_kesalahan = {"Kesalahan": akar}
        for nama in JENIS_KESALAHAN:
            if nama != "Kesalahan":
                self.kelas_kesalahan[nama] = Kelas(nama, akar)
        self.bawaan_env.nilai.update(self.kelas_kesalahan)

    def _turunan(self, kelas, dasar):
        while kelas is not None:
            if kelas is dasar:
                return True
            kelas = kelas.induk
        return False

    def _adalah_kesalahan(self, kelas):
        return self._turunan(kelas, self.kelas_kesalahan["Kesalahan"])

    def _kelas_tangkap(self, nama, env, baris):
        kelas = self.hitung(Nama(nama, baris), env)
        if not (isinstance(kelas, Kelas) and self._adalah_kesalahan(kelas)):
            raise KesalahanJalan(pesan_bukan_jenis_kesalahan(nama), baris, "KesalahanTipe")
        return kelas

    def _objek_dari_error(self, e):
        """Objek kesalahan untuk 'tangkap sebagai g' (objek yang dilempar, atau dibuat untuk error bawaan)."""
        if e.objek is None:
            kelas = self.kelas_kesalahan.get(e.jenis, self.kelas_kesalahan["Kesalahan"])
            e.objek = Objek(kelas, self)
            e.objek.atribut.update({"pesan": e.pesan, "jenis": e.jenis, "baris": e.baris})
        elif e.objek.atribut.get("baris") is None:
            e.objek.atribut["baris"] = e.baris
        return e.objek

    def _eks_Coba(self, n, env):
        # nama jenis pada 'tangkap' dicari saat 'coba' dijalankan (boleh kelas buatan sendiri atau hasil impor)
        terurai = [(t, [self._kelas_tangkap(nama, env, t.baris) for nama in t.jenis]) for t in n.tangkap]
        try:
            try:
                self._blok(n.badan, env)
            except KesalahanJalan as e:  # hanya error saat program berjalan; hentikan/kembalikan lolos
                objek = self._objek_dari_error(e)
                penangkap = next((t for t, daftar in terurai
                                  if not daftar or any(self._turunan(objek.kelas, k) for k in daftar)), None)
                if penangkap is None:
                    raise
                if penangkap.nama:
                    self._set_nama(env, penangkap.nama, objek)
                self._galat_aktif.append(e)
                try:
                    self._blok(penangkap.badan, env)
                finally:
                    self._galat_aktif.pop()
        finally:  # 'akhirnya' selalu jalan: normal, setelah error, hentikan, lanjutkan, atau kembalikan
            if n.akhirnya is not None:
                self._blok(n.akhirnya, env)

    def _eks_Lempar(self, n, env):
        if n.nilai is None:  # lempar ulang error yang sedang ditangani
            raise self._galat_aktif[-1]
        nilai = self.hitung(n.nilai, env)
        if isinstance(nilai, (Kelas, Objek)):
            kelas = nilai if isinstance(nilai, Kelas) else nilai.kelas
            if not self._adalah_kesalahan(kelas):
                raise KesalahanJalan("'lempar' hanya bisa melempar teks atau objek dari kelas turunan "
                                     f"Kesalahan, bukan {nama_tipe(nilai)}", n.baris, "KesalahanTipe")
            if isinstance(nilai, Kelas):  # lempar KesalahanNol -> objek dibuat tanpa argumen
                nilai = self._buat_objek(nilai, [], n.baris)
            if nilai.atribut.get("baris") is None:
                nilai.atribut["baris"] = n.baris
            galat = KesalahanJalan(tampilkan(nilai.atribut.get("pesan", kelas.nama)), n.baris, kelas.nama)
            galat.objek = nilai
        else:
            galat = KesalahanJalan(tampilkan(nilai), n.baris, "Kesalahan")
        galat.dilempar = True
        raise galat

    # --- kelas dan objek -----------------------------------------------------
    def _eks_DefKelas(self, n, env):
        induk = None
        if n.induk is not None:
            induk = self.hitung(n.induk, env)
            if not isinstance(induk, Kelas):
                raise KesalahanJalan(f"Induk kelas '{n.nama}' harus berupa kelas, bukan {nama_tipe(induk)}",
                                     n.baris, "KesalahanTipe")
        kelas = Kelas(n.nama, induk)
        ruang_nilai = Lingkungan(env)  # untuk menghitung nilai awal variabel kelas
        for p in n.badan:
            if isinstance(p, Fungsi):  # method melihat scope tempat kelas ditulis, bukan isi kelas
                kelas.ruang[p.nama] = FungsiPengguna(p.nama, p.param, p.badan, env, p.baris)
            elif isinstance(p, Tetapkan):
                nilai = self.hitung(p.nilai, ruang_nilai)
                ruang_nilai.nilai[p.target.nama] = kelas.ruang[p.target.nama] = nilai
        self._set_nama(env, n.nama, kelas)

    def _metode_khusus(self, objek, nama, argumen, baris, kegunaan, tanda):
        """Memanggil method khusus (negatif, berisi, ambil_item, ...) milik objek."""
        ada, fn = self._cari_di_kelas(objek.kelas, nama)
        if not (ada and isinstance(fn, FungsiPengguna)):
            raise KesalahanJalan(f"Objek {objek.kelas.nama} belum punya method '{nama}', jadi tidak bisa "
                                 f"{kegunaan}. Tulis method {tanda} di kelas {objek.kelas.nama}",
                                 baris, "KesalahanTipe")
        return self._panggil_terikat(fn, objek, argumen, baris)

    def _hint_operator(self, op, a, b):
        if op not in NAMA_OPERATOR:
            return ""
        if isinstance(a, Objek):
            return (f". Untuk memakai '{op}' pada objek, tulis method '{NAMA_OPERATOR[op]}(diri, lawan)' "
                    f"di kelas {a.kelas.nama}")
        if isinstance(b, Objek):
            nama = NAMA_OPERATOR[LAWAN_PEMBANDING[op]] if op in LAWAN_PEMBANDING else NAMA_OPERATOR[op] + "_kanan"
            return (f". Untuk memakai '{op}' dengan objek di sebelah kanan, tulis method "
                    f"'{nama}(diri, lawan)' di kelas {b.kelas.nama}")
        return ""

    def _cari_di_kelas(self, kelas, nama):
        while kelas is not None:
            if nama in kelas.ruang:
                return True, kelas.ruang[nama]
            kelas = kelas.induk
        return False, None

    def _pesan_atribut(self, objek, nama):
        kelas = objek if isinstance(objek, Kelas) else objek.kelas
        kandidat = set(objek.atribut) if isinstance(objek, Objek) else set()
        k = kelas
        while k is not None:
            kandidat.update(k.ruang)
            k = k.induk
        sebutan = f"Kelas '{kelas.nama}'" if isinstance(objek, Kelas) else f"Objek {kelas.nama}"
        pesan = f"{sebutan} tidak punya atribut atau method '{nama}'."
        saran = difflib.get_close_matches(nama, sorted(kandidat), n=1, cutoff=0.6)
        if saran:
            pesan += f" Maksud kamu '{saran[0]}'?"
        elif kandidat:
            pesan += " Yang ada: " + ", ".join(sorted(kandidat)) + "."
        return pesan

    def _ambil_atribut(self, objek, nama, baris):
        if isinstance(objek, Objek) and nama in objek.atribut:
            return objek.atribut[nama]
        kelas = objek if isinstance(objek, Kelas) else objek.kelas
        ada, nilai = self._cari_di_kelas(kelas, nama)
        if not ada:
            raise KesalahanJalan(self._pesan_atribut(objek, nama), baris, "KesalahanNama")
        if isinstance(objek, Objek) and isinstance(nilai, FungsiPengguna):
            return MetodeTerikat(objek, nilai)
        return nilai

    def _set_atribut(self, objek, nama, nilai, baris):
        if isinstance(objek, Objek):
            objek.atribut[nama] = nilai
        elif isinstance(objek, Kelas):
            objek.ruang[nama] = nilai
        elif isinstance(objek, Modul):
            raise KesalahanJalan(f"Isi modul tidak bisa diubah dari luar ('{objek.nama}.{nama} = ...')",
                                 baris, "KesalahanTipe")
        else:
            raise KesalahanJalan(f"{nama_tipe(objek)} tidak bisa diberi atribut '{nama}'", baris, "KesalahanTipe")

    def _panggil_atribut(self, objek, nama, argumen, baris):
        """objek.nama(...) untuk objek dan kelas."""
        return self.panggil(self._ambil_atribut(objek, nama, baris), argumen, baris, nama)

    def _panggil_terikat(self, fn, objek, argumen, baris):
        if not fn.param:
            raise KesalahanJalan(f"Method '{fn.nama}' tidak punya parameter untuk menerima objeknya; "
                                 "tulis 'diri' sebagai parameter pertama", baris, "KesalahanTipe")
        if len(argumen) != len(fn.param) - 1:
            raise KesalahanJalan(f"Method '{fn.nama}' membutuhkan {len(fn.param) - 1} argumen "
                                 f"(selain objeknya), tetapi diberi {len(argumen)}", baris, "KesalahanTipe")
        return self._panggil_pengguna(fn, [objek] + argumen, baris)

    def _buat_objek(self, kelas, argumen, baris):
        objek = Objek(kelas, self)
        galat = self._adalah_kesalahan(kelas)
        if galat:
            objek.atribut.update({"jenis": kelas.nama, "baris": None})
        ada, awal = self._cari_di_kelas(kelas, "awal")
        if ada and isinstance(awal, FungsiPengguna):
            if len(awal.param) != len(argumen) + 1:  # parameter pertama adalah objeknya
                raise KesalahanJalan(pesan_arity_kelas(kelas.nama, max(len(awal.param) - 1, 0), len(argumen)),
                                     baris, "KesalahanTipe")
            self._panggil_pengguna(awal, [objek] + argumen, baris)
        elif ada and isinstance(awal, FungsiBawaan):  # Kesalahan.awal
            self.panggil(awal, [objek] + argumen, baris, "awal")
        elif argumen:
            raise KesalahanJalan(pesan_kelas_tanpa_awal(kelas.nama, len(argumen)), baris, "KesalahanTipe")
        if galat:
            objek.atribut.setdefault("pesan", kelas.nama)
        return objek

    def teks_objek(self, objek, dalam=False):
        """Teks untuk cetak/f-string: ke_teks bila ada; kesalahan = pesannya; selain itu <NamaKelas>."""
        ada, fn = self._cari_di_kelas(objek.kelas, "ke_teks")
        if ada and isinstance(fn, FungsiPengguna):
            hasil = self._panggil_terikat(fn, objek, [], fn.baris)
            if not isinstance(hasil, str):
                raise KesalahanJalan(f"Method 'ke_teks' harus mengembalikan teks, bukan {nama_tipe(hasil)}",
                                     fn.baris, "KesalahanTipe")
            return hasil
        if self._adalah_kesalahan(objek.kelas):
            pesan = tampilkan(objek.atribut.get("pesan", objek.kelas.nama))
            return f"{objek.kelas.nama}({_kutip(pesan)})" if dalam else pesan
        return f"<{objek.kelas.nama}>"

    def _eks_Jika(self, n, env):
        for kondisi, badan in n.cabang:
            if self.hitung(kondisi, env):
                self._blok(badan, env)
                return
        if n.lain is not None:
            self._blok(n.lain, env)

    def _eks_Selama(self, n, env):
        while self.hitung(n.kondisi, env):
            try:
                self._blok(n.badan, env)
            except _Hentikan:
                break
            except _Lanjutkan:
                continue

    def _eks_Untuk(self, n, env):
        iterabel = self.hitung(n.iterabel, env)
        if isinstance(iterabel, Objek):
            iterabel = self._metode_khusus(iterabel, "iterasi", [], n.baris,
                                           "dipakai di perulangan 'untuk'", "iterasi(diri)")
        if isinstance(iterabel, (list, str)):
            urutan = list(iterabel)
        elif isinstance(iterabel, dict):
            urutan = list(iterabel)
        else:
            raise KesalahanJalan("Perulangan 'untuk' hanya bisa dipakai pada daftar, teks, kamus, "
                                 f"atau rentang(...), bukan {nama_tipe(iterabel)}", n.baris, "KesalahanTipe")
        for item in urutan:
            self._set_nama(env, n.nama, item)
            try:
                self._blok(n.badan, env)
            except _Hentikan:
                break
            except _Lanjutkan:
                continue

    def _eks_Fungsi(self, n, env):
        self._set_nama(env, n.nama, FungsiPengguna(n.nama, n.param, n.badan, env, n.baris))

    def _eks_Kembalikan(self, n, env):
        raise _Kembali(None if n.nilai is None else self.hitung(n.nilai, env))

    def _eks_Hentikan(self, n, env):
        raise _Hentikan()

    def _eks_Lanjutkan(self, n, env):
        raise _Lanjutkan()

    def _eks_Lewati(self, n, env):
        pass

    # --- ekspresi ---------------------------------------------------------
    def hitung(self, node, env):
        return getattr(self, "_hit_" + type(node).__name__)(node, env)

    def _hit_Literal(self, n, env):
        return n.nilai

    def _hit_Nama(self, n, env):
        if n.nama in env.nama_global:
            if n.nama in env.dasar.nilai:
                return env.dasar.nilai[n.nama]
            raise KesalahanJalan(self._pesan_nama(n.nama, env.dasar), n.baris, "KesalahanNama")
        e = env
        while e is not None:
            if n.nama in e.nilai:
                return e.nilai[n.nama]
            e = e.induk
        raise KesalahanJalan(self._pesan_nama(n.nama, env), n.baris, "KesalahanNama")

    def _pesan_nama(self, nama, env):
        return pesan_nama_tak_dikenal(nama, env.semua_nama() | {"Benar", "Salah", "Kosong"})

    # --- modul ---------------------------------------------------------------
    def buat_modul_env(self):
        env = Lingkungan(self.bawaan_env)
        env.dasar = env
        return env

    def _eks_Impor(self, n, env):
        modul = self.muat_modul(n.modul, env, n.baris)
        self._set_nama(env, n.alias or n.modul, modul)

    def _eks_DariImpor(self, n, env):
        modul = self.muat_modul(n.modul, env, n.baris)
        for nama, alias in n.nama:
            self._set_nama(env, alias or nama, self._anggota_modul(modul, nama, n.baris))

    def _anggota_modul(self, modul, nama, baris):
        if nama in modul.ruang:
            return modul.ruang[nama]
        raise KesalahanJalan(pesan_anggota_modul(modul.nama, nama, modul.ruang), baris, "KesalahanModul")

    def _hit_Atribut(self, n, env):
        objek = self.hitung(n.objek, env)
        if isinstance(objek, Modul):
            return self._anggota_modul(objek, n.nama, n.baris)
        if isinstance(objek, (Objek, Kelas)):
            return self._ambil_atribut(objek, n.nama, n.baris)
        jenis = nama_tipe(objek)
        tabel = METHOD.get(jenis, {})
        if n.nama in tabel:
            raise KesalahanJalan(f"Method '{n.nama}' harus dipanggil dengan tanda ( ), "
                                 f"misalnya: objek.{n.nama}()", n.baris, "KesalahanTipe")
        pesan = f"{jenis.capitalize()} tidak punya '{n.nama}'."
        saran = difflib.get_close_matches(n.nama, tabel, n=1, cutoff=0.6)
        if saran:
            pesan += f" Maksud kamu method '{saran[0]}()'?"
        raise KesalahanJalan(pesan, n.baris, "KesalahanNama")

    def _dir_pencarian(self, env):
        dirs = []
        if env.dasar.berkas:  # modul yang mengimpor: cari di foldernya dulu
            dirs.append(os.path.dirname(env.dasar.berkas))
        dirs.extend(self.jalur)
        return dirs

    def muat_modul(self, nama, env, baris):
        if nama in self.modul_dimuat:
            return self.modul_dimuat[nama]
        if nama in self.sedang_dimuat:
            rantai = " -> ".join(self.sedang_dimuat + [nama])
            raise KesalahanJalan(f"Impor melingkar terdeteksi: {rantai}", baris, "KesalahanModul")
        dirs = self._dir_pencarian(env)
        path = next((os.path.abspath(os.path.join(d, nama + ".satu")) for d in dirs
                     if os.path.isfile(os.path.join(d, nama + ".satu"))), None)
        if path is not None:
            modul = self._muat_file(nama, path, baris)
        elif nama in MODUL_BAWAAN:
            modul = Modul(nama, MODUL_BAWAAN[nama]())
        else:
            raise KesalahanJalan(self._pesan_modul(nama, dirs), baris, "KesalahanModul")
        self.modul_dimuat[nama] = modul
        return modul

    def _muat_file(self, nama, path, baris):
        try:
            with open(path, encoding="utf-8") as f:
                kode = f.read()
        except OSError as e:
            raise KesalahanJalan(f"Modul '{nama}' tidak bisa dibaca: {e.strerror}", baris, "KesalahanModul")
        self.sumber[path] = kode
        try:
            program = urai(kode)
        except KesalahanSintaks as e:
            e.berkas, e.kode = path, kode
            raise
        env = self.buat_modul_env()
        env.berkas = path
        self.sedang_dimuat.append(nama)
        try:
            for p in program:
                self.eksekusi(p, env)
        except (KesalahanSintaks, KesalahanJalan) as e:
            if e.berkas is None:
                e.berkas, e.kode = path, kode
            raise
        finally:
            self.sedang_dimuat.pop()
        return Modul(nama, env.nilai, path)

    def _pesan_modul(self, nama, dirs):
        return pesan_modul_tak_ada(nama, dirs)

    def _hit_Interpolasi(self, n, env):
        return "".join(b if isinstance(b, str) else tampilkan(self.hitung(b, env))
                       for b in n.bagian)

    def _hit_Daftar(self, n, env):
        return [self.hitung(u, env) for u in n.unsur]

    def _hit_Kamus(self, n, env):
        hasil = {}
        for k, v in n.pasangan:
            kunci = self.hitung(k, env)
            if isinstance(kunci, (list, dict)):
                raise KesalahanJalan("Kunci kamus tidak boleh berupa daftar atau kamus", n.baris, "KesalahanTipe")
            hasil[kunci] = self.hitung(v, env)
        return hasil

    def _hit_Logika(self, n, env):
        kiri = self.hitung(n.kiri, env)
        if n.op == "dan":
            return self.hitung(n.kanan, env) if kiri else kiri
        return kiri if kiri else self.hitung(n.kanan, env)

    def _hit_Unari(self, n, env):
        nilai = self.hitung(n.operand, env)
        if n.op == "bukan":
            return not nilai
        if isinstance(nilai, (int, float)):
            return -nilai
        if isinstance(nilai, Objek):
            return self._metode_khusus(nilai, "negatif", [], n.baris, "dipakai dengan tanda '-'", "negatif(diri)")
        raise KesalahanJalan(f"Tanda '-' hanya bisa dipakai pada angka, bukan {nama_tipe(nilai)}", n.baris, "KesalahanTipe")

    def _hit_Biner(self, n, env):
        return self._biner(n.op, self.hitung(n.kiri, env), self.hitung(n.kanan, env), n.baris)

    def _biner(self, op, a, b, baris):
        if op == "dalam":
            if isinstance(b, Objek):
                return bool(self._metode_khusus(b, "berisi", [a], baris, "dipakai dengan 'dalam'",
                                                "berisi(diri, nilai)"))
            if not isinstance(b, (str, list, dict)):
                raise KesalahanJalan(f"'dalam' hanya bisa dipakai pada teks, daftar, atau kamus, "
                                     f"bukan {nama_tipe(b)}", baris, "KesalahanTipe")
            try:
                return a in b
            except TypeError:
                raise KesalahanJalan(f"Tidak bisa mencari {nama_tipe(a)} di dalam {nama_tipe(b)}", baris, "KesalahanTipe")
        try:
            hasil = OPERASI[op](a, b)
        except ZeroDivisionError:
            raise KesalahanJalan("Tidak bisa membagi dengan nol", baris, "KesalahanNol")
        except OverflowError:
            raise KesalahanJalan("Hasil perhitungan terlalu besar", baris, "KesalahanNilai")
        except TypeError:
            raise KesalahanJalan(self._pesan_tipe(op, a, b), baris, "KesalahanTipe")
        if isinstance(hasil, complex):
            raise KesalahanJalan("Hasil perpangkatan ini bukan bilangan riil", baris, "KesalahanNilai")
        return hasil

    def _pesan_tipe(self, op, a, b):
        ta, tb = nama_tipe(a), nama_tipe(b)
        if op in ("<", ">", "<=", ">="):
            return (f"Tidak bisa membandingkan {ta} dengan {tb} menggunakan '{op}'"
                    + self._hint_operator(op, a, b))
        pesan = f"Tidak bisa {KATA_OPERASI[op]} {ta} dan {tb} dengan '{op}'"
        if op == "+" and {ta, tb} == {"teks", "angka"}:
            pesan += ('. Cara termudah: pakai teks f, misalnya f"Umur {umur}". '
                      "Atau ubah dengan teks(...) / bulat(...) / desimal(...)")
        return pesan + self._hint_operator(op, a, b)

    def _hit_Indeks(self, n, env):
        return self._ambil_indeks(self.hitung(n.objek, env), self.hitung(n.indeks, env), n.baris)

    def _cek_indeks_bulat(self, objek, idx, baris):
        if not isinstance(idx, int) or isinstance(idx, bool):
            raise KesalahanJalan(f"Indeks {nama_tipe(objek)} harus berupa bilangan bulat, "
                                 f"bukan {nama_tipe(idx)}", baris, "KesalahanTipe")

    def _ambil_indeks(self, objek, idx, baris):
        if isinstance(objek, Objek):
            return self._metode_khusus(objek, "ambil_item", [idx], baris, "diakses dengan [ ]",
                                       "ambil_item(diri, kunci)")
        if isinstance(objek, (list, str)):
            self._cek_indeks_bulat(objek, idx, baris)
            try:
                return objek[idx]
            except IndexError:
                raise KesalahanJalan(f"Indeks {idx} di luar jangkauan: {nama_tipe(objek)} ini "
                                     f"berisi {len(objek)} unsur (indeks dimulai dari 0)", baris, "KesalahanIndeks")
        if isinstance(objek, dict):
            try:
                return objek[idx]
            except KeyError:
                raise KesalahanJalan(f"Kunci {tampilkan(idx, True)} tidak ada di kamus", baris, "KesalahanKunci")
            except TypeError:
                raise KesalahanJalan("Kunci kamus tidak boleh berupa daftar atau kamus", baris, "KesalahanTipe")
        raise KesalahanJalan(f"{nama_tipe(objek)} tidak bisa diakses dengan [ ]", baris, "KesalahanTipe")

    def _set_indeks(self, objek, idx, nilai, baris):
        if isinstance(objek, Objek):
            self._metode_khusus(objek, "isi_item", [idx, nilai], baris, "diisi dengan [ ]",
                                "isi_item(diri, kunci, nilai)")
            return
        if isinstance(objek, list):
            self._cek_indeks_bulat(objek, idx, baris)
            try:
                objek[idx] = nilai
            except IndexError:
                raise KesalahanJalan(f"Indeks {idx} di luar jangkauan: daftar ini "
                                     f"berisi {len(objek)} unsur (indeks dimulai dari 0)", baris, "KesalahanIndeks")
        elif isinstance(objek, dict):
            if isinstance(idx, (list, dict)):
                raise KesalahanJalan("Kunci kamus tidak boleh berupa daftar atau kamus", baris, "KesalahanTipe")
            objek[idx] = nilai
        elif isinstance(objek, str):
            raise KesalahanJalan("Teks tidak bisa diubah per huruf; buat teks baru sebagai gantinya", baris, "KesalahanTipe")
        else:
            raise KesalahanJalan(f"{nama_tipe(objek)} tidak bisa diisi dengan [ ]", baris, "KesalahanTipe")

    def _hit_Panggil(self, n, env):
        fn = self.hitung(n.fungsi, env)
        argumen = [self.hitung(a, env) for a in n.argumen]
        nama = n.fungsi.nama if isinstance(n.fungsi, Nama) else None
        return self.panggil(fn, argumen, n.baris, nama)

    def panggil(self, fn, argumen, baris, nama=None):
        if isinstance(fn, FungsiBawaan):
            try:
                return fn.fn(*argumen)
            except GalatBawaan as e:
                raise KesalahanJalan(str(e), baris, e.jenis)
            except TypeError:
                raise KesalahanJalan(f"Jumlah argumen untuk '{fn.nama}()' tidak sesuai", baris, "KesalahanTipe")
            except (ValueError, ArithmeticError):
                raise KesalahanJalan(f"Nilai yang diberikan tidak bisa diproses oleh '{fn.nama}()'", baris, "KesalahanNilai")
        if isinstance(fn, FungsiPengguna):
            return self._panggil_pengguna(fn, argumen, baris)
        if isinstance(fn, MetodeTerikat):
            return self._panggil_terikat(fn.fungsi, fn.objek, argumen, baris)
        if isinstance(fn, Kelas):
            return self._buat_objek(fn, argumen, baris)
        nama = nama or nama_tipe(fn)
        raise KesalahanJalan(f"'{nama}' adalah {nama_tipe(fn)}, bukan fungsi, "
                             "jadi tidak bisa dipanggil dengan tanda ( )", baris, "KesalahanTipe")

    def _hit_PanggilMethod(self, n, env):
        objek = self.hitung(n.objek, env)
        argumen = [self.hitung(a, env) for a in n.argumen]
        if isinstance(objek, Modul):
            return self.panggil(self._anggota_modul(objek, n.nama, n.baris), argumen, n.baris, n.nama)
        if isinstance(objek, (Objek, Kelas)):
            return self._panggil_atribut(objek, n.nama, argumen, n.baris)
        jenis = nama_tipe(objek)
        tabel = METHOD.get(jenis)
        if tabel is None:
            raise KesalahanJalan(f"{jenis} tidak punya method apa pun, "
                                 f"jadi '.{n.nama}()' tidak bisa dipakai", n.baris, "KesalahanNama")
        if n.nama not in tabel:
            saran = difflib.get_close_matches(n.nama, tabel, n=1, cutoff=0.6)
            pesan = f"{jenis.capitalize()} tidak punya method '{n.nama}'."
            if saran:
                pesan += f" Maksud kamu '{saran[0]}'?"
            else:
                pesan += " Method yang tersedia: " + ", ".join(sorted(tabel)) + "."
            raise KesalahanJalan(pesan, n.baris, "KesalahanNama")
        fn, minimal, maksimal = tabel[n.nama]
        if not minimal <= len(argumen) <= maksimal:
            butuh = f"{minimal}" if minimal == maksimal else f"{minimal} sampai {maksimal}"
            raise KesalahanJalan(f"Method '{n.nama}' pada {jenis} membutuhkan {butuh} argumen, "
                                 f"tetapi diberi {len(argumen)}", n.baris, "KesalahanTipe")
        try:
            return fn(objek, *argumen)
        except GalatBawaan as e:
            raise KesalahanJalan(str(e), n.baris, e.jenis)

    def _panggil_pengguna(self, fn, argumen, baris):
        if len(argumen) != len(fn.param):
            raise KesalahanJalan(pesan_arity_fungsi(fn.nama, len(fn.param), len(argumen)), baris, "KesalahanTipe")
        if self.kedalaman >= self.KEDALAMAN_MAKS:
            raise KesalahanJalan(f"Pemanggilan fungsi bersarang terlalu dalam (lebih dari "
                                 f"{self.KEDALAMAN_MAKS}). Apakah ada rekursi yang tidak pernah berhenti?",
                                 baris, "KesalahanRekursi")
        lokal = Lingkungan(fn.lingkungan)
        lokal.nilai.update(zip(fn.param, argumen))
        self.kedalaman += 1
        try:
            self._blok(fn.badan, lokal)
        except _Kembali as k:
            return k.nilai
        except KesalahanJalan as e:
            if fn.berkas and e.berkas is None:  # error terjadi di fungsi milik file modul
                e.berkas, e.kode = fn.berkas, self.sumber.get(fn.berkas)
            raise
        finally:
            self.kedalaman -= 1
        return None
