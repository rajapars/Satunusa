"""Tes hover dan autocomplete (satunusa/layanan.py). Penanda § di dalam teks kode adalah posisi kursor."""
import os
import tempfile
import time
import unittest

from satunusa import parser as P
from satunusa.analisis import dalam_blok
from satunusa.dokumentasi import BAWAAN_DOK, KATA_KUNCI_DOK, METHOD_DOK, MODUL_DOK
from satunusa.kesalahan import JENIS_KESALAHAN
from satunusa.layanan import (FIELD, FUNGSI, KATA_KUNCI_K, KELAS, KONSTANTA, METODE, MODUL, PROPERTI, VARIABEL,
                              Layanan, konteks_baris, parse_reseptor, urai_toleran)

AKAR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def pisah(teks):
    i = teks.index("§")
    return teks.replace("§", ""), teks[:i].count("\n"), i - (teks.rfind("\n", 0, i) + 1)


def layanan(teks, **kw):
    kode, baris0, kolom0 = pisah(teks)
    return Layanan(kode, baris0, kolom0, **kw)


def lengkapi(teks, **kw):
    return layanan(teks, **kw).lengkapi()


def label(teks, **kw):
    return [i["label"] for i in lengkapi(teks, **kw)]


def butir(teks, nama, **kw):
    cocok = [i for i in lengkapi(teks, **kw) if i["label"] == nama]
    assert len(cocok) == 1, (nama, [i["label"] for i in lengkapi(teks, **kw)][:20])
    return cocok[0]


def hover(teks, **kw):
    return layanan(teks, **kw).hover()


def md(teks, **kw):
    h = hover(teks, **kw)
    return None if h is None else h["markdown"]


def nama_method(jenis):
    return {nama for (j, nama) in METHOD_DOK if j == jenis}


KELAS_A = ("kelas A:\n    jumlah = 0\n    fungsi awal(diri, x):\n        diri.x = x\n"
           "    fungsi bicara(diri, kata):\n        diri.y = kata\n")


class UjiPemindaiKonteks(unittest.TestCase):
    def test_konteks_baris(self):
        kasus = [
            ("x = 1", "kode"), ('x = "abc', "teks"), ("x = 1 # ha", "komentar"), ('x = "a # b', "teks"),
            ('x = "a" # c', "komentar"), ('cetak(f"halo {', "kode_f"), ('cetak(f"halo {x}', "teks"),
            ('f"{d["a"]', "kode_f"), ('f"{d["a', "teks"), ('f"{{x}} ', "teks"), ("f'{x}' +", "kode"),
            ('x = "a\\"b', "teks"), ('inf"{', "teks"), ('f"{ {"a": 1}', "kode_f"), ("", "kode"),
        ]
        for awalan, diharapkan in kasus:
            with self.subTest(awalan=awalan):
                self.assertEqual(konteks_baris(awalan), diharapkan)

    def test_parse_reseptor(self):
        nama = lambda t: type(parse_reseptor(t, 0)).__name__
        self.assertEqual(nama("x = nama"), "Nama")
        self.assertEqual(nama("cetak(a + b"), "Nama")
        self.assertEqual(parse_reseptor("cetak(a + b", 0).nama, "b")
        self.assertEqual(nama('y = "a,b".pisah(",")'), "PanggilMethod")
        self.assertEqual(nama('d["a"]'), "Indeks")
        self.assertEqual(nama('f"{x}"'), "Interpolasi")
        self.assertEqual(parse_reseptor("-x", 0).nama, "x")
        for tak_sah in ("", "x = (", "x = ", "a +"):
            self.assertIsNone(parse_reseptor(tak_sah, 0), tak_sah)

    def test_dalam_blok(self):
        kode = ["fungsi f():", "    a = 1", "", "    # komentar", "    b = 2", "", "c = 3", "    "]
        self.assertTrue(dalam_blok(kode, 0, 1))
        self.assertTrue(dalam_blok(kode, 0, 4))
        self.assertTrue(dalam_blok(kode, 0, 2))      # baris kosong di tengah blok
        self.assertFalse(dalam_blok(kode, 0, 6))
        self.assertFalse(dalam_blok(kode, 0, 0))     # baris header sendiri berada di luar
        self.assertTrue(dalam_blok(["fungsi f():", "    a = 1", "    "], 0, 2))   # baris baru yang menjorok
        self.assertFalse(dalam_blok(["fungsi f():", "    a = 1", ""], 0, 2))      # baris kosong tanpa indentasi

    def test_urai_toleran(self):
        self.assertIsNotNone(urai_toleran("x = 1\n", 0))
        self.assertIsNotNone(urai_toleran("fungsi f(a):\n    jika a\n        cetak(a)\n", 1))     # header kursor tak selesai
        self.assertIsNotNone(urai_toleran("x = 1\ny = = 2\ncetak(x)\n", 2))                      # baris rusak di tempat lain
        self.assertIsNotNone(urai_toleran("fungsi f(a)\n    cetak(a)\n", 1))                    # header di atas kursor
        self.assertIsNone(urai_toleran("x = (\ny = 1\n", 1))                                      # tak ada perbaikan yang masuk akal
        program = urai_toleran("fungsi f(a)\n    cetak(a)\n", 1)
        self.assertEqual(program[0].param, ["a"])   # parameter header yang lupa ':' tetap terjaga


