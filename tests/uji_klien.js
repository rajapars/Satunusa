'use strict';
// Tes klien VS Code (editor/vscode-satunusa/extension.js) dengan modul `vscode` tiruan dan server Python yang ASLI.
// Dijalankan lewat: node --test tests/uji_klien.js   (juga dipanggil dari tests/test_klien_vscode.py)

const { test } = require('node:test');
const assert = require('node:assert/strict');
const Module = require('module');
const path = require('path');
const fs = require('fs');
const { buatVscode, buatDokumen, Range, Position } = require('./vscode_tiruan');

const AKAR = process.env.AKAR_PROYEK || path.resolve(__dirname, '..');
const PYTHON = process.env.PYTHON_UJI || 'python3';
const FOLDER_EKSTENSI = path.join(AKAR, 'editor', 'vscode-satunusa');
const BERKAS_EKSTENSI = path.join(FOLDER_EKSTENSI, 'extension.js');

let vscodeAktif = null;
const muatAsli = Module._load;
Module._load = function (permintaan, ...sisa) {
  if (permintaan === 'vscode') return vscodeAktif;
  return muatAsli.call(this, permintaan, ...sisa);
};

function muatEkstensi(vscode) {
  vscodeAktif = vscode;
  delete require.cache[require.resolve(BERKAS_EKSTENSI)];
  return require(BERKAS_EKSTENSI);
}

const konfigNormal = () => ({ aktifkanServer: true, python: PYTHON, jalurProyek: AKAR });
const konteks = () => ({ subscriptions: [], extensionPath: FOLDER_EKSTENSI });

async function tunggu(kondisi, batas) {
  const sampai = Date.now() + (batas || 20000);
  for (;;) {
    const hasil = kondisi();
    if (hasil) return hasil;
    if (Date.now() > sampai) throw new Error('Waktu habis menunggu kondisi: ' + kondisi.toString());
    await new Promise((r) => setTimeout(r, 25));
  }
}

async function mulai(konfig, dokumen, opsi) {
  const vscode = buatVscode(konfig || konfigNormal(), opsi);
  vscode.workspace.textDocuments.push(...(dokumen || []));
  const modul = muatEkstensi(vscode);
  const ekstensi = modul.activate(konteks());
  return { vscode, modul, ekstensi, koleksi: vscode.languages.koleksi[0] };
}

async function tutup(m) {
  await m.modul.deactivate();
}

const URI_A = 'file:///tmp/tidak_ada/a.satu';

test('KlienLsp memotong pesan: potongan terpisah, karakter multibyte, dan beberapa pesan sekaligus', () => {
  const { KlienLsp } = muatEkstensi(buatVscode({}))._uji;
  const klien = new KlienLsp('tidak-dijalankan', []);
  const diterima = [];
  klien.pada('x/teks', (p) => diterima.push(p));
  const bingkai = (obj) => {
    const isi = Buffer.from(JSON.stringify(obj), 'utf8');
    return Buffer.concat([Buffer.from('Content-Length: ' + isi.length + '\r\n\r\n', 'ascii'), isi]);
  };
  const satu = bingkai({ method: 'x/teks', params: { teks: 'halo 😀 é' } });
  const titik = satu.indexOf(Buffer.from('😀')) + 2;           // potong di tengah karakter emoji
  klien._terima(satu.slice(0, titik));
  assert.deepEqual(diterima, []);
  klien._terima(satu.slice(titik));
  assert.deepEqual(diterima, [{ teks: 'halo 😀 é' }]);
  klien._terima(Buffer.concat([bingkai({ method: 'x/teks', params: { n: 1 } }), bingkai({ method: 'x/teks', params: { n: 2 } })]));
  assert.deepEqual(diterima.slice(1), [{ n: 1 }, { n: 2 }]);
  const kepala = bingkai({ method: 'x/teks', params: { n: 3 } });
  klien._terima(kepala.slice(0, 7));
  klien._terima(kepala.slice(7, 20));
  klien._terima(kepala.slice(20));
  assert.deepEqual(diterima[3], { n: 3 });
  klien._terima(Buffer.concat([Buffer.from('Content-Length: 5\r\n\r\n{bad}'), bingkai({ method: 'x/teks', params: { n: 4 } })]));
  assert.deepEqual(diterima[4], { n: 4 });
});

