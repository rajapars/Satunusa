"""Tes server bahasa (LSP): protokol JSON-RPC, diagnostik, perbaikan cepat, konversi UTF-16, dan modul."""
import contextlib
import io
import json
import os
import pathlib
import queue
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest import mock

from satunusa.analisis import periksa
from satunusa.dokumentasi import METHOD_DOK
from satunusa.lsp import ServerBahasa, dari_utf16, uri_ke_jalur, utf16

AKAR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def bingkai(obj):
    isi = json.dumps(obj, ensure_ascii=False).encode("utf-8")
    return b"Content-Length: " + str(len(isi)).encode("ascii") + b"\r\n\r\n" + isi


def urai_bingkai(data):
    hasil = []
    while data:
        kepala, _, data = data.partition(b"\r\n\r\n")
        n = int(kepala.split(b":")[1])
        hasil.append(json.loads(data[:n].decode("utf-8")))
        data = data[n:]
    return hasil


def terapkan_edit(teks, daftar_edit):
    """Menerapkan TextEdit LSP (kolom UTF-16) ke teks, seperti yang dilakukan editor."""
    garis = teks.split("\n")

    def offset(pos):
        baris = garis[pos["line"]]
        titik, unit = 0, 0
        while titik < len(baris) and unit < pos["character"]:
            unit += 2 if ord(baris[titik]) > 0xFFFF else 1
            titik += 1
        return sum(len(g) + 1 for g in garis[:pos["line"]]) + titik

    hasil = teks
    for e in sorted(daftar_edit, key=lambda e: (e["range"]["start"]["line"], e["range"]["start"]["character"]), reverse=True):
        hasil = hasil[:offset(e["range"]["start"])] + e["newText"] + hasil[offset(e["range"]["end"]):]
    return hasil


class Sesi:
    """Server di dalam proses dengan keluaran yang bisa dibaca per langkah."""

    def __init__(self):
        self.keluar = io.BytesIO()
        self.server = ServerBahasa(io.BytesIO(), self.keluar)
        self._baca = 0
        self.id = 0
        self.minta("initialize", {"capabilities": {}})
        self.beritahu("initialized", {})

    def _ambil(self):
        data = self.keluar.getvalue()[self._baca:]
        self._baca += len(data)
        return urai_bingkai(data)

    def minta(self, metode, params=None):
        self.id += 1
        self.server.tangani({"jsonrpc": "2.0", "id": self.id, "method": metode, "params": params or {}})
        pesan = self._ambil()
        balasan = [m for m in pesan if m.get("id") == self.id]
        self.pemberitahuan = [m for m in pesan if "method" in m]
        return balasan[0]

    def beritahu(self, metode, params):
        self.server.tangani({"jsonrpc": "2.0", "method": metode, "params": params})
        return self._ambil()

    def buka(self, uri, teks):
        pesan = self.beritahu("textDocument/didOpen", {"textDocument": {"uri": uri, "languageId": "satunusa", "version": 1, "text": teks}})
        return self.diagnostik(pesan, uri)

    def ubah(self, uri, teks):
        pesan = self.beritahu("textDocument/didChange", {"textDocument": {"uri": uri, "version": 2}, "contentChanges": [{"text": teks}]})
        return self.diagnostik(pesan, uri)

    @staticmethod
    def diagnostik(pesan, uri):
        hasil = [m["params"]["diagnostics"] for m in pesan
                 if m.get("method") == "textDocument/publishDiagnostics" and m["params"]["uri"] == uri]
        assert len(hasil) == 1, pesan
        return hasil[0]

    def aksi(self, uri, diagnostik, hanya=None):
        konteks = {"diagnostics": diagnostik}
        if hanya:
            konteks["only"] = hanya
        balasan = self.minta("textDocument/codeAction", {
            "textDocument": {"uri": uri}, "range": diagnostik[0]["range"], "context": konteks})
        return balasan["result"]


URI = "file:///tmp/tidak_ada/demo.satu"


