"""Analisis statis Satunusa: menemukan masalah tanpa menjalankan program.

Dipakai oleh server bahasa (garis merah di editor) dan `satunusa --periksa`. Pesannya sama persis
dengan pesan interpreter karena memakai fungsi pesan bersama di interpreter.py.

Prinsip: lebih baik melewatkan masalah daripada menuduh kode yang benar. Pemeriksaan hanya
melaporkan hal yang pasti salah menurut aturan bahasa:

- kesalahan penulisan (sintaks) dari lexer/parser,
- nama yang tidak didefinisikan di mana pun yang terlihat (beserta saran "Maksud kamu ...?"),
- `x += 1` pada variabel luar tanpa `global` / `nonlocal`,
- jumlah argumen yang salah untuk fungsi atau kelas yang hanya didefinisikan satu kali,
- modul atau isi modul yang tidak ada, dan `tangkap` dengan nama yang bukan jenis kesalahan,
- pembagian dengan angka nol literal (peringatan).
"""
import os
from dataclasses import dataclass
from typing import Optional

from . import parser as P
from .interpreter import (BAWAAN, HINT_FUNGSI_LAMA, MODUL_BAWAAN, pesan_anggota_modul, pesan_arity_fungsi,
                          pesan_arity_kelas, pesan_bukan_jenis_kesalahan, pesan_kelas_tanpa_awal,
                          pesan_modul_tak_ada, pesan_nama_tak_dikenal, pesan_ubah_variabel_luar,
                          saran_anggota_modul, saran_modul, saran_nama)
from .kesalahan import JENIS_KESALAHAN
from .lexer import KesalahanSintaks

NAMA_BAWAAN = set(BAWAAN) | set(JENIS_KESALAHAN)
_CACHE_INFO = {}  # (path, mtime_ns) -> {nama: (jenis, rincian)} di tingkat atas modul, atau None


@dataclass
class Temuan:
    baris: int       # mulai dari 1
    kolom: int       # mulai dari 1 (dalam titik kode, bukan UTF-16)
    panjang: int     # jumlah karakter yang digarisbawahi
    pesan: str
    jenis: str       # KesalahanSintaks, KesalahanNama, KesalahanTipe, KesalahanModul, KesalahanNol
    tingkat: str = "error"            # "error" atau "peringatan"
    perbaikan: Optional[dict] = None  # perbaikan otomatis, lihat suntingan()


# ----------------------------------------------------------------------------
# Utilitas teks
# ----------------------------------------------------------------------------

def akhir_kode(teks):
    """Indeks tepat setelah karakter kode terakhir di baris (tanpa spasi akhir dan komentar #)."""
    kutip, i, akhir = None, 0, 0
    while i < len(teks):
        c = teks[i]
        if kutip:
            if c == "\\":
                i += 1
            elif c == kutip:
                kutip = None
            akhir = i + 1
        elif c == "#":
            break
        elif c in "\"'":
            kutip = c
            akhir = i + 1
        elif not c.isspace():
            akhir = i + 1
        i += 1
    return akhir


def _panjang_token(teks, i):
    if i >= len(teks):
        return 0
    c = teks[i]
    if c.isalnum() or c == "_":
        j = i
        while j < len(teks) and (teks[j].isalnum() or teks[j] == "_"):
            j += 1
        return j - i
    if c in "\"'":
        j = i + 1
        while j < len(teks) and teks[j] != c:
            j += 2 if teks[j] == "\\" else 1
        return min(j + 1, len(teks)) - i
    if teks[i:i + 2] in ("==", "!=", "<=", ">=", "**", "//", "+=", "-=", "*=", "/="):
        return 2
    return 1


def _temuan_sintaks(e, kode):
    baris_kode = kode.split("\n")
    baris = min(max(e.baris, 1), len(baris_kode))
    teks = baris_kode[baris - 1].rstrip("\r")
    kolom = e.kolom
    if kolom > len(teks):  # error di akhir baris (misalnya ':' terlupa): tandai karakter terakhir
        kolom_tanda, panjang = max(len(teks), 1), (1 if teks else 0)
    else:
        kolom_tanda, panjang = kolom, _panjang_token(teks, kolom - 1)
    perbaikan = dict(e.saran) if getattr(e, "saran", None) else None
    if perbaikan and perbaikan["jenis"] == "sisip_titik_dua":
        pos = min(kolom - 1, akhir_kode(teks))
        while pos > 0 and teks[pos - 1].isspace():
            pos -= 1
        perbaikan = {"jenis": "sisip", "teks": ":", "baris": baris, "kolom": pos, "judul": perbaikan["judul"]}
    return Temuan(baris, kolom_tanda, panjang, e.pesan, "KesalahanSintaks", "error", perbaikan)


