"""Tes analisis statis (garis merah di editor): tidak boleh salah menuduh, dan pesannya sama dengan interpreter."""
import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout

from satunusa.analisis import akhir_kode, format_temuan, periksa, suntingan
from satunusa.interpreter import (Interpreter, KesalahanJalan, pesan_anggota_modul, pesan_modul_tak_ada,
                                  pesan_ubah_variabel_luar)
from satunusa.parser import urai

AKAR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def terapkan(kode, temuan):
    """Menerapkan perbaikan sebuah temuan ke kode (seperti yang dilakukan editor)."""
    garis = kode.split("\n")
    awal_baris = [0]
    for g in garis:
        awal_baris.append(awal_baris[-1] + len(g) + 1)
    hasil = kode
    for i, kol, i2, kol2, teks in sorted(suntingan(kode, temuan), reverse=True):
        hasil = hasil[:awal_baris[i] + kol] + teks + hasil[awal_baris[i2] + kol2:]
    return hasil


def jalankan_error(kode, folder=None):
    """Menjalankan program dan mengembalikan KesalahanJalan yang terjadi (atau None)."""
    keluaran = io.StringIO()
    interpreter = Interpreter(jalur=[folder] if folder else None)
    try:
        with redirect_stdout(keluaran):
            interpreter.jalankan(urai(kode))
    except KesalahanJalan as e:
        return e
    return None


# Program yang BENAR: analisis tidak boleh melaporkan apa pun.
PROGRAM_VALID = {
    "penutup dan nonlocal": ("fungsi buat():\n    n = 0\n    fungsi naik():\n        nonlocal n\n        n += 1\n"
                             "        kembalikan n\n    kembalikan naik\nc = buat()\ncetak(c(), c())\n"),
    "nama global dibuat di fungsi dan dipakai di modul": ("cetak(hasil)\nfungsi isi():\n    global hasil\n    hasil = 5\nisi()\n"),
    "global dengan penambahan": "n = 0\nfungsi f():\n    global n\n    n += 1\nf()\ncetak(n)\n",
    "rekursi dan rujukan maju": ("fungsi genap(n):\n    jika n == 0: kembalikan Benar\n    kembalikan ganjil(n - 1)\n"
                                 "fungsi ganjil(n):\n    jika n == 0: kembalikan Salah\n    kembalikan genap(n - 1)\ncetak(genap(4))\n"),
    "kelas, variabel kelas, nama kelas di method": ("kelas A:\n    jumlah = 0\n    dua = jumlah + 2\n    fungsi awal(diri):\n"
                                                    "        A.jumlah += 1\n        diri.n = A.jumlah\na = A()\ncetak(a.n, A.dua)\n"),
    "variabel perulangan dan tangkap sebagai tetap ada": ("untuk i dalam rentang(3):\n    lewati\ncetak(i)\ncoba:\n    cetak(1 / x)\n"
                                                          "tangkap sebagai galat:\n    lewati\ncetak(galat)\nx = 0\n"),
    "teks f": 'nama = "a"\ncetak(f"{nama} {nama.huruf_besar()} {[nama][0]}")\n',
    "penambahan di tingkat modul dan parameter": "x = 1\nx += 2\nfungsi f(y):\n    y += 1\n    kembalikan y\n",
    "impor": ("impor matematika\nimpor acak sebagai undi\ndari waktu impor tanggal sebagai hari_ini\n"
              "cetak(matematika.pi, undi.bulat(1, 2), hari_ini())\n"),
    "jenis kesalahan bawaan dan buatan": ("kelas KesalahanKu(KesalahanNilai):\n    lewati\nkelas Lain(KesalahanKu):\n    lewati\n"
                                          "coba:\n    lempar Lain(\"x\")\ntangkap KesalahanKu, KesalahanNol sebagai g:\n    cetak(g)\n"
                                          "tangkap Kesalahan:\n    lewati\n"),
    "kelas sebagai nama variabel": "kelas = 10\ncetak(kelas + 1)\nkelas += 1\n",
    "parameter menimpa nama fungsi": "fungsi f(a):\n    kembalikan a\nfungsi g(f):\n    kembalikan f(1, 2, 3)\n",
    "fungsi didefinisikan dua kali": ("jika Benar:\n    fungsi h(a):\n        kembalikan a\nlain:\n    fungsi h(a, b):\n"
                                      "        kembalikan a\nh(1)\nh(1, 2)\n"),
    "fungsi ditimpa variabel": "fungsi f(a):\n    kembalikan a\nf = cetak\nf(1, 2)\n",
    "operator khusus": ("kelas V:\n    fungsi awal(diri, x):\n        diri.x = x\n    fungsi tambah(diri, lawan):\n"
                        "        kembalikan V(diri.x + lawan.x)\ncetak((V(1) + V(2)).x)\n"),
    "kelas turunan dengan induk tak dikenal": "x = cetak\nkelas B(x):\n    lewati\nB(1, 2, 3)\n",
    "kelas turunan jenis kesalahan bawaan": "kelas K(KesalahanNilai):\n    lewati\nK(\"a\")\nK()\n",
    "bagi bukan nol": "x = 5\ncetak(x / 2, x // x, x % 3, x / Salah)\n",
    "komentar dan baris kosong": "# komentar\n\nx = 1  # lagi\n",
}