class UjiProtokol(unittest.TestCase):
    def test_initialize_memberi_kemampuan_server(self):
        keluar = io.BytesIO()
        server = ServerBahasa(io.BytesIO(), keluar)
        server.tangani({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"capabilities": {}}})
        hasil = urai_bingkai(keluar.getvalue())[0]["result"]
        self.assertEqual(hasil["capabilities"]["textDocumentSync"], {"openClose": True, "change": 1, "save": {"includeText": False}})
        self.assertEqual(hasil["capabilities"]["codeActionProvider"], {"codeActionKinds": ["quickfix"]})
        self.assertEqual(hasil["serverInfo"]["name"], "satunusa-lsp")

    def test_alur_shutdown_dan_exit(self):
        s = Sesi()
        self.assertIsNone(s.minta("shutdown")["result"])
        self.assertEqual(s.server.tangani({"jsonrpc": "2.0", "method": "exit"}), 0)

    def test_exit_tanpa_shutdown_berkode_1(self):
        self.assertEqual(Sesi().server.tangani({"jsonrpc": "2.0", "method": "exit"}), 1)

    def test_permintaan_setelah_shutdown_ditolak(self):
        s = Sesi()
        s.minta("shutdown")
        self.assertEqual(s.minta("textDocument/codeAction", {})["error"]["code"], -32600)

    def test_permintaan_sebelum_initialize_ditolak(self):
        keluar = io.BytesIO()
        server = ServerBahasa(io.BytesIO(), keluar)
        server.tangani({"jsonrpc": "2.0", "id": 7, "method": "textDocument/codeAction", "params": {}})
        galat = urai_bingkai(keluar.getvalue())[0]
        self.assertEqual((galat["id"], galat["error"]["code"]), (7, -32002))

    def test_metode_tak_dikenal_dan_pemberitahuan_tak_dikenal(self):
        s = Sesi()
        self.assertEqual(s.minta("foo/bar")["error"]["code"], -32601)
        self.assertEqual(s.beritahu("$/cancelRequest", {"id": 1}), [])
        self.assertIsNone(s.minta("shutdown")["result"])  # server tetap hidup

    def test_json_rusak_dibalas_parse_error_dan_server_lanjut(self):
        mentah = b"Content-Length: 5\r\n\r\n{bad}" + bingkai({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}) \
                 + bingkai({"jsonrpc": "2.0", "id": 2, "method": "shutdown"}) + bingkai({"jsonrpc": "2.0", "method": "exit"})
        keluar = io.BytesIO()
        kode = ServerBahasa(io.BytesIO(mentah), keluar).jalankan()
        pesan = urai_bingkai(keluar.getvalue())
        self.assertEqual(pesan[0]["error"]["code"], -32700)
        self.assertIn("capabilities", pesan[1]["result"])
        self.assertEqual(kode, 0)

    def test_stream_berakhir_tanpa_exit(self):
        self.assertEqual(ServerBahasa(io.BytesIO(b""), io.BytesIO()).jalankan(), 1)

    def test_header_tambahan_dan_huruf_kecil_diterima(self):
        isi = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}).encode()
        mentah = b"content-length: " + str(len(isi)).encode() + b"\r\nContent-Type: application/vscode-jsonrpc; charset=utf-8\r\n\r\n" + isi
        keluar = io.BytesIO()
        ServerBahasa(io.BytesIO(mentah), keluar).jalankan()
        self.assertIn("capabilities", urai_bingkai(keluar.getvalue())[0]["result"])

    def test_teks_non_ascii_di_dalam_protokol(self):
        s = Sesi()
        diag = s.buka(URI, 'x = "é😀"\ncetak(nämä)\n')
        self.assertEqual(diag[0]["message"], "Nama 'nämä' belum didefinisikan.")


