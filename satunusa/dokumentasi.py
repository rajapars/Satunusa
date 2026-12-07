"""Dokumentasi bahasa Satunusa untuk hover dan autocomplete di editor.

Notasi tanda (signature): `nama(a, b?)` berarti `b` opsional; `nama(a...)` berarti jumlah argumen bebas.
Tes (tests/test_dokumentasi.py) memastikan setiap kata kunci, fungsi bawaan, method, dan isi modul bawaan
punya dokumentasi, dan jumlah argumen pada tanda cocok dengan implementasi aslinya.

Tiap entri berupa (tanda, penjelasan, jenis_hasil). jenis_hasil dipakai menebak jenis nilai untuk
autocomplete berantai (mis. "a,b".pisah(",") adalah daftar): "teks", "angka", "daftar", "kamus",
"logika", atau None bila tidak tentu.
"""
import re

from .kesalahan import JENIS_KESALAHAN

JENIS_HASIL = {None, "teks", "angka", "daftar", "kamus", "logika"}
URUTAN_JENIS = ("daftar", "teks", "kamus", "angka")

# --- kata kunci: nama -> (bentuk penulisan, penjelasan) --------------------------------------------------

KATA_KUNCI_DOK = {
    "jika": ("jika kondisi:\n    ...\nlain jika kondisi:\n    ...\nlain:\n    ...",
             "Menjalankan blok hanya bila kondisinya `Benar`. `lain jika` dan `lain` bersifat opsional. "
             "Satu perintah boleh ditulis di baris yang sama: `jika x > 5: cetak(\"besar\")`."),
    "lain": ("lain:\n    ...",
             "Blok yang dijalankan bila semua kondisi `jika` / `lain jika` sebelumnya salah. "
             "`lain jika kondisi:` menambahkan kondisi lain."),
    "selama": ("selama kondisi:\n    ...",
               "Mengulang blok selama kondisinya `Benar`. `hentikan` untuk keluar, `lanjutkan` untuk "
               "melompat ke putaran berikutnya."),
    "untuk": ("untuk item dalam daftar:\n    ...",
              "Mengulang blok untuk setiap unsur daftar, huruf teks, atau kunci kamus. "
              "`rentang(n)` menghasilkan angka 0 sampai n-1."),
    "dalam": ("untuk x dalam daftar:\nx dalam daftar",
              "Dipakai di perulangan `untuk`, dan sebagai operator keanggotaan: `x dalam daftar` bernilai "
              "`Benar` bila x ada di dalam daftar, teks, atau kamus (kunci)."),
    "hentikan": ("hentikan", "Keluar dari perulangan `selama` atau `untuk` yang sedang berjalan."),
    "lanjutkan": ("lanjutkan", "Melompat ke putaran berikutnya pada perulangan yang sedang berjalan."),
    "lewati": ("lewati", "Tidak melakukan apa-apa. Dipakai untuk mengisi blok yang sengaja dikosongkan."),
    "fungsi": ("fungsi nama(a, b):\n    ...\n    kembalikan nilai",
               "Mendefinisikan fungsi. Di dalam kelas, parameter pertama (biasanya `diri`) menerima objeknya. "
               "Variabel yang diisi di dalam fungsi bersifat lokal."),
    "kembalikan": ("kembalikan nilai",
                   "Mengakhiri fungsi dan mengembalikan nilai. Tanpa nilai, hasilnya `Kosong`."),
    "global": ("global nama",
               "Di dalam fungsi, membuat pengisian `nama` mengubah variabel tingkat atas (bukan membuat "
               "variabel lokal). Tulis di awal fungsi."),
    "nonlocal": ("nonlocal nama",
                 "Di dalam fungsi bersarang, membuat pengisian `nama` mengubah variabel milik fungsi "
                 "pembungkus. Tulis di awal fungsi."),
    "impor": ("impor modul\nimpor modul sebagai alias\ndari modul impor nama",
              "Memuat modul bawaan (`matematika`, `acak`, `waktu`, `berkas`) atau berkas `.satu` di folder "
              "yang sama. Akses isinya dengan `modul.nama`."),
    "dari": ("dari modul impor nama1, nama2",
             "Mengambil nama tertentu dari modul agar bisa dipakai langsung tanpa awalan modul."),
    "sebagai": ("impor modul sebagai alias\ntangkap Jenis sebagai galat:",
                "Memberi nama lain pada `impor`, atau menyimpan kesalahan yang tertangkap di `tangkap`."),
    "coba": ("coba:\n    ...\ntangkap Jenis sebagai galat:\n    ...\nakhirnya:\n    ...",
             "Menjalankan blok dan menangkap kesalahan yang terjadi saat program berjalan. "
             "Harus diikuti `tangkap` atau `akhirnya`."),
    "tangkap": ("tangkap KesalahanNol, KesalahanTipe sebagai galat:\n    ...",
                "Blok yang dijalankan bila `coba` mengalami kesalahan dengan jenis tersebut. Tanpa jenis, "
                "menangkap semua kesalahan dan harus yang terakhir. `galat.pesan`, `galat.jenis`, dan "
                "`galat.baris` berisi rinciannya."),
    "akhirnya": ("akhirnya:\n    ...",
                 "Blok yang selalu dijalankan setelah `coba`, ada kesalahan atau tidak, bahkan saat keluar "
                 "lewat `kembalikan`, `hentikan`, atau `lanjutkan`."),
    "lempar": ("lempar \"pesan\"\nlempar KesalahanNilai(\"pesan\")\nlempar",
               "Membuat kesalahan sendiri. Tanpa nilai (hanya di dalam `tangkap`), melempar ulang kesalahan "
               "yang sedang ditangani."),
    "dan": ("a dan b", "Benar bila kedua sisi benar. Sisi kanan tidak dihitung bila sisi kiri sudah salah."),
    "atau": ("a atau b", "Benar bila salah satu sisi benar. Sisi kanan tidak dihitung bila sisi kiri sudah benar."),
    "bukan": ("bukan a", "Membalik kebenaran: `bukan Benar` adalah `Salah`."),
    "Benar": ("Benar", "Nilai logika benar."),
    "Salah": ("Salah", "Nilai logika salah."),
    "Kosong": ("Kosong", "Nilai \"tidak ada\": hasil fungsi tanpa `kembalikan`, atau nilai yang belum ada."),
}

