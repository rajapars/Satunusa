import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

from satunusa.interpreter import Interpreter, KesalahanJalan
from satunusa.lexer import KesalahanSintaks
from satunusa.cli import repl
from satunusa.parser import urai


def jalankan(kode):
    keluaran = io.StringIO()
    with redirect_stdout(keluaran):
        Interpreter().jalankan(urai(kode))
    return keluaran.getvalue()


def jalankan_dengan_berkas(berkas, kode):
    """Menjalankan kode dengan folder sementara berisi file modul {nama_file: isi}."""
    with tempfile.TemporaryDirectory() as d:
        for nama, isi in berkas.items():
            with open(os.path.join(d, nama), "w", encoding="utf-8") as f:
                f.write(isi)
        keluaran = io.StringIO()
        with redirect_stdout(keluaran):
            Interpreter(jalur=[d]).jalankan(urai(kode))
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
        self.galat("a = [1]\na.tambah", KesalahanJalan, "harus dipanggil dengan tanda")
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
                   KesalahanJalan, "tulis 'nonlocal n'")


GEOMETRI = "PI = 3\nfungsi luas_persegi(s):\n    kembalikan s * s\n"


class UjiModul(unittest.TestCase):
    def cek(self, berkas, kode, diharapkan):
        self.assertEqual(jalankan_dengan_berkas(berkas, kode), diharapkan)

    def galat(self, berkas, kode, jenis, pola):
        with self.assertRaisesRegex(jenis, pola):
            jalankan_dengan_berkas(berkas, kode)

    def test_impor_file(self):
        self.cek({"geometri.satu": GEOMETRI},
                 "impor geometri\ncetak(geometri.luas_persegi(4), geometri.PI)\n", "16 3\n")

    def test_alias_dan_dari_impor(self):
        kode = ("impor geometri sebagai g\ncetak(g.luas_persegi(2))\n"
                "dari geometri impor luas_persegi sebagai luas, PI\ncetak(luas(3), PI)\n")
        self.cek({"geometri.satu": GEOMETRI}, kode, "4\n9 3\n")

    def test_modul_hanya_dijalankan_sekali(self):
        self.cek({"m.satu": 'cetak("dimuat")\n'}, 'impor m\nimpor m\ncetak("selesai")\n',
                 "dimuat\nselesai\n")

    def test_global_di_modul_milik_modul_itu(self):
        modul = "n = 0\nfungsi naik():\n    global n\n    n += 1\n    kembalikan n\n"
        self.cek({"penghitung.satu": modul},
                 "impor penghitung\nn = 100\ncetak(penghitung.naik(), penghitung.naik(), penghitung.n, n)\n",
                 "1 2 2 100\n")

    def test_modul_mengimpor_modul_lain(self):
        self.cek({"a.satu": "impor b\nfungsi dua():\n    kembalikan b.satu() * 2\n",
                  "b.satu": "fungsi satu():\n    kembalikan 1\n"},
                 "impor a\ncetak(a.dua())\n", "2\n")

    def test_modul_bawaan_matematika(self):
        self.assertEqual(jalankan(
            "impor matematika\ncetak(matematika.akar(16), matematika.lantai(2.7), "
            "matematika.fpb(12, 18), matematika.kpk(4, 6), matematika.faktorial(5), "
            "matematika.pi > 3)\n"), "4.0 2 6 12 120 Benar\n")
        self.assertEqual(jalankan("dari matematika impor akar sebagai a\ncetak(a(9))\n"), "3.0\n")

    def test_modul_bawaan_acak(self):
        kode = ("impor acak\nacak.benih(1)\nx = acak.bulat(1, 6)\ndaftar = [1, 2, 3]\n"
                "acak.kocok(daftar)\ncetak(x >= 1 dan x <= 6, acak.pilih([5]), daftar.panjang(), "
                "acak.pecahan() < 1)\n")
        self.assertEqual(jalankan(kode), "Benar 5 3 Benar\n")

    def test_tampilan_dan_jenis_modul(self):
        self.assertEqual(jalankan("impor matematika\ncetak(matematika, jenis(matematika))\n"),
                         "<modul matematika> modul\n")

    def test_error_modul_tidak_ada(self):
        self.galat({}, "impor xyz", KesalahanJalan, "Modul 'xyz' tidak ditemukan")
        self.galat({}, "impor matematik", KesalahanJalan, "Maksud kamu 'matematika'")
        self.galat({"geometri.satu": GEOMETRI}, "impor geometr", KesalahanJalan, "Maksud kamu 'geometri'")

    def test_error_isi_modul(self):
        self.galat({}, "impor matematika\nmatematika.akr(4)", KesalahanJalan, "Maksud kamu 'akar'")
        self.galat({}, "impor matematika\nmatematika.akar(-1)", KesalahanJalan, "negatif")
        self.galat({}, "dari matematika impor xyz", KesalahanJalan, "tidak punya 'xyz'")
        self.galat({}, "impor matematika\nmatematika.pi()", KesalahanJalan, "bukan fungsi")
        self.galat({}, "cetak(matematika.pi)", KesalahanJalan, "lupa menulis 'impor matematika'")

    def test_error_sintaks_impor(self):
        self.galat({}, 'impor "x"', KesalahanSintaks, "nama modul")
        self.galat({}, "dari x", KesalahanSintaks, "kata 'impor'")
        self.galat({}, "impor m sebagai", KesalahanSintaks, "nama setelah 'sebagai'")

    def test_impor_melingkar(self):
        self.galat({"p.satu": "impor q\n", "q.satu": "impor p\n"}, "impor p", KesalahanJalan, "melingkar")

    def test_error_di_file_modul_mencatat_berkasnya(self):
        with self.assertRaises(KesalahanSintaks) as k:
            jalankan_dengan_berkas({"rusak.satu": "x = = 1\n"}, "impor rusak")
        self.assertTrue(k.exception.berkas.endswith("rusak.satu"))
        with self.assertRaises(KesalahanJalan) as k:
            jalankan_dengan_berkas({"salah.satu": "fungsi f():\n    kembalikan y\n"}, "impor salah\nsalah.f()")
        self.assertTrue(k.exception.berkas.endswith("salah.satu"))
        self.assertEqual(k.exception.baris, 2)

    def test_atribut_bukan_modul(self):
        self.galat({}, "x = 5\nx.xyz", KesalahanJalan, "tidak punya 'xyz'")