test('KlienLsp mencocokkan jawaban dengan permintaannya, termasuk galat', async () => {
  const { KlienLsp } = muatEkstensi(buatVscode({}))._uji;
  const klien = new KlienLsp('tidak-dijalankan', []);
  klien.proses = { stdin: { writable: true, write() {} } };
  klien.hidup = true;
  const p1 = klien.minta('a');
  const p2 = klien.minta('b');
  const tulis = (obj) => { const isi = Buffer.from(JSON.stringify(obj)); klien._terima(Buffer.concat([Buffer.from('Content-Length: ' + isi.length + '\r\n\r\n'), isi])); };
  tulis({ jsonrpc: '2.0', id: 2, error: { code: -1, message: 'gagal b' } });
  tulis({ jsonrpc: '2.0', id: 1, result: 'ok a' });
  assert.equal(await p1, 'ok a');
  await assert.rejects(p2, /gagal b/);
});

test('rentang bersinggungan menghitung sentuhan di ujung', () => {
  const { bersinggungan } = muatEkstensi(buatVscode({}))._uji;
  const r = (a, b, c, d) => ({ start: { line: a, character: b }, end: { line: c, character: d } });
  assert.equal(bersinggungan(r(1, 6, 1, 11), r(1, 11, 1, 11)), true);   // kursor tepat di ujung garis merah
  assert.equal(bersinggungan(r(1, 6, 1, 11), r(1, 8, 1, 8)), true);
  assert.equal(bersinggungan(r(1, 6, 1, 11), r(1, 12, 1, 12)), false);
  assert.equal(bersinggungan(r(1, 6, 1, 11), r(0, 0, 0, 99)), false);
});

test('diagnostik muncul untuk dokumen yang sudah terbuka, lalu berubah dan hilang mengikuti kode', async () => {
  const doc = buatDokumen(URI_A, 'nama = "Budi"\ncetak(namma)\n');
  const m = await mulai(null, [doc]);
  try {
    const diag = await tunggu(() => { const d = m.koleksi.get(doc.uri); return d && d.length ? d : null; });
    assert.equal(diag.length, 1);
    assert.equal(diag[0].message, "Nama 'namma' belum didefinisikan. Maksud kamu 'nama'?");
    assert.equal(diag[0].severity, 0);
    assert.equal(diag[0].source, 'satunusa');
    assert.equal(diag[0].code, 'KesalahanNama');
    assert.deepEqual([diag[0].range.start.line, diag[0].range.start.character, diag[0].range.end.character], [1, 6, 11]);

    doc.teks = 'nama = "Budi"\ncetak(nama)\n';
    doc.version = 2;
    m.vscode._uji.ubah.picu({ document: doc });
    await tunggu(() => (m.koleksi.get(doc.uri) || [1]).length === 0);

    doc.teks = 'x = 10 / 0\n';
    m.vscode._uji.ubah.picu({ document: doc });
    const peringatan = await tunggu(() => { const d = m.koleksi.get(doc.uri); return d && d.length ? d : null; });
    assert.equal(peringatan[0].severity, 1);
  } finally { await tutup(m); }
});

test('dokumen yang dibuka sesudah ekstensi aktif dan dokumen bahasa lain', async () => {
  const m = await mulai(null, []);
  try {
    await m.ekstensi.siap;
    const lain = buatDokumen('file:///tmp/tidak_ada/a.py', 'cetak(zz)', 'python');
    m.vscode._uji.buka.picu(lain);
    const baru = buatDokumen(URI_A, 'cetak(zz)\n');
    m.vscode._uji.buka.picu(baru);
    await tunggu(() => (m.koleksi.get(baru.uri) || []).length === 1);
    assert.equal(m.koleksi.get(lain.uri), undefined);
  } finally { await tutup(m); }
});

test('perbaikan cepat: mengganti nama yang salah ketik', async () => {
  const doc = buatDokumen(URI_A, 'nama = "Budi"\ncetak(namma)\n');
  const m = await mulai(null, [doc]);
  try {
    await tunggu(() => (m.koleksi.get(doc.uri) || []).length === 1);
    const aksi = await vscodeAktifProvider(m).provideCodeActions(doc, new Range(1, 8, 1, 8), {});
    assert.equal(aksi.length, 1);
    assert.equal(aksi[0].title, "Ganti dengan 'nama'");
    assert.equal(aksi[0].kind.value, 'quickfix');
    assert.equal(aksi[0].isPreferred, true);
    assert.equal(aksi[0].diagnostics.length, 1);
    assert.equal(aksi[0].edit.entri.length, 1);
    const e = aksi[0].edit.entri[0];
    assert.equal(e.uri, URI_A);
    assert.equal(e.teks, 'nama');
    assert.deepEqual([e.range.start.line, e.range.start.character, e.range.end.character], [1, 6, 11]);
    // kursor jauh dari garis merah: tidak ada aksi
    assert.deepEqual(await vscodeAktifProvider(m).provideCodeActions(doc, new Range(0, 0, 0, 0), {}), []);
    // meminta jenis aksi lain: kosong
    assert.deepEqual(await vscodeAktifProvider(m).provideCodeActions(doc, new Range(1, 8, 1, 8), { only: { value: 'refactor' } }), []);
  } finally { await tutup(m); }
});

