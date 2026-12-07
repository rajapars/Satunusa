"""Dokumentasi hover/autocomplete harus lengkap dan cocok dengan implementasi bahasa yang sebenarnya."""
import inspect
import unittest

from satunusa.dokumentasi import (BAWAAN_DOK, JENIS_HASIL, KATA_KUNCI_DOK, KESALAHAN_DOK, KONTEKSTUAL_DOK,
                                  METHOD_DOK, METHOD_KHUSUS_DOK, MODUL_DOK, arity_dari_tanda)
from satunusa.interpreter import BAWAAN, METHOD, MODUL_BAWAAN, FungsiBawaan, _DUNDER_OPERATOR
from satunusa.kesalahan import JENIS_KESALAHAN
from satunusa.lexer import KATA_KUNCI


def arity_python(fn):
    """(min, max) argumen posisional sebuah fungsi Python, atau None bila variadik."""
    parameter = list(inspect.signature(fn).parameters.values())
    if any(p.kind in (p.VAR_POSITIONAL, p.VAR_KEYWORD) for p in parameter):
        return None
    wajib = sum(1 for p in parameter if p.default is p.empty)
    return (wajib, len(parameter))


class UjiKelengkapan(unittest.TestCase):
    def test_setiap_kata_kunci_terdokumentasi_dan_tidak_ada_yang_usang(self):
        self.assertEqual(set(KATA_KUNCI_DOK), set(KATA_KUNCI))

    def test_kata_kontekstual_bukan_kata_kunci(self):
        for kata in KONTEKSTUAL_DOK:
            self.assertNotIn(kata, KATA_KUNCI)

    def test_fungsi_bawaan(self):
        self.assertEqual(set(BAWAAN_DOK), set(BAWAAN))
        for nama, (tanda, penjelasan, hasil) in BAWAAN_DOK.items():
            with self.subTest(fungsi=nama):
                self.assertTrue(tanda.startswith(nama + "("), tanda)
                tetap = arity_dari_tanda(tanda)
                if tetap is not None:
                    self.assertEqual(tetap, arity_python(BAWAAN[nama]), tanda)

    def test_method_per_jenis(self):
        nyata = {(jenis, nama) for jenis, tabel in METHOD.items() for nama in tabel}
        self.assertEqual(set(METHOD_DOK), nyata)
        for (jenis, nama), (tanda, penjelasan, hasil) in METHOD_DOK.items():
            with self.subTest(method=f"{jenis}.{nama}"):
                self.assertTrue(tanda.startswith(nama + "("), tanda)
                _, minimal, maksimal = METHOD[jenis][nama]
                self.assertEqual(arity_dari_tanda(tanda), (minimal, maksimal), tanda)

    def test_modul_bawaan(self):
        self.assertEqual(set(MODUL_DOK), set(MODUL_BAWAAN))
        for modul, dok in MODUL_DOK.items():
            ruang = MODUL_BAWAAN[modul]()
            self.assertTrue(dok["_ringkas"])
            self.assertEqual({k for k in dok if k != "_ringkas"}, set(ruang), modul)
            for nama, (tanda, penjelasan, hasil) in ((k, v) for k, v in dok.items() if k != "_ringkas"):
                with self.subTest(anggota=f"{modul}.{nama}"):
                    if isinstance(ruang[nama], FungsiBawaan):
                        self.assertTrue(tanda.startswith(nama + "("), tanda)
                        self.assertEqual(arity_dari_tanda(tanda), arity_python(ruang[nama].fn), tanda)
                    else:
                        self.assertEqual(tanda, nama)  # konstanta: tanpa tanda kurung

    def test_method_khusus_mencakup_semua_nama_operator(self):
        for nama in set(_DUNDER_OPERATOR.values()):
            self.assertIn(nama, METHOD_KHUSUS_DOK)
        for nama in ("awal", "ke_teks", "sama", "negatif", "berisi", "ambil_item", "isi_item", "iterasi"):
            self.assertIn(nama, METHOD_KHUSUS_DOK)
        for nama, (tanda, penjelasan) in METHOD_KHUSUS_DOK.items():
            self.assertTrue(tanda.startswith(nama + "(diri"), tanda)

    def test_jenis_kesalahan(self):
        self.assertEqual(set(KESALAHAN_DOK), set(JENIS_KESALAHAN))

    def test_jenis_hasil_sah_dan_teks_tidak_kosong(self):
        semua = list(BAWAAN_DOK.values()) + list(METHOD_DOK.values())
        for dok in MODUL_DOK.values():
            semua += [v for k, v in dok.items() if k != "_ringkas"]
        for tanda, penjelasan, hasil in semua:
            self.assertIn(hasil, JENIS_HASIL, tanda)
            self.assertTrue(tanda and penjelasan, tanda)
        for bentuk, penjelasan in list(KATA_KUNCI_DOK.values()) + list(KONTEKSTUAL_DOK.values()) + list(METHOD_KHUSUS_DOK.values()):
            self.assertTrue(bentuk and penjelasan)

    def test_arity_dari_tanda(self):
        self.assertEqual(arity_dari_tanda("panjang()"), (0, 0))
        self.assertEqual(arity_dari_tanda("ganti(lama, baru)"), (2, 2))
        self.assertEqual(arity_dari_tanda("ambil(indeks?)"), (0, 1))
        self.assertEqual(arity_dari_tanda("log(x, basis?)"), (1, 2))
        self.assertEqual(arity_dari_tanda("kamus.ambil(kunci, bawaan?)".split(".")[1]), (1, 2))
        self.assertIsNone(arity_dari_tanda("cetak(nilai...)"))
        self.assertIsNone(arity_dari_tanda("pi"))
        self.assertIsNone(arity_dari_tanda("rentang(akhir) atau rentang(awal, akhir, langkah?)"))


if __name__ == "__main__":
    unittest.main()