class UjiDiagnostik(unittest.TestCase):
    def test_dibuka_diubah_ditutup(self):
        s = Sesi()
        diag = s.buka(URI, 'nama = "Budi"\ncetak(namma)\n')
        self.assertEqual(len(diag), 1)
        d = diag[0]
        self.assertEqual(d["range"], {"start": {"line": 1, "character": 6}, "end": {"line": 1, "character": 11}})
        self.assertEqual((d["severity"], d["source"], d["code"]), (1, "satunusa", "KesalahanNama"))
        self.assertEqual(d["message"], "Nama 'namma' belum didefinisikan. Maksud kamu 'nama'?")
        self.assertEqual(s.ubah(URI, 'nama = "Budi"\ncetak(nama)\n'), [])
        pesan = s.beritahu("textDocument/didClose", {"textDocument": {"uri": URI}})
        self.assertEqual(pesan[0]["params"], {"uri": URI, "diagnostics": []})

    def test_kesalahan_sintaks(self):
        d = Sesi().buka(URI, "jika Benar\n    lewati\n")[0]
        self.assertEqual((d["code"], d["severity"]), ("KesalahanSintaks", 1))
        self.assertEqual(d["range"]["start"], {"line": 0, "character": 9})
        self.assertIn("lupa menulis ':'", d["message"])

    def test_peringatan_berseverity_2(self):
        d = Sesi().buka(URI, "x = 10 / 0\n")[0]
        self.assertEqual((d["severity"], d["code"], d["message"]), (2, "KesalahanNol", "Tidak bisa membagi dengan nol"))

    def test_kode_benar_tanpa_diagnostik(self):
        kode = (pathlib.Path(AKAR) / "contoh" / "kelas.satu").read_text(encoding="utf-8")
        self.assertEqual(Sesi().buka(URI, kode), [])

    def test_kolom_dalam_utf16(self):
        baris = 'cetak("😀", namma)'
        d = Sesi().buka(URI, baris + "\n")[0]
        titik = baris.index("namma")
        self.assertEqual(d["range"]["start"]["character"], titik + 1)  # emoji = 2 unit UTF-16, 1 titik kode
        self.assertEqual(d["range"]["end"]["character"], titik + 1 + 5)
        self.assertEqual(utf16("a😀b", 3), 4)
        self.assertEqual(utf16("abc", 99), 3)

    def test_akhir_baris_windows(self):
        d = Sesi().buka(URI, "x = 1\r\ncetak(yy)\r\n")[0]
        self.assertEqual((d["range"]["start"]["line"], d["range"]["start"]["character"]), (1, 6))

    def test_dokumen_kosong_dan_perubahan_tanpa_dibuka(self):
        s = Sesi()
        self.assertEqual(s.buka(URI, ""), [])
        self.assertEqual(len(s.ubah("file:///tmp/baru.satu", "cetak(zz)\n")), 1)

    def test_perubahan_inkremental_diabaikan_tanpa_merusak_keadaan(self):
        s = Sesi()
        s.buka(URI, "cetak(zz)\n")
        pesan = s.beritahu("textDocument/didChange", {"textDocument": {"uri": URI, "version": 2},
                                                     "contentChanges": [{"range": {}, "text": "x"}]})
        self.assertEqual(pesan, [])