class UjiSatuBaris(unittest.TestCase):
    def cek(self, kode, diharapkan):
        self.assertEqual(jalankan(kode), diharapkan)

    def galat(self, kode, jenis, pola):
        with self.assertRaisesRegex(jenis, pola):
            jalankan(kode)

    def test_jika_satu_baris(self):
        self.cek('x = 7\njika x > 5: cetak("besar")\njika x > 10: cetak("sangat besar")\n', "besar\n")

    def test_rantai_lain_jika_dan_lain(self):
        kode = ('untuk n dalam [1, 5, 50]:\n    jika n < 3: cetak("a")\n'
                '    lain jika n < 10: cetak("b")\n    lain: cetak("c")\n')
        self.cek(kode, "a\nb\nc\n")

    def test_campuran_satu_baris_dan_blok(self):
        self.cek('x = 1\njika x > 5: cetak("besar")\nlain:\n    cetak("kecil")\n', "kecil\n")
        self.cek('x = 9\njika x < 5:\n    cetak("kecil")\nlain: cetak("besar")\n', "besar\n")

    def test_selama_untuk_fungsi_satu_baris(self):
        self.cek("i = 0\nselama Benar:\n    i += 1\n    jika i > 3: hentikan\ncetak(i)\n", "4\n")
        self.cek("untuk i dalam rentang(3): cetak(i)\n", "0\n1\n2\n")
        self.cek("fungsi dobel(n): kembalikan n * 2\ncetak(dobel(4))\n", "8\n")

    def test_perintah_sederhana_lain(self):
        self.cek("jika Benar: x = 5\ncetak(x)\n", "5\n")
        self.cek("jika Benar: lewati\ncetak(1)\n", "1\n")
        self.cek("n = 0\nfungsi f():\n    global n\n    jika Benar: n += 1\nf()\ncetak(n)\n", "1\n")

    def test_error(self):
        self.galat("jika Benar: jika Benar: cetak(1)", KesalahanSintaks, "hanya boleh satu perintah sederhana")
        self.galat("untuk i dalam [1]: selama Benar: lewati", KesalahanSintaks, "baris baru dengan indentasi")
        self.galat("jika Benar: cetak(1) cetak(2)", KesalahanSintaks, "tidak diharapkan")
        self.galat("jika Benar cetak(1)", KesalahanSintaks, "lupa menulis ':'")
        self.galat("x = 1\njika x = 1: cetak(1)", KesalahanSintaks, "==")
        self.galat("jika Benar: hentikan", KesalahanSintaks, "perulangan")
        self.galat("jika Benar: kembalikan 1", KesalahanSintaks, "di dalam fungsi")


class UjiCoba(unittest.TestCase):
    def cek(self, kode, diharapkan):
        self.assertEqual(jalankan(kode), diharapkan)

    def galat(self, kode, jenis, pola):
        with self.assertRaisesRegex(jenis, pola):
            jalankan(kode)

    def test_dasar(self):
        self.cek('coba:\n    x = 1 / 0\ntangkap:\n    cetak("gagal")\ncetak("lanjut")\n', "gagal\nlanjut\n")

    def test_tanpa_error_tangkap_dilewati(self):
        self.cek('coba:\n    cetak("ok")\ntangkap:\n    cetak("gagal")\n', "ok\n")

    def test_perintah_sebelum_error_tetap_jalan(self):
        self.cek('coba:\n    cetak("a")\n    cetak(1 / 0)\n    cetak("b")\ntangkap:\n    cetak("c")\n', "a\nc\n")

    def test_tangkap_sebagai(self):
        self.cek("coba:\n    cetak(1 / 0)\ntangkap sebagai g:\n    cetak(g)\n", "Tidak bisa membagi dengan nol\n")
        self.cek('coba:\n    bulat("abc")\ntangkap sebagai g:\n    cetak(g)\n',
                 'Tidak bisa mengubah "abc" menjadi bilangan bulat\n')

    def test_satu_baris(self):
        self.cek('coba: cetak(1 / 0)\ntangkap: cetak("gagal")\n', "gagal\n")

    def test_hentikan_lanjutkan_di_dalam_coba(self):
        kode = ("untuk n dalam [1, 0, 2, 0, 5]:\n    coba:\n        jika n == 5: hentikan\n"
                "        cetak(10 / n)\n    tangkap:\n        lanjutkan\n")
        self.cek(kode, "10.0\n5.0\n")

    def test_kembalikan_di_dalam_coba_dan_tangkap(self):
        kode = ("fungsi aman_bagi(a, b):\n    coba:\n        kembalikan a / b\n    tangkap:\n"
                "        kembalikan Kosong\ncetak(aman_bagi(6, 3), aman_bagi(1, 0))\n")
        self.cek(kode, "2.0 Kosong\n")

    def test_bersarang_dan_error_di_dalam_tangkap(self):
        kode = ("coba:\n    coba:\n        x = 1 / 0\n    tangkap:\n        y = tidak_ada\n"
                'tangkap sebagai g:\n    cetak("belum didefinisikan" dalam g.pesan)\n')
        self.cek(kode, "Benar\n")

    def test_error_modul_dan_rekursi_bisa_ditangkap(self):
        self.cek('coba:\n    impor xyz_tidak_ada\ntangkap sebagai g:\n    cetak("tidak ditemukan" dalam g.pesan)\n', "Benar\n")
        kode = ('fungsi f(n):\n    kembalikan f(n + 1)\ncoba:\n    f(0)\ntangkap sebagai g:\n'
                '    cetak("terlalu dalam" dalam g.pesan)\ncetak("hidup")\n')
        self.cek(kode, "Benar\nhidup\n")

    def test_masukan_habis_bisa_ditangkap(self):
        with mock.patch("builtins.input", side_effect=EOFError):
            self.cek('coba:\n    x = masukan("? ")\ntangkap sebagai g:\n    cetak("habis" dalam g.pesan)\n', "Benar\n")

    def test_repl_blok_satu_baris_menunggu_tangkap(self):
        masukan = ["coba: cetak(1 / 0)", "tangkap sebagai g: cetak(g)", "", "keluar"]
        keluaran = io.StringIO()
        with mock.patch("builtins.input", side_effect=masukan), redirect_stdout(keluaran):
            repl()
        self.assertIn("Tidak bisa membagi dengan nol", keluaran.getvalue())

    def test_error_sintaks(self):
        self.galat("coba:\n    lewati\ncetak(1)", KesalahanSintaks, "harus diikuti blok 'tangkap'")
        self.galat("tangkap:\n    lewati", KesalahanSintaks, "tepat setelah blok 'coba'")
        self.galat("coba:\n    lewati\ntangkap sebagai:\n    lewati", KesalahanSintaks, "nama setelah 'sebagai'")
        self.galat("jika Benar: coba: lewati", KesalahanSintaks, "hanya boleh satu perintah sederhana")
        self.galat("coba:\n    x = = 1\ntangkap: lewati", KesalahanSintaks, "tidak valid")