def suntingan(kode, temuan):
    """Perbaikan sebagai daftar suntingan (baris0, kolom0, baris_akhir0, kolom_akhir0, teks).

    Semua nomor mulai dari 0 dan kolom dihitung dalam titik kode.
    """
    f = temuan.perbaikan
    if not f:
        return []
    baris = kode.split("\n")
    jenis = f["jenis"]
    if jenis == "ganti":
        i = temuan.baris - 1
        return [(i, temuan.kolom - 1, i, temuan.kolom - 1 + temuan.panjang, f["teks"])]
    if jenis == "sisip":
        i = f["baris"] - 1
        return [(i, f["kolom"], i, f["kolom"], f["teks"])]
    if jenis == "sisip_awal":
        return [(0, 0, 0, 0, f["teks"])]
    if jenis == "sisip_baris":
        i = f["baris"] - 1
        teks_baris = baris[i] if i < len(baris) else ""
        indentasi = teks_baris[:len(teks_baris) - len(teks_baris.lstrip())]
        return [(i, 0, i, 0, f"{indentasi}{f['teks']}\n")]
    return []


# ----------------------------------------------------------------------------
# Analisis
# ----------------------------------------------------------------------------

class Lingkup:
    def __init__(self, jenis, induk=None, node=None):
        self.jenis = jenis          # "modul", "fungsi", atau "kelas"
        self.induk = induk
        self.node = node            # Fungsi / DefKelas pemilik lingkup
        self.ikatan = {}            # nama -> daftar definisi (node Fungsi/DefKelas atau string penanda)
        self.global_ = set()
        self.nonlocal_ = set()
        self.kelas_pemilik = None   # DefKelas yang memiliki method ini (untuk lingkup method)


def _dirs_dari_lingkungan():
    return [d for d in os.environ.get("SATUNUSA_PATH", "").split(os.pathsep) if d]