function vscodeAktifProvider(m) {
  return m.vscode.languages.penyedia;
}

test('perbaikan cepat tanpa saran tidak menghasilkan aksi', async () => {
  const doc = buatDokumen(URI_A, 'fungsi f(a):\n    kembalikan a\nf()\n');
  const m = await mulai(null, [doc]);
  try {
    await tunggu(() => (m.koleksi.get(doc.uri) || []).length === 1);
    assert.deepEqual(await vscodeAktifProvider(m).provideCodeActions(doc, new Range(2, 0, 2, 1), {}), []);
  } finally { await tutup(m); }
});

test('menutup dokumen menghapus diagnostiknya', async () => {
  const doc = buatDokumen(URI_A, 'cetak(zz)\n');
  const m = await mulai(null, [doc]);
  try {
    await tunggu(() => (m.koleksi.get(doc.uri) || []).length === 1);
    m.vscode._uji.tutup.picu(doc);
    assert.equal(m.koleksi.get(doc.uri), undefined);
    assert.deepEqual(await vscodeAktifProvider(m).provideCodeActions(doc, new Range(0, 0, 0, 9), {}), []);
  } finally { await tutup(m); }
});

test('menyimpan dokumen meminta server memeriksa ulang dokumen terbuka (modul berubah di disk)', async () => {
  const fs2 = require('fs');
  const os = require('os');
  const folder = fs2.mkdtempSync(path.join(os.tmpdir(), 'satunusa-uji-'));
  const doc = buatDokumen('file://' + folder + '/utama.satu', 'impor bentuk\n');
  const m = await mulai(null, [doc]);
  try {
    await tunggu(() => (m.koleksi.get(doc.uri) || []).length === 1);
    fs2.writeFileSync(path.join(folder, 'bentuk.satu'), 'PI = 3\n');
    m.vscode._uji.simpan.picu(doc);
    await tunggu(() => (m.koleksi.get(doc.uri) || [1]).length === 0);
  } finally { await tutup(m); fs2.rmSync(folder, { recursive: true, force: true }); }
});

test('Python tidak ditemukan: satu peringatan, ekstensi tetap hidup', async () => {
  const m = await mulai({ aktifkanServer: true, python: '/tidak/ada/python-ini', jalurProyek: AKAR }, [buatDokumen(URI_A, 'cetak(zz)\n')]);
  try {
    await m.ekstensi.siap;
    await tunggu(() => m.vscode._uji.peringatan.length >= 1);
    await new Promise((r) => setTimeout(r, 200));
    assert.equal(m.vscode._uji.peringatan.length, 1);
    assert.match(m.vscode._uji.peringatan[0], /Server bahasa Satunusa tidak berjalan/);
    assert.match(m.vscode._uji.peringatan[0], /pewarnaan sintaks tetap aktif/i);
    assert.deepEqual(await vscodeAktifProvider(m).provideCodeActions(buatDokumen(URI_A, ''), new Range(0, 0, 0, 0), {}), []);
  } finally { await tutup(m); }
});

test('server yang langsung mati dilaporkan sekali', async () => {
  // Node dipakai sebagai "python": `node -m satunusa.lsp` langsung gagal dengan kode keluar bukan nol.
  const m = await mulai({ aktifkanServer: true, python: process.execPath, jalurProyek: AKAR }, [buatDokumen(URI_A, 'cetak(zz)\n')]);
  try {
    await m.ekstensi.siap;
    await tunggu(() => m.vscode._uji.peringatan.length >= 1);
    await new Promise((r) => setTimeout(r, 200));
    assert.equal(m.vscode._uji.peringatan.length, 1);
  } finally { await tutup(m); }
});

test('server dinonaktifkan lewat pengaturan', async () => {
  const m = await mulai({ aktifkanServer: false, python: PYTHON, jalurProyek: AKAR }, [buatDokumen(URI_A, 'cetak(zz)\n')]);
  try {
    await m.ekstensi.siap;
    assert.equal(m.ekstensi.klien, null);
    assert.equal(m.vscode._uji.peringatan.length, 0);
  } finally { await tutup(m); }
});

