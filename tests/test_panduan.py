"""Panduan belajar harus tetap benar: contoh dijalankan sungguhan, tautan hidup, dan nama yang disebut ada di bahasa."""
import contextlib
import glob
import io
import os
import re
import sys
import tempfile
import unittest

AKAR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if AKAR not in sys.path:
    sys.path.insert(0, AKAR)

from panduan import alat_panduan, buat_lampiran_a  # noqa: E402
from satunusa.dokumentasi import BAWAAN_DOK, METHOD_DOK, METHOD_KHUSUS_DOK, MODUL_DOK  # noqa: E402

FOLDER = os.path.join(AKAR, "panduan")
PELAJARAN = sorted(glob.glob(os.path.join(FOLDER, "[0-1][0-9]-*.md")))
SEMUA_MD = sorted(glob.glob(os.path.join(FOLDER, "*.md")))


def baca(jalur):
    with open(jalur, encoding="utf-8") as f:
        return f.read()


def jalankan_alat(*argumen):
    keluar = io.StringIO()
    with contextlib.redirect_stdout(keluar):
        kode = alat_panduan.main(list(argumen))
    return kode, keluar.getvalue()


class UjiContoh(unittest.TestCase):
    def test_semua_contoh_menghasilkan_keluaran_yang_tertulis(self):
        kode, laporan = jalankan_alat("periksa")
        self.assertEqual(kode, 0, laporan)

    def test_setiap_pelajaran_punya_contoh_yang_dijalankan(self):
        for jalur in PELAJARAN:
            contoh = [c for c in alat_panduan.kumpulkan_contoh(baca(jalur)) if c.mode != "sintaks"]
            self.assertTrue(contoh, f"{os.path.basename(jalur)} tidak punya contoh yang dijalankan")

    def test_padanan_python_yang_berbeda_terdeteksi(self):
        asal = ("```satunusa\ncetak(3 * 4)\n```\n```keluaran\n12\n```\n```python\nprint(3 * 5)\n```\n")
        with tempfile.TemporaryDirectory() as d:
            jalur = os.path.join(d, "x.md")
            with open(jalur, "w", encoding="utf-8") as f:
                f.write(asal)
            kode, laporan = jalankan_alat("periksa", jalur)
            self.assertEqual(kode, 1)
            self.assertIn("padanan Python berbeda", laporan)
            with open(jalur, "w", encoding="utf-8") as f:
                f.write(asal.replace("3 * 5", "3 * 4"))
            self.assertEqual(jalankan_alat("periksa", jalur)[0], 0)

    def test_keluaran_yang_salah_terdeteksi(self):
        with tempfile.TemporaryDirectory() as d:
            jalur = os.path.join(d, "x.md")
            with open(jalur, "w", encoding="utf-8") as f:
                f.write("```satunusa\ncetak(1 + 1)\n```\n```keluaran\n3\n```\n")
            self.assertEqual(jalankan_alat("periksa", jalur)[0], 1)

    def test_lampiran_b_punya_banyak_pasangan_python(self):
        contoh = alat_panduan.kumpulkan_contoh(baca(os.path.join(FOLDER, "lampiran-b-menuju-python.md")))
        self.assertGreaterEqual(sum(1 for c in contoh if c.blok_python is not None), 9)


class UjiStruktur(unittest.TestCase):
    def test_lampiran_a_mutakhir_terhadap_dokumentasi(self):
        self.assertEqual(buat_lampiran_a.main(["--periksa"]), 0)

    def test_tautan_relatif_menuju_berkas_yang_ada(self):
        for jalur in SEMUA_MD:
            for tujuan in re.findall(r"\]\(([^)]+)\)", baca(jalur)):
                if re.match(r"[a-z]+://", tujuan):
                    continue
                berkas = tujuan.split("#")[0]
                self.assertTrue(os.path.exists(os.path.join(FOLDER, berkas)),
                                f"{os.path.basename(jalur)} menaut ke '{tujuan}' yang tidak ada")

    def test_setiap_pelajaran_ada_di_indeks(self):
        indeks = baca(os.path.join(FOLDER, "README.md"))
        for jalur in PELAJARAN:
            self.assertIn(os.path.basename(jalur), indeks)

    def test_pelajaran_berurutan_dan_bertaut(self):
        nama = [os.path.basename(j) for j in PELAJARAN]
        for i, jalur in enumerate(PELAJARAN):
            teks = baca(jalur)
            if i + 1 < len(nama):
                self.assertIn(f"]({nama[i + 1]})", teks, f"{nama[i]} tidak menaut ke bab berikutnya")
            if i > 0:
                self.assertIn(f"]({nama[i - 1]})", teks, f"{nama[i]} tidak menaut ke bab sebelumnya")

    def test_pelajaran_punya_latihan_dan_rangkuman(self):
        for jalur in PELAJARAN[1:]:  # bab Persiapan tidak memakai latihan bernomor
            teks = baca(jalur)
            if os.path.basename(jalur).startswith("14-"):
                continue
            self.assertIn("## Latihan", teks, os.path.basename(jalur))
            self.assertIn("## Rangkuman", teks, os.path.basename(jalur))


class UjiNamaYangDisebut(unittest.TestCase):
    """Setiap `.nama(` di pelajaran dan lampiran C harus method atau fungsi modul yang benar-benar ada."""

    def nama_yang_dikenal(self):
        dikenal = {t for (_j, _n), (t, _p, _h) in METHOD_DOK.items()}
        dikenal |= {re.match(r"\w+", t).group(0) for (_j, _n), (t, _p, _h) in METHOD_DOK.items()}
        for isi in MODUL_DOK.values():
            dikenal |= {k for k in isi if not k.startswith("_")}
        dikenal |= {re.match(r"\w+", t).group(0) for t, _p in METHOD_KHUSUS_DOK.values()}
        dikenal |= set(BAWAAN_DOK) | {"awal", "ke_teks", "sama", "tambah"}
        return dikenal

    def test_method_yang_disebut_ada(self):
        dikenal = self.nama_yang_dikenal()
        for jalur in PELAJARAN + [os.path.join(FOLDER, "lampiran-c-pesan-error.md")]:
            teks = baca(jalur)
            buatan = set(re.findall(r"fungsi (\w+)\(", teks))
            asing = {m for m in re.findall(r"\.(\w+)\(", teks)} - dikenal - buatan
            self.assertFalse(asing, f"{os.path.basename(jalur)} menyebut method yang tidak ada: {sorted(asing)}")


if __name__ == "__main__":
    unittest.main()
