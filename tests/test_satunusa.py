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
        self.cek("a = [3, 1, 2]\na.tambah(9)\na[0] = 7\na.urutkan()\ncetak(a, a.panjang())\n",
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
        self.cek("a = [1,\n     2,  # dua\n     3]\ncetak(a.jumlah())\n", "6\n")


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


class UjiMethod(unittest.TestCase):
    def cek(self, kode, diharapkan):
        self.assertEqual(jalankan(kode), diharapkan)

    def galat(self, kode, jenis, pola):
        with self.assertRaisesRegex(jenis, pola):
            jalankan(kode)

    def test_method_daftar(self):
        kode = ("a = [5, 3, 8]\na.sisipkan(0, 1)\na.hapus(3)\nb = a.terurut()\nx = a.ambil()\n"
                "cetak(a, b, x, a.posisi(5), [1, 1, 2].hitung(1), a.salin() == a)\n"
                "a.balik()\ncetak(a)\n")
        self.cek(kode, "[1, 5] [1, 5, 8] 8 1 2 Benar\n[5, 1]\n")

    def test_method_teks(self):
        kode = ('cetak("  Halo  ".hapus_spasi().huruf_kecil(), "a,b,c".pisah(",").panjang())\n'
                'cetak(", ".gabung(["a", "b"]), "aXb".ganti("X", "-"), "halo".mulai_dengan("ha"),\n'
                '      "halo".akhir_dengan("x"), "banana".hitung("an"), "a b  c".pisah())\n')
        self.cek(kode, 'halo 3\na, b a-b Benar Salah 2 ["a", "b", "c"]\n')

    def test_method_kamus(self):
        kode = ('k = {"a": 1, "b": 2}\ncetak(k.kunci(), k.nilai(), k.ambil("z", 0), k.ambil("z"))\n'
                'cetak(k.hapus("a"), k.panjang(), k)\n')
        self.cek(kode, '["a", "b"] [1, 2] 0 Kosong\n1 1 {"b": 2}\n')

    def test_method_angka(self):
        self.cek("cetak((-5).mutlak(), 3.14159.bulatkan(2), 2.7.bulatkan())", "5 3.14 3\n")

    def test_method_dirangkai_pada_hasil_indeks(self):
        self.cek('nama = ["budi", "ani"]\ncetak(nama[0].huruf_besar())', "BUDI\n")

    def test_error_method(self):
        self.galat("[1].tambh(2)", KesalahanJalan, "Maksud kamu 'tambah'")
        self.galat("5.panjang()", KesalahanJalan, "Angka tidak punya method 'panjang'")
        self.galat("Kosong.tambah(1)", KesalahanJalan, "tidak punya method apa pun")
        self.galat("[1].tambah()", KesalahanJalan, "membutuhkan 1 argumen, tetapi diberi 0")
        self.galat("[1].hapus(5)", KesalahanJalan, "tidak ada di daftar")
        self.galat("[].ambil()", KesalahanJalan, "daftar yang kosong")
        self.galat('", ".gabung([1, 2])', KesalahanJalan, "teks semua")
        self.galat("[1, \"a\"].urutkan()", KesalahanJalan, "jenis nilai berbeda")
        self.galat("a = [1]\na.tambah", KesalahanSintaks, "harus dipanggil dengan tanda")
        self.galat("cetak(panjang([1]))", KesalahanJalan, "berupa method")
        self.galat("a = [1]\ntambah(a, 2)", KesalahanJalan, "daftar.tambah")


class UjiInterpolasi(unittest.TestCase):
    def cek(self, kode, diharapkan):
        self.assertEqual(jalankan(kode), diharapkan)

    def galat(self, kode, jenis, pola):
        with self.assertRaisesRegex(jenis, pola):
            jalankan(kode)

    def test_dasar(self):
        self.cek('nama = "Budi"\numur = 17\ncetak(f"Halo {nama}, umur {umur + 1}!")\n',
                 "Halo Budi, umur 18!\n")

    def test_kurawal_ganda_dan_method(self):
        self.cek('''cetak(f"{{kurung}} {1 + 2} {'x'.huruf_besar()}")''', "{kurung} 3 X\n")

    def test_kutip_sama_di_dalam_ekspresi(self):
        self.cek('d = {"a": 1}\ncetak(f"nilai {d["a"]} dari {d.panjang()}")\n', "nilai 1 dari 1\n")

    def test_tampilan_nilai(self):
        self.cek('cetak(f"{Benar} {Kosong} {[1, "a"]} {3.5}")', 'Benar Kosong [1, "a"] 3.5\n')

    def test_kutip_tunggal_dan_pemanggilan_fungsi(self):
        self.cek("fungsi dobel(n):\n    kembalikan n * 2\ncetak(f'dobel(4) = {dobel(4)}')\n",
                 "dobel(4) = 8\n")

    def test_f_tanpa_kutip_tetap_nama(self):
        self.cek("f = 3\ncetak(f + 1)\n", "4\n")

    def test_error_sintaks(self):
        self.galat('cetak(f"{x")', KesalahanSintaks, "tidak ditutup")
        self.galat('cetak(f"abc)', KesalahanSintaks, "tidak ditutup")
        self.galat('cetak(f"}")', KesalahanSintaks, "tunggal")
        self.galat('cetak(f"{}")', KesalahanSintaks, "kosong")
        self.galat('cetak(f"{x:.2f}")', KesalahanSintaks, "belum didukung")
        self.galat('cetak(f"{1 +}")', KesalahanSintaks, "tidak valid")
        self.galat('cetak(f"{a b}")', KesalahanSintaks, "tidak diharapkan")

    def test_nomor_baris_error_di_dalam_teks_f(self):
        with self.assertRaises(KesalahanJalan) as konteks:
            jalankan('x = 1\ncetak(f"nilai {y}")\n')
        self.assertEqual(konteks.exception.baris, 2)
        self.assertIn("Nama 'y'", konteks.exception.pesan)

    def test_kolom_error_di_dalam_teks_f(self):
        with self.assertRaises(KesalahanSintaks) as konteks:
            jalankan('cetak(f"{1 +}")')
        self.assertEqual((konteks.exception.baris, konteks.exception.kolom), (1, 13))

    def test_petunjuk_teks_f_pada_error_plus(self):
        self.galat('cetak("Umur " + 17)', KesalahanJalan, "teks f")


class UjiGlobal(unittest.TestCase):
    def cek(self, kode, diharapkan):
        self.assertEqual(jalankan(kode), diharapkan)

    def galat(self, kode, jenis, pola):
        with self.assertRaisesRegex(jenis, pola):
            jalankan(kode)

    def test_ubah_variabel_luar(self):
        self.cek("hitung = 0\nfungsi tambah_satu():\n    global hitung\n    hitung += 1\n"
                 "tambah_satu()\ntambah_satu()\ncetak(hitung)\n", "2\n")

    def test_buat_variabel_global_baru(self):
        self.cek('fungsi atur():\n    global nama\n    nama = "Budi"\natur()\ncetak(nama)\n', "Budi\n")

    def test_beberapa_nama_dan_perulangan(self):
        kode = ("a = 0\nb = 0\nfungsi isi():\n    global a, b\n    untuk i dalam rentang(3):\n"
                "        a += i\n    b = a * 2\nisi()\ncetak(a, b)\n")
        self.cek(kode, "3 6\n")

    def test_tanpa_global_tetap_lokal(self):
        self.cek("x = 1\nfungsi f():\n    x = 99\n    kembalikan x\ncetak(f(), x)\n", "99 1\n")

    def test_membaca_variabel_luar_tanpa_global(self):
        self.cek("x = 7\nfungsi f():\n    kembalikan x * 2\ncetak(f())\n", "14\n")

    def test_fungsi_bersarang(self):
        kode = ("total = 0\nfungsi luar():\n    fungsi anak():\n        global total\n"
                "        total += 5\n    anak()\n    anak()\nluar()\ncetak(total)\n")
        self.cek(kode, "10\n")

    def test_global_tidak_bocor_antar_pemanggilan(self):
        self.cek("n = 0\nfungsi f():\n    global n\n    n += 1\n    kembalikan n\n"
                 "cetak(f(), f(), f())\n", "1 2 3\n")

    def test_error(self):
        self.galat("global x", KesalahanSintaks, "di dalam fungsi")
        self.galat("fungsi f():\n    global\n", KesalahanSintaks, "nama setelah 'global'")
        self.galat("x = 1\nfungsi f():\n    x += 1\nf()", KesalahanJalan, "tulis 'global x'")
        self.galat("fungsi f(a):\n    global a\nf(1)", KesalahanJalan, "sebelum 'global'")
        self.galat("fungsi f():\n    x = 1\n    global x\nf()", KesalahanJalan, "sebelum 'global'")
        self.galat("fungsi f():\n    global y\n    cetak(y)\nf()", KesalahanJalan, "belum didefinisikan")
        self.galat("fungsi luar():\n    n = 0\n    fungsi anak():\n        n += 1\n    anak()\nluar()",
                   KesalahanJalan, "milik fungsi lain")


if __name__ == "__main__":
    unittest.main()