class UjiLemparDanAkhirnya(unittest.TestCase):
    def cek(self, kode, diharapkan):
        self.assertEqual(jalankan(kode), diharapkan)

    def galat(self, kode, jenis, pola):
        with self.assertRaisesRegex(jenis, pola):
            jalankan(kode)

    def jalankan_dengan_error(self, kode):
        """Menjalankan kode yang harus berakhir dengan KesalahanJalan; mengembalikan (keluaran, error)."""
        keluaran = io.StringIO()
        with redirect_stdout(keluaran), self.assertRaises(KesalahanJalan) as konteks:
            Interpreter().jalankan(urai(kode))
        return keluaran.getvalue(), konteks.exception

    def test_lempar_dan_tangkap(self):
        self.cek('coba:\n    lempar "Umur tidak boleh negatif"\ntangkap sebagai g:\n    cetak(g)\n',
                 "Umur tidak boleh negatif\n")

    def test_lempar_dari_dalam_fungsi_dan_satu_baris(self):
        kode = ('fungsi cek_umur(umur):\n    jika umur < 0: lempar "Umur tidak boleh negatif"\n'
                '    kembalikan umur\ncoba:\n    cek_umur(-5)\ntangkap sebagai g:\n    cetak(f"Error: {g}")\n'
                "cetak(cek_umur(20))\n")
        self.cek(kode, "Error: Umur tidak boleh negatif\n20\n")

    def test_lempar_nilai_bukan_teks_menjadi_teks(self):
        self.cek("coba:\n    lempar 404\ntangkap sebagai g:\n    cetak(g, jenis(g))\n", "404 Kesalahan\n")

    def test_lempar_tidak_tertangkap(self):
        _, e = self.jalankan_dengan_error('x = 1\nlempar "boom"\n')
        self.assertEqual((e.pesan, e.baris, e.dilempar), ("boom", 2, True))
        _, e = self.jalankan_dengan_error("cetak(1 / 0)")
        self.assertFalse(e.dilempar)

    def test_lempar_ulang_tanpa_nilai(self):
        kode = ('coba:\n    coba:\n        lempar "asli"\n    tangkap:\n        cetak("dalam")\n        lempar\n'
                'tangkap sebagai g:\n    cetak("luar:", g)\n')
        self.cek(kode, "dalam\nluar: asli\n")
        _, e = self.jalankan_dengan_error("coba:\n    cetak(1 / 0)\ntangkap:\n    lempar\n")
        self.assertEqual((e.pesan, e.baris, e.dilempar), ("Tidak bisa membagi dengan nol", 2, False))

    def test_akhirnya_selalu_jalan(self):
        self.cek('coba:\n    cetak("a")\nakhirnya:\n    cetak("selesai")\n', "a\nselesai\n")
        self.cek('coba:\n    cetak(1 / 0)\ntangkap:\n    cetak("gagal")\nakhirnya:\n    cetak("selesai")\n',
                 "gagal\nselesai\n")

    def test_akhirnya_jalan_lalu_error_tetap_naik(self):
        keluaran, e = self.jalankan_dengan_error('coba:\n    cetak(1 / 0)\nakhirnya:\n    cetak("bersih")\n')
        self.assertEqual(keluaran, "bersih\n")
        keluaran, e = self.jalankan_dengan_error(
            'coba:\n    lempar "a"\ntangkap:\n    lempar "b"\nakhirnya:\n    cetak("tutup")\n')
        self.assertEqual((keluaran, e.pesan), ("tutup\n", "b"))

    def test_akhirnya_dengan_kembalikan_lanjutkan_hentikan(self):
        kode = ('fungsi f():\n    coba:\n        kembalikan "nilai"\n    akhirnya:\n        cetak("tutup")\ncetak(f())\n')
        self.cek(kode, "tutup\nnilai\n")
        kode = ('untuk i dalam rentang(3):\n    coba:\n        jika i == 1: lanjutkan\n        cetak(f"isi {i}")\n'
                '    akhirnya:\n        cetak(f"tutup {i}")\n')
        self.cek(kode, "isi 0\ntutup 0\ntutup 1\nisi 2\ntutup 2\n")
        self.cek('selama Benar:\n    coba:\n        hentikan\n    akhirnya:\n        cetak("tutup")\n', "tutup\n")

    def test_error_sintaks(self):
        self.galat("lempar", KesalahanSintaks, "di dalam blok 'tangkap'")
        self.galat("coba:\n    lewati\ntangkap:\n    fungsi f():\n        lempar\n", KesalahanSintaks,
                   "di dalam blok 'tangkap'")
        self.galat("akhirnya:\n    lewati", KesalahanSintaks, "setelah blok 'coba' atau 'tangkap'")
        self.galat("coba:\n    lewati\nakhirnya:\n    lewati\ntangkap:\n    lewati", KesalahanSintaks,
                   "tepat setelah blok 'coba'")
        self.galat("coba:\n    lewati\ncetak(1)", KesalahanSintaks, "'tangkap' atau 'akhirnya'")


class UjiJenisKesalahan(unittest.TestCase):
    KASUS = [
        ("cetak(1 / 0)", "KesalahanNol"),
        ('cetak("a" + 1)', "KesalahanTipe"),
        ("x = 5\nx()", "KesalahanTipe"),
        ("[1].tambah()", "KesalahanTipe"),
        ('bulat("abc")', "KesalahanNilai"),
        ("[1].hapus(5)", "KesalahanNilai"),
        ("impor matematika\nmatematika.akar(-1)", "KesalahanNilai"),
        ("tidak_ada", "KesalahanNama"),
        ("[1].tambh(1)", "KesalahanNama"),
        ("[1][5]", "KesalahanIndeks"),
        ("[].ambil()", "KesalahanIndeks"),
        ('{"a": 1}["b"]', "KesalahanKunci"),
        ('{"a": 1}.hapus("b")', "KesalahanKunci"),
        ("impor tidak_ada_modul", "KesalahanModul"),
        ("impor matematika\nmatematika.akr(1)", "KesalahanModul"),
        ("fungsi f(n):\n    kembalikan f(n + 1)\nf(0)", "KesalahanRekursi"),
        ('lempar "x"', "Kesalahan"),
        ('lempar KesalahanNilai("x")', "KesalahanNilai"),
    ]

    def cek(self, kode, diharapkan):
        self.assertEqual(jalankan(kode), diharapkan)

    def galat(self, kode, jenis, pola):
        with self.assertRaisesRegex(jenis, pola):
            jalankan(kode)

    def jalankan_dengan_error(self, kode):
        keluaran = io.StringIO()
        with redirect_stdout(keluaran), self.assertRaises(KesalahanJalan) as konteks:
            Interpreter().jalankan(urai(kode))
        return keluaran.getvalue(), konteks.exception

    def test_setiap_error_punya_jenis_yang_benar(self):
        import textwrap
        for kode, jenis in self.KASUS:
            with self.subTest(kode=kode):
                program = "coba:\n" + textwrap.indent(kode, "    ") + "\ntangkap sebagai g:\n    cetak(g.jenis)\n"
                self.cek(program, jenis + "\n")

    def test_masukan_habis(self):
        with mock.patch("builtins.input", side_effect=EOFError):
            self.cek('coba:\n    masukan("? ")\ntangkap sebagai g:\n    cetak(g.jenis)\n', "KesalahanMasukan\n")

    def test_beberapa_tangkap_berurutan(self):
        kode = ('data = [2, 0, "a"]\nfungsi uji(i):\n    coba:\n        kembalikan 10 / data[i]\n'
                '    tangkap KesalahanNol:\n        kembalikan "nol"\n'
                '    tangkap KesalahanTipe, KesalahanNama sebagai g:\n        kembalikan "tipe/nama"\n'
                "    tangkap sebagai g:\n        kembalikan g.jenis\n"
                "cetak(uji(0), uji(1), uji(2), uji(3))\n")
        self.cek(kode, "5.0 nol tipe/nama KesalahanIndeks\n")

    def test_jenis_tidak_cocok_lolos_dan_akhirnya_tetap_jalan(self):
        keluaran, e = self.jalankan_dengan_error(
            'coba:\n    cetak(1 / 0)\ntangkap KesalahanTipe:\n    cetak("tipe")\nakhirnya:\n    cetak("bersih")\n')
        self.assertEqual((keluaran, e.jenis), ("bersih\n", "KesalahanNol"))

    def test_kesalahan_menangkap_semua(self):
        self.cek("coba:\n    cetak(1 / 0)\ntangkap Kesalahan sebagai g:\n    cetak(g.jenis)\n", "KesalahanNol\n")

    def test_atribut_dan_tampilan_nilai_kesalahan(self):
        self.cek("coba:\n    cetak(1 / 0)\ntangkap sebagai g:\n    cetak(g.pesan, g.jenis, g.baris, jenis(g))\n",
                 "Tidak bisa membagi dengan nol KesalahanNol 2 KesalahanNol\n")
        self.cek('cetak(KesalahanNol().pesan, KesalahanNol("x"), [KesalahanNol("x")])\n',
                 'KesalahanNol x [KesalahanNol("x")]\n')
        self.galat('coba:\n    lempar "x"\ntangkap sebagai g:\n    cetak(g.xyz)\n', KesalahanJalan, "tidak punya atribut atau method 'xyz'")

    def test_lempar_objek_dan_lempar_ulang_nilai_tertangkap(self):
        kode = ('coba:\n    coba:\n        lempar KesalahanNilai("Umur tidak valid")\n'
                '    tangkap KesalahanNilai sebagai g:\n        cetak("dalam:", g.pesan)\n        lempar g\n'
                'tangkap KesalahanNilai sebagai h:\n    cetak("luar:", h.jenis, h)\n')
        self.cek(kode, "dalam: Umur tidak valid\nluar: KesalahanNilai Umur tidak valid\n")
        _, e = self.jalankan_dengan_error('lempar KesalahanKunci("k")')
        self.assertEqual((e.jenis, e.pesan, e.dilempar), ("KesalahanKunci", "k", True))

    def test_error_sintaks(self):
        def program(kepala):
            return f"coba:\n    lewati\n{kepala}:\n    lewati\n"
        self.galat(program("tangkap KesalahanNll"), KesalahanJalan, "Maksud kamu 'KesalahanNol'")
        self.galat(program("tangkap Foo"), KesalahanJalan, "Nama 'Foo' belum didefinisikan")
        self.galat(program("tangkap KesalahanNol,"), KesalahanSintaks, "nama jenis kesalahan")
        self.galat("coba:\n    lewati\ntangkap:\n    lewati\ntangkap KesalahanNol:\n    lewati\n",
                   KesalahanSintaks, "tidak akan pernah dijalankan")
        self.galat("coba:\n    lewati\ntangkap Kesalahan:\n    lewati\ntangkap KesalahanNol:\n    lewati\n",
                   KesalahanSintaks, "tidak akan pernah dijalankan")