class UjiPerbaikanCepat(unittest.TestCase):
    def terapkan_aksi(self, teks, **kw):
        s = Sesi()
        diag = s.buka(URI, teks)
        aksi = s.aksi(URI, diag, **kw)
        return s, diag, aksi

    def test_ganti_nama_yang_salah_ketik(self):
        teks = 'nama = "Budi"\ncetak(namma)\n'
        _, diag, aksi = self.terapkan_aksi(teks)
        self.assertEqual(len(aksi), 1)
        self.assertEqual((aksi[0]["title"], aksi[0]["kind"], aksi[0]["isPreferred"]), ("Ganti dengan 'nama'", "quickfix", True))
        self.assertEqual(aksi[0]["diagnostics"], diag)
        baru = terapkan_edit(teks, aksi[0]["edit"]["changes"][URI])
        self.assertEqual(baru, 'nama = "Budi"\ncetak(nama)\n')
        self.assertEqual(periksa(baru), [])

    def test_titik_dua_sebelum_komentar(self):
        teks = "jika Benar   # cek\n    lewati\n"
        _, _, aksi = self.terapkan_aksi(teks)
        self.assertEqual(aksi[0]["title"], "Tambahkan ':'")
        self.assertEqual(terapkan_edit(teks, aksi[0]["edit"]["changes"][URI]), "jika Benar:   # cek\n    lewati\n")

    def test_sama_dengan_ganda(self):
        teks = "x = 1\njika x = 1:\n    lewati\n"
        _, _, aksi = self.terapkan_aksi(teks)
        self.assertEqual(terapkan_edit(teks, aksi[0]["edit"]["changes"][URI]), "x = 1\njika x == 1:\n    lewati\n")

    def test_tambah_global_dan_impor(self):
        teks = "n = 0\nfungsi f():\n    n += 1\n"
        _, _, aksi = self.terapkan_aksi(teks)
        self.assertEqual(terapkan_edit(teks, aksi[0]["edit"]["changes"][URI]), "n = 0\nfungsi f():\n    global n\n    n += 1\n")
        teks = "cetak(waktu.jam())\n"
        _, _, aksi = self.terapkan_aksi(teks)
        self.assertEqual(terapkan_edit(teks, aksi[0]["edit"]["changes"][URI]), "impor waktu\ncetak(waktu.jam())\n")

    def test_perbaikan_dengan_emoji_di_baris_yang_sama(self):
        teks = 'cetak("😀", namma, nama)\nnama = 1\n'
        _, _, aksi = self.terapkan_aksi(teks)
        self.assertEqual(terapkan_edit(teks, aksi[0]["edit"]["changes"][URI]), 'cetak("😀", nama, nama)\nnama = 1\n')

    def test_tanpa_perbaikan_tidak_ada_aksi(self):
        _, _, aksi = self.terapkan_aksi("fungsi f(a):\n    kembalikan a\nf()\n")
        self.assertEqual(aksi, [])
        _, _, aksi = self.terapkan_aksi("x = 1\ncetak(xx)\n")  # tidak ada nama yang cukup mirip
        self.assertEqual(aksi, [])

    def test_filter_jenis_aksi(self):
        teks = "nama = 1\ncetak(namma)\n"  # masukan yang sama selalu punya satu perbaikan
        self.assertEqual(len(self.terapkan_aksi(teks)[2]), 1)
        self.assertEqual(len(self.terapkan_aksi(teks, hanya=["quickfix"])[2]), 1)
        self.assertEqual(len(self.terapkan_aksi(teks, hanya=["quickfix", "refactor"])[2]), 1)
        self.assertEqual(self.terapkan_aksi(teks, hanya=["refactor"])[2], [])
        self.assertEqual(self.terapkan_aksi(teks, hanya=["source"])[2], [])

    def test_diagnostik_usang_diabaikan(self):
        s = Sesi()
        diag = s.buka(URI, "cetak(namma)\nnama = 1\n")
        s.ubah(URI, "cetak(nama)\nnama = 1\n")  # sudah diperbaiki, klien masih membawa diagnostik lama
        self.assertEqual(s.aksi(URI, diag), [])

    def test_dokumen_tak_dikenal(self):
        s = Sesi()
        diag = [{"range": {"start": {"line": 0, "character": 0}, "end": {"line": 0, "character": 1}}, "message": "x"}]
        self.assertEqual(s.aksi("file:///tidak/dibuka.satu", diag), [])


