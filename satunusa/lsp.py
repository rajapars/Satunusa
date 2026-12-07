"""Server bahasa (Language Server Protocol) untuk Satunusa, berjalan lewat stdio tanpa pustaka tambahan.

Memberi garis merah/kuning langsung di editor dengan pesan error yang sama seperti interpreter, plus
perbaikan cepat (quick fix) seperti mengganti nama yang salah ketik atau menambah ':' yang terlupa.

    python -m satunusa.lsp        (atau: satunusa --lsp)

Fitur: textDocument/didOpen, didChange (sinkronisasi penuh), didClose, didSave, publishDiagnostics,
textDocument/codeAction, textDocument/hover, dan textDocument/completion (pemicu "."). Kolom pada protokol
dihitung dalam satuan UTF-16, sedangkan analisis memakai titik kode Python, jadi ada konversi di sini.
"""
import json
import ntpath
import os
import re
import sys
import urllib.parse

from . import __version__
from .analisis import periksa_lengkap, suntingan
from .layanan import Layanan

TINGKAT = {"error": 1, "peringatan": 2}  # DiagnosticSeverity: Error = 1, Warning = 2


def utf16(teks_baris, kolom):
    """Posisi (titik kode) -> posisi UTF-16 pada baris itu."""
    kolom = max(0, min(kolom, len(teks_baris)))
    return sum(2 if ord(c) > 0xFFFF else 1 for c in teks_baris[:kolom])


def dari_utf16(teks_baris, unit):
    """Posisi UTF-16 -> indeks titik kode pada baris itu (kebalikan utf16)."""
    total = 0
    for i, c in enumerate(teks_baris):
        if total >= unit:
            return i
        total += 2 if ord(c) > 0xFFFF else 1
    return len(teks_baris)


def uri_ke_jalur(uri, windows=None):
    """URI file:// -> jalur berkas lokal, atau None bila bukan berkas lokal.

    Ditulis sendiri karena url2pathname bawaan tidak menangani 'file:///c%3A/Users/...' (cara VS Code
    mengirim jalur Windows), padahal salah jalur berarti salah folder pencarian modul.
    """
    if windows is None:
        windows = os.name == "nt"
    penguraian = urllib.parse.urlparse(uri)
    if penguraian.scheme != "file":
        return None
    jalur = urllib.parse.unquote(penguraian.path)
    if windows:
        if re.match(r"^/[A-Za-z]:", jalur):
            jalur = jalur[1:]
        elif penguraian.netloc and penguraian.netloc != "localhost":
            jalur = "//" + penguraian.netloc + jalur
        return ntpath.normpath(jalur)
    return jalur