test('ruang kerja yang belum dipercaya tidak menjalankan server sampai dipercaya', async () => {
  const doc = buatDokumen(URI_A, 'cetak(zz)\n');
  const vscode = buatVscode(konfigNormal(), { isTrusted: false });
  vscode.workspace.textDocuments.push(doc);
  const modul = muatEkstensi(vscode);
  const ekstensi = modul.activate(konteks());
  try {
    await ekstensi.siap;
    assert.equal(ekstensi.klien, null);
    vscode.workspace.isTrusted = true;
    vscode._uji.percaya.picu();
    await tunggu(() => (vscode.languages.koleksi[0].get(doc.uri) || []).length === 1);
  } finally { await modul.deactivate(); }
});

test('deactivate menghentikan proses server', async () => {
  const doc = buatDokumen(URI_A, 'cetak(zz)\n');
  const m = await mulai(null, [doc]);
  await tunggu(() => (m.koleksi.get(doc.uri) || []).length === 1);
  const pid = m.ekstensi.klien.proses.pid;
  await m.modul.deactivate();
  await tunggu(() => { try { process.kill(pid, 0); return false; } catch (e) { return e.code === 'ESRCH'; } }, 5000);
});

test('perintah "mulai ulang server" memulai proses baru yang berfungsi', async () => {
  const doc = buatDokumen(URI_A, 'cetak(zz)\n');
  const m = await mulai(null, [doc]);
  try {
    await tunggu(() => (m.koleksi.get(doc.uri) || []).length === 1);
    const pidLama = m.ekstensi.klien.proses.pid;
    await m.vscode._uji.perintah.get('satunusa.mulaiUlangServer')();
    const pidBaru = m.ekstensi.klien.proses.pid;
    assert.notEqual(pidLama, pidBaru);
    await tunggu(() => (m.koleksi.get(doc.uri) || []).length === 1);
  } finally { await tutup(m); }
});

test('package.json konsisten dengan kode ekstensi', async () => {
  const pkg = JSON.parse(fs.readFileSync(path.join(FOLDER_EKSTENSI, 'package.json'), 'utf8'));
  const m = await mulai({ aktifkanServer: false }, []);
  try {
    assert.equal(pkg.main, './extension.js');
    assert.ok(fs.existsSync(path.join(FOLDER_EKSTENSI, pkg.main)));
    assert.ok(pkg.activationEvents.includes('onLanguage:satunusa'));
    const diDaftarkan = [...m.vscode._uji.perintah.keys()];
    for (const c of pkg.contributes.commands) assert.ok(diDaftarkan.includes(c.command), c.command + ' tidak didaftarkan');
    const propertiConfig = Object.keys(pkg.contributes.configuration.properties).map((k) => k.replace(/^satunusa\./, ''));
    for (const kunci of m.vscode._uji.kunciDibaca) assert.ok(propertiConfig.includes(kunci), 'pengaturan tidak dideklarasikan: ' + kunci);
    for (const k of ['python', 'jalurProyek']) {
      assert.equal(pkg.contributes.configuration.properties['satunusa.' + k].scope, 'machine');
    }
    assert.deepEqual(pkg.capabilities.untrustedWorkspaces.restrictedConfigurations.sort(), ['satunusa.jalurProyek', 'satunusa.python']);
    assert.equal(m.vscode.languages.metadata.providedCodeActionKinds[0].value, 'quickfix');
  } finally { await tutup(m); }
});

const diagnostikTerbit = (m, doc) => tunggu(() => m.koleksi.get(doc.uri) !== undefined);