# kata yang hanya menjadi kata kunci pada posisi tertentu (tetap boleh dipakai sebagai nama variabel)
KONTEKSTUAL_DOK = {
    "kelas": ("kelas Nama:\n    fungsi awal(diri, ...):\n        ...\n\nkelas Anak(Induk):\n    ...",
              "Mendefinisikan kelas. Method `awal` dipanggil saat objek dibuat. `kelas` hanya dianggap kata "
              "kunci di awal `kelas Nama`, jadi `kelas = 10` tetap variabel biasa."),
}

# --- fungsi bawaan -------------------------------------------------------------------------------------

BAWAAN_DOK = {
    "cetak": ("cetak(nilai...)", "Mencetak nilai-nilai yang dipisah spasi, lalu pindah baris.", None),
    "masukan": ("masukan(pesan?)",
                "Menampilkan pesan lalu membaca satu baris ketikan pengguna sebagai teks. Pakai `bulat(...)` "
                "atau `desimal(...)` untuk mengubahnya menjadi angka.", "teks"),
    "rentang": ("rentang(akhir) atau rentang(awal, akhir, langkah?)",
                "Membuat daftar bilangan bulat: `rentang(3)` adalah `[0, 1, 2]`, `rentang(1, 4)` adalah "
                "`[1, 2, 3]`, dan `rentang(0, 10, 2)` melompat dua-dua.", "daftar"),
    "teks": ("teks(nilai)", "Mengubah nilai apa pun menjadi teks: `teks(5)` adalah `\"5\"`.", "teks"),
    "bulat": ("bulat(nilai)",
              "Mengubah teks atau angka menjadi bilangan bulat: `bulat(\"12\")` adalah 12, `bulat(3.9)` adalah "
              "3. Gagal dengan `KesalahanNilai` bila tidak bisa diubah.", "angka"),
    "desimal": ("desimal(nilai)",
                "Mengubah teks atau angka menjadi bilangan desimal: `desimal(\"2.5\")` adalah 2.5. Gagal dengan "
                "`KesalahanNilai` bila tidak bisa diubah.", "angka"),
    "maksimum": ("maksimum(a, b...)", "Nilai terbesar dari argumen, atau dari satu daftar: `maksimum([3, 9, 4])`.", None),
    "minimum": ("minimum(a, b...)", "Nilai terkecil dari argumen, atau dari satu daftar.", None),
    "jenis": ("jenis(nilai)",
              "Nama jenis nilai: `angka`, `teks`, `daftar`, `kamus`, `Benar/Salah`, `Kosong`, `fungsi`, `modul`, "
              "`kelas`, atau nama kelas bila nilainya objek.", "teks"),
    "adalah": ("adalah(objek, jenis)",
               "Memeriksa jenis: `adalah(k, Hewan)` benar bila `k` objek `Hewan` (termasuk turunannya). "
               "`adalah(5, \"angka\")` membandingkan dengan nama jenis.", "logika"),
}