class UjiModulWaktu(unittest.TestCase):
    def cek(self, kode, diharapkan):
        self.assertEqual(jalankan(kode), diharapkan)

    def galat(self, kode, jenis, pola):
        with self.assertRaisesRegex(jenis, pola):
            jalankan(kode)

    def test_selisih_dan_nama_hari(self):
        self.cek('impor waktu\ncetak(waktu.selisih_hari("2026-01-01", "2026-12-25"), '
                 'waktu.selisih_hari("2026-12-25", "2026-01-01"))\n', "358 -358\n")
        self.cek('impor waktu\ncetak(waktu.nama_hari("2026-11-24"), waktu.nama_hari("2000-01-01"), '
                 'waktu.nama_hari("2026-08-17"))\n', "Selasa Sabtu Senin\n")

    def test_sekarang_tanggal_jam_stempel(self):
        kode = ('impor waktu\ns = waktu.sekarang()\ncetak(s.panjang(), jenis(s["jam"]), s["tahun"] >= 2000, '
                's["nama_hari"] dalam ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"])\n'
                'cetak(waktu.tanggal().panjang(), waktu.tanggal().hitung("-"), waktu.jam().panjang(), '
                'waktu.jam().hitung(":"), waktu.stempel() > 0)\n')
        self.cek(kode, "8 angka Benar Benar\n10 2 8 2 Benar\n")

    def test_tidur(self):
        self.cek("impor waktu\nmulai = waktu.stempel()\nwaktu.tidur(0.05)\n"
                 "cetak(waktu.stempel() - mulai >= 0.04)\nwaktu.tidur(0)\n", "Benar\n")

    def test_error(self):
        self.galat('impor waktu\nwaktu.selisih_hari("2026-13-45", "2026-01-01")', KesalahanJalan, "tidak valid")
        self.galat("impor waktu\nwaktu.nama_hari(5)", KesalahanJalan, "butuh tanggal berupa teks")
        self.galat("impor waktu\nwaktu.tidur(-1)", KesalahanJalan, "antara 0 dan 3600")
        self.galat('impor waktu\nwaktu.tidur("a")', KesalahanJalan, "butuh angka")
        self.galat("impor waktu\nwaktu.tidr(1)", KesalahanJalan, "Maksud kamu 'tidur'")
        self.galat("cetak(waktu.jam())", KesalahanJalan, "lupa menulis 'impor waktu'")
        self.cek('impor waktu\ncoba:\n    waktu.nama_hari("kemarin")\ntangkap KesalahanNilai sebagai g:\n    cetak(g.jenis)\n',
                 "KesalahanNilai\n")