class UjiHoverDanLengkapiLsp(unittest.TestCase):
    def hover(self, s, uri, baris, karakter):
        return s.minta("textDocument/hover", {"textDocument": {"uri": uri}, "position": {"line": baris, "character": karakter}})["result"]

    def lengkapi(self, s, uri, baris, karakter):
        hasil = s.minta("textDocument/completion", {"textDocument": {"uri": uri}, "position": {"line": baris, "character": karakter}})
        self.assertNotIn("error", hasil)
        return hasil["result"]

    def test_kemampuan_yang_diumumkan(self):
        keluar = io.BytesIO()
        server = ServerBahasa(io.BytesIO(), keluar)
        server.tangani({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"capabilities": {}}})
        kemampuan = urai_bingkai(keluar.getvalue())[0]["result"]["capabilities"]
        self.assertIs(kemampuan["hoverProvider"], True)
        self.assertEqual(kemampuan["completionProvider"], {"triggerCharacters": ["."], "resolveProvider": False})

    def test_hover_dengan_rentang_utf16_dan_dari_semua_posisi_dalam_kata(self):
        s = Sesi()
        baris = 'cetak("😀", teks)'
        s.buka(URI, baris + "\n")
        awal = baris.index("teks") + 1   # emoji = 2 unit UTF-16 tetapi 1 titik kode
        for karakter in (awal, awal + 2, awal + 4):
            with self.subTest(karakter=karakter):
                hasil = self.hover(s, URI, 0, karakter)
                self.assertEqual(hasil["contents"]["kind"], "markdown")
                self.assertIn("teks(nilai)", hasil["contents"]["value"])
                self.assertEqual(hasil["range"], {"start": {"line": 0, "character": awal}, "end": {"line": 0, "character": awal + 4}})

    def test_hover_method_setelah_titik_dan_fungsi_buatan(self):
        s = Sesi()
        s.buka(URI, "x = [1]\nx.tambah(2)\n")
        self.assertIn("daftar.tambah(nilai)", self.hover(s, URI, 1, 3)["contents"]["value"])
        s.ubah(URI, "fungsi f(a):\r\n    kembalikan a\r\nf(1)\r\n")
        self.assertIn("fungsi f(a)", self.hover(s, URI, 2, 0)["contents"]["value"])

    def test_hover_tanpa_isi_memberi_null(self):
        s = Sesi()
        s.buka(URI, "x = 1  # komentar\n\nzzz\n")
        self.assertIsNone(self.hover(s, URI, 0, 14))      # di dalam komentar
        self.assertIsNone(self.hover(s, URI, 1, 0))       # baris kosong
        self.assertIsNone(self.hover(s, URI, 2, 1))       # nama yang tidak dikenal
        self.assertIsNone(self.hover(s, "file:///tidak/dibuka.satu", 0, 0))

    def test_autocomplete_setelah_titik(self):
        s = Sesi()
        s.buka(URI, "")
        s.ubah(URI, "x = [1]\nx.")
        hasil = self.lengkapi(s, URI, 1, 2)
        self.assertIs(hasil["isIncomplete"], False)
        self.assertEqual({i["label"] for i in hasil["items"]}, {n for (j, n) in METHOD_DOK if j == "daftar"})
        for i in hasil["items"]:
            self.assertTrue({"label", "kind", "sortText"} <= set(i))

    def test_autocomplete_dengan_posisi_utf16(self):
        s = Sesi()
        teks = 'cetak("😀", [1].'
        s.buka(URI, teks)
        hasil = self.lengkapi(s, URI, 0, utf16(teks, len(teks)))
        self.assertEqual({i["label"] for i in hasil["items"]}, {n for (j, n) in METHOD_DOK if j == "daftar"})

    def test_pohon_sintaks_terakhir_yang_sah_dipakai_bila_berkas_terlalu_rusak(self):
        s = Sesi()
        s.buka(URI, "x = 1\ncetak(x)\n")
        s.ubah(URI, "x = (\nw = $\ncetak(")
        nama = {i["label"] for i in self.lengkapi(s, URI, 2, 6)["items"]}
        self.assertIn("x", nama)

    def test_modul_tetangga_di_folder_nyata_tanpa_berkas_sendiri(self):
        with tempfile.TemporaryDirectory() as d:
            (pathlib.Path(d) / "bentuk.satu").write_text("PI = 3\n", encoding="utf-8")
            uri = (pathlib.Path(d) / "utama.satu").as_uri()
            s = Sesi()
            s.buka(uri, "impor ")
            nama = {i["label"] for i in self.lengkapi(s, uri, 0, 6)["items"]}
            self.assertTrue({"bentuk", "matematika", "acak"} <= nama)
            self.assertNotIn("utama", nama)

    def test_dokumen_tak_dikenal_dan_sesudah_ditutup(self):
        s = Sesi()
        self.assertEqual(self.lengkapi(s, "file:///tidak/dibuka.satu", 0, 0), {"isIncomplete": False, "items": []})
        s.buka(URI, "cetak(1)\n")
        s.beritahu("textDocument/didClose", {"textDocument": {"uri": URI}})
        self.assertIsNone(self.hover(s, URI, 0, 1))
        self.assertEqual(self.lengkapi(s, URI, 0, 1)["items"], [])

    def test_galat_internal_tidak_pernah_menjadi_galat_protokol(self):
        s = Sesi()
        s.buka(URI, "x = [1]\nx.")
        with mock.patch("satunusa.lsp.Layanan", side_effect=RuntimeError("rusak")), \
                contextlib.redirect_stderr(io.StringIO()) as galat:
            self.assertIsNone(self.hover(s, URI, 1, 0))
            self.assertEqual(self.lengkapi(s, URI, 1, 2)["items"], [])
        self.assertIn("galat hover", galat.getvalue())
        self.assertIn("galat autocomplete", galat.getvalue())
        self.assertTrue(self.lengkapi(s, URI, 1, 2)["items"])   # server tetap sehat sesudahnya

    def test_dari_utf16_adalah_kebalikan_utf16(self):
        teks = "a😀b😀c"
        for i in range(len(teks) + 1):
            self.assertEqual(dari_utf16(teks, utf16(teks, i)), i)
        self.assertEqual(dari_utf16(teks, 999), len(teks))
        self.assertEqual(dari_utf16("", 3), 0)


