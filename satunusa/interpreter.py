"""Interpreter Satunusa: menjalankan AST hasil parser (tree-walking).

Nilai Satunusa dipetakan ke nilai Python:
    angka -> int/float, teks -> str, Benar/Salah -> bool, Kosong -> None,
    daftar -> list, kamus -> dict.

Fungsi bawaan (cetak, rentang, teks, ...) ada di BAWAAN; operasi milik daftar, teks,
kamus, dan angka ada di METHOD dan dipanggil dengan objek.nama(...).
"""
import difflib
import math
import operator
import os
import random
import sys

from .lexer import KesalahanSintaks
from .parser import Ekspresi, Nama, urai


class KesalahanJalan(Exception):
    """Kesalahan yang terjadi ketika program sedang berjalan."""

    def __init__(self, pesan, baris):
        super().__init__(f"Baris {baris}: {pesan}")
        self.pesan, self.baris = pesan, baris
        self.berkas = None  # diisi bila error berasal dari file modul
        self.kode = None


class GalatBawaan(Exception):
    """Dipakai fungsi bawaan; interpreter menambahkan nomor barisnya."""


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
        self.dasar = induk.dasar if induk is not None else self  # scope tingkat modul
        self.berkas = None  # path file, hanya diisi pada scope modul

    def semua_nama(self):
        env, nama = self, set()
        while env is not None:
            nama.update(env.nilai)
            env = env.induk
        return nama


class FungsiPengguna:
    def __init__(self, nama, param, badan, lingkungan):
        self.nama, self.param, self.badan, self.lingkungan = nama, param, badan, lingkungan
        self.berkas = lingkungan.dasar.berkas  # file tempat fungsi ditulis (None = program utama)


class FungsiBawaan:
    def __init__(self, nama, fn):
        self.nama, self.fn = nama, fn


class Modul:
    def __init__(self, nama, ruang, berkas=None):
        self.nama, self.ruang, self.berkas = nama, ruang, berkas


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
        raise GalatBawaan("Tidak ada masukan yang bisa dibaca (masukan sudah habis)")


def _rentang(*arg):
    if not 1 <= len(arg) <= 3 or not all(isinstance(a, int) and not isinstance(a, bool) for a in arg):
        raise GalatBawaan("rentang() butuh 1 sampai 3 bilangan bulat: rentang(akhir), "
                          "rentang(awal, akhir), atau rentang(awal, akhir, langkah)")
    if len(arg) == 3 and arg[2] == 0:
        raise GalatBawaan("langkah pada rentang() tidak boleh 0")
    return list(range(*arg))


def _teks(x):
    return tampilkan(x)


def _bulat(x):
    if isinstance(x, (int, float, str)):
        try:
            return int(x)
        except (ValueError, OverflowError):
            pass
    raise GalatBawaan(f"Tidak bisa mengubah {tampilkan(x, True)} menjadi bilangan bulat")


def _desimal(x):
    if isinstance(x, (int, float, str)):
        try:
            return float(x)
        except (ValueError, OverflowError):
            pass
    raise GalatBawaan(f"Tidak bisa mengubah {tampilkan(x, True)} menjadi bilangan desimal")


def _kumpulan(nama, arg):
    nilai = list(arg[0]) if len(arg) == 1 and isinstance(arg[0], list) else list(arg)
    if not nilai:
        raise GalatBawaan(f"{nama}() butuh minimal satu nilai")
    return nilai


def _maksimum(*arg):
    try:
        return max(_kumpulan("maksimum", arg))
    except TypeError:
        raise GalatBawaan("maksimum() tidak bisa membandingkan jenis nilai yang berbeda")


def _minimum(*arg):
    try:
        return min(_kumpulan("minimum", arg))
    except TypeError:
        raise GalatBawaan("minimum() tidak bisa membandingkan jenis nilai yang berbeda")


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
        raise GalatBawaan(f"{nama}() butuh bilangan bulat, bukan {nama_tipe(x)}")


def _cek_teks(x, nama):
    if not isinstance(x, str):
        raise GalatBawaan(f"{nama}() butuh teks, bukan {nama_tipe(x)}")