class UjiAutocompleteNama(unittest.TestCase):
    def test_awal_pernyataan_dan_dalam_ekspresi(self):
        semua = label("x = 1\nce§")
        for harus in ("cetak", "coba", "jika", "selama", "fungsi", "kelas", "lempar", "impor", "global", "x"):
            self.assertIn(harus, semua)
        for jangan in ("dan", "atau", "bukan", "dalam"):
            self.assertNotIn(jangan, semua)
        ekspresi = label("x = 1\ncetak(x §")
        for harus in ("dan", "atau", "bukan", "dalam", "Benar", "Kosong", "x", "cetak"):
            self.assertIn(harus, ekspresi)
        for jangan in ("jika", "fungsi", "selama"):
            self.assertNotIn(jangan, ekspresi)

    def test_lingkup_fungsi_dan_modul(self):
        kode = "x = 1\nfungsi f(a):\n    b = 2\n    cetak(§)\nfungsi g():\n    z = 3\n"
        nama = label(kode)
        for harus in ("a", "b", "x", "f", "g"):
            self.assertIn(harus, nama)
        self.assertNotIn("z", nama)

    def test_variabel_kelas_hanya_terlihat_di_badan_kelas_bukan_di_method(self):
        di_method = label("kelas A:\n    jumlah = 0\n    fungsi m(diri):\n        cetak(§)\n")
        self.assertNotIn("jumlah", di_method)
        for harus in ("diri", "A"):
            self.assertIn(harus, di_method)
        self.assertIn("jumlah", label("kelas A:\n    jumlah = 0\n    dua = §\n"))

    def test_nama_pengguna_menutupi_nama_bawaan(self):
        semua = [i for i in lengkapi("teks = 5\nte§") if i["label"] == "teks"]
        self.assertEqual(len(semua), 1)
        self.assertEqual(semua[0]["detail"], "variabel (angka)")

    def test_jenis_butir_dan_detail(self):
        kode = ("fungsi f(a):\n    kembalikan a\nkelas K(Dasar):\n    lewati\nimpor acak sebagai u\n"
                "dari matematika impor akar\nv = [1]\nuntuk i dalam v:\n    lewati\n§")
        kasus = {"f": (FUNGSI, "fungsi f(a)"), "K": (KELAS, "kelas K(Dasar)"), "u": (MODUL, "modul acak"),
                 "akar": (VARIABEL, "dari matematika impor akar"), "v": (VARIABEL, "variabel (daftar)"),
                 "i": (VARIABEL, "variabel perulangan"), "cetak": (FUNGSI, BAWAAN_DOK["cetak"][0]),
                 "KesalahanNol": (KELAS, "jenis kesalahan bawaan"), "Benar": (KONSTANTA, "konstanta"),
                 "jika": (KATA_KUNCI_K, "jika")}
        for nama, (jenis, detail) in kasus.items():
            with self.subTest(nama=nama):
                b = butir(kode, nama)
                self.assertEqual((b["kind"], b["detail"]), (jenis, detail))
        param = butir("fungsi f(a):\n    cetak(§)\n", "a")
        self.assertEqual((param["kind"], param["detail"]), (VARIABEL, "parameter"))

    def test_nama_pengguna_diurutkan_sebelum_bawaan_dan_kata_kunci(self):
        kode = "v = 1\n§"
        urut = {i["label"]: i["sortText"] for i in lengkapi(kode)}
        self.assertLess(urut["v"], urut["cetak"])
        self.assertLess(urut["cetak"], urut["jika"])

    def test_nama_unicode_dan_teks_f(self):
        self.assertIn("é", label("é = 1\ncetak(§)"))
        self.assertIn("x", label('x = 1\ncetak(f"halo {§}")'))
        self.assertEqual(set(label('s = "a"\ncetak(f"{s.§}")')), nama_method("teks"))

    def test_tidak_ada_saran_di_komentar_teks_dan_saat_memberi_nama(self):
        for kode in ("x = 1  # kom§", 'x = "abc§"', 'cetak(f"halo §")', "fungsi §", "kelas §", "untuk §",
                     "fungsi f(§", "x = 1\ny = (.§", "coba:\n    lewati\ntangkap KesalahanNol sebagai §",
                     "impor acak sebagai §"):
            with self.subTest(kode=kode):
                self.assertEqual(label(kode), [])

    def test_kode_belum_selesai_tetap_menawarkan_nama(self):
        self.assertIn("a", label("fungsi f(a):\n    jika a§\n        cetak(a)\n"))
        self.assertIn("x", label("x = 1\ny = = 2\ncetak(§)"))                        # satu baris rusak di tempat lain
        self.assertIn("a", label("fungsi f(a)\n    cetak(§)"))                        # header lupa ':' di atas kursor
        self.assertIn("x", label("x = 1\ncetak(na§"))                                 # kurung belum ditutup di baris kursor

    def test_pohon_sintaks_cadangan_dipakai_bila_berkas_terlalu_rusak(self):
        rusak = "x = (\nw = $\ncetak(§)"
        self.assertNotIn("x", label(rusak))
        cadangan = P.urai("x = 1\ncetak(x)\n")
        self.assertIn("x", label(rusak, program_cadangan=cadangan))

    def test_global_dan_nonlocal_hanya_menawarkan_variabel(self):
        self.assertEqual(label("x = 1\nfungsi f():\n    global §"), ["x"])
        self.assertEqual(label("x = 1\ny = 2\nfungsi f():\n    global x, §").count("x"), 1)
        self.assertNotIn("cetak", label("x = 1\nfungsi f():\n    nonlocal §"))

    def test_header_di_akhir_berkas_tanpa_isi_blok_tetap_memberi_nama(self):
        for kode in ("x = 1\nfungsi f(a):\n    lewati\ntangkap §", "x = 1\njika x:§", "x = 1\njika x > §",
                     "x = 1\nselama x§", "x = 1\nuntuk i dalam [x]:§", "x = 1\nkelas K:§", "x = 1\ncoba:§"):
            with self.subTest(kode=kode):
                self.assertIsNotNone(layanan(kode).program)
        kode = ("kelas KesalahanKu(KesalahanNilai):\n    lewati\nx = 1\ncoba:\n    lewati\ntangkap §")
        self.assertIn("KesalahanKu", label(kode))
        self.assertIn("x", label("x = 1\nfungsi f(a):\n    jika a > §"))

    def test_kata_kunci_lain_dan_baris_kosong(self):
        self.assertIn("lain", label("jika Benar:\n    lewati\n§"))
        self.assertIn("cetak", label("§"))


