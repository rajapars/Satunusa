"""Parser Satunusa: mengubah daftar token menjadi AST (pohon sintaks).

Teknik: recursive descent. Setiap tingkat prioritas operator punya satu method,
dari yang paling lemah (atau) sampai yang paling kuat (pemanggilan fungsi, indeks).
"""
from dataclasses import dataclass, field

from .kesalahan import menangkap_semua
from .lexer import KesalahanSintaks, tokenisasi

# ----------------------------------------------------------------------------
# Node ekspresi
# ----------------------------------------------------------------------------


@dataclass
class Literal:
    nilai: object
    baris: int


@dataclass
class Nama:
    nama: str
    baris: int
    kolom: int = 0


@dataclass
class Daftar:
    unsur: list
    baris: int


@dataclass
class Kamus:
    pasangan: list  # daftar (kunci, nilai)
    baris: int


@dataclass
class Biner:
    op: str
    kiri: object
    kanan: object
    baris: int
    kolom: int = 0


@dataclass
class Logika:
    op: str  # "dan" / "atau"
    kiri: object
    kanan: object
    baris: int


@dataclass
class Unari:
    op: str  # "-" / "bukan"
    operand: object
    baris: int


@dataclass
class Panggil:
    fungsi: object
    argumen: list
    baris: int


@dataclass
class Indeks:
    objek: object
    indeks: object
    baris: int


@dataclass
class Atribut:
    objek: object
    nama: str
    baris: int


@dataclass
class Interpolasi:
    bagian: list  # str atau node ekspresi
    baris: int


@dataclass
class PanggilMethod:
    objek: object
    nama: str
    argumen: list
    baris: int


# ----------------------------------------------------------------------------
# Node pernyataan
# ----------------------------------------------------------------------------


@dataclass
class Ekspresi:
    ekspr: object
    baris: int


@dataclass
class Tetapkan:
    target: object  # Nama atau Indeks
    nilai: object
    baris: int
    op_tambahan: object = None  # "+", "-", "*", "/" untuk x += ...; selain itu None


@dataclass
class Jika:
    cabang: list  # daftar (kondisi, badan) untuk 'jika' dan 'lain jika'
    lain: object  # badan 'lain' atau None
    baris: int


@dataclass
class Selama:
    kondisi: object
    badan: list
    baris: int


@dataclass
class Untuk:
    nama: str
    iterabel: object
    badan: list
    baris: int


@dataclass
class Fungsi:
    nama: str
    param: list
    badan: list
    baris: int


@dataclass
class Kembalikan:
    nilai: object
    baris: int


@dataclass
class DefKelas:
    nama: str
    induk: object  # ekspresi kelas induk atau None
    badan: list
    baris: int


@dataclass
class Global:
    nama: list
    baris: int


@dataclass
class Nonlocal:
    nama: list
    baris: int


@dataclass
class Tangkap:
    jenis: list   # nama jenis kesalahan yang ditangkap; kosong = semua
    nama: object  # nama variabel penampung kesalahan, atau None
    badan: list
    baris: int
    posisi_jenis: list = field(default_factory=list)  # (baris, kolom) tiap nama jenis


@dataclass
class Coba:
    badan: list
    tangkap: list     # daftar Tangkap (dicoba berurutan)
    akhirnya: object  # blok 'akhirnya' atau None
    baris: int


@dataclass
class Lempar:
    nilai: object  # None = lempar ulang error yang sedang ditangani
    baris: int


@dataclass
class Impor:
    modul: str
    alias: object  # nama lain atau None
    baris: int
    posisi_modul: tuple = (0, 0)  # (baris, kolom) nama modul


@dataclass
class DariImpor:
    modul: str
    nama: list  # daftar (nama, alias)
    baris: int
    posisi_modul: tuple = (0, 0)
    posisi_nama: list = field(default_factory=list)  # (baris, kolom) tiap nama yang diimpor


@dataclass
class Hentikan:
    baris: int


@dataclass
class Lanjutkan:
    baris: int