class UjiTanpaSalahTuduh(unittest.TestCase):
    def test_program_valid_tidak_menghasilkan_temuan(self):
        for nama, kode in PROGRAM_VALID.items():
            with self.subTest(program=nama):
                urai(kode)  # memastikan memang program yang sah
                self.assertEqual([format_temuan(t) for t in periksa(kode)], [])

    def test_semua_contoh_bersih(self):
        folder = os.path.join(AKAR, "contoh")
        for nama in sorted(os.listdir(folder)):
            if nama.endswith(".satu"):
                with self.subTest(berkas=nama):
                    with open(os.path.join(folder, nama), encoding="utf-8") as f:
                        kode = f.read()
                    self.assertEqual([format_temuan(t, nama) for t in periksa(kode, folder=folder)], [])


class UjiDeteksi(unittest.TestCase):
    def satu(self, kode, **kw):
        hasil = periksa(kode, **kw)
        self.assertEqual(len(hasil), 1, [format_temuan(t) for t in hasil])
        return hasil[0]

    def test_nama_tak_dikenal_dengan_saran_dan_posisi(self):
        t = self.satu('nama = "Budi"\ncetak(namma)\n')
        self.assertEqual((t.baris, t.kolom, t.panjang, t.jenis, t.tingkat), (2, 7, 5, "KesalahanNama", "error"))
        self.assertEqual(t.pesan, "Nama 'namma' belum didefinisikan. Maksud kamu 'nama'?")
        self.assertEqual((t.perbaikan["jenis"], t.perbaikan["teks"]), ("ganti", "nama"))

    def test_huruf_besar_kecil_dan_petunjuk_khusus(self):
        self.assertIn("Maksud kamu 'Benar'", self.satu("x = benar\n").pesan)
        t = self.satu("cetak(matematika.pi)\n")
        self.assertIn("lupa menulis 'impor matematika'", t.pesan)
        self.assertEqual(t.perbaikan["jenis"], "sisip_awal")
        t = self.satu("x = [1]\ncetak(panjang(x))\n")
        self.assertIn("berupa method", t.pesan)
        self.assertIsNone(t.perbaikan)

    def test_nama_di_dalam_teks_f_punya_posisi_tepat(self):
        t = self.satu('a = 1\ncetak(f"{a} {bb} ")\n')
        self.assertEqual((t.baris, t.kolom, t.panjang), (2, 14, 2))

    def test_variabel_kelas_tidak_terlihat_dari_method(self):
        t = self.satu("kelas A:\n    jumlah = 0\n    fungsi f(diri):\n        kembalikan jumlah\n")
        self.assertTrue(t.pesan.startswith("Nama 'jumlah' belum didefinisikan."))
        self.assertEqual((t.baris, t.kolom), (4, 20))

    def test_penambahan_pada_variabel_luar(self):
        kode = "n = 0\nfungsi f():\n    n += 1\nf()\n"
        t = self.satu(kode)
        self.assertEqual((t.baris, t.kolom, t.panjang, t.jenis), (3, 5, 1, "KesalahanNama"))
        self.assertEqual(t.pesan, pesan_ubah_variabel_luar("n", "+", True))
        self.assertEqual(t.perbaikan["judul"], "Tambahkan 'global n' di awal fungsi")
        kode_nonlocal = "fungsi a():\n    n = 0\n    fungsi b():\n        n += 1\n    b()\n"
        t = self.satu(kode_nonlocal)
        self.assertEqual(t.pesan, pesan_ubah_variabel_luar("n", "+", False))
        self.assertEqual(t.perbaikan["teks"], "nonlocal n")

    def test_fungsi_satu_baris_tanpa_perbaikan_otomatis(self):
        self.assertIsNone(self.satu("n = 0\nfungsi f(): n += 1\nf()\n").perbaikan)

    def test_jumlah_argumen_fungsi_dan_kelas(self):
        t = self.satu("fungsi bagi(a, b):\n    kembalikan a / b\nbagi(1)\n")
        self.assertEqual((t.baris, t.kolom, t.panjang, t.jenis), (3, 1, 4, "KesalahanTipe"))
        self.assertEqual(t.pesan, "Fungsi 'bagi' membutuhkan 2 argumen, tetapi diberi 1")
        awal = "kelas A:\n    fungsi awal(diri, x):\n        diri.x = x\n"
        self.assertEqual(self.satu(awal + "A()\n").pesan, "Kelas 'A' membutuhkan 1 argumen untuk dibuat, tetapi diberi 0")
        self.assertIn("membutuhkan 1 argumen", self.satu(awal + "kelas B(A):\n    lewati\nB(1, 2)\n").pesan)
        self.assertIn("tidak punya method 'awal'", self.satu("kelas C:\n    lewati\nC(1)\n").pesan)

    def test_tangkap_dengan_nama_yang_salah(self):
        t = self.satu("coba:\n    lewati\ntangkap KesalahanNll:\n    lewati\n")
        self.assertEqual((t.baris, t.kolom, t.panjang, t.jenis), (3, 9, 12, "KesalahanNama"))
        self.assertIn("Maksud kamu 'KesalahanNol'", t.pesan)
        t = self.satu("kelas A:\n    lewati\ncoba:\n    lewati\ntangkap A:\n    lewati\n")
        self.assertEqual((t.baris, t.kolom, t.jenis), (5, 9, "KesalahanTipe"))
        self.assertIn("'A' bukan jenis kesalahan", t.pesan)
        self.assertIn("bukan jenis kesalahan", self.satu("coba:\n    lewati\ntangkap cetak:\n    lewati\n").pesan)

    def test_pembagian_dengan_nol_literal_adalah_peringatan(self):
        for kode, kolom, panjang in (("x = 10 / 0\n", 8, 1), ("x = 10 // 0\n", 8, 2), ("x = 10 % 0.0\n", 8, 1)):
            with self.subTest(kode=kode):
                t = self.satu(kode)
                self.assertEqual((t.tingkat, t.jenis, t.kolom, t.panjang), ("peringatan", "KesalahanNol", kolom, panjang))
        self.assertEqual(periksa("x = 1\nx /= 0\n"), [])  # tanpa posisi operator: dilewati

    def test_kesalahan_sintaks_hanya_satu_temuan(self):
        t = self.satu("jika x\n    lewati\ncetak(tidak_ada)\n")
        self.assertEqual((t.jenis, t.baris, t.tingkat), ("KesalahanSintaks", 1, "error"))
        self.assertIn("lupa menulis ':'", t.pesan)

    def test_posisi_dan_panjang_kesalahan_sintaks(self):
        t = self.satu("jika Benar\n    lewati\n")          # error di akhir baris: tandai karakter terakhir
        self.assertEqual((t.baris, t.kolom, t.panjang), (1, 10, 1))
        t = self.satu("x = 1 +\n")
        self.assertEqual((t.kolom, t.panjang), (7, 1))
        t = self.satu("x = $\n")
        self.assertEqual((t.kolom, t.panjang), (5, 1))
        t = self.satu("jika Benar:\n  lewati\n lewati\n")      # indentasi tidak sejajar
        self.assertEqual(t.baris, 3)

    def test_urutan_temuan_menurut_posisi(self):
        hasil = periksa("cetak(b)\ncetak(a)\n")
        self.assertEqual([(t.baris, t.kolom) for t in hasil], [(1, 7), (2, 7)])


