"""Jenis kesalahan Satunusa yang bisa dibedakan dengan 'tangkap Jenis'."""

DASAR = "Kesalahan"

JENIS_KESALAHAN = {
    "Kesalahan": "semua jenis kesalahan (induk dari yang lain)",
    "KesalahanNol": "pembagian dengan nol",
    "KesalahanTipe": "jenis nilai tidak cocok (misalnya teks + angka) atau argumen salah",
    "KesalahanNilai": "nilai tidak masuk akal (misalnya bulat(\"abc\"), akar(-1))",
    "KesalahanNama": "nama variabel, method, atau isi modul tidak ditemukan",
    "KesalahanIndeks": "indeks di luar jangkauan",
    "KesalahanKunci": "kunci tidak ada di kamus",
    "KesalahanModul": "modul tidak ditemukan atau tidak bisa diimpor",
    "KesalahanBerkas": "berkas atau folder tidak ditemukan / tidak bisa diakses",
    "KesalahanRekursi": "pemanggilan fungsi bersarang terlalu dalam",
    "KesalahanMasukan": "masukan dari pengguna sudah habis",
}


def menangkap_semua(jenis):
    """True bila daftar jenis pada 'tangkap' menangkap semua error (kosong atau memuat Kesalahan)."""
    return not jenis or DASAR in jenis
