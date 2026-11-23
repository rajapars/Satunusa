"""Interpreter Satunusa: menjalankan AST hasil parser (tree-walking).

Nilai Satunusa dipetakan ke nilai Python:
    angka -> int/float, teks -> str, Benar/Salah -> bool, Kosong -> None,
    daftar -> list, kamus -> dict.
"""
import difflib
import operator
import sys

from .parser import Ekspresi, Nama


class KesalahanJalan(Exception):
    """Kesalahan yang terjadi ketika program sedang berjalan."""

    def __init__(self, pesan, baris):
        super().__init__(f"Baris {baris}: {pesan}")
        self.pesan, self.baris = pesan, baris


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

    def semua_nama(self):
        env, nama = self, set()
        while env is not None:
            nama.update(env.nilai)
            env = env.induk
        return nama


class FungsiPengguna:
    def __init__(self, nama, param, badan, lingkungan):
        self.nama, self.param, self.badan, self.lingkungan = nama, param, badan, lingkungan


class FungsiBawaan:
    def __init__(self, nama, fn):
        self.nama, self.fn = nama, fn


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
    return str(v)


# ----------------------------------------------------------------------------
# Fungsi bawaan
# ----------------------------------------------------------------------------

def _cetak(*arg):
    print(" ".join(tampilkan(a) for a in arg))


def _masukan(pesan=""):
    return input(tampilkan(pesan))


def _panjang(x):
    if isinstance(x, (str, list, dict)):
        return len(x)
    raise GalatBawaan(f"panjang() hanya bisa dipakai pada teks, daftar, atau kamus, "
                      f"bukan {nama_tipe(x)}")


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


def _tambah(daftar, nilai):
    if not isinstance(daftar, list):
        raise GalatBawaan(f"tambah() butuh daftar di argumen pertama, bukan {nama_tipe(daftar)}")
    daftar.append(nilai)


def _mutlak(x):
    if isinstance(x, (int, float)) and not isinstance(x, bool):
        return abs(x)
    raise GalatBawaan(f"mutlak() hanya bisa dipakai pada angka, bukan {nama_tipe(x)}")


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


def _jumlah(daftar):
    if not isinstance(daftar, list):
        raise GalatBawaan(f"jumlah() butuh daftar, bukan {nama_tipe(daftar)}")
    try:
        return sum(daftar)
    except TypeError:
        raise GalatBawaan("jumlah() hanya bisa menjumlahkan daftar yang isinya angka semua")


def _urutkan(daftar):
    if not isinstance(daftar, list):
        raise GalatBawaan(f"urutkan() butuh daftar, bukan {nama_tipe(daftar)}")
    try:
        return sorted(daftar)
    except TypeError:
        raise GalatBawaan("urutkan() tidak bisa mengurutkan daftar berisi jenis nilai yang berbeda")


BAWAAN = {
    "cetak": _cetak, "masukan": _masukan, "panjang": _panjang, "rentang": _rentang,
    "teks": _teks, "bulat": _bulat, "desimal": _desimal, "tambah": _tambah,
    "mutlak": _mutlak, "maksimum": _maksimum, "minimum": _minimum, "jumlah": _jumlah,
    "urutkan": _urutkan, "jenis": nama_tipe,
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
# Interpreter
# ----------------------------------------------------------------------------

class Interpreter:
    KEDALAMAN_MAKS = 400  # batas pemanggilan fungsi bersarang

    def __init__(self):
        sys.setrecursionlimit(max(sys.getrecursionlimit(), 20000))
        self.global_ = Lingkungan()
        for nama, fn in BAWAAN.items():
            self.global_.nilai[nama] = FungsiBawaan(nama, fn)
        self.kedalaman = 0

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
        nilai = self.hitung(n.nilai, env)
        t = n.target
        if isinstance(t, Nama):
            env.nilai[t.nama] = nilai
        else:
            objek = self.hitung(t.objek, env)
            idx = self.hitung(t.indeks, env)
            self._set_indeks(objek, idx, nilai, t.baris)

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
            env.nilai[n.nama] = item
            try:
                self._blok(n.badan, env)
            except _Hentikan:
                break
            except _Lanjutkan:
                continue

    def _eks_Fungsi(self, n, env):
        env.nilai[n.nama] = FungsiPengguna(n.nama, n.param, n.badan, env)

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
        if saran:
            pesan += f" Maksud kamu '{saran[0]}'?"
        return pesan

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
            pesan += (". Ubah angka menjadi teks dengan teks(...), "
                      "atau teks menjadi angka dengan bulat(...) / desimal(...)")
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
        if isinstance(fn, FungsiBawaan):
            try:
                return fn.fn(*argumen)
            except GalatBawaan as e:
                raise KesalahanJalan(str(e), n.baris)
            except TypeError:
                raise KesalahanJalan(f"Jumlah argumen untuk '{fn.nama}()' tidak sesuai", n.baris)
        if isinstance(fn, FungsiPengguna):
            return self._panggil_pengguna(fn, argumen, n.baris)
        nama = n.fungsi.nama if isinstance(n.fungsi, Nama) else nama_tipe(fn)
        raise KesalahanJalan(f"'{nama}' adalah {nama_tipe(fn)}, bukan fungsi, "
                             "jadi tidak bisa dipanggil dengan tanda ( )", n.baris)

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
        finally:
            self.kedalaman -= 1
        return None