class UjiModulBerkas(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.d = self._tmp.name

    def p(self, nama):
        return os.path.join(self.d, nama)

    def jalan(self, kode):
        return jalankan(kode.replace("<D>", self.d))

    def test_tulis_tambah_baca(self):
        kode = ('impor berkas\np = "<D>/a.txt"\nberkas.tulis(p, "halo\\ndunia\\n")\nberkas.tambah(p, "tiga\\n")\n'
                "cetak(berkas.baca_baris(p), berkas.baca(p).panjang())\n")
        self.assertEqual(self.jalan(kode), '["halo", "dunia", "tiga"] 16\n')

    def test_isi_bukan_teks_diubah_menjadi_teks(self):
        self.jalan('impor berkas\nberkas.tulis("<D>/n.txt", 123)\nberkas.tambah("<D>/n.txt", [1, Benar])\n')
        with open(self.p("n.txt"), encoding="utf-8") as f:
            self.assertEqual(f.read(), "123[1, Benar]")

    def test_ada_hapus_daftar(self):
        kode = ('impor berkas\nberkas.tulis("<D>/b.txt", "x")\nberkas.tulis("<D>/a.txt", "y")\n'
                'cetak(berkas.daftar("<D>"), berkas.ada("<D>/a.txt"))\nberkas.hapus("<D>/a.txt")\n'
                'cetak(berkas.ada("<D>/a.txt"), berkas.daftar("<D>"))\n')
        self.assertEqual(self.jalan(kode), '["a.txt", "b.txt"] Benar\nSalah ["b.txt"]\n')

    def test_error_berkas(self):
        def jenis_dan_pesan(ekspresi):
            return self.jalan('impor berkas\ncoba:\n    ' + ekspresi +
                              '\ntangkap sebagai g:\n    cetak(g.jenis, "|", g.pesan)\n')
        self.assertIn("KesalahanBerkas | Berkas atau folder", jenis_dan_pesan('berkas.baca("<D>/tidak_ada.txt")'))
        self.assertIn("adalah folder", jenis_dan_pesan('berkas.baca("<D>")'))
        self.assertIn("tidak ditemukan", jenis_dan_pesan('berkas.tulis("<D>/tidak_ada/x.txt", "a")'))
        self.assertIn("tidak ditemukan", jenis_dan_pesan('berkas.hapus("<D>/tidak_ada.txt")'))
        self.assertIn("tidak ditemukan", jenis_dan_pesan('berkas.daftar("<D>/tidak_ada")'))
        with open(self.p("biner.bin"), "wb") as f:
            f.write(b"\xff\xfe\xfa")
        self.assertIn("bukan teks UTF-8", jenis_dan_pesan('berkas.baca("<D>/biner.bin")'))

    def test_error_argumen(self):
        with self.assertRaisesRegex(KesalahanJalan, "nama berkas berupa teks"):
            jalankan("impor berkas\nberkas.baca(5)")
        with self.assertRaisesRegex(KesalahanJalan, "tidak kosong"):
            jalankan('impor berkas\nberkas.baca("")')
        with self.assertRaisesRegex(KesalahanJalan, "Maksud kamu 'baca_baris'"):
            jalankan("impor berkas\nberkas.baca_bari('x')")


class UjiNonlocal(unittest.TestCase):
    def cek(self, kode, diharapkan):
        self.assertEqual(jalankan(kode), diharapkan)

    def galat(self, kode, jenis, pola):
        with self.assertRaisesRegex(jenis, pola):
            jalankan(kode)

    def test_penghitung_closure(self):
        kode = ("fungsi buat_penghitung(awal):\n    hitung = awal\n    fungsi naik():\n        nonlocal hitung\n"
                "        hitung += 1\n        kembalikan hitung\n    kembalikan naik\n"
                "a = buat_penghitung(0)\nb = buat_penghitung(100)\ncetak(a(), a(), a())\ncetak(b(), a())\n")
        self.cek(kode, "1 2 3\n101 4\n")

    def test_parameter_pembungkus_dan_beberapa_fungsi(self):
        kode = ("fungsi akun(saldo):\n    riwayat = []\n    fungsi setor(jumlah):\n        nonlocal saldo\n"
                "        saldo += jumlah\n        riwayat.tambah(jumlah)\n        kembalikan saldo\n"
                "    fungsi lihat():\n        kembalikan riwayat\n    kembalikan [setor, lihat]\n"
                "a = akun(100)\ncetak(a[0](50), a[0](25), a[1]())\n")
        self.cek(kode, "150 175 [50, 25]\n")

    def test_melewati_fungsi_di_tengah(self):
        kode = ("fungsi a():\n    x = 1\n    fungsi b():\n        fungsi c():\n            nonlocal x\n"
                "            x += 10\n        c()\n        kembalikan x\n    kembalikan [b(), x]\ncetak(a())\n")
        self.cek(kode, "[11, 11]\n")

    def test_fungsi_di_tengah_juga_nonlocal(self):
        kode = ("fungsi a():\n    x = 0\n    fungsi b():\n        nonlocal x\n        fungsi c():\n"
                "            nonlocal x\n            x += 1\n        c()\n        c()\n        kembalikan x\n"
                "    kembalikan [b(), x]\ncetak(a())\n")
        self.cek(kode, "[2, 2]\n")

    def test_tidak_menyentuh_variabel_global(self):
        kode = ('x = "global"\nfungsi luar():\n    x = "luar"\n    fungsi anak():\n        nonlocal x\n'
                '        x = "diubah"\n    anak()\n    kembalikan x\ncetak(luar(), x)\n')
        self.cek(kode, "diubah global\n")

    def test_tanpa_nonlocal_tetap_lokal(self):
        self.cek("fungsi luar():\n    x = 1\n    fungsi anak():\n        x = 99\n    anak()\n    kembalikan x\ncetak(luar())\n", "1\n")

    def test_jenis_error_runtime(self):
        kode = ("coba:\n    {}\ntangkap sebagai g:\n    cetak(g.jenis)\n")
        for isi in ("fungsi f():\n        fungsi g():\n            nonlocal tidak_ada\n        g()\n    f()",
                    "fungsi f():\n        fungsi g():\n            nonlocal x\n        g()\n    x = 1\n    f()"):
            self.cek(kode.format(isi), "KesalahanNama\n")

    def test_error_runtime(self):
        self.galat("x = 1\nfungsi f():\n    fungsi g():\n        nonlocal x\n    g()\nf()", KesalahanJalan,
                   "Tidak ada variabel 'x'.*pakai 'global'")
        self.galat("fungsi f():\n    y = 0\n    fungsi g(y):\n        nonlocal y\n    g(1)\nf()", KesalahanJalan,
                   "sebelum 'nonlocal'")
        self.galat("fungsi f():\n    y = 0\n    fungsi g():\n        global y\n        nonlocal y\n    g()\nf()",
                   KesalahanJalan, "sudah dideklarasikan 'global'")
        self.galat("fungsi f():\n    y = 0\n    fungsi g():\n        nonlocal y\n        global y\n    g()\nf()",
                   KesalahanJalan, "sudah dideklarasikan 'nonlocal'")

    def test_error_sintaks(self):
        self.galat("nonlocal x", KesalahanSintaks, "fungsi yang ditulis di dalam fungsi lain")
        self.galat("fungsi f():\n    nonlocal x\n", KesalahanSintaks, "butuh fungsi pembungkus")
        self.galat("fungsi f():\n    fungsi g():\n        nonlocal\n", KesalahanSintaks, "nama setelah 'nonlocal'")


HEWAN = ("kelas Hewan:\n    fungsi awal(diri, nama):\n        diri.nama = nama\n"
         "    fungsi bicara(diri):\n        kembalikan \"...\"\n"
         "    fungsi perkenalan(diri):\n        kembalikan f\"{diri.nama} berkata {diri.bicara()}\"\n")


class UjiKelas(unittest.TestCase):
    def cek(self, kode, diharapkan):
        self.assertEqual(jalankan(kode), diharapkan)

    def galat(self, kode, jenis, pola):
        with self.assertRaisesRegex(jenis, pola):
            jalankan(kode)

    def test_kelas_dasar(self):
        kode = ('kelas Hewan:\n    fungsi awal(diri, nama):\n        diri.nama = nama\n'
                '    fungsi bicara(diri):\n        cetak(f"{diri.nama} bersuara")\n'
                'h = Hewan("Rex")\nh.bicara()\ncetak(h.nama)\nh.nama = "Bo"\nh.bicara()\n')
        self.cek(kode, "Rex bersuara\nRex\nBo bersuara\n")

    def test_pewarisan_override_dan_konstruktor_induk(self):
        kode = (HEWAN + 'kelas Kucing(Hewan):\n    fungsi awal(diri, nama, warna):\n        Hewan.awal(diri, nama)\n'
                '        diri.warna = warna\n    fungsi bicara(diri):\n        kembalikan "meong"\n'
                'kelas Anjing(Hewan):\n    lewati\n'
                'k = Kucing("Tom", "abu-abu")\ncetak(k.perkenalan(), k.warna)\ncetak(Anjing("Bo").nama)\n'
                'cetak(adalah(k, Kucing), adalah(k, Hewan), adalah(Hewan("x"), Kucing), jenis(k), jenis(Kucing))\n')
        self.cek(kode, "Tom berkata meong abu-abu\nBo\nBenar Benar Salah Kucing kelas\n")

    def test_variabel_kelas_dan_atribut_objek(self):
        kode = ("kelas Penghitung:\n    jumlah = 0\n    fungsi awal(diri):\n        Penghitung.jumlah += 1\n"
                "        diri.nomor = Penghitung.jumlah\n"
                "a = Penghitung()\nb = Penghitung()\ncetak(a.nomor, b.nomor, Penghitung.jumlah, a.jumlah)\n"
                "b.jumlah = 99\ncetak(a.jumlah, b.jumlah, Penghitung.jumlah)\na.nomor += 10\ncetak(a.nomor)\n")
        self.cek(kode, "1 2 2 2\n2 99 2\n11\n")

    def test_method_sebagai_nilai(self):
        kode = ('kelas Sapa:\n    fungsi awal(diri, nama):\n        diri.nama = nama\n'
                '    fungsi halo(diri):\n        kembalikan f"Halo {diri.nama}"\n'
                's = Sapa("Ani")\nm = s.halo\ncetak(m(), jenis(m))\ns.cb = s.halo\ncetak(s.cb())\n')
        self.cek(kode, "Halo Ani fungsi\nHalo Ani\n")

    def test_ke_teks_dan_tampilan_bawaan(self):
        kode = ("kelas Titik:\n    fungsi awal(diri, x, y):\n        diri.x = x\n        diri.y = y\n"
                '    fungsi ke_teks(diri):\n        kembalikan f"({diri.x}, {diri.y})"\n'
                'p = Titik(1, 2)\ncetak(p)\ncetak(f"titik: {p}", [p], teks(p))\n')
        self.cek(kode, "(1, 2)\ntitik: (1, 2) [(1, 2)] (1, 2)\n")
        self.cek("kelas A:\n    lewati\ncetak(A(), A, [A()])\n", "<A> <kelas A> [<A>]\n")

    def test_objek_adalah_referensi(self):
        kode = ("kelas Kotak:\n    fungsi awal(diri):\n        diri.isi = []\n"
                "k = Kotak()\ndaftar = [k, k]\ndaftar[0].isi.tambah(1)\n"
                "cetak(daftar[1].isi, k == daftar[1], Kotak() == k, k dalam daftar)\n")
        self.cek(kode, "[1] Benar Salah Benar\n")

    def test_kelas_di_dalam_fungsi_dengan_nonlocal(self):
        kode = ("fungsi pabrik():\n    jumlah = 0\n    kelas Barang:\n        fungsi awal(diri):\n"
                "            nonlocal jumlah\n            jumlah += 1\n    Barang()\n    Barang()\n"
                "    kembalikan jumlah\ncetak(pabrik())\n")
        self.cek(kode, "2\n")

    def test_kelas_dari_modul(self):
        modul = "kelas Persegi:\n    fungsi awal(diri, sisi):\n        diri.sisi = sisi\n    fungsi luas(diri):\n        kembalikan diri.sisi ** 2\n"
        self.assertEqual(jalankan_dengan_berkas({"bentuk.satu": modul}, "dari bentuk impor Persegi\ncetak(Persegi(3).luas())\n"), "9\n")
        self.assertEqual(jalankan_dengan_berkas({"bentuk.satu": modul}, "impor bentuk\ncetak(bentuk.Persegi(4).luas(), jenis(bentuk.Persegi(1)))\n"), "16 Persegi\n")

    def test_satu_baris_dan_kelas_sebagai_nama_variabel(self):
        self.cek("kelas A: lewati\ncetak(A())\n", "<A>\n")
        self.cek("kelas = 10\ncetak(kelas + 1)\nkelas += 5\ncetak(kelas)\n", "11\n15\n")

    def test_error_saat_berjalan(self):
        self.galat("kelas A:\n    lewati\nA().x", KesalahanJalan, "tidak punya atribut atau method 'x'")
        self.galat('kelas A:\n    fungsi awal(diri):\n        diri.nama = 1\nA().namma', KesalahanJalan, "Maksud kamu 'nama'")
        self.galat(HEWAN + 'Hewan("a").bicara(1)', KesalahanJalan, "membutuhkan 0 argumen \\(selain objeknya\\)")
        self.galat(HEWAN + "Hewan()", KesalahanJalan, "Kelas 'Hewan' membutuhkan 1 argumen")
        self.galat("kelas A:\n    lewati\nA(1)", KesalahanJalan, "tidak punya method 'awal'")
        self.galat("kelas B(5):\n    lewati", KesalahanJalan, "harus berupa kelas")
        self.galat("kelas B(tidak_ada):\n    lewati", KesalahanJalan, "belum didefinisikan")
        self.galat("x = 5\nx.nama = 1", KesalahanJalan, "tidak bisa diberi atribut")
        self.galat("impor matematika\nmatematika.pi = 3", KesalahanJalan, "tidak bisa diubah dari luar")
        self.galat("kelas A:\n    fungsi ke_teks(diri):\n        kembalikan 5\ncetak(A())", KesalahanJalan, "harus mengembalikan teks")
        self.galat("kelas A:\n    lewati\nA() + 1", KesalahanJalan, "Tidak bisa menjumlahkan A dan angka")

    def test_jenis_error_dan_nomor_baris(self):
        kode = "kelas A:\n    lewati\ncoba:\n    A().x\ntangkap KesalahanNama sebagai g:\n    cetak(g.jenis, g.baris)\n"
        self.cek(kode, "KesalahanNama 4\n")
        self.cek("kelas A:\n    lewati\ncoba:\n    A(1)\ntangkap KesalahanTipe:\n    cetak('tipe')\n".replace("'tipe'", '"tipe"'), "tipe\n")

    def test_error_sintaks(self):
        self.galat("kelas A:\n    cetak(1)\n", KesalahanSintaks, "Di dalam kelas hanya boleh")
        self.galat("kelas A:\n    x = 1\n    fungsi f():\n        lewati\n", KesalahanSintaks, "parameter pertama")
        self.galat("kelas A\n    lewati\n", KesalahanSintaks, "lupa menulis ':' di akhir baris 'kelas'")
        self.galat("kelas A:\n    a.b = 1\n", KesalahanSintaks, "Di dalam kelas hanya boleh")
        self.galat("jika Benar: kelas A: lewati", KesalahanSintaks, "hanya boleh satu perintah sederhana")
        self.galat("kelas A(+):\n    lewati\n", KesalahanSintaks, "tidak valid")
        self.galat("kelas A(:\n    lewati\n", KesalahanSintaks, "belum ditutup")
        self.galat("cetak(1) = 2", KesalahanSintaks, "Sebelah kiri.*atribut objek")


VEKTOR = ("kelas Vektor:\n    fungsi awal(diri, x, y):\n        diri.x = x\n        diri.y = y\n"
          "    fungsi tambah(diri, lawan):\n        kembalikan Vektor(diri.x + lawan.x, diri.y + lawan.y)\n"
          "    fungsi kurang(diri, lawan):\n        kembalikan Vektor(diri.x - lawan.x, diri.y - lawan.y)\n"
          "    fungsi kali(diri, k):\n        kembalikan Vektor(diri.x * k, diri.y * k)\n"
          "    fungsi kali_kanan(diri, k):\n        kembalikan diri * k\n"
          "    fungsi negatif(diri):\n        kembalikan diri * -1\n"
          "    fungsi sama(diri, lawan):\n"
          "        kembalikan adalah(lawan, Vektor) dan diri.x == lawan.x dan diri.y == lawan.y\n"
          "    fungsi lebih_kecil(diri, lawan):\n"
          "        kembalikan diri.x ** 2 + diri.y ** 2 < lawan.x ** 2 + lawan.y ** 2\n"
          '    fungsi ke_teks(diri):\n        kembalikan f"({diri.x}, {diri.y})"\n')


class UjiOperatorObjek(unittest.TestCase):
    def cek(self, kode, diharapkan):
        self.assertEqual(jalankan(kode), diharapkan)

    def galat(self, kode, jenis, pola):
        with self.assertRaisesRegex(jenis, pola):
            jalankan(kode)

    def test_aritmatika_dan_sisi_kanan(self):
        kode = VEKTOR + "a = Vektor(1, 2)\nb = Vektor(3, 4)\ncetak(a + b, b - a, a * 3, 2 * a, -a)\n"
        self.cek(kode, "(4, 6) (2, 2) (3, 6) (2, 4) (-1, -2)\n")

    def test_penugasan_bertambah(self):
        self.cek(VEKTOR + "a = Vektor(1, 2)\na += Vektor(10, 10)\na *= 2\ncetak(a)\n", "(22, 24)\n")

    def test_sama_dan_tidak_sama(self):
        kode = VEKTOR + ("cetak(Vektor(1, 2) == Vektor(1, 2), Vektor(1, 2) != Vektor(1, 3), "
                         "Vektor(1, 2) == 5, 5 == Vektor(1, 2))\n")
        self.cek(kode, "Benar Benar Salah Salah\n")

    def test_bawaan_identitas_jika_tanpa_sama(self):
        self.cek("kelas A:\n    lewati\na = A()\ncetak(a == a, A() == A(), a != A(), a dalam [a], A() dalam [a])\n",
                 "Benar Salah Benar Benar Salah\n")

    def test_perbandingan_urutan_dan_turunannya(self):
        kode = VEKTOR + ("daftar = [Vektor(3, 4), Vektor(1, 1), Vektor(0, 2)]\ndaftar.urutkan()\ncetak(daftar)\n"
                         "cetak(Vektor(1, 1) < Vektor(2, 2), Vektor(2, 2) > Vektor(1, 1), "
                         "daftar.terurut() == daftar)\n")
        self.cek(kode, "[(1, 1), (0, 2), (3, 4)]\nBenar Benar Benar\n")

    def test_sama_dipakai_di_dalam_daftar(self):
        kode = VEKTOR + ("cetak(Vektor(1, 2) dalam [Vektor(0, 0), Vektor(1, 2)], "
                         "[Vektor(0, 0), Vektor(1, 2)].posisi(Vektor(1, 2)), [Vektor(1, 1)] == [Vektor(1, 1)])\n")
        self.cek(kode, "Benar 1 Benar\n")

    def test_jumlah_memakai_sisi_kanan(self):
        kode = ("kelas Uang:\n    fungsi awal(diri, n):\n        diri.n = n\n"
                "    fungsi tambah(diri, lawan):\n        kembalikan Uang(diri.n + lawan.n)\n"
                "    fungsi tambah_kanan(diri, lawan):\n        kembalikan Uang(diri.n + lawan)\n"
                '    fungsi ke_teks(diri):\n        kembalikan f"Rp{diri.n}"\n'
                "cetak([Uang(1), Uang(2), Uang(4)].jumlah())\n")
        self.cek(kode, "Rp7\n")

    def test_koleksi_berisi_item_dan_iterasi(self):
        kode = ("kelas Koleksi:\n    fungsi awal(diri):\n        diri.data = []\n"
                "    fungsi tambah(diri, x):\n        diri.data.tambah(x)\n        kembalikan diri\n"
                "    fungsi berisi(diri, x):\n        kembalikan x dalam diri.data\n"
                "    fungsi ambil_item(diri, i):\n        kembalikan diri.data[i]\n"
                "    fungsi isi_item(diri, i, v):\n        diri.data[i] = v\n"
                "    fungsi iterasi(diri):\n        kembalikan diri.data\n"
                "k = Koleksi()\nk.tambah(10)\nk = k + 20\ncetak(10 dalam k, 99 dalam k, k[1])\nk[0] = 5\n"
                "untuk x dalam k:\n    cetak(x)\n")
        self.cek(kode, "Benar Salah 20\n5\n20\n")

    def test_error_method_belum_ada_dengan_petunjuk(self):
        awal = "kelas A:\n    lewati\n"
        self.galat(awal + "A() + A()", KesalahanJalan, "Tidak bisa menjumlahkan A dan A.*method 'tambah\\(diri, lawan\\)' di kelas A")
        self.galat(awal + "A() < A()", KesalahanJalan, "membandingkan A dengan A.*'lebih_kecil\\(diri, lawan\\)'")
        self.galat(awal + "5 - A()", KesalahanJalan, "sebelah kanan.*'kurang_kanan\\(diri, lawan\\)'")
        self.galat(awal + "5 < A()", KesalahanJalan, "sebelah kanan.*'lebih_besar\\(diri, lawan\\)'")
        self.galat(awal + "-A()", KesalahanJalan, "belum punya method 'negatif'.*negatif\\(diri\\)")
        self.galat(awal + "1 dalam A()", KesalahanJalan, "belum punya method 'berisi'.*berisi\\(diri, nilai\\)")
        self.galat(awal + "A()[0]", KesalahanJalan, "belum punya method 'ambil_item'")
        self.galat(awal + "A()[0] = 1", KesalahanJalan, "belum punya method 'isi_item'")
        self.galat(awal + "untuk x dalam A():\n    lewati\n", KesalahanJalan, "belum punya method 'iterasi'")

    def test_error_di_dalam_method_operator(self):
        self.galat("kelas A:\n    fungsi tambah(diri):\n        lewati\nA() + A()", KesalahanJalan,
                   "Method 'tambah' membutuhkan 0 argumen \\(selain objeknya\\), tetapi diberi 1")
        self.galat("kelas A:\n    fungsi iterasi(diri):\n        kembalikan 5\nuntuk x dalam A():\n    lewati\n",
                   KesalahanJalan, "Perulangan 'untuk' hanya bisa dipakai pada")
        kode = "kelas A:\n    lewati\ncoba:\n    A() + A()\ntangkap KesalahanTipe sebagai g:\n    cetak(g.jenis)\n"
        self.cek(kode, "KesalahanTipe\n")


KELAS_UMUR = ("kelas KesalahanUmur(KesalahanNilai):\n    fungsi awal(diri, umur):\n"
              '        Kesalahan.awal(diri, f"Umur tidak valid: {umur}")\n        diri.umur = umur\n')


class UjiKesalahanBuatan(unittest.TestCase):
    def cek(self, kode, diharapkan):
        self.assertEqual(jalankan(kode), diharapkan)

    def galat(self, kode, jenis, pola):
        with self.assertRaisesRegex(jenis, pola):
            jalankan(kode)

    def jalankan_dengan_error(self, kode):
        keluaran = io.StringIO()
        with redirect_stdout(keluaran), self.assertRaises(KesalahanJalan) as konteks:
            Interpreter().jalankan(urai(kode))
        return keluaran.getvalue(), konteks.exception

    def test_turunan_kesalahan_dengan_awal_bawaan(self):
        kode = ('kelas KesalahanKu(Kesalahan):\n    lewati\ncoba:\n    lempar KesalahanKu("halo")\n'
                "tangkap KesalahanKu sebagai g:\n    cetak(g, g.pesan, g.jenis, jenis(g), g.baris)\n")
        self.cek(kode, "halo halo KesalahanKu KesalahanKu 4\n")

    def test_awal_buatan_sendiri_dan_atribut_tambahan(self):
        kode = KELAS_UMUR + ("coba:\n    lempar KesalahanUmur(-3)\ntangkap KesalahanUmur sebagai g:\n"
                             "    cetak(g, g.umur, g.jenis)\n")
        self.cek(kode, "Umur tidak valid: -3 -3 KesalahanUmur\n")

    def test_pewarisan_menentukan_siapa_yang_menangkap(self):
        for nama, hasil in (("KesalahanUmur", "ok"), ("KesalahanNilai", "ok"), ("Kesalahan", "ok"),
                            ("KesalahanTipe", "lolos"), ("KesalahanNol", "lolos")):
            with self.subTest(tangkap=nama):
                kode = KELAS_UMUR + (f"coba:\n    coba:\n        lempar KesalahanUmur(1)\n    tangkap {nama}:\n"
                                     '        cetak("ok")\ntangkap Kesalahan:\n    cetak("lolos")\n')
                self.cek(kode, hasil + "\n")

    def test_beberapa_tangkap_berurutan_dengan_kelas_buatan(self):
        kode = KELAS_UMUR + ("kelas KesalahanSaldo(Kesalahan):\n    lewati\n"
                             "fungsi uji(i):\n    coba:\n        jika i == 0: lempar KesalahanUmur(5)\n"
                             '        jika i == 1: lempar KesalahanSaldo("saldo")\n        kembalikan "aman"\n'
                             '    tangkap KesalahanSaldo:\n        kembalikan "saldo"\n'
                             '    tangkap KesalahanNilai:\n        kembalikan "nilai"\n'
                             "cetak(uji(0), uji(1), uji(2))\n")
        self.cek(kode, "nilai saldo aman\n")

    def test_tidak_cocok_lolos_dengan_jenis_kelas(self):
        keluaran, e = self.jalankan_dengan_error(
            KELAS_UMUR + 'coba:\n    lempar KesalahanUmur(1)\ntangkap KesalahanTipe:\n    lewati\n')
        self.assertEqual((e.jenis, e.pesan, e.dilempar), ("KesalahanUmur", "Umur tidak valid: 1", True))
        self.assertEqual(e.objek.atribut["umur"], 1)

    def test_awal_tidak_memanggil_induk_dan_lempar_kelas_langsung(self):
        kode = ("kelas K(Kesalahan):\n    fungsi awal(diri):\n        diri.x = 1\n"
                "coba:\n    lempar K()\ntangkap K sebagai g:\n    cetak(g.pesan, g.x)\n"
                "coba:\n    lempar KesalahanNol\ntangkap KesalahanNol sebagai g:\n    cetak(g.pesan)\n")
        self.cek(kode, "K 1\nKesalahanNol\n")

    def test_lempar_ulang_menjaga_objek_dan_atributnya(self):
        kode = KELAS_UMUR + ("coba:\n    coba:\n        lempar KesalahanUmur(5)\n    tangkap KesalahanUmur:\n"
                             "        lempar\ntangkap KesalahanUmur sebagai b:\n    cetak(b.umur, b.baris)\n")
        self.cek(kode, "5 7\n")

    def test_error_bawaan_adalah_objek_kelas_kesalahan(self):
        kode = ('coba:\n    bulat("x")\ntangkap sebagai g:\n    cetak(adalah(g, KesalahanNilai), adalah(g, Kesalahan), '
                "adalah(g, KesalahanTipe), jenis(g))\n")
        self.cek(kode, "Benar Benar Salah KesalahanNilai\n")

    def test_tampilan_di_dalam_daftar(self):
        self.cek(KELAS_UMUR + "cetak([KesalahanUmur(1)], KesalahanUmur(2))\n",
                 '[KesalahanUmur("Umur tidak valid: 1")] Umur tidak valid: 2\n')

    def test_kelas_kesalahan_dari_modul_dan_alias(self):
        modul = "kelas KesalahanDb(Kesalahan):\n    lewati\n"
        kode = ('dari galat impor KesalahanDb sebagai KDb\ncoba:\n    lempar KDb("x")\n'
                "tangkap KDb sebagai g:\n    cetak(g.jenis)\n")
        self.assertEqual(jalankan_dengan_berkas({"galat.satu": modul}, kode), "KesalahanDb\n")
        kode = 'impor galat\ncoba:\n    lempar galat.KesalahanDb("x")\ntangkap galat.KesalahanDb:\n    cetak(1)\n'
        with self.assertRaises(KesalahanSintaks):  # nama berkualifikasi belum didukung di 'tangkap'
            jalankan_dengan_berkas({"galat.satu": modul}, kode)

    def test_error_saat_berjalan(self):
        self.galat("kelas A:\n    lewati\nlempar A()", KesalahanJalan, "hanya bisa melempar teks atau objek dari kelas turunan Kesalahan")
        self.galat("kelas A:\n    lewati\nlempar A", KesalahanJalan, "hanya bisa melempar teks atau objek")
        self.galat("kelas A:\n    lewati\ncoba:\n    lewati\ntangkap A:\n    lewati\n", KesalahanJalan,
                   "'A' bukan jenis kesalahan")
        self.galat("x = 5\ncoba:\n    lewati\ntangkap x:\n    lewati\n", KesalahanJalan, "bukan jenis kesalahan")
        self.galat('coba:\n    cetak(1 / 0)\ntangkap KesalahanNll:\n    lewati\n', KesalahanJalan,
                   "Maksud kamu 'KesalahanNol'")
        self.galat("coba:\n    lewati\ntangkap Foo:\n    lewati\n", KesalahanJalan, "Nama 'Foo' belum didefinisikan")
        self.galat('Kesalahan("a", "b")', KesalahanJalan, "Jumlah argumen untuk 'Kesalahan.awal\\(\\)'")
        self.galat("kelas K(Kesalahan):\n    lewati\nK().xyz", KesalahanJalan, "tidak punya atribut atau method 'xyz'")

    def test_nama_jenis_salah_dilaporkan_saat_coba_dijalankan_sebelum_isinya(self):
        kode = 'cetak("sebelum")\ncoba:\n    cetak("isi")\ntangkap KesalahanNll:\n    lewati\n'
        keluaran, e = self.jalankan_dengan_error(kode)
        self.assertEqual(keluaran, "sebelum\n")  # pernyataan sebelum 'coba' jalan; isi 'coba' tidak
        self.assertIn("Maksud kamu 'KesalahanNol'", e.pesan)
        self.assertEqual((e.jenis, e.baris), ("KesalahanNama", 4))


if __name__ == "__main__":
    unittest.main()