class UjiModul(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.d = self._tmp.name
        with open(os.path.join(self.d, "bentuk.satu"), "w", encoding="utf-8") as f:
            f.write("PI = 3\nfungsi luas(s):\n    kembalikan s * s\nfungsi isi():\n    global z\n    z = 1\n")

    def test_modul_file_ada_dan_isinya(self):
        kode = "impor bentuk\ndari bentuk impor luas, PI, z\ncetak(bentuk.luas(2))\n"
        self.assertEqual(periksa(kode, folder=self.d), [])

    def test_modul_tidak_ditemukan(self):
        hasil = periksa("impor bentk\n", folder=self.d)
        self.assertEqual(len(hasil), 1)
        t = hasil[0]
        self.assertEqual((t.baris, t.kolom, t.panjang, t.jenis), (1, 7, 5, "KesalahanModul"))
        self.assertEqual(t.pesan, pesan_modul_tak_ada("bentk", [self.d]))
        self.assertIn("Maksud kamu 'bentuk'", t.pesan)
        self.assertEqual(t.perbaikan["teks"], "bentuk")

    def test_nama_tidak_ada_di_modul(self):
        hasil = periksa("dari bentuk impor luaz, PI\ndari matematika impor akr\n", folder=self.d)
        self.assertEqual([(t.baris, t.kolom, t.panjang) for t in hasil], [(1, 19, 4), (2, 23, 3)])
        self.assertIn("Maksud kamu 'luas'", hasil[0].pesan)
        self.assertIn("Maksud kamu 'akar'", hasil[1].pesan)

    def test_tanpa_folder_hanya_modul_bawaan_yang_diperiksa(self):
        self.assertEqual(periksa("impor modul_entah\ndari modul_entah impor x\n"), [])
        self.assertEqual(len(periksa("dari matematika impor akr\n")), 1)

    def test_modul_yang_rusak_tidak_dituduh(self):
        with open(os.path.join(self.d, "rusak.satu"), "w", encoding="utf-8") as f:
            f.write("x = = 1\n")
        self.assertEqual(periksa("dari rusak impor apa_saja\n", folder=self.d), [])

    def test_berkas_modul_menggantikan_cache_saat_berubah(self):
        jalan = os.path.join(self.d, "bentuk.satu")
        kode = "dari bentuk impor luas\n"
        self.assertEqual(periksa(kode, folder=self.d), [])
        with open(jalan, "w", encoding="utf-8") as f:
            f.write("PI = 3\n")
        os.utime(jalan, ns=(1_700_000_000_000_000_000, 1_700_000_000_000_000_000))
        self.assertEqual(len(periksa(kode, folder=self.d)), 1)


class UjiKonsistenDenganInterpreter(unittest.TestCase):
    """Janji utama: pesan di editor SAMA PERSIS dengan pesan yang muncul saat program dijalankan."""

    KASUS = {
        "nama salah ketik": 'nama = 1\ncetak(namma)\n',
        "modul lupa diimpor": "cetak(matematika.pi)\n",
        "fungsi lama": "x = [1]\ncetak(panjang(x))\n",
        "argumen fungsi": "fungsi f(a, b):\n    kembalikan a\nf(1)\n",
        "argumen kelas": "kelas A:\n    fungsi awal(diri, x):\n        diri.x = x\nA()\n",
        "kelas tanpa awal": "kelas A:\n    lewati\nA(1)\n",
        "ubah variabel global": "n = 0\nfungsi f():\n    n += 1\nf()\n",
        "ubah variabel pembungkus": "fungsi a():\n    n = 0\n    fungsi b():\n        n += 1\n    b()\na()\n",
        "tangkap bukan jenis kesalahan": "kelas A:\n    lewati\ncoba:\n    lewati\ntangkap A:\n    lewati\n",
        "tangkap nama salah": "coba:\n    lewati\ntangkap KesalahanNll:\n    lewati\n",
        "nama tidak ada di modul": "dari matematika impor akr\n",
        "bagi nol": "x = 10 / 0\n",
    }

    def test_pesan_dan_jenis_sama_dengan_saat_berjalan(self):
        for nama, kode in self.KASUS.items():
            with self.subTest(kasus=nama):
                statis = periksa(kode)
                self.assertEqual(len(statis), 1, [format_temuan(t) for t in statis])
                runtime = jalankan_error(kode)
                self.assertIsNotNone(runtime, "program ini seharusnya gagal saat berjalan")
                self.assertEqual(statis[0].pesan, runtime.pesan)
                self.assertEqual(statis[0].jenis, runtime.jenis)

    def test_modul_tidak_ditemukan_sama_dengan_saat_berjalan(self):
        with tempfile.TemporaryDirectory() as d:
            kode = "impor modul_yang_tidak_ada\n"
            statis = periksa(kode, folder=d)
            runtime = jalankan_error(kode, folder=d)
            self.assertEqual((statis[0].pesan, statis[0].jenis), (runtime.pesan, runtime.jenis))

    def test_nama_tidak_ada_di_modul_file_sama_dengan_saat_berjalan(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "bentuk.satu"), "w", encoding="utf-8") as f:
                f.write("fungsi luas(s):\n    kembalikan s\n")
            kode = "dari bentuk impor luaz\n"
            statis = periksa(kode, folder=d)
            runtime = jalankan_error(kode, folder=d)
            self.assertEqual((statis[0].pesan, statis[0].jenis), (runtime.pesan, runtime.jenis))
            self.assertEqual(statis[0].pesan, pesan_anggota_modul("bentuk", "luaz", {"luas"}))

    def test_sintaks_sama_dengan_pesan_parser(self):
        from satunusa.lexer import KesalahanSintaks
        for kode in ("jika x\n    lewati\n", "x = 1 +\n", "jika x = 1:\n    lewati\n", "fungsi f(:\n"):
            with self.subTest(kode=kode):
                with self.assertRaises(KesalahanSintaks) as konteks:
                    urai(kode)
                self.assertEqual(periksa(kode)[0].pesan, konteks.exception.pesan)