class ServerBahasa:
    def __init__(self, masuk=None, keluar=None):
        self.masuk = masuk if masuk is not None else sys.stdin.buffer
        self.keluar = keluar if keluar is not None else sys.stdout.buffer
        self.dokumen = {}          # uri -> teks
        self.program_terakhir = {}  # uri -> pohon sintaks terakhir yang sah (cadangan saat berkas sedang rusak)
        self.diinisialisasi = False
        self.sudah_shutdown = False

    # --- transport (JSON-RPC dengan header Content-Length) ------------------------
    def baca_pesan(self):
        """Pesan berikutnya (dict), None bila stream berakhir. ValueError bila JSON rusak."""
        while True:
            panjang = None
            while True:
                baris = self.masuk.readline()
                if not baris:
                    return None
                baris = baris.strip()
                if not baris:
                    break
                kunci, _, nilai = baris.partition(b":")
                if kunci.strip().lower() == b"content-length":
                    panjang = int(nilai.strip())
            if panjang is None:
                continue
            isi = self.masuk.read(panjang)
            if len(isi) < panjang:
                return None
            return json.loads(isi.decode("utf-8"))

    def kirim(self, pesan):
        pesan["jsonrpc"] = "2.0"
        isi = json.dumps(pesan, ensure_ascii=False).encode("utf-8")
        self.keluar.write(b"Content-Length: " + str(len(isi)).encode("ascii") + b"\r\n\r\n" + isi)
        self.keluar.flush()

    def balas_galat(self, id_, kode, pesan):
        self.kirim({"id": id_, "error": {"code": kode, "message": pesan}})

    # --- alur utama ------------------------------------------------------------------
    def jalankan(self):
        """Memproses pesan sampai 'exit' atau stream berakhir. Mengembalikan kode keluar proses."""
        while True:
            try:
                pesan = self.baca_pesan()
            except ValueError:
                self.balas_galat(None, -32700, "JSON tidak valid")
                continue
            except OSError:
                break
            if pesan is None:
                break
            kode_keluar = self.tangani(pesan)
            if kode_keluar is not None:
                return kode_keluar
        return 0 if self.sudah_shutdown else 1

    def tangani(self, pesan):
        metode, id_ = pesan.get("method"), pesan.get("id")
        params = pesan.get("params") or {}
        if metode is None:  # balasan klien atas permintaan kita: tidak ada yang perlu dilakukan
            return None
        if metode == "exit":
            return 0 if self.sudah_shutdown else 1
        if id_ is not None and metode != "initialize" and not self.diinisialisasi:
            self.balas_galat(id_, -32002, "Server belum diinisialisasi")
            return None
        if id_ is not None and self.sudah_shutdown:
            self.balas_galat(id_, -32600, "Server sudah dimatikan (shutdown)")
            return None
        penangan = getattr(self, "m_" + metode.replace("/", "_").replace("$", "dolar"), None)
        if penangan is None:
            if id_ is not None:
                self.balas_galat(id_, -32601, f"Metode tidak dikenal: {metode}")
            return None
        try:
            hasil = penangan(params)
        except Exception as e:  # server tidak boleh mati karena satu permintaan bermasalah
            print(f"satunusa-lsp: galat internal pada {metode}: {e!r}", file=sys.stderr)
            if id_ is not None:
                self.balas_galat(id_, -32603, f"Galat internal: {e}")
            return None
        if id_ is not None:
            self.kirim({"id": id_, "result": hasil})
        return None

    # --- metode protokol ---------------------------------------------------------------
    def m_initialize(self, params):
        self.diinisialisasi = True
        return {
            "capabilities": {
                "textDocumentSync": {"openClose": True, "change": 1, "save": {"includeText": False}},
                "codeActionProvider": {"codeActionKinds": ["quickfix"]},
                "hoverProvider": True,
                "completionProvider": {"triggerCharacters": ["."], "resolveProvider": False},
            },
            "serverInfo": {"name": "satunusa-lsp", "version": __version__},
        }

    def m_initialized(self, params):
        return None

    def m_shutdown(self, params):
        self.sudah_shutdown = True
        return None

    def m_textDocument_didOpen(self, params):
        td = params["textDocument"]
        self.dokumen[td["uri"]] = td["text"]
        self.terbitkan(td["uri"])

    def m_textDocument_didChange(self, params):
        uri = params["textDocument"]["uri"]
        perubahan = params.get("contentChanges") or []
        if perubahan and "range" not in perubahan[-1]:  # sinkronisasi penuh: teks utuh ada di perubahan terakhir
            self.dokumen[uri] = perubahan[-1]["text"]
            self.terbitkan(uri)

    def m_textDocument_didClose(self, params):
        uri = params["textDocument"]["uri"]
        self.dokumen.pop(uri, None)
        self.program_terakhir.pop(uri, None)
        self.kirim({"method": "textDocument/publishDiagnostics", "params": {"uri": uri, "diagnostics": []}})

    def m_textDocument_didSave(self, params):
        # berkas lain mungkin mengimpor berkas yang baru disimpan: periksa ulang semua dokumen terbuka
        for uri in list(self.dokumen):
            self.terbitkan(uri)

    def m_textDocument_codeAction(self, params):
        uri = params["textDocument"]["uri"]
        konteks = params.get("context") or {}
        jenis = konteks.get("only")
        if jenis and not any("quickfix".startswith(j) or j.startswith("quickfix") for j in jenis):
            return []
        if uri not in self.dokumen:
            return []
        teks = self.dokumen[uri]
        baris_kode = teks.split("\n")
        temuan = self.analisis(uri)
        hasil = []
        for diag in konteks.get("diagnostics") or []:
            awal = diag.get("range", {}).get("start", {})
            for t in temuan:
                if t.perbaikan and t.pesan == diag.get("message") and t.baris - 1 == awal.get("line"):
                    hasil.append(self.aksi_perbaikan(uri, teks, baris_kode, t, diag))
                    break
        return hasil

    def buat_layanan(self, uri, posisi):
        teks = self.dokumen[uri]
        baris_kode = teks.split("\n")
        baris0 = posisi.get("line", 0)
        teks_baris = baris_kode[baris0].rstrip("\r") if 0 <= baris0 < len(baris_kode) else ""
        jalur, folder = self.folder_dokumen(uri)
        nama_berkas = os.path.splitext(os.path.basename(jalur))[0] if jalur else None
        return Layanan(teks, baris0, dari_utf16(teks_baris, posisi.get("character", 0)), folder=folder,
                       program_cadangan=self.program_terakhir.get(uri), nama_berkas=nama_berkas)

    def m_textDocument_hover(self, params):
        uri = params["textDocument"]["uri"]
        if uri not in self.dokumen:
            return None
        try:
            layan = self.buat_layanan(uri, params["position"])
            hasil = layan.hover()
        except Exception as e:  # hover yang gagal tidak boleh mengganggu editor
            print(f"satunusa-lsp: galat hover {uri}: {e!r}", file=sys.stderr)
            return None
        if hasil is None:
            return None
        return {"contents": {"kind": "markdown", "value": hasil["markdown"]},
                "range": {"start": {"line": layan.baris0, "character": utf16(layan.teks_baris, hasil["awal"])},
                          "end": {"line": layan.baris0, "character": utf16(layan.teks_baris, hasil["akhir"])}}}

    def m_textDocument_completion(self, params):
        uri = params["textDocument"]["uri"]
        if uri not in self.dokumen:
            return {"isIncomplete": False, "items": []}
        try:
            items = self.buat_layanan(uri, params["position"]).lengkapi()
        except Exception as e:
            print(f"satunusa-lsp: galat autocomplete {uri}: {e!r}", file=sys.stderr)
            items = []
        return {"isIncomplete": False, "items": items}

    # --- analisis dan konversi ---------------------------------------------------------
    def folder_dokumen(self, uri):
        jalur = uri_ke_jalur(uri)
        folder = os.path.dirname(jalur) if jalur else None
        if folder is not None and not os.path.isdir(folder):
            folder = None  # folder tidak jelas: lebih baik tidak menuduh modul "tidak ditemukan"
        return jalur, folder

    def analisis(self, uri):
        _, folder = self.folder_dokumen(uri)
        try:
            temuan, program = periksa_lengkap(self.dokumen[uri], folder=folder)
        except Exception as e:  # kekeliruan di analisis tidak boleh menjatuhkan editor
            print(f"satunusa-lsp: galat analisis {uri}: {e!r}", file=sys.stderr)
            return []
        if program is not None:
            self.program_terakhir[uri] = program
        return temuan

    def terbitkan(self, uri):
        baris_kode = self.dokumen[uri].split("\n")
        diagnostik = [self.ke_diagnostik(baris_kode, t) for t in self.analisis(uri)]
        self.kirim({"method": "textDocument/publishDiagnostics",
                    "params": {"uri": uri, "diagnostics": diagnostik}})

    @staticmethod
    def ke_diagnostik(baris_kode, t):
        i = t.baris - 1
        teks = baris_kode[i].rstrip("\r") if i < len(baris_kode) else ""
        awal = t.kolom - 1
        return {
            "range": {"start": {"line": i, "character": utf16(teks, awal)},
                      "end": {"line": i, "character": utf16(teks, awal + t.panjang)}},
            "severity": TINGKAT.get(t.tingkat, 1),
            "source": "satunusa",
            "code": t.jenis,
            "message": t.pesan,
        }

    def aksi_perbaikan(self, uri, teks, baris_kode, t, diag):
        suntingan_lsp = []
        for i, kol, i_akhir, kol_akhir, isi in suntingan(teks, t):
            def pos(baris, kolom):
                teks_baris = baris_kode[baris].rstrip("\r") if baris < len(baris_kode) else ""
                return {"line": baris, "character": utf16(teks_baris, kolom)}
            suntingan_lsp.append({"range": {"start": pos(i, kol), "end": pos(i_akhir, kol_akhir)}, "newText": isi})
        return {"title": t.perbaikan["judul"], "kind": "quickfix", "diagnostics": [diag], "isPreferred": True,
                "edit": {"changes": {uri: suntingan_lsp}}}


def main(argv=None):
    server = ServerBahasa()
    sys.stdout = sys.stderr  # cetakan sembarang tidak boleh merusak aliran protokol di stdout
    return server.jalankan()


if __name__ == "__main__":
    raise SystemExit(main())