def _cek_kunci(x):
    if isinstance(x, (list, dict)):
        raise GalatBawaan("Kunci kamus tidak boleh berupa daftar atau kamus")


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
        raise GalatBawaan(f"Nilai {tampilkan(x, True)} tidak ada di daftar, jadi tidak bisa dihapus")


@method("daftar", "ambil", 0, 1)
def _d_ambil(d, i=-1):
    _cek_bulat(i, "ambil")
    if not d:
        raise GalatBawaan("Tidak bisa mengambil unsur dari daftar yang kosong")
    try:
        return d.pop(i)
    except IndexError:
        raise GalatBawaan(f"Indeks {i} di luar jangkauan: daftar ini berisi {len(d)} unsur")


@method("daftar", "urutkan")
def _d_urutkan(d):
    try:
        d.sort()
    except TypeError:
        raise GalatBawaan("Tidak bisa mengurutkan daftar yang berisi jenis nilai berbeda")


@method("daftar", "terurut")
def _d_terurut(d):
    try:
        return sorted(d)
    except TypeError:
        raise GalatBawaan("Tidak bisa mengurutkan daftar yang berisi jenis nilai berbeda")


@method("daftar", "balik")
def _d_balik(d):
    d.reverse()


@method("daftar", "jumlah")
def _d_jumlah(d):
    try:
        return sum(d)
    except TypeError:
        raise GalatBawaan("jumlah() hanya bisa dipakai pada daftar yang isinya angka semua")


@method("daftar", "posisi", 1)
def _d_posisi(d, x):
    try:
        return d.index(x)
    except ValueError:
        raise GalatBawaan(f"Nilai {tampilkan(x, True)} tidak ada di daftar")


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
        raise GalatBawaan("Pemisah pada pisah() tidak boleh teks kosong")
    return s.split(pemisah)


@method("teks", "gabung", 1)
def _t_gabung(s, daftar):
    if not isinstance(daftar, list) or not all(isinstance(x, str) for x in daftar):
        raise GalatBawaan("gabung() butuh daftar yang isinya teks semua "
                          "(ubah angka dengan teks(...) dulu)")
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
        raise GalatBawaan(f"Kunci {tampilkan(kunci, True)} tidak ada di kamus")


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
        raise GalatBawaan("Nilai ini tidak bisa dibulatkan")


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
    "jenis": nama_tipe,
}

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
        raise GalatBawaan(f"{nama}() butuh angka, bukan {nama_tipe(x)}")
    return x


def _buat_matematika():
    def akar(x):
        if _angka(x, "akar") < 0:
            raise GalatBawaan("akar() tidak bisa dipakai pada angka negatif")
        return math.sqrt(x)

    def lantai(x):
        try:
            return math.floor(_angka(x, "lantai"))
        except (OverflowError, ValueError):
            raise GalatBawaan("lantai() tidak bisa dipakai pada nilai ini")

    def langit(x):
        try:
            return math.ceil(_angka(x, "langit"))
        except (OverflowError, ValueError):
            raise GalatBawaan("langit() tidak bisa dipakai pada nilai ini")

    def sin(x):
        return math.sin(_angka(x, "sin"))

    def cos(x):
        return math.cos(_angka(x, "cos"))

    def tan(x):
        return math.tan(_angka(x, "tan"))

    def log(x, basis=None):
        if _angka(x, "log") <= 0:
            raise GalatBawaan("log() hanya bisa dipakai pada angka positif")
        if basis is None:
            return math.log(x)
        if _angka(basis, "log") <= 0 or basis == 1:
            raise GalatBawaan("Basis pada log() harus positif dan bukan 1")
        return math.log(x, basis)

    def faktorial(n):
        _cek_bulat(n, "faktorial")
        if n < 0:
            raise GalatBawaan("faktorial() hanya bisa dipakai pada bilangan bulat tidak negatif")
        if n > 5000:
            raise GalatBawaan("faktorial() terlalu besar (maksimal 5000)")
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
            raise GalatBawaan("acak.bulat(a, b) butuh a lebih kecil atau sama dengan b")
        return random.randint(a, b)

    def pecahan():
        return random.random()

    def pilih(x):
        if isinstance(x, (list, str)) and len(x) > 0:
            return random.choice(x)
        raise GalatBawaan("pilih() butuh daftar atau teks yang tidak kosong")

    def kocok(daftar):
        if not isinstance(daftar, list):
            raise GalatBawaan(f"kocok() butuh daftar, bukan {nama_tipe(daftar)}")
        random.shuffle(daftar)

    def benih(n):
        _cek_bulat(n, "benih")
        random.seed(n)

    fungsi = {"bulat": bulat, "pecahan": pecahan, "pilih": pilih, "kocok": kocok, "benih": benih}
    return {k: FungsiBawaan(f"acak.{k}", f) for k, f in fungsi.items()}


