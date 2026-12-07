"""Mesin TextMate mini untuk menguji tata bahasa pewarnaan sintaks tanpa VS Code.

Mendukung yang dipakai tata bahasa Satunusa: aturan `match` dan `begin`/`end` bersarang, `captures`,
`include` ke repository dan $self, serta aturan `end` yang menang bila bertemu di posisi yang sama.
Regex Oniguruma yang dipakai sengaja dibatasi ke sintaks yang juga dimengerti `re` Python.
"""
import re


class TataBahasa:
    def __init__(self, data):
        self.data = data
        self.repo = data.get("repository", {})
        self._rx = {}

    def _re(self, pola):
        if pola not in self._rx:
            self._rx[pola] = re.compile(pola)
        return self._rx[pola]

    def _ratakan(self, daftar):
        hasil = []
        for p in daftar:
            if "include" in p:
                ref = p["include"]
                if ref == "$self":
                    hasil.extend(self._ratakan(self.data["patterns"]))
                else:
                    hasil.extend(self._ratakan([self.repo[ref[1:]]]))
            elif "match" in p or "begin" in p:
                hasil.append(p)
            else:
                hasil.extend(self._ratakan(p.get("patterns", [])))
        return hasil

    @staticmethod
    def _terapkan(skop, m, nama, captures, dasar):
        for i in range(m.start(), m.end()):
            skop[i] = dasar + ([nama] if nama else [])
        for grup, info in (captures or {}).items():
            awal, akhir = (m.start(), m.end()) if int(grup) == 0 else m.span(int(grup))
            if awal == -1 or "name" not in info:
                continue
            for i in range(awal, akhir):
                skop[i] = skop[i] + [info["name"]]

    def baris(self, teks, tumpukan):
        """Mewarnai satu baris. Mengembalikan daftar scope per karakter; tumpukan diubah di tempat."""
        n = len(teks)
        skop = [None] * n

        def dasar():
            return ["source.satunusa"] + [a["name"] for a in tumpukan if a.get("name")]

        pos, putaran = 0, 0
        while pos <= n and putaran < 10000:
            putaran += 1
            konteks = tumpukan[-1].get("patterns", []) if tumpukan else self.data["patterns"]
            terbaik = None
            if tumpukan:
                m = self._re(tumpukan[-1]["end"]).search(teks, pos)
                if m:
                    terbaik = (m.start(), "end", tumpukan[-1], m)
            for a in self._ratakan(konteks):
                m = self._re(a.get("match") or a["begin"]).search(teks, pos)
                if m and m.end() > m.start() and (terbaik is None or m.start() < terbaik[0]):
                    terbaik = (m.start(), "match" if "match" in a else "begin", a, m)
            if terbaik is None:
                break
            awal, tipe, a, m = terbaik
            for i in range(pos, awal):
                skop[i] = dasar()
            if tipe == "match":
                self._terapkan(skop, m, a.get("name"), a.get("captures"), dasar())
            elif tipe == "begin":
                self._terapkan(skop, m, a.get("name"), a.get("beginCaptures") or a.get("captures"), dasar())
                tumpukan.append(a)
            else:
                self._terapkan(skop, m, None, a.get("endCaptures") or a.get("captures"), dasar())
                tumpukan.pop()
            pos = max(m.end(), pos)
        for i in range(pos, n):
            skop[i] = dasar()
        return skop


def skop_dokumen(tata, kode):
    """Daftar per baris dari daftar scope per karakter."""
    tumpukan, hasil = [], []
    for baris in kode.split("\n"):
        hasil.append(tata.baris(baris, tumpukan))
    return hasil
