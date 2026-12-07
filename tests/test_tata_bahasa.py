"""Tes ekstensi VS Code: tata bahasa pewarnaan sintaks, konfigurasi bahasa, snippet, dan paket .vsix."""
import importlib.util
import json
import os
import re
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile
from unittest import mock

from satunusa.lexer import KATA_KUNCI, tokenisasi
from satunusa.parser import urai
from tm_mini import TataBahasa, skop_dokumen

AKAR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FOLDER = os.path.join(AKAR, "editor", "vscode-satunusa")
BERKAS_TATA = os.path.join(FOLDER, "syntaxes", "satunusa.tmLanguage.json")


def muat_modul(nama, jalur):
    spec = importlib.util.spec_from_file_location(nama, jalur)
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


GENERATOR = muat_modul("buat_tata_bahasa", os.path.join(AKAR, "editor", "buat_tata_bahasa.py"))
VSIX = muat_modul("bungkus_vsix", os.path.join(AKAR, "editor", "bungkus_vsix.py"))


def baca_json(*jalur):
    with open(os.path.join(FOLDER, *jalur), encoding="utf-8") as f:
        return json.load(f)


class UjiTataBahasa(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tata = TataBahasa(baca_json("syntaxes", "satunusa.tmLanguage.json"))

    def skop(self, kode, potongan, kejadian=0, karakter=0):
        """Scope pada karakter ke-`karakter` dari kemunculan ke-`kejadian` potongan di dalam kode."""
        dokumen = skop_dokumen(self.tata, kode)
        for i, baris in enumerate(kode.split("\n")):
            awal = 0
            while (idx := baris.find(potongan, awal)) != -1:
                if kejadian == 0:
                    return dokumen[i][idx + karakter]
                kejadian -= 1
                awal = idx + 1
        raise AssertionError(f"{potongan!r} tidak ditemukan")

    def ada(self, kode, potongan, scope, kejadian=0, karakter=0):
        s = self.skop(kode, potongan, kejadian, karakter)
        self.assertIn(scope, s, f"{potongan!r} -> {s}")

    def tidak(self, kode, potongan, scope, kejadian=0, karakter=0):
        s = self.skop(kode, potongan, kejadian, karakter)
        self.assertNotIn(scope, s, f"{potongan!r} -> {s}")

    def polos(self, kode, potongan, kejadian=0):
        self.assertEqual(self.skop(kode, potongan, kejadian), ["source.satunusa"], potongan)

    # --- sinkronisasi dengan bahasa -------------------------------------------------
    def test_berkas_tata_bahasa_sinkron_dengan_generator(self):
        self.assertEqual(baca_json("syntaxes", "satunusa.tmLanguage.json"), GENERATOR.bangun(),
                         "Jalankan: python editor/buat_tata_bahasa.py")

    def test_kata_kunci_baru_wajib_dikelompokkan(self):
        GENERATOR.periksa_kelompok()
        with mock.patch.object(GENERATOR, "KATA_KUNCI", set(KATA_KUNCI) | {"kata_baru"}):
            with self.assertRaisesRegex(ValueError, "kata_baru"):
                GENERATOR.periksa_kelompok()

    # --- unsur dasar ----------------------------------------------------------------
    def test_kata_kunci_angka_operator_komentar(self):
        kode = "jika x >= 5: # cek\n    x += 2 ** 3\n"
        self.ada(kode, "jika", "keyword.control.satunusa")
        self.ada(kode, ">=", "keyword.operator.comparison.satunusa")
        self.ada(kode, "5", "constant.numeric.satunusa")
        self.ada(kode, "# cek", "comment.line.number-sign.satunusa")
        self.ada(kode, "cek", "comment.line.number-sign.satunusa")
        self.ada(kode, "+=", "keyword.operator.assignment.satunusa")
        self.ada(kode, "**", "keyword.operator.arithmetic.satunusa")
        self.ada(kode, "2", "constant.numeric.satunusa")
        self.ada("x = 3.14", "3.14", "constant.numeric.satunusa", karakter=3)

    def test_lain_jika_dan_operator_logika(self):
        kode = "lain jika a dan bukan b atau c dalam d:\n"
        for kata in ("lain", "jika"):
            self.ada(kode, kata, "keyword.control.satunusa")
        for kata in ("dan", "bukan", "atau", "dalam"):
            self.ada(kode, kata, "keyword.operator.logical.satunusa")

    def test_konstanta(self):
        for kata in ("Benar", "Salah", "Kosong"):
            self.ada(f"x = {kata}", kata, "constant.language.satunusa")

    def test_bukan_kata_kunci_jika_bagian_dari_nama(self):
        self.polos("jikalau = 1", "jikalau")
        self.polos("x = benar", "benar")  # huruf kecil: nama variabel biasa
        self.tidak("x.lain", "lain", "keyword.control.satunusa")
        self.ada("x.lain", "lain", "variable.other.property.satunusa")

    # --- teks ------------------------------------------------------------------------
    def test_string_dan_escape(self):
        kode = "x = \"a\\tb 'q' # bukan komentar\"\ny = 'ok'"
        self.ada(kode, '"a', "string.quoted.double.satunusa")
        self.ada(kode, "\\t", "constant.character.escape.satunusa")
        self.tidak(kode, "'q'", "string.quoted.single.satunusa")
        self.ada(kode, "# bukan", "string.quoted.double.satunusa")
        self.tidak(kode, "# bukan", "comment.line.number-sign.satunusa")
        self.ada(kode, "'ok'", "string.quoted.single.satunusa")

    def test_tanda_kutip_di_dalam_komentar(self):
        self.tidak('x = 1 # kata "kutip"', '"kutip"', "string.quoted.double.satunusa")

    def test_string_tak_tertutup_berakhir_di_akhir_baris(self):
        kode = 'x = "abc\ny = 1'
        self.tidak(kode, "y", "string.quoted.double.satunusa")
        self.ada(kode, "1", "constant.numeric.satunusa")

    def test_fstring(self):
        kode = 'cetak(f"Halo {nama}, {1 + 2} {{x}}")'
        self.ada(kode, 'f"', "storage.type.string.satunusa")
        self.ada(kode, "Halo", "string.quoted.double.interpolated.satunusa")
        self.ada(kode, "{nama", "punctuation.section.interpolation.begin.satunusa")
        self.ada(kode, "nama", "meta.interpolation.satunusa")
        self.ada(kode, "1", "constant.numeric.satunusa")
        self.ada(kode, "1", "meta.interpolation.satunusa")
        self.ada(kode, "}, ", "punctuation.section.interpolation.end.satunusa")
        self.ada(kode, "{{", "constant.character.escape.satunusa")
        self.tidak(kode, "{{", "meta.interpolation.satunusa")
        self.ada(kode, '")', "punctuation.definition.string.end.satunusa")
        self.tidak(kode, ")", "string.quoted.double.interpolated.satunusa")  # ")" penutup di luar teks f

    def test_fstring_dengan_tanda_kutip_di_dalam_ekspresi(self):
        kode = 'cetak(f"nilai {d["a"]} dari {d.panjang()}")'
        self.ada(kode, '"a"', "string.quoted.double.satunusa", karakter=1)
        self.ada(kode, '"a"', "meta.interpolation.satunusa", karakter=1)
        self.ada(kode, "panjang", "entity.name.function.member.satunusa")
        self.ada(kode, "dari", "string.quoted.double.interpolated.satunusa")
        self.tidak(kode, "dari", "meta.interpolation.satunusa")
        self.ada(kode, '")', "punctuation.definition.string.end.satunusa")

    def test_fstring_dengan_kamus_di_dalam_ekspresi_dan_kutip_tunggal(self):
        kode = "x = f'{ {\"a\": 1}[\"a\"] } selesai'"
        self.ada(kode, "selesai", "string.quoted.single.interpolated.satunusa")
        self.tidak(kode, "selesai", "meta.interpolation.satunusa")

    def test_f_biasa_bukan_fstring(self):
        self.polos("f = 3", "f")
        self.tidak('inf"x"', 'f"', "storage.type.string.satunusa")

    def test_interpolasi_tak_tertutup_tidak_bocor_ke_baris_berikutnya(self):
        kode = 'x = f"{abc\nz = 1'
        self.polos(kode, "z")

    # --- definisi --------------------------------------------------------------------
    def test_definisi_fungsi_dan_method_khusus(self):
        kode = "fungsi hitung(diri, x):\nfungsi awal(diri, nama):\nfungsi tambah_kanan(diri, lawan):\n"
        self.ada(kode, "fungsi", "storage.type.function.satunusa")
        self.ada(kode, "hitung", "entity.name.function.satunusa")
        self.tidak(kode, "hitung", "support.function.magic.satunusa")
        self.ada(kode, "awal", "support.function.magic.satunusa")
        self.ada(kode, "tambah_kanan", "support.function.magic.satunusa")
        self.ada(kode, "diri", "variable.language.self.satunusa")

    def test_nama_fungsi_unicode(self):
        self.ada("fungsi jumlah_é(x):", "jumlah_é", "entity.name.function.satunusa", karakter=7)

    def test_definisi_kelas(self):
        kode = "kelas Kucing(Hewan):\n    lewati\n"
        self.ada(kode, "kelas", "storage.type.class.satunusa")
        self.ada(kode, "Kucing", "entity.name.type.class.satunusa")
        self.ada(kode, "Hewan", "entity.other.inherited-class.satunusa")
        self.ada("kelas Hewan:", "Hewan", "entity.name.type.class.satunusa")

    def test_kelas_sebagai_nama_variabel_tidak_diwarnai(self):
        for kode in ("kelas = 10", "cetak(kelas + 1)", "kelas += 5"):
            self.tidak(kode, "kelas", "storage.type.class.satunusa")
            self.polos(kode, "kelas")

    def test_pengubah_dan_impor(self):
        self.ada("global x", "global", "storage.modifier.satunusa")
        self.ada("nonlocal y", "nonlocal", "storage.modifier.satunusa")
        kode = "impor matematika\ndari acak impor bulat, pilih sebagai p\n"
        self.ada(kode, "impor", "keyword.control.import.satunusa")
        self.ada(kode, "matematika", "entity.name.namespace.satunusa")
        self.ada(kode, "dari", "keyword.control.import.satunusa")
        self.ada(kode, "acak", "entity.name.namespace.satunusa")
        self.ada(kode, "impor", "keyword.control.import.satunusa", kejadian=1)
        self.tidak(kode, "bulat", "entity.name.namespace.satunusa")
        self.ada(kode, "sebagai", "keyword.control.satunusa")

    # --- nama bawaan dan anggota -----------------------------------------------------
    def test_bawaan_dan_kesalahan(self):
        self.ada('cetak("a")', "cetak", "support.function.builtin.satunusa")
        self.ada("x = adalah(a, B)", "adalah", "support.function.builtin.satunusa")
        kode = "tangkap KesalahanNilai sebagai g:\nlempar KesalahanKu(\"x\")\nlempar Kesalahan(\"y\")"
        self.ada(kode, "tangkap", "keyword.control.satunusa")
        self.ada(kode, "KesalahanNilai", "support.class.exception.satunusa")
        self.ada(kode, "Kesalahan(", "support.class.exception.satunusa")
        self.ada(kode, "KesalahanKu", "entity.name.function.call.satunusa")
        self.ada("x = Hewan(1)", "Hewan", "entity.name.function.call.satunusa")

    def test_anggota_method_dan_properti(self):
        kode = "acak.bulat(1, 6)\ng.jenis\nk.nama = 1\nHewan.awal(diri, n)"
        self.ada(kode, "bulat", "entity.name.function.member.satunusa")
        self.tidak(kode, "bulat", "support.function.builtin.satunusa")
        self.ada(kode, "jenis", "variable.other.property.satunusa")
        self.tidak(kode, "jenis", "support.function.builtin.satunusa")
        self.ada(kode, "nama", "variable.other.property.satunusa")
        self.ada(kode, "awal", "entity.name.function.member.satunusa")
        self.ada(kode, ".", "punctuation.accessor.satunusa")

    def test_satu_baris(self):
        kode = 'jika x: cetak("besar")'
        self.ada(kode, "cetak", "support.function.builtin.satunusa")
        self.ada(kode, '"besar"', "string.quoted.double.satunusa")

    # --- pembandingan dengan lexer asli ----------------------------------------------
    def test_semua_contoh_konsisten_dengan_lexer(self):
        folder = os.path.join(AKAR, "contoh")
        berkas = sorted(f for f in os.listdir(folder) if f.endswith(".satu"))
        self.assertGreater(len(berkas), 10)
        for nama in berkas:
            with self.subTest(berkas=nama):
                with open(os.path.join(folder, nama), encoding="utf-8") as f:
                    kode = f.read()
                dokumen = skop_dokumen(self.tata, kode)
                for tok in tokenisasi(kode):
                    if tok.jenis not in ("KATA_KUNCI", "STRING", "ANGKA", "NAMA"):
                        continue
                    skop = dokumen[tok.baris - 1][tok.kolom - 1]
                    teks = f"{nama}:{tok.baris}:{tok.kolom} {tok.jenis} {tok.nilai!r} -> {skop}"
                    if tok.jenis == "KATA_KUNCI":
                        self.assertTrue(any(s.startswith(("keyword.", "constant.language", "storage."))
                                            for s in skop), teks)
                    elif tok.jenis == "STRING":
                        self.assertTrue(any(s.startswith("string.quoted") for s in skop), teks)
                    elif tok.jenis == "ANGKA":
                        self.assertIn("constant.numeric.satunusa", skop, teks)
                    elif tok.nilai != "kelas":  # nama biasa tidak boleh diwarnai sebagai kata kunci
                        self.assertFalse(any(s.startswith(("keyword.control", "keyword.operator.logical",
                                                           "storage.modifier", "constant.language")) for s in skop), teks)


class UjiKonfigurasiBahasa(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.konfig = baca_json("language-configuration.json")
        cls.naik = re.compile(cls.konfig["indentationRules"]["increaseIndentPattern"])
        cls.turun = re.compile(cls.konfig["indentationRules"]["decreaseIndentPattern"])
        cls.enter = re.compile(cls.konfig["onEnterRules"][0]["beforeText"])

    def test_komentar_dan_pasangan(self):
        self.assertEqual(self.konfig["comments"]["lineComment"], "#")
        self.assertIn(["(", ")"], self.konfig["brackets"])

    def test_indentasi_naik_setelah_baris_berakhir_titik_dua(self):
        for baris in ("jika x > 5:", "    lain jika y:  # catatan", "lain:", "selama Benar:", "untuk i dalam rentang(3):",
                      "fungsi f(a, b):", "kelas A(B):", "coba:", "tangkap KesalahanNol sebagai g:", "akhirnya:"):
            with self.subTest(baris=baris):
                self.assertTrue(self.naik.match(baris))
                self.assertTrue(self.enter.match(baris))

    def test_tidak_naik_untuk_satu_baris_atau_bukan_blok(self):
        for baris in ('jika x: cetak(1)', 'cetak("jika x:")', "x = {1: 2}", "kelas = 10", "# jika x:"):
            with self.subTest(baris=baris):
                self.assertFalse(self.naik.match(baris))

    def test_indentasi_turun_untuk_lain_tangkap_akhirnya(self):
        for baris in ("lain:", "    lain jika x:", "tangkap sebagai g:", "akhirnya:"):
            with self.subTest(baris=baris):
                self.assertTrue(self.turun.match(baris))
        self.assertFalse(self.turun.match("jika x:"))


class UjiSnippet(unittest.TestCase):
    @staticmethod
    def kode_dari(body):
        teks = "\n".join(body).replace("\t", "    ")
        teks = re.sub(r"\$\{\d+:([^}]*)\}", r"\1", teks)
        teks = re.sub(r"\$\{\d+\}|\$\d+", "", teks)
        return teks + "\n"

    def test_prefix_unik_dan_lengkap(self):
        snippet = baca_json("snippets", "satunusa.json")
        prefix = [s["prefix"] for s in snippet.values()]
        self.assertEqual(len(prefix), len(set(prefix)))
        for nama, s in snippet.items():
            self.assertTrue(s["description"], nama)
            self.assertTrue(s["body"], nama)

    def test_setiap_snippet_menghasilkan_kode_satunusa_yang_valid(self):
        for nama, s in baca_json("snippets", "satunusa.json").items():
            with self.subTest(snippet=nama):
                urai(self.kode_dari(s["body"]))  # tidak boleh melempar KesalahanSintaks


class UjiPaketEkstensi(unittest.TestCase):
    def test_package_json_konsisten(self):
        pkg = baca_json("package.json")
        bahasa = pkg["contributes"]["languages"][0]
        self.assertEqual(bahasa["extensions"], [".satu"])
        tata = pkg["contributes"]["grammars"][0]
        self.assertEqual(tata["language"], bahasa["id"])
        self.assertEqual(tata["scopeName"], baca_json("syntaxes", "satunusa.tmLanguage.json")["scopeName"])
        self.assertEqual(pkg["contributes"]["snippets"][0]["language"], bahasa["id"])
        for jalur in (bahasa["configuration"], tata["path"], pkg["contributes"]["snippets"][0]["path"]):
            self.assertTrue(os.path.isfile(os.path.join(FOLDER, jalur)), jalur)

    def test_bungkus_vsix(self):
        pkg = baca_json("package.json")
        with tempfile.TemporaryDirectory() as d:
            jalur = VSIX.bangun(os.path.join(d, "satunusa.vsix"))
            with zipfile.ZipFile(jalur) as z:
                nama = z.namelist()
                self.assertEqual(nama[0], "[Content_Types].xml")
                for wajib in ("extension.vsixmanifest", "extension/package.json", "extension/readme.md", "extension/extension.js",
                              "extension/language-configuration.json", "extension/snippets/satunusa.json",
                              "extension/syntaxes/satunusa.tmLanguage.json"):
                    self.assertIn(wajib, nama)
                self.assertNotIn("extension/README.md", nama)
                with open(os.path.join(FOLDER, "package.json"), "rb") as f:
                    self.assertEqual(z.read("extension/package.json"), f.read())
                ET.fromstring(z.read("[Content_Types].xml"))
                akar = ET.fromstring(z.read("extension.vsixmanifest"))
                ns = {"v": "http://schemas.microsoft.com/developer/vsx-schema/2011"}
                identitas = akar.find("v:Metadata/v:Identity", ns)
                self.assertEqual((identitas.get("Id"), identitas.get("Version"), identitas.get("Publisher")),
                                 (pkg["name"], pkg["version"], pkg["publisher"]))
                aset = {a.get("Path") for a in akar.findall("v:Assets/v:Asset", ns)}
                self.assertIn("extension/package.json", aset)
                for a in aset:
                    self.assertIn(a, nama)


if __name__ == "__main__":
    unittest.main()