class Penganalisis:
    def __init__(self, folder=None, jalur=None):
        self.folder = folder
        self.dirs = ([folder] if folder else []) + _dirs_dari_lingkungan() + list(jalur or [])
        self.temuan = []
        self.modul = Lingkup("modul")
        self.lingkup_kelas = {}  # id(DefKelas) -> Lingkup tempat kelas itu ditulis

    # --- alur utama -----------------------------------------------------------
    def analisis(self, program):
        self.pra_global(program)
        self.kumpulkan(self.modul, program)
        self.periksa_badan(self.modul, program)
        unik, terlihat = [], set()
        for t in sorted(self.temuan, key=lambda t: (t.baris, t.kolom)):
            kunci = (t.baris, t.kolom, t.pesan)
            if kunci not in terlihat:
                terlihat.add(kunci)
                unik.append(t)
        return unik

    def tambah(self, baris, kolom, panjang, pesan, jenis, tingkat="error", perbaikan=None):
        self.temuan.append(Temuan(baris, max(kolom, 1), max(panjang, 1), pesan, jenis, tingkat, perbaikan))

    # --- pengumpulan ikatan (nama apa yang terdefinisi di tiap lingkup) -----------
    @staticmethod
    def _anak(p):
        """Badan bersarang di lingkup yang sama (jika/selama/untuk/coba)."""
        if isinstance(p, P.Jika):
            for _, badan in p.cabang:
                yield badan
            if p.lain is not None:
                yield p.lain
        elif isinstance(p, (P.Selama, P.Untuk)):
            yield p.badan
        elif isinstance(p, P.Coba):
            yield p.badan
            for t in p.tangkap:
                yield t.badan
            if p.akhirnya is not None:
                yield p.akhirnya

    def pra_global(self, badan):
        """'global x' di fungsi mana pun membuat x terdefinisi di tingkat modul (dicatat sebelum analisis)."""
        for p in badan:
            if isinstance(p, P.Global):
                for nama in p.nama:
                    self.modul.ikatan.setdefault(nama, []).append("global")
            elif isinstance(p, (P.Fungsi, P.DefKelas)):
                self.pra_global(p.badan)
            for b in self._anak(p):
                self.pra_global(b)

    def kumpulkan(self, lingkup, badan):
        self._deklarasi(lingkup, badan)
        self._ikat_badan(lingkup, badan)

    def _deklarasi(self, lingkup, badan):
        for p in badan:
            if isinstance(p, P.Global):
                lingkup.global_.update(p.nama)
            elif isinstance(p, P.Nonlocal):
                lingkup.nonlocal_.update(p.nama)
            for b in self._anak(p):
                self._deklarasi(lingkup, b)

    def _ikat(self, lingkup, nama, definisi):
        if nama in lingkup.global_:
            self.modul.ikatan.setdefault(nama, []).append(definisi)
        elif nama not in lingkup.nonlocal_:
            lingkup.ikatan.setdefault(nama, []).append(definisi)

    def _ikat_badan(self, lingkup, badan):
        """Penanda ikatan: node Fungsi/DefKelas, atau 'param' / 'global' / ('tetapan', nilai) / ('untuk', iterabel) /
        ('impor_modul', modul) / ('impor_nama', modul, nama) / ('tangkap', Tangkap)."""
        for p in badan:
            if isinstance(p, P.Tetapkan):
                if isinstance(p.target, P.Nama) and not p.op_tambahan:  # x += 1 tidak membuat variabel baru
                    self._ikat(lingkup, p.target.nama, ("tetapan", p.nilai))
            elif isinstance(p, P.Untuk):
                self._ikat(lingkup, p.nama, ("untuk", p.iterabel))
            elif isinstance(p, (P.Fungsi, P.DefKelas)):
                self._ikat(lingkup, p.nama, p)
                if isinstance(p, P.DefKelas):
                    self.lingkup_kelas[id(p)] = lingkup
            elif isinstance(p, P.Impor):
                self._ikat(lingkup, p.alias or p.modul, ("impor_modul", p.modul))
            elif isinstance(p, P.DariImpor):
                for nama, alias in p.nama:
                    self._ikat(lingkup, alias or nama, ("impor_nama", p.modul, nama))
            elif isinstance(p, P.Coba):
                for t in p.tangkap:
                    if t.nama:
                        self._ikat(lingkup, t.nama, ("tangkap", t))
            for b in self._anak(p):
                self._ikat_badan(lingkup, b)

    # --- pencarian nama -----------------------------------------------------------
    @staticmethod
    def cari(lingkup, nama):
        while lingkup is not None:
            if nama in lingkup.ikatan:
                return lingkup
            lingkup = lingkup.induk
        return None

    @staticmethod
    def nama_terlihat(lingkup):
        hasil = set()
        while lingkup is not None:
            hasil.update(lingkup.ikatan)
            lingkup = lingkup.induk
        return hasil

    def definisi_tunggal(self, lingkup, nama):
        """Definisi fungsi/kelas bila nama itu hanya terikat sekali (selain itu None: tidak bisa dipastikan)."""
        if lingkup is None:
            return None
        l = self.cari(lingkup, nama)
        if l is None:
            return None
        d = l.ikatan[nama]
        return d[0] if len(d) == 1 and isinstance(d[0], (P.Fungsi, P.DefKelas)) else None

    # --- pemeriksaan pernyataan -----------------------------------------------------
    def periksa_badan(self, lingkup, badan):
        for p in badan:
            self.pernyataan(lingkup, p)

    def pernyataan(self, lingkup, p):
        if isinstance(p, P.Ekspresi):
            self.ekspresi(lingkup, p.ekspr)
        elif isinstance(p, P.Tetapkan):
            self.tetapkan(lingkup, p)
        elif isinstance(p, P.Jika):
            for kondisi, badan in p.cabang:
                self.ekspresi(lingkup, kondisi)
                self.periksa_badan(lingkup, badan)
            if p.lain is not None:
                self.periksa_badan(lingkup, p.lain)
        elif isinstance(p, P.Selama):
            self.ekspresi(lingkup, p.kondisi)
            self.periksa_badan(lingkup, p.badan)
        elif isinstance(p, P.Untuk):
            self.ekspresi(lingkup, p.iterabel)
            self.periksa_badan(lingkup, p.badan)
        elif isinstance(p, P.Fungsi):
            self.fungsi(lingkup, p)
        elif isinstance(p, P.DefKelas):
            self.kelas(lingkup, p)
        elif isinstance(p, (P.Kembalikan, P.Lempar)):
            if p.nilai is not None:
                self.ekspresi(lingkup, p.nilai)
        elif isinstance(p, P.Coba):
            self.coba(lingkup, p)
        elif isinstance(p, P.Impor):
            self.impor(p)
        elif isinstance(p, P.DariImpor):
            self.dari_impor(p)

    def tetapkan(self, lingkup, p):
        t = p.target
        if isinstance(t, P.Nama):
            if p.op_tambahan:
                self.cek_tambahan(lingkup, t, p.op_tambahan)
        elif isinstance(t, P.Indeks):
            self.ekspresi(lingkup, t.objek)
            self.ekspresi(lingkup, t.indeks)
        elif isinstance(t, P.Atribut):
            self.ekspresi(lingkup, t.objek)
        self.ekspresi(lingkup, p.nilai)

    def cek_tambahan(self, lingkup, nama_node, op):
        """x += 1 di dalam fungsi pada variabel milik lingkup luar (sama dengan pemeriksaan saat berjalan)."""
        nama = nama_node.nama
        if lingkup.jenis != "fungsi" or nama in lingkup.ikatan or nama in lingkup.global_ \
                or nama in lingkup.nonlocal_:
            return
        l = lingkup.induk
        while l is not None:
            if nama in l.ikatan:
                ke_global = l.jenis == "modul"
                perbaikan = self.perbaikan_deklarasi(lingkup, nama, "global" if ke_global else "nonlocal")
                self.tambah(nama_node.baris, nama_node.kolom, len(nama),
                            pesan_ubah_variabel_luar(nama, op, ke_global), "KesalahanNama", perbaikan=perbaikan)
                return
            l = l.induk

    @staticmethod
    def perbaikan_deklarasi(lingkup, nama, kata):
        fungsi = lingkup.node
        if fungsi is None or not fungsi.badan or fungsi.badan[0].baris <= fungsi.baris:
            return None  # fungsi satu baris: tidak ada tempat yang jelas untuk menyisipkan
        return {"jenis": "sisip_baris", "baris": fungsi.badan[0].baris, "teks": f"{kata} {nama}",
                "judul": f"Tambahkan '{kata} {nama}' di awal fungsi"}

    def buat_lingkup_fungsi(self, lingkup, p):
        induk = lingkup.induk if lingkup.jenis == "kelas" else lingkup  # method tidak melihat isi kelas
        baru = Lingkup("fungsi", induk, p)
        if lingkup.jenis == "kelas":
            baru.kelas_pemilik = lingkup.node
        for nama in p.param:
            baru.ikatan.setdefault(nama, []).append("param")
        self.kumpulkan(baru, p.badan)
        return baru

    def buat_lingkup_kelas(self, lingkup, p):
        ruang = Lingkup("kelas", lingkup, p)
        self.kumpulkan(ruang, p.badan)
        return ruang

    def fungsi(self, lingkup, p):
        self.periksa_badan(self.buat_lingkup_fungsi(lingkup, p), p.badan)

    def kelas(self, lingkup, p):
        if p.induk is not None:
            self.ekspresi(lingkup, p.induk)
        ruang = self.buat_lingkup_kelas(lingkup, p)
        for s in p.badan:
            if isinstance(s, P.Fungsi):
                self.fungsi(ruang, s)
            elif isinstance(s, P.Tetapkan):
                self.tetapkan(ruang, s)

    # --- lingkup di posisi kursor (untuk hover dan autocomplete) -------------------------------
    def lingkup_di(self, program, baris_kode, baris0):
        """Lingkup terdalam yang berisi baris0 (mulai dari 0), menurut indentasi teks."""
        self.pra_global(program)
        self.kumpulkan(self.modul, program)
        return self._turun(self.modul, program, baris_kode, baris0)

    def _turun(self, lingkup, badan, baris_kode, baris0):
        for p in badan:
            if isinstance(p, (P.Fungsi, P.DefKelas)) and p.baris - 1 < len(baris_kode) \
                    and baris_kode[p.baris - 1].lstrip().startswith(("fungsi", "kelas")) \
                    and dalam_blok(baris_kode, p.baris - 1, baris0):
                baru = (self.buat_lingkup_fungsi(lingkup, p) if isinstance(p, P.Fungsi)
                        else self.buat_lingkup_kelas(lingkup, p))
                return self._turun(baru, p.badan, baris_kode, baris0)
            for b in self._anak(p):
                hasil = self._turun(lingkup, b, baris_kode, baris0)
                if hasil is not lingkup:
                    return hasil
        return lingkup

    def coba(self, lingkup, p):
        self.periksa_badan(lingkup, p.badan)
        for t in p.tangkap:
            for nama, (baris, kolom) in zip(t.jenis, t.posisi_jenis):
                self.jenis_tangkap(lingkup, nama, baris, kolom)
            self.periksa_badan(lingkup, t.badan)
        if p.akhirnya is not None:
            self.periksa_badan(lingkup, p.akhirnya)

    def jenis_tangkap(self, lingkup, nama, baris, kolom):
        l = self.cari(lingkup, nama)
        if l is None:
            if nama in JENIS_KESALAHAN:
                return
            if nama in BAWAAN:
                self.tambah(baris, kolom, len(nama), pesan_bukan_jenis_kesalahan(nama), "KesalahanTipe")
            else:
                self.baca_nama(lingkup, P.Nama(nama, baris, kolom))
            return
        d = l.ikatan[nama]
        if len(d) == 1 and isinstance(d[0], P.DefKelas) and self.bukan_kesalahan(d[0], 0) is True:
            self.tambah(baris, kolom, len(nama), pesan_bukan_jenis_kesalahan(nama), "KesalahanTipe")

    def bukan_kesalahan(self, defn, kedalaman):
        """True: pasti bukan turunan Kesalahan; False: turunan Kesalahan; None: tidak bisa dipastikan."""
        if defn.induk is None:
            return True
        if kedalaman > 20 or not isinstance(defn.induk, P.Nama):
            return None
        lingkup = self.lingkup_kelas.get(id(defn))
        induk = self.definisi_tunggal(lingkup, defn.induk.nama)
        if isinstance(induk, P.DefKelas):
            return self.bukan_kesalahan(induk, kedalaman + 1)
        if lingkup is not None and self.cari(lingkup, defn.induk.nama) is None \
                and defn.induk.nama in JENIS_KESALAHAN:
            return False
        return None

    # --- ekspresi -----------------------------------------------------------------
    def ekspresi(self, lingkup, n):
        if isinstance(n, P.Nama):
            self.baca_nama(lingkup, n)
        elif isinstance(n, P.Daftar):
            for u in n.unsur:
                self.ekspresi(lingkup, u)
        elif isinstance(n, P.Kamus):
            for k, v in n.pasangan:
                self.ekspresi(lingkup, k)
                self.ekspresi(lingkup, v)
        elif isinstance(n, (P.Biner, P.Logika)):
            self.ekspresi(lingkup, n.kiri)
            self.ekspresi(lingkup, n.kanan)
            if isinstance(n, P.Biner):
                self.cek_bagi_nol(n)
        elif isinstance(n, P.Unari):
            self.ekspresi(lingkup, n.operand)
        elif isinstance(n, P.Panggil):
            self.panggilan(lingkup, n)
        elif isinstance(n, P.Indeks):
            self.ekspresi(lingkup, n.objek)
            self.ekspresi(lingkup, n.indeks)
        elif isinstance(n, P.PanggilMethod):
            self.ekspresi(lingkup, n.objek)
            for a in n.argumen:
                self.ekspresi(lingkup, a)
        elif isinstance(n, P.Atribut):
            self.ekspresi(lingkup, n.objek)
        elif isinstance(n, P.Interpolasi):
            for b in n.bagian:
                if not isinstance(b, str):
                    self.ekspresi(lingkup, b)

    def baca_nama(self, lingkup, n):
        if self.cari(lingkup, n.nama) is not None or n.nama in NAMA_BAWAAN:
            return
        kandidat = self.nama_terlihat(lingkup) | NAMA_BAWAAN | {"Benar", "Salah", "Kosong"}
        perbaikan = None
        saran = saran_nama(n.nama, kandidat)
        if n.nama in MODUL_BAWAAN:
            perbaikan = {"jenis": "sisip_awal", "teks": f"impor {n.nama}\n",
                         "judul": f"Tambahkan 'impor {n.nama}' di awal program"}
        elif n.nama not in HINT_FUNGSI_LAMA and saran:
            perbaikan = {"jenis": "ganti", "teks": saran, "judul": f"Ganti dengan '{saran}'"}
        self.tambah(n.baris, n.kolom, len(n.nama), pesan_nama_tak_dikenal(n.nama, kandidat), "KesalahanNama",
                    perbaikan=perbaikan)

    def cek_bagi_nol(self, n):
        if n.op in ("/", "//", "%") and n.kolom and isinstance(n.kanan, P.Literal) \
                and not isinstance(n.kanan.nilai, bool) and n.kanan.nilai == 0:
            self.tambah(n.baris, n.kolom, len(n.op), "Tidak bisa membagi dengan nol", "KesalahanNol",
                        tingkat="peringatan")

    def panggilan(self, lingkup, n):
        self.ekspresi(lingkup, n.fungsi)
        for a in n.argumen:
            self.ekspresi(lingkup, a)
        if not isinstance(n.fungsi, P.Nama):
            return
        defn = self.definisi_tunggal(lingkup, n.fungsi.nama)
        nama = n.fungsi
        if isinstance(defn, P.Fungsi):
            if len(defn.param) != len(n.argumen):
                self.tambah(nama.baris, nama.kolom, len(nama.nama),
                            pesan_arity_fungsi(defn.nama, len(defn.param), len(n.argumen)), "KesalahanTipe")
        elif isinstance(defn, P.DefKelas):
            status, awal = self.konstruktor(defn, 0)
            if status == "ada":
                butuh = max(len(awal.param) - 1, 0)
                if butuh != len(n.argumen):
                    self.tambah(nama.baris, nama.kolom, len(nama.nama),
                                pesan_arity_kelas(defn.nama, butuh, len(n.argumen)), "KesalahanTipe")
            elif status == "tidak_ada" and n.argumen:
                self.tambah(nama.baris, nama.kolom, len(nama.nama),
                            pesan_kelas_tanpa_awal(defn.nama, len(n.argumen)), "KesalahanTipe")

    def konstruktor(self, defn, kedalaman):
        """('ada', fungsi awal) / ('tidak_ada', None) / ('tidak_diketahui', None) untuk sebuah kelas."""
        awal = None
        for p in defn.badan:
            if isinstance(p, P.Fungsi) and p.nama == "awal":
                awal = p  # definisi terakhir menang, seperti saat berjalan
        if awal is not None:
            return "ada", awal
        if defn.induk is None:
            return "tidak_ada", None
        if kedalaman > 20 or not isinstance(defn.induk, P.Nama):
            return "tidak_diketahui", None
        induk = self.definisi_tunggal(self.lingkup_kelas.get(id(defn)), defn.induk.nama)
        if isinstance(induk, P.DefKelas):
            return self.konstruktor(induk, kedalaman + 1)
        return "tidak_diketahui", None

    # --- modul ----------------------------------------------------------------------
    def _jalur_modul(self, nama):
        for d in self.dirs:
            jalan = os.path.join(d, nama + ".satu")
            if os.path.isfile(jalan):
                return jalan
        return None

    def ekspor_modul(self, nama):
        """('ada', himpunan nama atau None) / ('tidak_ada', None) / ('tidak_diketahui', None)."""
        jalan = self._jalur_modul(nama)
        if jalan is not None:
            return "ada", nama_di_berkas(jalan)
        if nama in MODUL_BAWAAN:
            return "ada", set(MODUL_BAWAAN[nama]())
        return ("tidak_ada" if self.folder else "tidak_diketahui"), None

    def modul_tidak_ada(self, nama, baris, kolom):
        saran = saran_modul(nama, self.dirs)
        perbaikan = {"jenis": "ganti", "teks": saran, "judul": f"Ganti dengan '{saran}'"} if saran else None
        self.tambah(baris, kolom, len(nama), pesan_modul_tak_ada(nama, self.dirs), "KesalahanModul",
                    perbaikan=perbaikan)

    def impor(self, p):
        status, _ = self.ekspor_modul(p.modul)
        if status == "tidak_ada":
            self.modul_tidak_ada(p.modul, *p.posisi_modul)

    def dari_impor(self, p):
        status, nama_nama = self.ekspor_modul(p.modul)
        if status == "tidak_ada":
            self.modul_tidak_ada(p.modul, *p.posisi_modul)
        elif status == "ada" and nama_nama is not None:
            for (nama, _), (baris, kolom) in zip(p.nama, p.posisi_nama):
                if nama not in nama_nama:
                    saran = saran_anggota_modul(nama, nama_nama)
                    perbaikan = ({"jenis": "ganti", "teks": saran, "judul": f"Ganti dengan '{saran}'"}
                                 if saran else None)
                    self.tambah(baris, kolom, len(nama), pesan_anggota_modul(p.modul, nama, nama_nama),
                                "KesalahanModul", perbaikan=perbaikan)