# --- method per jenis nilai ---------------------------------------------------------------------------

METHOD_DOK = {
    ("daftar", "panjang"): ("panjang()", "Jumlah unsur dalam daftar.", "angka"),
    ("daftar", "tambah"): ("tambah(nilai)", "Menambahkan nilai di akhir daftar. Daftar itu sendiri yang berubah.", None),
    ("daftar", "sisipkan"): ("sisipkan(indeks, nilai)", "Menyisipkan nilai pada posisi indeks.", None),
    ("daftar", "hapus"): ("hapus(nilai)",
                          "Menghapus kemunculan pertama nilai. Gagal (`KesalahanNilai`) bila tidak ada.", None),
    ("daftar", "ambil"): ("ambil(indeks?)",
                          "Mengambil sekaligus menghapus unsur pada indeks (bawaan: yang terakhir), lalu "
                          "mengembalikannya.", None),
    ("daftar", "urutkan"): ("urutkan()", "Mengurutkan daftar itu sendiri dari kecil ke besar. Hasilnya `Kosong`.", None),
    ("daftar", "terurut"): ("terurut()", "Daftar baru yang sudah terurut; daftar asli tidak berubah.", "daftar"),
    ("daftar", "balik"): ("balik()", "Membalik urutan daftar itu sendiri.", None),
    ("daftar", "jumlah"): ("jumlah()", "Jumlah semua unsur (harus angka semua).", "angka"),
    ("daftar", "posisi"): ("posisi(nilai)",
                           "Indeks kemunculan pertama nilai. Gagal (`KesalahanNilai`) bila tidak ada.", "angka"),
    ("daftar", "hitung"): ("hitung(nilai)", "Berapa kali nilai muncul di daftar.", "angka"),
    ("daftar", "salin"): ("salin()", "Salinan daftar.", "daftar"),
    ("teks", "panjang"): ("panjang()", "Jumlah huruf dalam teks.", "angka"),
    ("teks", "huruf_besar"): ("huruf_besar()", "Teks baru dengan semua huruf kapital.", "teks"),
    ("teks", "huruf_kecil"): ("huruf_kecil()", "Teks baru dengan semua huruf kecil.", "teks"),
    ("teks", "hapus_spasi"): ("hapus_spasi()", "Teks baru tanpa spasi di awal dan akhir.", "teks"),
    ("teks", "pisah"): ("pisah(pemisah?)",
                        "Memecah teks menjadi daftar. Tanpa pemisah: memecah di spasi (spasi berurutan dihitung "
                        "satu).", "daftar"),
    ("teks", "gabung"): ("gabung(daftar)",
                         "Menggabungkan daftar teks dengan teks ini sebagai pemisah: `\", \".gabung([\"a\", \"b\"])` "
                         "adalah `\"a, b\"`.", "teks"),
    ("teks", "ganti"): ("ganti(lama, baru)", "Teks baru dengan setiap `lama` diganti `baru`.", "teks"),
    ("teks", "mulai_dengan"): ("mulai_dengan(awalan)", "`Benar` bila teks diawali `awalan`.", "logika"),
    ("teks", "akhir_dengan"): ("akhir_dengan(akhiran)", "`Benar` bila teks diakhiri `akhiran`.", "logika"),
    ("teks", "hitung"): ("hitung(bagian)", "Berapa kali `bagian` muncul di teks.", "angka"),
    ("kamus", "panjang"): ("panjang()", "Jumlah pasangan kunci-nilai.", "angka"),
    ("kamus", "kunci"): ("kunci()", "Daftar semua kunci.", "daftar"),
    ("kamus", "nilai"): ("nilai()", "Daftar semua nilai.", "daftar"),
    ("kamus", "ambil"): ("ambil(kunci, bawaan?)",
                         "Nilai untuk kunci, atau `bawaan` (bawaan: `Kosong`) bila kuncinya tidak ada.", None),
    ("kamus", "hapus"): ("hapus(kunci)",
                         "Menghapus kunci dan mengembalikan nilainya. Gagal (`KesalahanKunci`) bila tidak ada.", None),
    ("angka", "mutlak"): ("mutlak()", "Nilai mutlak: `(-5).mutlak()` adalah 5.", "angka"),
    ("angka", "bulatkan"): ("bulatkan(digit?)",
                            "Membulatkan ke bilangan bulat, atau ke sejumlah digit desimal: "
                            "`3.14159.bulatkan(2)` adalah 3.14.", "angka"),
}