class UjiUriKeJalur(unittest.TestCase):
    def test_posix(self):
        self.assertEqual(uri_ke_jalur("file:///tmp/a%20b/x.satu", windows=False), "/tmp/a b/x.satu")
        self.assertEqual(uri_ke_jalur("file:///tmp/%C3%A9t%C3%A9/a.satu", windows=False), "/tmp/été/a.satu")

    def test_windows_seperti_yang_dikirim_vs_code(self):
        self.assertEqual(uri_ke_jalur("file:///c%3A/Users/Budi/Proyek%20Saya/a.satu", windows=True),
                         "c:\\Users\\Budi\\Proyek Saya\\a.satu")
        self.assertEqual(uri_ke_jalur("file:///C:/x/a.satu", windows=True), "C:\\x\\a.satu")
        self.assertEqual(uri_ke_jalur("file://server/share/a.satu", windows=True), "\\\\server\\share\\a.satu")

    def test_bukan_berkas_lokal(self):
        for uri in ("untitled:Untitled-1", "vscode-notebook-cell:/x", "https://contoh.id/a.satu"):
            self.assertIsNone(uri_ke_jalur(uri, windows=False))
            self.assertIsNone(uri_ke_jalur(uri, windows=True))

    def test_folder_yang_tidak_ada_tidak_memicu_tuduhan_modul(self):
        s = Sesi()
        self.assertEqual(s.buka("file:///folder/yang/tidak/ada/a.satu", "impor modul_entah\n"), [])