test('hover: dokumentasi dari server tampil sebagai Markdown dengan rentang yang benar', async () => {
  const doc = buatDokumen(URI_A, 'x = [1]\nx.tambah(2)\n');
  const m = await mulai(null, [doc]);
  try {
    await diagnostikTerbit(m, doc);
    const penyedia = m.vscode.languages.penyediaHover;
    const hover = await penyedia.provideHover(doc, new Position(1, 3), {});
    assert.ok(hover instanceof m.vscode.Hover);
    assert.ok(hover.isi instanceof m.vscode.MarkdownString);
    assert.match(hover.isi.value, /daftar\.tambah\(nilai\)/);
    assert.match(hover.isi.value, /^```satunusa/);
    assert.deepEqual([hover.range.start.line, hover.range.start.character, hover.range.end.character], [1, 2, 8]);
    assert.equal(await penyedia.provideHover(doc, new Position(0, 2), {}), undefined);    // tidak ada kata di bawah kursor
  } finally { await tutup(m); }
});

test('autocomplete: jenis butir diterjemahkan, dokumentasi Markdown, pemicu titik terdaftar', async () => {
  const doc = buatDokumen(URI_A, 'x = [1]\nx.');
  const m = await mulai(null, [doc]);
  try {
    await diagnostikTerbit(m, doc);
    assert.deepEqual(m.vscode.languages.pemicuLengkap, ['.']);
    const daftar = await m.vscode.languages.penyediaLengkap.provideCompletionItems(doc, new Position(1, 2), {}, {});
    assert.ok(daftar instanceof m.vscode.CompletionList);
    assert.equal(daftar.isIncomplete, false);
    const nama = daftar.items.map((i) => i.label);
    for (const harus of ['tambah', 'urutkan', 'panjang', 'jumlah']) assert.ok(nama.includes(harus), harus);
    assert.ok(!nama.includes('huruf_besar'));
    const tambah = daftar.items.find((i) => i.label === 'tambah');
    assert.equal(tambah.kind, m.vscode.CompletionItemKind.Method);   // LSP 2 -> VS Code 1
    assert.match(tambah.detail, /tambah\(nilai\)/);
    assert.ok(tambah.documentation instanceof m.vscode.MarkdownString);
    assert.match(tambah.documentation.value, /Menambahkan nilai/);
    assert.ok(tambah.sortText.endsWith('tambah'));
  } finally { await tutup(m); }
});

test('autocomplete mengikuti teks terbaru walau diminta segera setelah perubahan', async () => {
  const doc = buatDokumen(URI_A, 'x = [1]\nx.');
  const m = await mulai(null, [doc]);
  try {
    await diagnostikTerbit(m, doc);
    doc.teks = 'y = "a"\ny.';
    doc.version = 2;
    m.vscode._uji.ubah.picu({ document: doc });
    const daftar = await m.vscode.languages.penyediaLengkap.provideCompletionItems(doc, new Position(1, 2), {}, {});
    const nama = daftar.items.map((i) => i.label);
    assert.ok(nama.includes('huruf_besar'));
    assert.ok(!nama.includes('urutkan'));
  } finally { await tutup(m); }
});

test('hover dan autocomplete memakai posisi UTF-16 milik VS Code', async () => {
  const teks = 'cetak("😀", [1].';
  const doc = buatDokumen(URI_A, teks);
  const m = await mulai(null, [doc]);
  try {
    await diagnostikTerbit(m, doc);
    const daftar = await m.vscode.languages.penyediaLengkap.provideCompletionItems(doc, new Position(0, teks.length), {}, {});
    assert.ok(daftar.items.some((i) => i.label === 'urutkan'));
    doc.teks = 'cetak("😀", teks)';
    m.vscode._uji.ubah.picu({ document: doc });
    const hover = await m.vscode.languages.penyediaHover.provideHover(doc, new Position(0, doc.teks.indexOf('teks') + 1), {});
    assert.match(hover.isi.value, /teks\(nilai\)/);
    assert.equal(hover.range.start.character, doc.teks.indexOf('teks'));
  } finally { await tutup(m); }
});

test('hover dan autocomplete tanpa server: tidak ada hasil dan tidak ada galat', async () => {
  const m = await mulai({ aktifkanServer: true, python: '/tidak/ada/python-ini', jalurProyek: AKAR }, [buatDokumen(URI_A, 'x = [1]\nx.')]);
  try {
    await m.ekstensi.siap;
    const doc = buatDokumen(URI_A, 'x = [1]\nx.');
    assert.equal(await m.vscode.languages.penyediaHover.provideHover(doc, new Position(0, 0), {}), undefined);
    assert.equal(await m.vscode.languages.penyediaLengkap.provideCompletionItems(doc, new Position(1, 2), {}, {}), undefined);
  } finally { await tutup(m); }
});

test('keButirLengkap menerima dokumentasi berupa teks biasa dan butir minimal', () => {
  const { keButirLengkap } = muatEkstensi(buatVscode({}))._uji;
  const a = keButirLengkap({ label: 'a', kind: 14, documentation: 'teks biasa', filterText: 'a' });
  assert.equal(a.kind, 13);
  assert.equal(a.documentation.value, 'teks biasa');
  const b = keButirLengkap({ label: 'b' });
  assert.equal(b.kind, 0);
  assert.equal(b.detail, undefined);
});