MODUL_BAWAAN = {"matematika": _buat_matematika, "acak": _buat_acak}


# ----------------------------------------------------------------------------
# Interpreter
# ----------------------------------------------------------------------------

class Interpreter:
    KEDALAMAN_MAKS = 400  # batas pemanggilan fungsi bersarang

    def __init__(self, jalur=None):
        """jalur: daftar folder tempat mencari file modul (bawaan: folder kerja)."""
        sys.setrecursionlimit(max(sys.getrecursionlimit(), 20000))
        self.bawaan_env = Lingkungan()
        for nama, fn in BAWAAN.items():
            self.bawaan_env.nilai[nama] = FungsiBawaan(nama, fn)
        self.global_ = self.buat_modul_env()
        self.kedalaman = 0
        self.jalur = list(jalur) if jalur is not None else [os.getcwd()]
        self.jalur += [d for d in os.environ.get("SATUNUSA_PATH", "").split(os.pathsep) if d]
        self.modul_dimuat = {}   # nama modul -> Modul (setiap modul hanya dijalankan sekali)
        self.sedang_dimuat = []  # untuk mendeteksi impor melingkar
        self.sumber = {}         # path -> isi file, untuk laporan error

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
            raise KesalahanJalan("Perhitungan terlalu bersarang sehingga melewati batas kedalaman", 0)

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
        else:
            objek = self.hitung(t.objek, env)
            idx = self.hitung(t.indeks, env)
            self._set_indeks(objek, idx, nilai, t.baris)

    def _set_nama(self, env, nama, nilai):
        """Mengisi variabel; nama yang dideklarasikan 'global' ditulis ke scope global."""
        if nama in env.nama_global:
            env.dasar.nilai[nama] = nilai
        else:
            env.nilai[nama] = nilai

    def _cek_tambahan(self, nama, op, env, baris):
        """x += 1 di dalam fungsi pada variabel luar: tolak dengan petunjuk (seperti Python)."""
        if env is env.dasar or nama in env.nilai or nama in env.nama_global:
            return
        e = env.induk
        while e is not None:
            if nama in e.nilai:
                if e is self.bawaan_env:
                    return
                if e is env.dasar:
                    raise KesalahanJalan(
                        f"Variabel '{nama}' berada di luar fungsi, jadi tidak bisa diubah dengan "
                        f"'{op}=' dari dalam fungsi. Jika memang ingin mengubahnya, "
                        f"tulis 'global {nama}' di awal fungsi", baris)
                raise KesalahanJalan(
                    f"Variabel '{nama}' milik fungsi lain di luar fungsi ini, "
                    f"jadi tidak bisa diubah dengan '{op}=' dari sini", baris)
            e = e.induk

    def _eks_Global(self, n, env):
        for nama in n.nama:
            if nama in env.nilai:
                raise KesalahanJalan(
                    f"Nama '{nama}' sudah dipakai di fungsi ini (sebagai parameter atau variabel "
                    f"lokal) sebelum 'global'. Tulis 'global {nama}' di baris paling awal fungsi",
                    n.baris)
            env.nama_global.add(nama)

    def _eks_Coba(self, n, env):
        try:
            self._blok(n.badan, env)
        except KesalahanJalan as e:  # hanya error saat program berjalan; hentikan/kembalikan lolos
            if n.nama_galat:
                self._set_nama(env, n.nama_galat, e.pesan)
            self._blok(n.penangkap, env)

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
        if isinstance(iterabel, (list, str)):
            urutan = list(iterabel)
        elif isinstance(iterabel, dict):
            urutan = list(iterabel)
        else:
            raise KesalahanJalan("Perulangan 'untuk' hanya bisa dipakai pada daftar, teks, kamus, "
                                 f"atau rentang(...), bukan {nama_tipe(iterabel)}", n.baris)
        for item in urutan:
            self._set_nama(env, n.nama, item)
            try:
                self._blok(n.badan, env)
            except _Hentikan:
                break
            except _Lanjutkan:
                continue

    def _eks_Fungsi(self, n, env):
        self._set_nama(env, n.nama, FungsiPengguna(n.nama, n.param, n.badan, env))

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
            raise KesalahanJalan(self._pesan_nama(n.nama, env.dasar), n.baris)
        e = env
        while e is not None:
            if n.nama in e.nilai:
                return e.nilai[n.nama]
            e = e.induk
        raise KesalahanJalan(self._pesan_nama(n.nama, env), n.baris)

    def _pesan_nama(self, nama, env):
        kandidat = list(env.semua_nama() | {"Benar", "Salah", "Kosong"})
        saran = [k for k in kandidat if k.lower() == nama.lower()]
        if not saran:
            saran = difflib.get_close_matches(nama, kandidat, n=1, cutoff=0.7)
        pesan = f"Nama '{nama}' belum didefinisikan."
        if nama in MODUL_BAWAAN:
            return pesan + f" Apakah kamu lupa menulis 'impor {nama}' di awal program?"
        if nama in HINT_FUNGSI_LAMA:
            return pesan + f" Di Satunusa '{nama}' berupa method, tulis misalnya: {HINT_FUNGSI_LAMA[nama]}"
        if saran:
            pesan += f" Maksud kamu '{saran[0]}'?"
        return pesan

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
        publik = sorted(k for k in modul.ruang if not k.startswith("_"))
        pesan = f"Modul '{modul.nama}' tidak punya '{nama}'."
        saran = difflib.get_close_matches(nama, publik, n=1, cutoff=0.6)
        if saran:
            pesan += f" Maksud kamu '{saran[0]}'?"
        elif publik:
            pesan += " Isi modul: " + ", ".join(publik) + "."
        raise KesalahanJalan(pesan, baris)

    def _hit_Atribut(self, n, env):
        objek = self.hitung(n.objek, env)
        if isinstance(objek, Modul):
            return self._anggota_modul(objek, n.nama, n.baris)
        jenis = nama_tipe(objek)
        tabel = METHOD.get(jenis, {})
        if n.nama in tabel:
            raise KesalahanJalan(f"Method '{n.nama}' harus dipanggil dengan tanda ( ), "
                                 f"misalnya: objek.{n.nama}()", n.baris)
        pesan = f"{jenis.capitalize()} tidak punya '{n.nama}'."
        saran = difflib.get_close_matches(n.nama, tabel, n=1, cutoff=0.6)
        if saran:
            pesan += f" Maksud kamu method '{saran[0]}()'?"
        raise KesalahanJalan(pesan, n.baris)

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
            raise KesalahanJalan(f"Impor melingkar terdeteksi: {rantai}", baris)
        dirs = self._dir_pencarian(env)
        path = next((os.path.abspath(os.path.join(d, nama + ".satu")) for d in dirs
                     if os.path.isfile(os.path.join(d, nama + ".satu"))), None)
        if path is not None:
            modul = self._muat_file(nama, path, baris)
        elif nama in MODUL_BAWAAN:
            modul = Modul(nama, MODUL_BAWAAN[nama]())
        else:
            raise KesalahanJalan(self._pesan_modul(nama, dirs), baris)
        self.modul_dimuat[nama] = modul
        return modul

    def _muat_file(self, nama, path, baris):
        try:
            with open(path, encoding="utf-8") as f:
                kode = f.read()
        except OSError as e:
            raise KesalahanJalan(f"Modul '{nama}' tidak bisa dibaca: {e.strerror}", baris)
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
        kandidat = set(MODUL_BAWAAN)
        for d in dirs:
            try:
                kandidat.update(f[:-5] for f in os.listdir(d) if f.endswith(".satu"))
            except OSError:
                pass
        saran = difflib.get_close_matches(nama, sorted(kandidat), n=1, cutoff=0.6)
        pesan = f"Modul '{nama}' tidak ditemukan."
        if saran:
            pesan += f" Maksud kamu '{saran[0]}'?"
        else:
            pesan += " Modul bawaan: " + ", ".join(sorted(MODUL_BAWAAN)) + "."
        return pesan + f" File '{nama}.satu' dicari di: " + ", ".join(dirs)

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
                raise KesalahanJalan("Kunci kamus tidak boleh berupa daftar atau kamus", n.baris)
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
        raise KesalahanJalan(f"Tanda '-' hanya bisa dipakai pada angka, bukan {nama_tipe(nilai)}", n.baris)

    def _hit_Biner(self, n, env):
        return self._biner(n.op, self.hitung(n.kiri, env), self.hitung(n.kanan, env), n.baris)

    def _biner(self, op, a, b, baris):
        if op == "dalam":
            if not isinstance(b, (str, list, dict)):
                raise KesalahanJalan(f"'dalam' hanya bisa dipakai pada teks, daftar, atau kamus, "
                                     f"bukan {nama_tipe(b)}", baris)
            try:
                return a in b
            except TypeError:
                raise KesalahanJalan(f"Tidak bisa mencari {nama_tipe(a)} di dalam {nama_tipe(b)}", baris)
        try:
            hasil = OPERASI[op](a, b)
        except ZeroDivisionError:
            raise KesalahanJalan("Tidak bisa membagi dengan nol", baris)
        except OverflowError:
            raise KesalahanJalan("Hasil perhitungan terlalu besar", baris)
        except TypeError:
            raise KesalahanJalan(self._pesan_tipe(op, a, b), baris)
        if isinstance(hasil, complex):
            raise KesalahanJalan("Hasil perpangkatan ini bukan bilangan riil", baris)
        return hasil

    def _pesan_tipe(self, op, a, b):
        ta, tb = nama_tipe(a), nama_tipe(b)
        if op in ("<", ">", "<=", ">="):
            return f"Tidak bisa membandingkan {ta} dengan {tb} menggunakan '{op}'"
        pesan = f"Tidak bisa {KATA_OPERASI[op]} {ta} dan {tb} dengan '{op}'"
        if op == "+" and {ta, tb} == {"teks", "angka"}:
            pesan += ('. Cara termudah: pakai teks f, misalnya f"Umur {umur}". '
                      "Atau ubah dengan teks(...) / bulat(...) / desimal(...)")
        return pesan

    def _hit_Indeks(self, n, env):
        return self._ambil_indeks(self.hitung(n.objek, env), self.hitung(n.indeks, env), n.baris)

    def _cek_indeks_bulat(self, objek, idx, baris):
        if not isinstance(idx, int) or isinstance(idx, bool):
            raise KesalahanJalan(f"Indeks {nama_tipe(objek)} harus berupa bilangan bulat, "
                                 f"bukan {nama_tipe(idx)}", baris)

    def _ambil_indeks(self, objek, idx, baris):
        if isinstance(objek, (list, str)):
            self._cek_indeks_bulat(objek, idx, baris)
            try:
                return objek[idx]
            except IndexError:
                raise KesalahanJalan(f"Indeks {idx} di luar jangkauan: {nama_tipe(objek)} ini "
                                     f"berisi {len(objek)} unsur (indeks dimulai dari 0)", baris)
        if isinstance(objek, dict):
            try:
                return objek[idx]
            except KeyError:
                raise KesalahanJalan(f"Kunci {tampilkan(idx, True)} tidak ada di kamus", baris)
            except TypeError:
                raise KesalahanJalan("Kunci kamus tidak boleh berupa daftar atau kamus", baris)
        raise KesalahanJalan(f"{nama_tipe(objek)} tidak bisa diakses dengan [ ]", baris)

    def _set_indeks(self, objek, idx, nilai, baris):
        if isinstance(objek, list):
            self._cek_indeks_bulat(objek, idx, baris)
            try:
                objek[idx] = nilai
            except IndexError:
                raise KesalahanJalan(f"Indeks {idx} di luar jangkauan: daftar ini "
                                     f"berisi {len(objek)} unsur (indeks dimulai dari 0)", baris)
        elif isinstance(objek, dict):
            if isinstance(idx, (list, dict)):
                raise KesalahanJalan("Kunci kamus tidak boleh berupa daftar atau kamus", baris)
            objek[idx] = nilai
        elif isinstance(objek, str):
            raise KesalahanJalan("Teks tidak bisa diubah per huruf; buat teks baru sebagai gantinya", baris)
        else:
            raise KesalahanJalan(f"{nama_tipe(objek)} tidak bisa diisi dengan [ ]", baris)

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
                raise KesalahanJalan(str(e), baris)
            except TypeError:
                raise KesalahanJalan(f"Jumlah argumen untuk '{fn.nama}()' tidak sesuai", baris)
            except (ValueError, ArithmeticError):
                raise KesalahanJalan(f"Nilai yang diberikan tidak bisa diproses oleh '{fn.nama}()'", baris)
        if isinstance(fn, FungsiPengguna):
            return self._panggil_pengguna(fn, argumen, baris)
        nama = nama or nama_tipe(fn)
        raise KesalahanJalan(f"'{nama}' adalah {nama_tipe(fn)}, bukan fungsi, "
                             "jadi tidak bisa dipanggil dengan tanda ( )", baris)

    def _hit_PanggilMethod(self, n, env):
        objek = self.hitung(n.objek, env)
        argumen = [self.hitung(a, env) for a in n.argumen]
        if isinstance(objek, Modul):
            return self.panggil(self._anggota_modul(objek, n.nama, n.baris), argumen, n.baris, n.nama)
        jenis = nama_tipe(objek)
        tabel = METHOD.get(jenis)
        if tabel is None:
            raise KesalahanJalan(f"{jenis} tidak punya method apa pun, "
                                 f"jadi '.{n.nama}()' tidak bisa dipakai", n.baris)
        if n.nama not in tabel:
            saran = difflib.get_close_matches(n.nama, tabel, n=1, cutoff=0.6)
            pesan = f"{jenis.capitalize()} tidak punya method '{n.nama}'."
            if saran:
                pesan += f" Maksud kamu '{saran[0]}'?"
            else:
                pesan += " Method yang tersedia: " + ", ".join(sorted(tabel)) + "."
            raise KesalahanJalan(pesan, n.baris)
        fn, minimal, maksimal = tabel[n.nama]
        if not minimal <= len(argumen) <= maksimal:
            butuh = f"{minimal}" if minimal == maksimal else f"{minimal} sampai {maksimal}"
            raise KesalahanJalan(f"Method '{n.nama}' pada {jenis} membutuhkan {butuh} argumen, "
                                 f"tetapi diberi {len(argumen)}", n.baris)
        try:
            return fn(objek, *argumen)
        except GalatBawaan as e:
            raise KesalahanJalan(str(e), n.baris)

    def _panggil_pengguna(self, fn, argumen, baris):
        if len(argumen) != len(fn.param):
            raise KesalahanJalan(f"Fungsi '{fn.nama}' membutuhkan {len(fn.param)} argumen, "
                                 f"tetapi diberi {len(argumen)}", baris)
        if self.kedalaman >= self.KEDALAMAN_MAKS:
            raise KesalahanJalan(f"Pemanggilan fungsi bersarang terlalu dalam (lebih dari "
                                 f"{self.KEDALAMAN_MAKS}). Apakah ada rekursi yang tidak pernah berhenti?",
                                 baris)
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
