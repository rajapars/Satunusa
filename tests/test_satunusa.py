import io
import unittest
from contextlib import redirect_stdout

from satunusa.interpreter import Interpreter, KesalahanJalan
from satunusa.lexer import KesalahanSintaks
from satunusa.parser import urai


def jalankan(kode):
    keluaran = io.StringIO()
    with redirect_stdout(keluaran):
        Interpreter().jalankan(urai(kode))
    return keluaran.getvalue()


class UjiProgram(unittest.TestCase):
    def cek(self, kode, diharapkan):
        self.assertEqual(jalankan(kode), diharapkan)

    def test_aritmatika(self):
        self.cek("cetak(2 + 3 * 4, 2 ** 3 ** 2, -2 ** 2, 7 // 2, 7 % 3)", "14 512 -4 3 1\n")

    def test_tampilan_nilai(self):
        self.cek('cetak(Benar, Salah, Kosong, [1, "a", Benar], {"k": 1})',
                 'Benar Salah Kosong [1, "a", Benar] {"k": 1}\n')

    def test_percabangan(self):
        self.cek('x = 5\njika x < 3:\n    cetak("kecil")\nlain jika x < 10:\n    cetak("sedang")\n'
                 'lain:\n    cetak("besar")\n', "sedang\n")

    def test_lain_jika_berantai(self):
        kode = ("untuk n dalam [1, 5, 50]:\n    jika n < 3:\n        cetak(\"a\")\n"
                "    lain jika n < 10:\n        cetak(\"b\")\n    lain jika n < 20:\n"
                "        cetak(\"c\")\n    lain:\n        cetak(\"d\")\n")
        self.cek(kode, "a\nb\nd\n")

    def test_selama_hentikan_lanjutkan(self):
        kode = ("i = 0\nselama Benar:\n    i += 1\n    jika i == 2:\n        lanjutkan\n"
                "    jika i > 4:\n        hentikan\n    cetak(i)\n")
        self.cek(kode, "1\n3\n4\n")

    def test_rekursi(self):
        kode = ("fungsi faktorial(n):\n    jika n <= 1:\n        kembalikan 1\n"
                "    kembalikan n * faktorial(n - 1)\ncetak(faktorial(5))\n")
        self.cek(kode, "120\n")

    def test_daftar(self):
        self.cek("a = [3, 1, 2]\ntambah(a, 9)\na[0] = 7\ncetak(urutkan(a), panjang(a))\n",
                 "[1, 2, 7, 9] 4\n")

    def test_kamus(self):
        self.cek('k = {"a": 1}\nk["b"] = 2\ncetak(k["a"] + k["b"], "a" dalam k, "z" dalam k)\n',
                 "3 Benar Salah\n")

    def test_logika(self):
        self.cek('cetak(1 < 2 dan bukan Salah, Salah atau "x")', "Benar x\n")

    def test_closure(self):
        kode = ("fungsi buat(n):\n    fungsi tambah_n(x):\n        kembalikan x + n\n"
                "    kembalikan tambah_n\nt = buat(10)\ncetak(t(5))\n")
        self.cek(kode, "15\n")

    def test_teks(self):
        self.cek('cetak("a" * 3, "halo"[1], "x" + teks(5))', "aaa a x5\n")

    def test_komentar_dan_kurung_multibaris(self):
        self.cek("a = [1,\n     2,  # dua\n     3]\ncetak(jumlah(a))\n", "6\n")


class UjiError(unittest.TestCase):
    def galat(self, kode, jenis, pola):
        with self.assertRaisesRegex(jenis, pola):
            jalankan(kode)

    def test_sintaks(self):
        self.galat("x = 1 +", KesalahanSintaks, "tidak valid")
        self.galat("jika Benar\n    cetak(1)", KesalahanSintaks, "lupa menulis ':'")
        self.galat("jika x = 1:\n    lewati", KesalahanSintaks, "==")
        self.galat("lain:\n    lewati", KesalahanSintaks, "tepat setelah blok 'jika'")
        self.galat("jika Benar:\n    lewati\nlain jika Benar\n    lewati", KesalahanSintaks,
                   "akhir baris 'lain jika'")
        self.galat("hentikan", KesalahanSintaks, "perulangan")
        self.galat("kembalikan 1", KesalahanSintaks, "di dalam fungsi")
        self.galat("cetak(1 < 2 < 3)", KesalahanSintaks, "berantai")
        self.galat("cetak(1", KesalahanSintaks, "belum ditutup")

    def test_jalan(self):
        self.galat("cetak(benar)", KesalahanJalan, "Maksud kamu 'Benar'")
        self.galat("cetak(cetek(1))", KesalahanJalan, "Maksud kamu 'cetak'")
        self.galat('cetak("a" + 1)', KesalahanJalan, "menjumlahkan teks dan angka")
        self.galat("cetak(1 / 0)", KesalahanJalan, "membagi dengan nol")
        self.galat("a = [1]\ncetak(a[5])", KesalahanJalan, "di luar jangkauan")
        self.galat("fungsi f(a):\n    kembalikan a\nf(1, 2)", KesalahanJalan, "membutuhkan 1 argumen")
        self.galat("fungsi f(n):\n    kembalikan f(n + 1)\nf(0)", KesalahanJalan, "terlalu dalam")
        self.galat("x = 5\nx()", KesalahanJalan, "bukan fungsi")

    def test_nomor_baris_error(self):
        try:
            jalankan("a = 1\nb = 2\ncetak(c)")
        except KesalahanJalan as e:
            self.assertEqual(e.baris, 3)


if __name__ == "__main__":
    unittest.main()