class UjiAutocompleteAnggota(unittest.TestCase):
    def test_isi_modul_bawaan_dan_alias(self):
        butiran = lengkapi("impor matematika\nmatematika.§")
        self.assertEqual({b["label"] for b in butiran}, {k for k in MODUL_DOK["matematika"] if k != "_ringkas"})
        jenis = {b["label"]: b["kind"] for b in butiran}
        self.assertEqual((jenis["pi"], jenis["akar"]), (KONSTANTA, FUNGSI))
        self.assertEqual(butir("impor matematika\nmatematika.§", "akar")["detail"], "matematika.akar(x)")
        self.assertEqual(set(label("impor acak sebagai u\nu.§")), {k for k in MODUL_DOK["acak"] if k != "_ringkas"})
        self.assertIn("akar", label("matematika.§"))   # lupa impor: isi modul tetap ditawarkan

    def test_isi_modul_berkas_sendiri(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "bentuk.satu"), "w", encoding="utf-8") as f:
                f.write("PI = 3\nfungsi luas(s):\n    kembalikan s * s\nkelas Kotak:\n    lewati\nfungsi _rahasia():\n    lewati\n")
            kode = "impor bentuk\nbentuk.§"
            butiran = lengkapi(kode, folder=d)
            self.assertEqual({b["label"] for b in butiran}, {"PI", "luas", "Kotak"})
            jenis = {b["label"]: b["kind"] for b in butiran}
            self.assertEqual((jenis["PI"], jenis["luas"], jenis["Kotak"]), (VARIABEL, FUNGSI, KELAS))
            self.assertEqual(butir(kode, "luas", folder=d)["detail"], "bentuk.luas(s)")

    def test_literal_dan_variabel_per_jenis_nilai(self):
        kasus = [("[1, 2].§", "daftar"), ('"abc".§', "teks"), ('{"a": 1}.§', "kamus"), ("5.§", "angka"),
                 ("3.5.§", "angka"), ('f"{y}".§', "teks"), ("x = [1]\nx.§", "daftar"), ('s = "a"\ns.§', "teks"),
                 ("d = {}\nd.§", "kamus"), ("n = 5\nn.§", "angka"), ("x = 1.5\nx.§", "angka"),
                 ("x = [1]\nx = [2]\nx.§", "daftar")]
        for kode, jenis in kasus:
            with self.subTest(kode=kode):
                self.assertEqual(set(label(kode)), nama_method(jenis))

    def test_rantai_method_dan_fungsi_bawaan_dengan_hasil_diketahui(self):
        kasus = [('"a,b".pisah(",").§', "daftar"), ("[3, 1].terurut().§", "daftar"), ('"x".panjang().§', "angka"),
                 ('{"a": 1}.kunci().§', "daftar"), ("teks(5).§", "teks"), ("rentang(3).§", "daftar"),
                 ('bulat("1").§', "angka"), ("masukan().§", "teks"), ("impor waktu\nwaktu.tanggal().§", "teks"),
                 ("impor waktu\nwaktu.sekarang().§", "kamus"), ("impor berkas\nberkas.baca_baris(\"x\").§", "daftar")]
        for kode, jenis in kasus:
            with self.subTest(kode=kode):
                self.assertEqual(set(label(kode)), nama_method(jenis))

    def test_jenis_tidak_pasti_menawarkan_gabungan_bukan_satu_jenis_yang_keliru(self):
        for kode in ('x = [1]\nx = "a"\nx.§', "u = cetak\nu.§", "zzz.§", "fungsi f(a):\n    a.§"):
            with self.subTest(kode=kode):
                semua = set(label(kode))
                self.assertTrue({"tambah", "huruf_besar", "kunci", "mutlak"} <= semua)
        panjang = butir("zzz.§", "panjang")
        self.assertTrue(panjang["detail"].endswith("(daftar, teks, kamus)"), panjang["detail"])
        self.assertIn("**teks**", panjang["documentation"]["value"])

    def test_gabungan_memuat_method_kelas_buatan_di_berkas(self):
        kode = KELAS_A + "u = cetak\nu.§"
        b = butir(kode, "bicara")
        self.assertEqual((b["kind"], b["detail"]), (METODE, "A.bicara(kata)"))
        self.assertNotIn("awal", label(kode))

    def test_objek_diri_dan_kelas(self):
        kode_objek = KELAS_A + "a = A(1)\na.§"
        self.assertEqual(set(label(kode_objek)), {"bicara", "x", "y", "jumlah"})
        self.assertEqual(butir(kode_objek, "bicara")["detail"], "A.bicara(kata)")
        self.assertEqual(butir(kode_objek, "x")["kind"], FIELD)
        di_method = "kelas A:\n    jumlah = 0\n    fungsi awal(diri, x):\n        diri.x = x\n    fungsi m(diri):\n        diri.§\n"
        self.assertEqual(set(label(di_method)), {"m", "x", "jumlah"})
        self.assertEqual(set(label(KELAS_A + "A.§")), {"awal", "bicara", "jumlah"})
        self.assertEqual(butir(KELAS_A + "A.§", "awal")["detail"], "A.awal(diri, x)")
        self.assertEqual(set(label(KELAS_A + "A(1).§")), {"bicara", "x", "y", "jumlah"})

    def test_pewarisan_dan_penimpaan(self):
        kode = (KELAS_A + "kelas B(A):\n    fungsi bicara(diri):\n        lewati\n    fungsi baru(diri):\n"
                "        diri.z = 1\nb = B(1)\nb.§")
        self.assertEqual(set(label(kode)), {"bicara", "baru", "x", "y", "z", "jumlah"})
        self.assertEqual(butir(kode, "bicara")["detail"], "B.bicara()")  # milik B menutupi milik A

    def test_kelas_kesalahan_membawa_atribut_kesalahan(self):
        kode = "kelas KesalahanKu(KesalahanNilai):\n    lewati\nk = KesalahanKu(\"x\")\nk.§"
        self.assertEqual(set(label(kode)), {"pesan", "jenis", "baris"})
        self.assertEqual(butir(kode, "pesan")["kind"], PROPERTI)
        kode = ("kelas K(Kesalahan):\n    fungsi awal(diri, u):\n        diri.u = u\ncoba:\n    lewati\n"
                "tangkap K sebagai g:\n    g.§")
        self.assertEqual(set(label(kode)), {"u", "pesan", "jenis", "baris"})
        self.assertEqual(set(label("coba:\n    lewati\ntangkap KesalahanNol sebagai g:\n    g.§")), {"pesan", "jenis", "baris"})

    def test_induk_tidak_dikenal_tidak_menambah_atribut_kesalahan(self):
        kode = "x = cetak\nkelas B(x):\n    fungsi m(diri):\n        lewati\nb = B()\nb.§"
        self.assertEqual(set(label(kode)), {"m"})

    def test_setelah_titik_dengan_nama_sebagian(self):
        self.assertEqual(set(label("x = [1]\nx.ta§")), nama_method("daftar"))

    def test_tanpa_penerima_tidak_ada_saran(self):
        self.assertEqual(label("(.§"), [])

    def test_setiap_method_terdokumentasi_muncul_untuk_jenisnya(self):
        penerima = {"daftar": "[1]", "teks": '"a"', "kamus": '{"a": 1}', "angka": "5"}
        for (jenis, nama), (tanda, _, _) in METHOD_DOK.items():
            with self.subTest(method=f"{jenis}.{nama}"):
                b = butir(f"{penerima[jenis]}.§", nama)
                self.assertEqual(b["detail"], f"{jenis}.{tanda}")