def _indentasi(teks):
    return len(teks) - len(teks.lstrip())


def dalam_blok(baris_kode, awal0, baris0):
    """Apakah baris0 berada di dalam blok yang dibuka baris awal0? (menurut indentasi, semua nomor dari 0)."""
    if baris0 <= awal0 or awal0 >= len(baris_kode):
        return False
    dasar = _indentasi(baris_kode[awal0])
    akhir = awal0
    for i in range(awal0 + 1, len(baris_kode)):
        teks = baris_kode[i]
        if not teks.strip() or teks.lstrip().startswith("#"):
            continue  # baris kosong dan komentar tidak mengakhiri blok
        if _indentasi(teks) > dasar:
            akhir = i
        else:
            break
    if baris0 <= akhir:
        return True
    # baris baru yang sedang diketik di bawah isi terakhir blok: masih di dalam bila menjorok lebih dalam
    antara = baris_kode[akhir + 1:baris0]
    kursor = baris_kode[baris0] if baris0 < len(baris_kode) else ""
    return all(not t.strip() or t.lstrip().startswith("#") for t in antara) and _indentasi(kursor) > dasar


def info_di_berkas(jalan):
    """{nama: (jenis, rincian)} untuk nama tingkat atas sebuah berkas modul, atau None bila tidak bisa dibaca.

    jenis: "fungsi" (rincian = tanda, mis. "luas(s)"), "kelas", atau "variabel".
    """
    try:
        kunci = (jalan, os.stat(jalan).st_mtime_ns)
    except OSError:
        return None
    if kunci not in _CACHE_INFO:
        try:
            with open(jalan, encoding="utf-8") as f:
                program = P.urai(f.read())
            pa = Penganalisis()
            pa.pra_global(program)
            pa.kumpulkan(pa.modul, program)
            info = {}
            for nama, definisi in pa.modul.ikatan.items():
                d = definisi[-1]
                if isinstance(d, P.Fungsi):
                    info[nama] = ("fungsi", f"{nama}({', '.join(d.param)})")
                elif isinstance(d, P.DefKelas):
                    info[nama] = ("kelas", nama + (f"({d.induk.nama})" if isinstance(d.induk, P.Nama) else ""))
                else:
                    info[nama] = ("variabel", None)
            _CACHE_INFO[kunci] = info
        except (OSError, KesalahanSintaks, UnicodeDecodeError):
            _CACHE_INFO[kunci] = None
    return _CACHE_INFO[kunci]