class UjiModulDiBerkas(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.d = pathlib.Path(self._tmp.name)
        self.uri = (self.d / "utama.satu").as_uri()

    def test_modul_dicari_di_folder_dokumen_dan_diperiksa_ulang_saat_disimpan(self):
        s = Sesi()
        diag = s.buka(self.uri, "impor bentuk\n")
        self.assertEqual(diag[0]["code"], "KesalahanModul")
        self.assertIn(str(self.d), diag[0]["message"])
        (self.d / "bentuk.satu").write_text("PI = 3\n", encoding="utf-8")
        pesan = s.beritahu("textDocument/didSave", {"textDocument": {"uri": self.uri}})
        self.assertEqual(s.diagnostik(pesan, self.uri), [])

    def test_isi_modul_berubah_di_disk(self):
        modul = self.d / "bentuk.satu"
        modul.write_text("fungsi luas(s):\n    kembalikan s\n", encoding="utf-8")
        s = Sesi()
        self.assertEqual(s.buka(self.uri, "dari bentuk impor luas\n"), [])
        modul.write_text("PI = 3\n", encoding="utf-8")
        os.utime(modul, ns=(1_700_000_000_000_000_001, 1_700_000_000_000_000_001))
        pesan = s.beritahu("textDocument/didSave", {"textDocument": {"uri": self.uri}})
        diag = s.diagnostik(pesan, self.uri)
        self.assertEqual(len(diag), 1)
        self.assertIn("Modul 'bentuk' tidak punya 'luas'", diag[0]["message"])

    def test_dokumen_bukan_berkas_tidak_dituduh_soal_modul(self):
        self.assertEqual(Sesi().buka("untitled:Untitled-1", "impor modul_entah\n"), [])

    def test_semua_dokumen_terbuka_diperiksa_ulang_saat_simpan(self):
        s = Sesi()
        uri2 = (self.d / "kedua.satu").as_uri()
        s.buka(self.uri, "impor bentuk\n")
        s.buka(uri2, "impor bentuk\n")
        (self.d / "bentuk.satu").write_text("x = 1\n", encoding="utf-8")
        pesan = s.beritahu("textDocument/didSave", {"textDocument": {"uri": self.uri}})
        self.assertEqual(s.diagnostik(pesan, self.uri), [])
        self.assertEqual(s.diagnostik(pesan, uri2), [])


class KlienProses:
    """Menjalankan server sebagai proses terpisah lewat pipa stdio, seperti yang dilakukan editor."""

    def __init__(self):
        self.proses = subprocess.Popen([sys.executable, "-m", "satunusa.lsp"], stdin=subprocess.PIPE,
                                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=AKAR)
        self.antrean = queue.Queue()
        self.pembaca = threading.Thread(target=self._baca, daemon=True)
        self.pembaca.start()

    def tutup(self):
        """Mematikan proses dan menutup semua pipa (dipanggil lewat addCleanup)."""
        try:
            self.proses.kill()
        except OSError:
            pass
        self.proses.wait(timeout=15)
        self.pembaca.join(timeout=5)
        for aliran in (self.proses.stdin, self.proses.stdout, self.proses.stderr):
            try:
                aliran.close()
            except (OSError, ValueError):
                pass

    def _baca(self):
        out = self.proses.stdout
        while True:
            kepala = out.readline()
            if not kepala:
                self.antrean.put(None)
                return
            if kepala.strip() == b"":
                continue
            n = int(kepala.split(b":")[1])
            out.readline()
            self.antrean.put(json.loads(out.read(n).decode("utf-8")))

    def kirim(self, obj):
        self.proses.stdin.write(bingkai(obj))
        self.proses.stdin.flush()

    def terima(self):
        pesan = self.antrean.get(timeout=15)
        if pesan is None:
            raise AssertionError("server berhenti tiba-tiba")
        return pesan


class UjiProsesNyata(unittest.TestCase):
    def test_sesi_lengkap_lewat_pipa(self):
        k = KlienProses()
        self.addCleanup(k.tutup)
        k.kirim({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"capabilities": {}}})
        self.assertIn("capabilities", k.terima()["result"])
        k.kirim({"jsonrpc": "2.0", "method": "initialized", "params": {}})
        teks = 'nama = 1\ncetak("😀", namma)\n'
        k.kirim({"jsonrpc": "2.0", "method": "textDocument/didOpen",
                 "params": {"textDocument": {"uri": URI, "languageId": "satunusa", "version": 1, "text": teks}}})
        diag = k.terima()
        self.assertEqual(diag["method"], "textDocument/publishDiagnostics")
        d = diag["params"]["diagnostics"][0]
        k.kirim({"jsonrpc": "2.0", "id": 2, "method": "textDocument/codeAction",
                 "params": {"textDocument": {"uri": URI}, "range": d["range"], "context": {"diagnostics": [d]}}})
        aksi = k.terima()["result"]
        self.assertEqual(len(aksi), 1)
        self.assertEqual(terapkan_edit(teks, aksi[0]["edit"]["changes"][URI]), 'nama = 1\ncetak("😀", nama)\n')
        k.kirim({"jsonrpc": "2.0", "id": 3, "method": "shutdown"})
        self.assertIsNone(k.terima()["result"])
        k.kirim({"jsonrpc": "2.0", "method": "exit"})
        self.assertEqual(k.proses.wait(timeout=15), 0)
        galat = k.proses.stderr.read().decode()
        self.assertNotIn("Traceback", galat)

    def test_cetakan_sembarang_tidak_merusak_protokol(self):
        """print() sembarang di dalam server dialihkan ke stderr, jadi stdout hanya berisi bingkai protokol."""
        kode = ("from satunusa import lsp\n"
                "lsp.ServerBahasa.m_initialized = lambda self, params: print('CETAKAN-SEMBARANG')\n"
                "raise SystemExit(lsp.main())\n")
        masuk = (bingkai({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
                 + bingkai({"jsonrpc": "2.0", "method": "initialized", "params": {}})
                 + bingkai({"jsonrpc": "2.0", "id": 2, "method": "shutdown"})
                 + bingkai({"jsonrpc": "2.0", "method": "exit"}))
        p = subprocess.run([sys.executable, "-c", kode], input=masuk, capture_output=True, cwd=AKAR, timeout=20)
        self.assertEqual(p.returncode, 0)
        self.assertNotIn(b"CETAKAN-SEMBARANG", p.stdout)
        self.assertIn(b"CETAKAN-SEMBARANG", p.stderr)
        self.assertEqual([m["id"] for m in urai_bingkai(p.stdout)], [1, 2])  # seluruh stdout adalah bingkai yang sah

    def test_stdin_ditutup_tanpa_exit_berkode_1(self):
        k = KlienProses()
        self.addCleanup(k.tutup)
        k.proses.stdin.close()
        self.assertEqual(k.proses.wait(timeout=15), 1)

    def test_perintah_cli_lsp_dan_periksa(self):
        masuk = bingkai({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}) \
                + bingkai({"jsonrpc": "2.0", "id": 2, "method": "shutdown"}) + bingkai({"jsonrpc": "2.0", "method": "exit"})
        p = subprocess.run([sys.executable, "-m", "satunusa", "--lsp"], input=masuk, capture_output=True, cwd=AKAR, timeout=20)
        self.assertEqual(p.returncode, 0)
        self.assertIn("capabilities", urai_bingkai(p.stdout)[0]["result"])
        with tempfile.TemporaryDirectory() as d:
            berkas = os.path.join(d, "x.satu")
            with open(berkas, "w", encoding="utf-8") as f:
                f.write("cetak(zzz)\nx = 1 / 0\n")
            p = subprocess.run([sys.executable, "-m", "satunusa", "--periksa", berkas], capture_output=True, text=True, cwd=AKAR, timeout=20)
            self.assertEqual(p.returncode, 1)
            self.assertIn("x.satu:1:7: error [KesalahanNama] Nama 'zzz' belum didefinisikan.", p.stdout)
            self.assertIn("x.satu:2:7: peringatan [KesalahanNol]", p.stdout)
            with open(berkas, "w", encoding="utf-8") as f:
                f.write("x = 1 / 0\n")  # hanya peringatan: kode keluar 0
            p = subprocess.run([sys.executable, "-m", "satunusa", "--periksa", berkas], capture_output=True, text=True, cwd=AKAR, timeout=20)
            self.assertEqual(p.returncode, 0)
            p = subprocess.run([sys.executable, "-m", "satunusa", "--periksa", os.path.join(d, "tidak_ada.satu")],
                               capture_output=True, text=True, cwd=AKAR, timeout=20)
            self.assertEqual(p.returncode, 1)
            self.assertIn("tidak ditemukan", p.stderr)


if __name__ == "__main__":
    unittest.main()