class UjiKonteksKhusus(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.d = self._tmp.name
        with open(os.path.join(self.d, "bentuk.satu"), "w", encoding="utf-8") as f:
            f.write("fungsi luas(s):\n    kembalikan s\n")
        with open(os.path.join(self.d, "utama.satu"), "w", encoding="utf-8") as f:
            f.write("")
        with open(os.path.join(self.d, "2salah.satu"), "w", encoding="utf-8") as f:
            f.write("")

    def test_nama_modul_setelah_impor_dan_dari(self):
        for awal in ("impor ", "dari "):
            with self.subTest(awal=awal):
                butiran = lengkapi(awal + "§", folder=self.d, nama_berkas="utama")
                nama = {b["label"] for b in butiran}
                self.assertEqual(nama, {"matematika", "acak", "waktu", "berkas", "bentuk"})
                self.assertTrue(all(b["kind"] == MODUL for b in butiran))

    def test_isi_modul_setelah_dari_impor_dan_kata_penghubung(self):
        self.assertEqual(set(label("dari matematika impor §")), {k for k in MODUL_DOK["matematika"] if k != "_ringkas"})
        self.assertIn("akar", label("dari matematika impor akar, §"))
        self.assertEqual(set(label("dari bentuk impor §", folder=self.d)), {"luas"})
        self.assertEqual(label("dari matematika §"), ["impor"])
        self.assertEqual(label("impor acak §"), ["sebagai"])
        self.assertEqual(label("dari matematika impor akar §"), ["sebagai"])
        self.assertEqual(label("dari matematika impor akar sebagai §"), [])

    def test_tangkap_menawarkan_hanya_jenis_kesalahan(self):
        kode = ("kelas KesalahanKu(KesalahanNilai):\n    lewati\nkelas Biasa:\n    lewati\nx = 1\n"
                "coba:\n    lewati\ntangkap §")
        nama = set(label(kode))
        self.assertEqual(nama, set(JENIS_KESALAHAN) | {"KesalahanKu"})
        self.assertEqual(butir(kode, "KesalahanKu")["detail"], "jenis kesalahan buatan sendiri")
        self.assertTrue(set(label(kode.replace("tangkap §", "tangkap KesalahanNol, §"))) == nama)
        self.assertEqual(label(kode.replace("tangkap §", "tangkap KesalahanNol §")), ["sebagai"])
        self.assertEqual(label(kode.replace("tangkap §", "tangkap KesalahanNol sebagai §")), [])

    def test_untuk_fungsi_kelas(self):
        self.assertEqual(label("untuk i §"), ["dalam"])
        parent = lengkapi("kelas D:\n    lewati\nx = 1\nfungsi f():\n    lewati\nkelas B(§")
        self.assertEqual({b["label"] for b in parent if b["kind"] != KELAS}, set())
        self.assertIn("D", {b["label"] for b in parent})
        self.assertIn("KesalahanNol", {b["label"] for b in parent})


class UjiHover(unittest.TestCase):
    def test_kata_kunci_dan_rentangnya(self):
        h = hover("jik§a x:\n    lewati")
        self.assertIn("jika kondisi:", h["markdown"])
        self.assertEqual((h["awal"], h["akhir"]), (0, 4))
        for kata, (bentuk, penjelasan) in KATA_KUNCI_DOK.items():
            with self.subTest(kata=kata):
                m = md(f"§{kata}")
                self.assertIn(penjelasan, m)

    def test_kelas_hanya_kata_kunci_di_awal_kelas_nama(self):
        self.assertIn("Mendefinisikan kelas", md("kel§as A:\n    lewati"))
        self.assertIn("(variabel) kelas", md("kelas = 10\ncetak(kel§as)"))

    def test_fungsi_bawaan_kesalahan_konstanta_dan_modul_belum_diimpor(self):
        for nama, (tanda, penjelasan, _) in BAWAAN_DOK.items():
            with self.subTest(fungsi=nama):
                m = md(f"{nama}§(1)")
                self.assertIn(tanda, m)
                self.assertIn("fungsi bawaan", m)
        self.assertIn("jenis kesalahan bawaan", md("Kesalahan§Nol"))
        self.assertIn("Nilai logika benar", md("x = Ben§ar"))
        m = md("mate§matika.pi")
        self.assertIn("modul bawaan", m)

    def test_fungsi_dan_kelas_buatan_sendiri(self):
        m = md("fungsi bagi(a, b):\n    kembalikan a\nbag§i(1, 2)")
        self.assertIn("fungsi bagi(a, b)", m)
        self.assertIn("baris 1", m)
        m = md("kelas H:\n    lewati\nkelas Kucing(H):\n    fungsi bicara(diri):\n        lewati\nKuc§ing()")
        self.assertIn("kelas Kucing(H)", m)
        self.assertIn("`bicara`", m)
        self.assertIn("Jenis kesalahan", md("kelas K(Kesalahan):\n    lewati\nK§"))

    def test_parameter_diri_dan_variabel(self):
        self.assertIn("(parameter) a", md("fungsi f(a):\n    kembalikan a§"))
        self.assertIn("Parameter fungsi `f`", md("fungsi f(a):\n    kembalikan a§"))
        self.assertIn("Objek dari kelas `A`", md("kelas A:\n    fungsi m(diri):\n        kembalikan diri§"))
        self.assertIn("Objek dari kelas `A`", md("kelas A:\n    fungsi m(di§ri):\n        lewati"))      # di header
        self.assertIn("Parameter fungsi `bagi`", md("fungsi bagi(a, b§):\n    kembalikan a"))
        m = md("x = [1]\nx§")
        self.assertIn("(variabel) x", m)
        self.assertIn("Jenis: daftar", m)
        self.assertIn("variabel perulangan", md("untuk i dalam [1]:\n    i§"))
        self.assertIn("Kesalahan yang tertangkap", md("coba:\n    lewati\ntangkap sebagai g:\n    g§"))
        self.assertIn("lebih dari satu tempat", md("x = 1\nx = 2\nx§"))

    def test_impor(self):
        self.assertIn("Modul bawaan", md("impor matematika sebagai m\nm§"))
        m = md("dari matematika impor akar\nak§ar(4)")
        self.assertIn("matematika.akar(x)", m)
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "bentuk.satu"), "w", encoding="utf-8") as f:
                f.write("fungsi luas(s):\n    kembalikan s\n")
            self.assertIn("Modul buatan sendiri", md("impor bentuk\nbent§uk", folder=d))
            self.assertIn("`luas`", md("impor bentuk\nbent§uk", folder=d))
            self.assertIn("luas(s)", md("dari bentuk impor luas\nlu§as(1)", folder=d))
            self.assertIn("bentuk.luas(s)", md("impor bentuk\nbentuk.lu§as(2)", folder=d))

    def test_setiap_method_dan_anggota_modul_terdokumentasi_bisa_di_hover(self):
        penerima = {"daftar": "[1]", "teks": '"a"', "kamus": '{"a": 1}', "angka": "5"}
        for (jenis, nama), (tanda, penjelasan, _) in METHOD_DOK.items():
            with self.subTest(method=f"{jenis}.{nama}"):
                m = md(f"{penerima[jenis]}.{nama[:1]}§{nama[1:]}()")
                self.assertIn(f"{jenis}.{tanda}", m)
                self.assertIn(penjelasan, m)
        for modul, dok in MODUL_DOK.items():
            for nama, (tanda, penjelasan, _) in ((k, v) for k, v in dok.items() if k != "_ringkas"):
                with self.subTest(anggota=f"{modul}.{nama}"):
                    m = md(f"impor {modul}\n{modul}.{nama[:1]}§{nama[1:]}")
                    self.assertIn(f"{modul}.{tanda}", m)

    def test_anggota_objek_dan_kesalahan(self):
        kode = KELAS_A + "a = A(1)\na.{}"
        self.assertIn("A.bicara(kata)", md(kode.format("bic§ara(1)")))
        self.assertIn("diri.x = ...", md(kode.format("§x")))
        self.assertIn("variabel kelas", md(kode.format("jum§lah")))
        self.assertIn("atribut kesalahan", md("coba:\n    lewati\ntangkap sebagai g:\n    g.pe§san"))

    def test_jenis_tidak_pasti_menampilkan_semua_kemungkinan(self):
        m = md("u = cetak\nu.pan§jang()")
        self.assertIn("daftar.panjang()", m)
        self.assertIn("teks.panjang()", m)
        self.assertIn("kamus.panjang()", m)
        self.assertIn("---", m)
        self.assertIn("A.bicara(kata)", md(KELAS_A + "u = cetak\nu.bic§ara(1)"))

    def test_method_khusus_pada_definisi(self):
        self.assertIn("Dipanggil saat objek dibuat", md("kelas A:\n    fungsi aw§al(diri):\n        lewati"))
        self.assertIn("Mengatur `objek + lawan`", md("kelas A:\n    fungsi tam§bah(diri, lawan):\n        lewati"))
        self.assertNotIn("Dipanggil saat objek dibuat", md("fungsi aw§al(diri):\n    lewati"))  # di luar kelas

    def test_hover_di_dalam_teks_f_dan_batas(self):
        self.assertIn("(variabel) x", md('x = 5\ncetak(f"{x§}")'))
        for kode in ('x = "ha§lo"', "x = 1  # ha§lo", 'cetak(f"ha§lo {1}")', "x = 1§2", "zzz§", "x = § 1", "§"):
            with self.subTest(kode=kode):
                self.assertIsNone(hover(kode))
        self.assertIn("(variabel) x", md("x = 5\nx§"))   # kursor tepat di ujung kata