def nama_di_berkas(jalan):
    """Himpunan nama yang didefinisikan di tingkat atas sebuah berkas modul, atau None bila tidak bisa dibaca."""
    info = info_di_berkas(jalan)
    return None if info is None else set(info)


# ----------------------------------------------------------------------------
# API publik
# ----------------------------------------------------------------------------

def periksa_lengkap(kode, folder=None, jalur=None):
    """Seperti periksa(), tetapi mengembalikan (temuan, program); program None bila ada kesalahan sintaks."""
    try:
        program = P.urai(kode)
    except KesalahanSintaks as e:
        return [_temuan_sintaks(e, kode)], None
    return Penganalisis(folder, jalur).analisis(program), program


def periksa(kode, folder=None, jalur=None):
    """Menganalisis kode tanpa menjalankannya. Mengembalikan daftar Temuan terurut (baris, kolom).

    folder: folder berkas yang dianalisis (untuk mencari modul); bila None, pemeriksaan "modul tidak
    ditemukan" dilewati. jalur: folder tambahan pencarian modul (selain SATUNUSA_PATH).
    """
    return periksa_lengkap(kode, folder, jalur)[0]


def format_temuan(t, nama_berkas="<kode>"):
    return f"{nama_berkas}:{t.baris}:{t.kolom}: {t.tingkat} [{t.jenis}] {t.pesan}"