# --- modul bawaan: modul -> {nama: (tanda, penjelasan, jenis_hasil)}; kunci "_ringkas" = deskripsi modul ----

MODUL_DOK = {
    "matematika": {
        "_ringkas": "Fungsi dan konstanta matematika.",
        "pi": ("pi", "Nilai π (3.14159...).", "angka"),
        "e": ("e", "Bilangan Euler (2.71828...).", "angka"),
        "akar": ("akar(x)", "Akar kuadrat. Gagal (`KesalahanNilai`) untuk angka negatif.", "angka"),
        "lantai": ("lantai(x)", "Pembulatan ke bawah: `lantai(2.7)` adalah 2.", "angka"),
        "langit": ("langit(x)", "Pembulatan ke atas: `langit(2.1)` adalah 3.", "angka"),
        "sin": ("sin(x)", "Sinus (x dalam radian).", "angka"),
        "cos": ("cos(x)", "Kosinus (x dalam radian).", "angka"),
        "tan": ("tan(x)", "Tangen (x dalam radian).", "angka"),
        "log": ("log(x, basis?)", "Logaritma natural, atau berbasis `basis` bila diberikan. x harus positif.", "angka"),
        "faktorial": ("faktorial(n)", "n! untuk bilangan bulat tidak negatif (maksimal 5000).", "angka"),
        "fpb": ("fpb(a, b)", "Faktor persekutuan terbesar dua bilangan bulat.", "angka"),
        "kpk": ("kpk(a, b)", "Kelipatan persekutuan terkecil dua bilangan bulat.", "angka"),
    },
    "acak": {
        "_ringkas": "Bilangan dan pilihan acak.",
        "bulat": ("bulat(a, b)", "Bilangan bulat acak dari a sampai b (keduanya ikut).", "angka"),
        "pecahan": ("pecahan()", "Bilangan desimal acak antara 0 dan 1.", "angka"),
        "pilih": ("pilih(x)", "Satu unsur acak dari daftar, atau satu huruf acak dari teks.", None),
        "kocok": ("kocok(daftar)", "Mengacak urutan daftar itu sendiri.", None),
        "benih": ("benih(n)", "Menetapkan benih supaya urutan acak bisa diulang persis.", None),
    },
    "waktu": {
        "_ringkas": "Tanggal, jam, dan jeda.",
        "sekarang": ("sekarang()",
                     "Kamus berisi `tahun`, `bulan`, `hari`, `jam`, `menit`, `detik`, `nama_hari`, `nama_bulan`.",
                     "kamus"),
        "tanggal": ("tanggal()", "Tanggal hari ini sebagai teks `\"TTTT-BB-HH\"`.", "teks"),
        "jam": ("jam()", "Jam sekarang sebagai teks `\"JJ:MM:DD\"`.", "teks"),
        "stempel": ("stempel()", "Detik sejak 1970 (desimal), berguna untuk mengukur lama proses.", "angka"),
        "tidur": ("tidur(detik)", "Menunggu sejumlah detik (0 sampai 3600).", None),
        "selisih_hari": ("selisih_hari(awal, akhir)",
                         "Jumlah hari dari tanggal `awal` ke `akhir` (teks `\"TTTT-BB-HH\"`); negatif bila mundur.",
                         "angka"),
        "nama_hari": ("nama_hari(tanggal)", "Nama hari (`Senin` sampai `Minggu`) untuk tanggal `\"TTTT-BB-HH\"`.", "teks"),
    },
    "berkas": {
        "_ringkas": "Membaca dan menulis berkas teks (UTF-8) dari folder kerja.",
        "baca": ("baca(nama)", "Seluruh isi berkas sebagai teks. Gagal dengan `KesalahanBerkas` bila tidak ada.", "teks"),
        "baca_baris": ("baca_baris(nama)", "Isi berkas sebagai daftar baris (tanpa tanda baris baru).", "daftar"),
        "tulis": ("tulis(nama, isi)", "Menulis `isi` ke berkas (menimpa isi lama).", None),
        "tambah": ("tambah(nama, isi)", "Menambahkan `isi` di akhir berkas (dibuat bila belum ada).", None),
        "ada": ("ada(nama)", "`Benar` bila berkas atau folder itu ada.", "logika"),
        "hapus": ("hapus(nama)", "Menghapus berkas.", None),
        "daftar": ("daftar(folder?)", "Daftar nama isi folder (bawaan: folder kerja), terurut.", "daftar"),
    },
}