class UjiKetahanan(unittest.TestCase):
    """Kode yang sedang diketik hampir selalu belum sah: layanan tidak boleh gagal di posisi mana pun."""

    def test_potongan_setiap_contoh_di_banyak_titik(self):
        folder = os.path.join(AKAR, "contoh")
        for nama in sorted(os.listdir(folder)):
            if not nama.endswith(".satu"):
                continue
            with open(os.path.join(folder, nama), encoding="utf-8") as f:
                kode = f.read()
            for n in range(0, len(kode) + 1, 5):
                potongan = kode[:n]
                baris = potongan.split("\n")
                with self.subTest(berkas=nama, titik=n):
                    layan = Layanan(potongan, len(baris) - 1, len(baris[-1]), folder=folder)
                    self.assertIsInstance(layan.lengkapi(), list)
                    layan.hover()

    def test_kursor_di_setiap_baris_dan_kolom_berkas_utuh(self):
        folder = os.path.join(AKAR, "contoh")
        for nama in ("kelas.satu", "operator.satu", "kesalahan_buatan.satu", "coba_tangkap.satu"):
            with open(os.path.join(folder, nama), encoding="utf-8") as f:
                kode = f.read()
            for i, baris in enumerate(kode.split("\n")):
                for kolom in range(0, len(baris) + 1, 3):
                    with self.subTest(berkas=nama, baris=i, kolom=kolom):
                        layan = Layanan(kode, i, kolom, folder=folder)
                        layan.lengkapi()
                        layan.hover()

    def test_posisi_di_luar_batas_dan_teks_kosong(self):
        for kode, b, k in (("", 0, 0), ("x = 1", 9, 99), ("x = 1", -3, -3), ("\n\n", 1, 5)):
            with self.subTest(kode=kode, b=b, k=k):
                layan = Layanan(kode, b, k)
                self.assertIsInstance(layan.lengkapi(), list)
                layan.hover()

    def test_berkas_besar_tetap_cepat(self):
        blok = "fungsi f{n}(a, b):\n    c = a + b\n    kembalikan c\n\n"
        kode = "".join(blok.format(n=n) for n in range(300)) + "x = 1\nx."
        awal = time.perf_counter()
        butiran = Layanan(kode, len(kode.split("\n")) - 1, 2).lengkapi()
        self.assertTrue(butiran)
        self.assertLess(time.perf_counter() - awal, 3.0)


if __name__ == "__main__":
    unittest.main()