class UjiPerbaikanOtomatis(unittest.TestCase):
    def setelah_perbaikan(self, kode, **kw):
        hasil = periksa(kode, **kw)
        self.assertTrue(hasil and hasil[0].perbaikan, [format_temuan(t) for t in hasil])
        return terapkan(kode, hasil[0])

    def test_titik_dua_di_akhir_baris(self):
        baru = self.setelah_perbaikan("jika Benar\n    lewati\n")
        self.assertEqual(baru, "jika Benar:\n    lewati\n")
        self.assertEqual(periksa(baru), [])

    def test_titik_dua_sebelum_komentar_dan_spasi(self):
        baru = self.setelah_perbaikan("jika Benar   # cek\n    lewati\n")
        self.assertEqual(baru, "jika Benar:   # cek\n    lewati\n")
        self.assertEqual(periksa(baru), [])

    def test_titik_dua_di_tengah_baris(self):
        baru = self.setelah_perbaikan("jika Benar cetak(1)\n")
        self.assertEqual(baru, "jika Benar: cetak(1)\n")
        self.assertEqual(periksa(baru), [])

    def test_sama_dengan_ganda_untuk_perbandingan(self):
        baru = self.setelah_perbaikan("x = 1\njika x = 1:\n    lewati\n")
        self.assertEqual(baru, "x = 1\njika x == 1:\n    lewati\n")
        self.assertEqual(periksa(baru), [])

    def test_ganti_nama_salah_ketik(self):
        baru = self.setelah_perbaikan('nama = "Budi"\ncetak(namma, nama)\n')
        self.assertEqual(baru, 'nama = "Budi"\ncetak(nama, nama)\n')
        self.assertEqual(periksa(baru), [])

    def test_ganti_nama_modul_dan_isi_modul(self):
        self.assertEqual(self.setelah_perbaikan("dari matematika impor akr\n"), "dari matematika impor akar\n")
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "bentuk.satu"), "w", encoding="utf-8") as f:
                f.write("PI = 3\n")
            self.assertEqual(self.setelah_perbaikan("impor bentk\n", folder=d), "impor bentuk\n")

    def test_tambah_impor_di_awal(self):
        baru = self.setelah_perbaikan("cetak(matematika.pi)\n")
        self.assertEqual(baru, "impor matematika\ncetak(matematika.pi)\n")
        self.assertEqual(periksa(baru), [])

    def test_tambah_global_dan_program_menjadi_benar_saat_berjalan(self):
        baru = self.setelah_perbaikan("n = 0\nfungsi f():\n    n += 1\nf()\ncetak(n)\n")
        self.assertEqual(baru, "n = 0\nfungsi f():\n    global n\n    n += 1\nf()\ncetak(n)\n")
        self.assertEqual(periksa(baru), [])
        self.assertIsNone(jalankan_error(baru))

    def test_tambah_nonlocal_menjaga_indentasi(self):
        baru = self.setelah_perbaikan("fungsi a():\n    n = 0\n    fungsi b():\n        n += 1\n    b()\na()\n")
        self.assertIn("    fungsi b():\n        nonlocal n\n        n += 1\n", baru)
        self.assertEqual(periksa(baru), [])
        self.assertIsNone(jalankan_error(baru))


class UjiUtilitas(unittest.TestCase):
    def test_akhir_kode(self):
        self.assertEqual(akhir_kode("jika x:"), 7)
        self.assertEqual(akhir_kode("jika x   # cek"), 6)
        self.assertEqual(akhir_kode('x = "a # b"'), 11)
        self.assertEqual(akhir_kode('x = "a" # c'), 7)
        self.assertEqual(akhir_kode("   "), 0)
        self.assertEqual(akhir_kode("# hanya komentar"), 0)

    def test_format_temuan(self):
        t = periksa("cetak(a)\n")[0]
        self.assertEqual(format_temuan(t, "x.satu"),
                         "x.satu:1:7: error [KesalahanNama] Nama 'a' belum didefinisikan.")


if __name__ == "__main__":
    unittest.main()