@dataclass
class Lewati:
    baris: int


# ----------------------------------------------------------------------------
# Parser
# ----------------------------------------------------------------------------

OP_PERBANDINGAN = ("==", "!=", "<", ">", "<=", ">=")
OP_TUGAS = ("+=", "-=", "*=", "/=")
NILAI_LITERAL = {"Benar": True, "Salah": False, "Kosong": None}


def deskripsi(tok):
    """Deskripsi token yang enak dibaca untuk pesan error."""
    if tok.jenis == "NEWLINE":
        return "akhir baris"
    if tok.jenis == "EOF":
        return "akhir program"
    if tok.jenis == "INDENT":
        return "indentasi yang tidak diharapkan"
    if tok.jenis == "DEDENT":
        return "akhir blok"
    if tok.jenis == "STRING":
        return f"teks {tok.nilai!r}"
    if tok.jenis == "FSTRING":
        return "teks f"
    return f"'{tok.nilai}'"


class Parser:
    def __init__(self, tokens):
        self.token = tokens
        self.pos = 0
        self.kedalaman_fungsi = 0
        self.kedalaman_loop = 0
        self.kedalaman_tangkap = 0

    # --- utilitas ---------------------------------------------------------
    @property
    def sekarang(self):
        return self.token[self.pos]

    def maju(self):
        tok = self.token[self.pos]
        if tok.jenis != "EOF":
            self.pos += 1
        return tok

    def galat(self, pesan, tok=None, saran=None):
        """saran: perbaikan otomatis untuk editor, misalnya {"jenis": "ganti", "teks": "==", "judul": "..."}."""
        tok = tok or self.sekarang
        e = KesalahanSintaks(pesan, tok.baris, tok.kolom)
        e.saran = saran
        raise e

    def adalah_op(self, *nilai):
        t = self.sekarang
        return t.jenis == "OPERATOR" and t.nilai in nilai

    def adalah_kata(self, *nilai):
        t = self.sekarang
        return t.jenis == "KATA_KUNCI" and t.nilai in nilai

    def intip_kata(self, nilai):
        """Apakah token sesudah token sekarang adalah kata kunci `nilai`?"""
        t = self.token[min(self.pos + 1, len(self.token) - 1)]
        return t.jenis == "KATA_KUNCI" and t.nilai == nilai

    def harap_op(self, nilai, konteks):
        if not self.adalah_op(nilai):
            self.galat(
                f"Seharusnya ada '{nilai}' {konteks}, tetapi ditemukan {deskripsi(self.sekarang)}")
        return self.maju()

    def harap_nama(self, konteks):
        if self.sekarang.jenis != "NAMA":
            self.galat(
                f"Seharusnya ada nama {konteks}, tetapi ditemukan {deskripsi(self.sekarang)}")
        return self.maju()

    def akhir_baris(self):
        t = self.sekarang
        if t.jenis == "NEWLINE":
            self.maju()
        elif t.jenis != "EOF":
            self.galat(f"Ada {deskripsi(t)} yang tidak diharapkan di akhir pernyataan")

    # --- program & pernyataan --------------------------------------------
    def program(self):
        hasil = []
        while self.sekarang.jenis != "EOF":
            hasil.append(self.pernyataan())
        return hasil

    def pernyataan(self):
        t = self.sekarang
        if t.jenis == "INDENT":
            self.galat("Indentasi tidak diharapkan di sini (baris ini bukan bagian dari blok manapun)")
        if self.adalah_awal_kelas():
            return self.pernyataan_kelas()
        if t.jenis == "KATA_KUNCI":
            k = t.nilai
            if k == "jika":
                return self.pernyataan_jika()
            if k == "selama":
                return self.pernyataan_selama()
            if k == "untuk":
                return self.pernyataan_untuk()
            if k == "fungsi":
                return self.pernyataan_fungsi()
            if k == "kembalikan":
                return self.pernyataan_kembalikan()
            if k == "global":
                return self.pernyataan_global()
            if k == "nonlocal":
                return self.pernyataan_nonlocal()
            if k == "impor":
                return self.pernyataan_impor()
            if k == "dari":
                return self.pernyataan_dari()
            if k == "coba":
                return self.pernyataan_coba()
            if k == "lempar":
                return self.pernyataan_lempar()
            if k in ("hentikan", "lanjutkan", "lewati"):
                return self.pernyataan_kontrol()
            if k == "lain":
                self.galat("'lain' harus berada tepat setelah blok 'jika' dengan indentasi yang sama")
            if k == "tangkap":
                self.galat("'tangkap' harus berada tepat setelah blok 'coba' dengan indentasi yang sama")
            if k == "akhirnya":
                self.galat("'akhirnya' harus berada setelah blok 'coba' atau 'tangkap' dengan indentasi yang sama")
        return self.pernyataan_sederhana()

    def pernyataan_sederhana(self):
        awal = self.sekarang
        ekspr = self.ekspresi()
        if self.adalah_op("="):
            if not isinstance(ekspr, (Nama, Indeks, Atribut)):
                self.galat("Sebelah kiri '=' harus berupa nama variabel (atau elemen daftar atau atribut objek), "
                           "misalnya: x = 5")
            self.maju()
            node = Tetapkan(ekspr, self.ekspresi(), awal.baris)
        elif self.adalah_op(*OP_TUGAS):
            if not isinstance(ekspr, (Nama, Indeks, Atribut)):
                self.galat("Sebelah kiri operator ini harus berupa nama variabel, misalnya: x += 1")
            op = self.maju().nilai[0]  # "+=" -> "+"
            nilai = self.ekspresi()
            node = Tetapkan(ekspr, Biner(op, ekspr, nilai, awal.baris), awal.baris, op)
        else:
            node = Ekspresi(ekspr, awal.baris)
        self.akhir_baris()
        return node

    def pernyataan_kontrol(self):
        t = self.sekarang
        if t.nilai in ("hentikan", "lanjutkan") and self.kedalaman_loop == 0:
            self.galat(f"'{t.nilai}' hanya bisa dipakai di dalam perulangan 'selama' atau 'untuk'")
        self.maju()
        self.akhir_baris()
        return {"hentikan": Hentikan, "lanjutkan": Lanjutkan, "lewati": Lewati}[t.nilai](t.baris)

    def pernyataan_coba(self):
        awal = self.maju()
        badan = self.blok("coba")
        daftar, akhirnya = [], None
        while self.adalah_kata("tangkap"):
            t = self.maju()
            if daftar and menangkap_semua(daftar[-1].jenis):
                self.galat("Blok 'tangkap' ini tidak akan pernah dijalankan karena 'tangkap' sebelumnya "
                           "sudah menangkap semua jenis kesalahan. Taruh 'tangkap' tanpa jenis "
                           "di paling akhir", t)
            jenis, posisi = [], []
            if self.sekarang.jenis == "NAMA":
                while True:
                    tok = self.harap_nama("jenis kesalahan setelah 'tangkap'")
                    jenis.append(tok.nilai)
                    posisi.append((tok.baris, tok.kolom))
                    if self.adalah_op(","):
                        self.maju()
                        continue
                    break
            nama = None
            if self.adalah_kata("sebagai"):
                self.maju()
                nama = self.harap_nama("setelah 'sebagai'").nilai
            self.kedalaman_tangkap += 1
            try:
                isi = self.blok("tangkap")
            finally:
                self.kedalaman_tangkap -= 1
            daftar.append(Tangkap(jenis, nama, isi, t.baris, posisi))
        if self.adalah_kata("akhirnya"):
            self.maju()
            akhirnya = self.blok("akhirnya")
        if not daftar and akhirnya is None:
            self.galat("Blok 'coba' harus diikuti blok 'tangkap' atau 'akhirnya' "
                       "dengan indentasi yang sama", awal)
        return Coba(badan, daftar, akhirnya, awal.baris)

    def pernyataan_lempar(self):
        t = self.maju()
        if self.sekarang.jenis in ("NEWLINE", "EOF"):
            if self.kedalaman_tangkap == 0:
                self.galat("'lempar' tanpa nilai hanya bisa dipakai di dalam blok 'tangkap' "
                           "(untuk melempar ulang error). Tulis pesannya, misalnya: "
                           "lempar \"Ada masalah\"", t)
            self.akhir_baris()
            return Lempar(None, t.baris)
        nilai = self.ekspresi()
        self.akhir_baris()
        return Lempar(nilai, t.baris)

    def adalah_awal_kelas(self):
        """'kelas' adalah kata kunci kontekstual: hanya jika diikuti nama (kelas Hewan:)."""
        t = self.sekarang
        depan = self.token[min(self.pos + 1, len(self.token) - 1)]
        return t.jenis == "NAMA" and t.nilai == "kelas" and depan.jenis == "NAMA"

    def pernyataan_kelas(self):
        awal = self.maju()
        nama = self.harap_nama("kelas setelah kata 'kelas'")
        induk = None
        if self.adalah_op("("):
            self.maju()
            induk = self.ekspresi()
            self.harap_op(")", "untuk menutup induk kelas")
        badan = self.blok("kelas")
        for p in badan:
            if isinstance(p, Fungsi):
                if not p.param:
                    raise KesalahanSintaks(
                        f"Method '{p.nama}' harus punya parameter pertama untuk menerima objeknya "
                        f"(biasanya 'diri'), misalnya: fungsi {p.nama}(diri):", p.baris, 1)
            elif isinstance(p, Tetapkan) and isinstance(p.target, Nama):
                pass
            elif not isinstance(p, Lewati):
                raise KesalahanSintaks("Di dalam kelas hanya boleh ada fungsi (method), pengisian variabel "
                                       "kelas (x = ...), dan 'lewati'", p.baris, 1)
        return DefKelas(nama.nilai, induk, badan, awal.baris)

    def pernyataan_impor(self):
        awal = self.maju()
        tok_modul = self.harap_nama("modul setelah 'impor'")
        modul = tok_modul.nilai
        alias = None
        if self.adalah_kata("sebagai"):
            self.maju()
            alias = self.harap_nama("setelah 'sebagai'").nilai
        self.akhir_baris()
        return Impor(modul, alias, awal.baris, (tok_modul.baris, tok_modul.kolom))

    def pernyataan_dari(self):
        awal = self.maju()
        tok_modul = self.harap_nama("modul setelah 'dari'")
        modul = tok_modul.nilai
        if not self.adalah_kata("impor"):
            self.galat(f"Setelah 'dari {modul}' harus ada kata 'impor', "
                       f"tetapi ditemukan {deskripsi(self.sekarang)}")
        self.maju()
        daftar, posisi = [], []
        while True:
            tok_nama = self.harap_nama("yang diimpor setelah 'impor'")
            nama = tok_nama.nilai
            posisi.append((tok_nama.baris, tok_nama.kolom))
            alias = None
            if self.adalah_kata("sebagai"):
                self.maju()
                alias = self.harap_nama("setelah 'sebagai'").nilai
            daftar.append((nama, alias))
            if self.adalah_op(","):
                self.maju()
                continue
            break
        self.akhir_baris()
        return DariImpor(modul, daftar, awal.baris, (tok_modul.baris, tok_modul.kolom), posisi)

    def pernyataan_nonlocal(self):
        t = self.sekarang
        if self.kedalaman_fungsi == 0:
            self.galat("'nonlocal' hanya bisa dipakai di dalam fungsi yang ditulis di dalam fungsi lain")
        if self.kedalaman_fungsi == 1:
            self.galat("'nonlocal' butuh fungsi pembungkus: fungsi ini tidak ditulis di dalam fungsi lain. "
                       "Untuk variabel di luar semua fungsi, pakai 'global'")
        self.maju()
        nama = [self.harap_nama("setelah 'nonlocal'").nilai]
        while self.adalah_op(","):
            self.maju()
            nama.append(self.harap_nama("setelah tanda ','").nilai)
        self.akhir_baris()
        return Nonlocal(nama, t.baris)

    def pernyataan_global(self):
        t = self.sekarang
        if self.kedalaman_fungsi == 0:
            self.galat("'global' hanya bisa dipakai di dalam fungsi "
                       "(variabel di luar fungsi sudah otomatis global)")
        self.maju()
        nama = [self.harap_nama("setelah 'global'").nilai]
        while self.adalah_op(","):
            self.maju()
            nama.append(self.harap_nama("setelah tanda ','").nilai)
        self.akhir_baris()
        return Global(nama, t.baris)

    def pernyataan_kembalikan(self):
        t = self.sekarang
        if self.kedalaman_fungsi == 0:
            self.galat("'kembalikan' hanya bisa dipakai di dalam fungsi")
        self.maju()
        nilai = None if self.sekarang.jenis in ("NEWLINE", "EOF") else self.ekspresi()
        self.akhir_baris()
        return Kembalikan(nilai, t.baris)

    def pernyataan_satu_baris(self, nama):
        """Isi blok yang ditulis sesudah ':' di baris yang sama (hanya satu perintah sederhana)."""
        t = self.sekarang
        if (t.jenis == "KATA_KUNCI" and t.nilai in ("jika", "lain", "selama", "untuk", "fungsi", "coba")) \
                or self.adalah_awal_kelas():
            self.galat(f"Pada penulisan satu baris, isi '{nama}' hanya boleh satu perintah sederhana. "
                       f"Tulis '{t.nilai}' di baris baru dengan indentasi")
        return self.pernyataan()

    def blok(self, nama):
        """Membaca blok: ':' lalu satu perintah di baris yang sama, atau NEWLINE INDENT ... DEDENT."""
        if self.adalah_op("="):
            self.galat(f"Untuk membandingkan nilai di '{nama}' gunakan '==' "
                       "(tanda '=' dipakai untuk mengisi variabel)",
                       saran={"jenis": "ganti", "teks": "==", "judul": "Ganti '=' dengan '=='"})
        if not self.adalah_op(":"):
            self.galat(f"Kamu lupa menulis ':' di akhir baris '{nama}' "
                       f"(ditemukan {deskripsi(self.sekarang)})",
                       saran={"jenis": "sisip_titik_dua", "teks": ":", "judul": "Tambahkan ':'"})
        self.maju()
        if self.sekarang.jenis != "NEWLINE":  # satu baris: jika x > 5: cetak("besar")
            return [self.pernyataan_satu_baris(nama)]
        self.maju()
        if self.sekarang.jenis != "INDENT":
            self.galat(f"Isi blok '{nama}' harus diindentasi (menjorok ke dalam). "
                       "Pakai 'lewati' jika memang sengaja dikosongkan")
        self.maju()
        isi = []
        while self.sekarang.jenis not in ("DEDENT", "EOF"):
            isi.append(self.pernyataan())
        if self.sekarang.jenis == "DEDENT":
            self.maju()
        return isi

    def pernyataan_jika(self):
        awal = self.maju()
        cabang = []
        kondisi = self.ekspresi()
        cabang.append((kondisi, self.blok("jika")))
        while self.adalah_kata("lain") and self.intip_kata("jika"):
            self.maju()  # 'lain'
            self.maju()  # 'jika'
            kondisi = self.ekspresi()
            cabang.append((kondisi, self.blok("lain jika")))
        lain = None
        if self.adalah_kata("lain"):
            self.maju()
            lain = self.blok("lain")
        return Jika(cabang, lain, awal.baris)

    def pernyataan_selama(self):
        awal = self.maju()
        kondisi = self.ekspresi()
        self.kedalaman_loop += 1
        try:
            badan = self.blok("selama")
        finally:
            self.kedalaman_loop -= 1
        return Selama(kondisi, badan, awal.baris)

    def pernyataan_untuk(self):
        awal = self.maju()
        nama = self.harap_nama("sebagai variabel perulangan setelah 'untuk'")
        if not self.adalah_kata("dalam"):
            self.galat(f"Setelah 'untuk {nama.nilai}' harus ada kata 'dalam', "
                       f"tetapi ditemukan {deskripsi(self.sekarang)}")
        self.maju()
        iterabel = self.ekspresi()
        self.kedalaman_loop += 1
        try:
            badan = self.blok("untuk")
        finally:
            self.kedalaman_loop -= 1
        return Untuk(nama.nilai, iterabel, badan, awal.baris)

    def pernyataan_fungsi(self):
        awal = self.maju()
        nama = self.harap_nama("untuk fungsi setelah kata 'fungsi'")
        self.harap_op("(", f"setelah nama fungsi '{nama.nilai}'")
        param = []
        if not self.adalah_op(")"):
            while True:
                p = self.harap_nama("sebagai parameter fungsi")
                if p.nilai in param:
                    self.galat(f"Parameter '{p.nilai}' ditulis dua kali", p)
                param.append(p.nilai)
                if self.adalah_op(","):
                    self.maju()
                    continue
                break
        self.harap_op(")", "untuk menutup daftar parameter")
        loop_lama, self.kedalaman_loop = self.kedalaman_loop, 0
        tangkap_lama, self.kedalaman_tangkap = self.kedalaman_tangkap, 0
        self.kedalaman_fungsi += 1
        try:
            badan = self.blok("fungsi")
        finally:
            self.kedalaman_fungsi -= 1
            self.kedalaman_loop = loop_lama
            self.kedalaman_tangkap = tangkap_lama
        return Fungsi(nama.nilai, param, badan, awal.baris)

    # --- ekspresi (dari prioritas terendah ke tertinggi) -------------------
    def ekspresi(self):
        return self.ekspr_atau()

    def ekspr_atau(self):
        kiri = self.ekspr_dan()
        while self.adalah_kata("atau"):
            t = self.maju()
            kiri = Logika("atau", kiri, self.ekspr_dan(), t.baris)
        return kiri

    def ekspr_dan(self):
        kiri = self.ekspr_bukan()
        while self.adalah_kata("dan"):
            t = self.maju()
            kiri = Logika("dan", kiri, self.ekspr_bukan(), t.baris)
        return kiri

    def ekspr_bukan(self):
        if self.adalah_kata("bukan"):
            t = self.maju()
            return Unari("bukan", self.ekspr_bukan(), t.baris)
        return self.ekspr_banding()

    def adalah_pembanding(self):
        return self.adalah_op(*OP_PERBANDINGAN) or self.adalah_kata("dalam")

    def ekspr_banding(self):
        kiri = self.ekspr_tambah()
        if self.adalah_pembanding():
            t = self.maju()
            kanan = self.ekspr_tambah()
            if self.adalah_pembanding():
                self.galat("Perbandingan berantai (misalnya 1 < x < 5) tidak didukung. "
                           "Pisahkan dengan 'dan': 1 < x dan x < 5")
            return Biner(t.nilai, kiri, kanan, t.baris)
        return kiri

    def ekspr_tambah(self):
        kiri = self.ekspr_kali()
        while self.adalah_op("+", "-"):
            t = self.maju()
            kiri = Biner(t.nilai, kiri, self.ekspr_kali(), t.baris)
        return kiri

    def ekspr_kali(self):
        kiri = self.ekspr_unari()
        while self.adalah_op("*", "/", "//", "%"):
            t = self.maju()
            kiri = Biner(t.nilai, kiri, self.ekspr_unari(), t.baris, t.kolom)
        return kiri

    def ekspr_unari(self):
        if self.adalah_op("-"):
            t = self.maju()
            return Unari("-", self.ekspr_unari(), t.baris)
        return self.ekspr_pangkat()

    def ekspr_pangkat(self):
        kiri = self.ekspr_pascafiks()
        if self.adalah_op("**"):
            t = self.maju()
            return Biner("**", kiri, self.ekspr_unari(), t.baris)  # asosiatif kanan
        return kiri

    def daftar_argumen(self, konteks):
        """Membaca argumen sampai ')' (tanda '(' sudah dibaca)."""
        argumen = []
        if not self.adalah_op(")"):
            while True:
                argumen.append(self.ekspresi())
                if self.adalah_op(","):
                    self.maju()
                    continue
                break
        self.harap_op(")", konteks)
        return argumen

    def ekspr_pascafiks(self):
        ekspr = self.primer()
        while True:
            if self.adalah_op("("):
                t = self.maju()
                argumen = self.daftar_argumen("untuk menutup pemanggilan fungsi")
                ekspr = Panggil(ekspr, argumen, t.baris)
            elif self.adalah_op("."):
                t = self.maju()
                nama = self.harap_nama("setelah tanda '.'")
                if self.adalah_op("("):
                    self.maju()
                    argumen = self.daftar_argumen(f"untuk menutup pemanggilan '{nama.nilai}'")
                    ekspr = PanggilMethod(ekspr, nama.nilai, argumen, t.baris)
                else:
                    ekspr = Atribut(ekspr, nama.nilai, t.baris)
            elif self.adalah_op("["):
                t = self.maju()
                indeks = self.ekspresi()
                self.harap_op("]", "untuk menutup tanda '['")
                ekspr = Indeks(ekspr, indeks, t.baris)
            else:
                return ekspr

    def urai_bagian_f(self, sumber, kolom, tok):
        isi = sumber.strip()
        if not isi:
            raise KesalahanSintaks("Tanda { } di teks f kosong; tulis ekspresi di dalamnya, "
                                   "misalnya {nama}", tok.baris, kolom)
        awal_kosong = len(sumber) - len(sumber.lstrip())
        sub = Parser(tokenisasi(isi, tok.baris, kolom - 1 + awal_kosong))
        ekspr = sub.ekspresi()
        if sub.sekarang.jenis not in ("NEWLINE", "EOF"):
            sub.galat(f"Ada {deskripsi(sub.sekarang)} yang tidak diharapkan di dalam { '{ }' }")
        return ekspr

    def bangun_interpolasi(self, tok):
        bagian = []
        for b in tok.nilai:
            if isinstance(b, str):
                bagian.append(b)
            else:
                bagian.append(self.urai_bagian_f(b[0], b[1], tok))
        return Interpolasi(bagian, tok.baris)

    def primer(self):
        t = self.sekarang
        if t.jenis in ("ANGKA", "STRING"):
            self.maju()
            return Literal(t.nilai, t.baris)
        if t.jenis == "KATA_KUNCI" and t.nilai in NILAI_LITERAL:
            self.maju()
            return Literal(NILAI_LITERAL[t.nilai], t.baris)
        if t.jenis == "FSTRING":
            self.maju()
            return self.bangun_interpolasi(t)
        if t.jenis == "NAMA":
            self.maju()
            return Nama(t.nilai, t.baris, t.kolom)
        if self.adalah_op("("):
            self.maju()
            ekspr = self.ekspresi()
            self.harap_op(")", "untuk menutup tanda kurung '('")
            return ekspr
        if self.adalah_op("["):
            self.maju()
            unsur = []
            while not self.adalah_op("]"):
                unsur.append(self.ekspresi())
                if not self.adalah_op(","):
                    break
                self.maju()
            self.harap_op("]", "untuk menutup daftar")
            return Daftar(unsur, t.baris)
        if self.adalah_op("{"):
            self.maju()
            pasangan = []
            while not self.adalah_op("}"):
                kunci = self.ekspresi()
                self.harap_op(":", "setelah kunci kamus")
                pasangan.append((kunci, self.ekspresi()))
                if not self.adalah_op(","):
                    break
                self.maju()
            self.harap_op("}", "untuk menutup kamus")
            return Kamus(pasangan, t.baris)
        self.galat(f"Ekspresi tidak lengkap atau tidak valid, ditemukan {deskripsi(t)}")


def urai(kode):
    """Teks program -> daftar pernyataan (AST)."""
    return Parser(tokenisasi(kode)).program()