# --- method khusus (dipanggil bahasa, bukan oleh pemanggil) ---------------------------------------------

METHOD_KHUSUS_DOK = {
    "awal": ("awal(diri, ...)", "Dipanggil saat objek dibuat: `Kelas(argumen)`. Pada kelas kesalahan, "
                                 "`Kesalahan.awal(diri, pesan)` mengisi pesannya."),
    "ke_teks": ("ke_teks(diri)", "Menentukan tampilan objek di `cetak`, teks f, dan daftar. Harus mengembalikan teks."),
    "sama": ("sama(diri, lawan)", "Mengatur `a == b` (dan `a != b`). Juga dipakai `dalam`, `posisi`, dan `hapus` pada daftar."),
    "negatif": ("negatif(diri)", "Mengatur `-objek`."),
    "berisi": ("berisi(diri, nilai)", "Mengatur `nilai dalam objek`."),
    "ambil_item": ("ambil_item(diri, kunci)", "Mengatur `objek[kunci]`."),
    "isi_item": ("isi_item(diri, kunci, nilai)", "Mengatur `objek[kunci] = nilai`."),
    "iterasi": ("iterasi(diri)", "Mengatur `untuk x dalam objek`. Harus mengembalikan daftar, teks, atau kamus."),
}
_OPERATOR_ARITMATIKA = {"tambah": "+", "kurang": "-", "kali": "*", "bagi": "/", "bagi_bulat": "//",
                        "sisa": "%", "pangkat": "**"}
_OPERATOR_BANDING = {"lebih_kecil": ("<", ">"), "lebih_besar": (">", "<"), "kecil_sama": ("<=", ">="),
                     "besar_sama": (">=", "<=")}
for _nama, _op in _OPERATOR_ARITMATIKA.items():
    METHOD_KHUSUS_DOK[_nama] = (f"{_nama}(diri, lawan)", f"Mengatur `objek {_op} lawan`.")
    METHOD_KHUSUS_DOK[_nama + "_kanan"] = (
        f"{_nama}_kanan(diri, lawan)", f"Mengatur `lawan {_op} objek` ketika `lawan` bukan objek yang punya `{_nama}` "
                                       f"(misalnya `2 {_op} objek`).")
for _nama, (_op, _balik) in _OPERATOR_BANDING.items():
    METHOD_KHUSUS_DOK[_nama] = (
        f"{_nama}(diri, lawan)", f"Mengatur `objek {_op} lawan`. Bila `{_op}` tidak ditulis, `lawan {_balik} objek` dicoba.")

# --- deskripsi jenis kesalahan: lihat JENIS_KESALAHAN di kesalahan.py ----------------------------------

KESALAHAN_DOK = {nama: (nama, deskripsi.capitalize() + ".") for nama, deskripsi in JENIS_KESALAHAN.items()}


def arity_dari_tanda(tanda):
    """'ganti(lama, baru)' -> (2, 2); 'ambil(indeks?)' -> (0, 1); None bila bukan pemanggilan tetap."""
    cocok = re.match(r"^[^\W\d]\w*\(([^()]*)\)$", tanda)  # satu pemanggilan saja: tanpa tanda kurung bersarang
    if not cocok:
        return None
    isi = cocok.group(1).strip()
    if not isi:
        return (0, 0)
    if "..." in isi:
        return None
    bagian = [b.strip() for b in isi.split(",")]
    opsional = sum(1 for b in bagian if b.endswith("?"))
    return (len(bagian) - opsional, len(bagian))
