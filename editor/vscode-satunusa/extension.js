'use strict';
// Klien server bahasa Satunusa untuk VS Code.
//
// Menjalankan `python -m satunusa.lsp` dan menampilkan hasilnya sebagai garis merah/kuning, perbaikan cepat
// (lampu kuning / Ctrl+.), hover (dokumentasi), dan autocomplete. Tidak memakai paket npm: protokol JSON-RPC lewat stdio ditulis langsung di
// KlienLsp, sehingga ekstensi cukup disalin tanpa `npm install`. Kode sengaja memakai sintaks yang juga
// dimengerti Node 14 (dipakai VS Code lama).

const vscode = require('vscode');
const cp = require('child_process');
const fs = require('fs');
const path = require('path');

const ID_BAHASA = 'satunusa';
const BATAS_WAKTU_MS = 10000;

// --- klien JSON-RPC lewat stdio ---------------------------------------------------------------

class KlienLsp {
  constructor(perintah, argumen, opsi, log) {
    this.perintah = perintah;
    this.argumen = argumen;
    this.opsi = opsi || {};
    this.log = log || function () {};
    this.proses = null;
    this.buffer = Buffer.alloc(0);
    this.nomor = 0;
    this.menunggu = new Map();
    this.penangan = new Map();
    this.hidup = false;
    this.berhentiSengaja = false;
    this.stderrTerakhir = '';
    this.padaBerhenti = null;
  }

  pada(metode, fungsi) {
    this.penangan.set(metode, fungsi);
  }

  mulai() {
    const proses = cp.spawn(this.perintah, this.argumen, {
      cwd: this.opsi.cwd,
      env: this.opsi.env,
      stdio: ['pipe', 'pipe', 'pipe'],
    });
    this.proses = proses;
    this.hidup = true;
    proses.stdin.on('error', () => {});
    proses.on('error', (galat) => {
      this.hidup = false;
      this._tolakSemua(galat);
      if (this.padaGalat) this.padaGalat(galat);
    });
    proses.on('exit', (kode) => {
      this.hidup = false;
      this._tolakSemua(new Error('Server bahasa berhenti (kode ' + kode + ')'));
      if (this.padaBerhenti && !this.berhentiSengaja) this.padaBerhenti(kode, this.stderrTerakhir);
    });
    proses.stdout.on('data', (potongan) => this._terima(potongan));
    proses.stderr.on('data', (potongan) => {
      const teks = potongan.toString('utf8');
      this.stderrTerakhir = (this.stderrTerakhir + teks).slice(-2000);
      this.log(teks.trimEnd());
    });
  }

  minta(metode, params, batas) {
    return new Promise((selesai, gagal) => {
      const id = ++this.nomor;
      const pewaktu = setTimeout(() => {
        this.menunggu.delete(id);
        gagal(new Error('Waktu habis menunggu server: ' + metode));
      }, batas || BATAS_WAKTU_MS);
      this.menunggu.set(id, {
        selesai: (hasil) => { clearTimeout(pewaktu); selesai(hasil); },
        gagal: (galat) => { clearTimeout(pewaktu); gagal(galat); },
      });
      this._kirim({ jsonrpc: '2.0', id: id, method: metode, params: params });
    });
  }

  beritahu(metode, params) {
    this._kirim({ jsonrpc: '2.0', method: metode, params: params });
  }

  _kirim(obj) {
    if (!this.proses || !this.hidup || !this.proses.stdin.writable) return;
    const isi = Buffer.from(JSON.stringify(obj), 'utf8');
    this.proses.stdin.write(Buffer.concat([Buffer.from('Content-Length: ' + isi.length + '\r\n\r\n', 'ascii'), isi]));
  }

  _terima(potongan) {
    this.buffer = Buffer.concat([this.buffer, potongan]);
    for (;;) {
      const akhirKepala = this.buffer.indexOf('\r\n\r\n');
      if (akhirKepala === -1) return;
      const kepala = this.buffer.slice(0, akhirKepala).toString('ascii');
      const cocok = /content-length:\s*(\d+)/i.exec(kepala);
      if (!cocok) {
        this.buffer = this.buffer.slice(akhirKepala + 4);
        continue;
      }
      const mulai = akhirKepala + 4;
      const panjang = parseInt(cocok[1], 10);
      if (this.buffer.length < mulai + panjang) return;
      const isi = this.buffer.slice(mulai, mulai + panjang).toString('utf8');
      this.buffer = this.buffer.slice(mulai + panjang);
      let pesan;
      try {
        pesan = JSON.parse(isi);
      } catch (galat) {
        this.log('Pesan server tidak bisa dibaca: ' + galat.message);
        continue;
      }
      this._tangani(pesan);
    }
  }

  _tangani(pesan) {
    if (pesan.method === undefined && pesan.id !== undefined) {
      const tunggu = this.menunggu.get(pesan.id);
      if (!tunggu) return;
      this.menunggu.delete(pesan.id);
      if (pesan.error) tunggu.gagal(new Error(pesan.error.message));
      else tunggu.selesai(pesan.result);
    } else if (pesan.method !== undefined) {
      const fungsi = this.penangan.get(pesan.method);
      if (fungsi) fungsi(pesan.params);
    }
  }

  _tolakSemua(galat) {
    const semua = Array.from(this.menunggu.values());
    this.menunggu.clear();
    semua.forEach((m) => m.gagal(galat));
  }

  async hentikan() {
    const proses = this.proses;
    if (!proses) return;
    this.berhentiSengaja = true;
    const sudahBerhenti = () => proses.exitCode !== null || proses.signalCode !== null;
    try {
      if (this.hidup) {
        await this.minta('shutdown', undefined, 2000);
        this.beritahu('exit', undefined);
      }
    } catch (galat) {
      // server tidak menjawab: lanjut ke penghentian paksa
    }
    const selesai = new Promise((res) => {
      if (sudahBerhenti()) return res();
      proses.once('exit', () => res());
    });
    const pewaktu = setTimeout(() => { try { proses.kill(); } catch (galat) { /* sudah berhenti */ } }, 1500);
    await selesai;
    clearTimeout(pewaktu);
    this.hidup = false;
    this.proses = null;
  }
}

// --- konversi LSP <-> VS Code -----------------------------------------------------------------------

function keRentang(r) {
  return new vscode.Range(new vscode.Position(r.start.line, r.start.character),
                          new vscode.Position(r.end.line, r.end.character));
}

function keRentangLsp(r) {
  return { start: { line: r.start.line, character: r.start.character },
           end: { line: r.end.line, character: r.end.character } };
}

function urutPosisi(p, q) {
  return p.line - q.line || p.character - q.character;
}

function bersinggungan(a, b) {
  return urutPosisi(a.start, b.end) <= 0 && urutPosisi(b.start, a.end) <= 0;
}

function keTingkat(tingkat) {
  const S = vscode.DiagnosticSeverity;
  return [S.Error, S.Warning, S.Information, S.Hint][(tingkat || 1) - 1] || S.Error;
}

// LSP memberi nomor jenis butir mulai dari 1, sedangkan enum CompletionItemKind di VS Code mulai dari 0.
function keButirLengkap(i) {
  const butir = new vscode.CompletionItem(i.label, (i.kind || 1) - 1);
  if (i.detail) butir.detail = i.detail;
  if (i.documentation) {
    butir.documentation = new vscode.MarkdownString(typeof i.documentation === 'string' ? i.documentation : i.documentation.value);
  }
  if (i.sortText) butir.sortText = i.sortText;
  if (i.filterText) butir.filterText = i.filterText;
  return butir;
}

function keDiagnostik(d) {
  const hasil = new vscode.Diagnostic(keRentang(d.range), d.message, keTingkat(d.severity));
  hasil.source = d.source || 'satunusa';
  hasil.code = d.code;
  return hasil;
}

// --- ekstensi ---------------------------------------------------------------------------------------------

class Ekstensi {
  constructor(konteks) {
    this.konteks = konteks;
    this.klien = null;
    this.diagLsp = new Map();        // uri (string) -> diagnostik LSP terakhir (dipakai untuk perbaikan cepat)
    this.koleksi = vscode.languages.createDiagnosticCollection(ID_BAHASA);
    this.log = vscode.window.createOutputChannel('Satunusa');
    this.peringatanDitampilkan = false;
    this.siap = Promise.resolve();
  }

  konfigurasi() {
    const k = vscode.workspace.getConfiguration('satunusa');
    return {
      aktif: k.get('aktifkanServer', true),
      python: k.get('python', '') || (process.platform === 'win32' ? 'python' : 'python3'),
      jalurProyek: k.get('jalurProyek', ''),
    };
  }

  jalurProyek(k) {
    if (k.jalurProyek) return k.jalurProyek;
    const calon = path.resolve(this.konteks.extensionPath || '.', '..', '..');  // ekstensi dijalankan dari repo
    return fs.existsSync(path.join(calon, 'satunusa', 'lsp.py')) ? calon : '';
  }

  dokumenSatunusa() {
    return vscode.workspace.textDocuments.filter((d) => d.languageId === ID_BAHASA);
  }

  async mulaiServer() {
    const k = this.konfigurasi();
    if (!k.aktif) return;
    if (vscode.workspace.isTrusted === false) {
      this.log.appendLine('Ruang kerja belum dipercaya: server bahasa tidak dijalankan.');
      return;
    }
    const proyek = this.jalurProyek(k);
    const env = Object.assign({}, process.env);
    if (proyek) env.PYTHONPATH = proyek + (env.PYTHONPATH ? path.delimiter + env.PYTHONPATH : '');
    env.PYTHONIOENCODING = 'utf-8';
    const folder = vscode.workspace.workspaceFolders && vscode.workspace.workspaceFolders[0];
    const klien = new KlienLsp(k.python, ['-m', 'satunusa.lsp'],
                               { cwd: proyek || (folder ? folder.uri.fsPath : undefined), env: env },
                               (teks) => this.log.appendLine(teks));
    this.klien = klien;
    klien.pada('textDocument/publishDiagnostics', (params) => this.terimaDiagnostik(params));
    klien.padaGalat = (galat) => this.laporkanGagal('tidak bisa menjalankan "' + k.python + '": ' + galat.message);
    klien.padaBerhenti = (kode, stderr) => this.laporkanGagal('server berhenti tiba-tiba (kode ' + kode + '). ' + stderr.trim().split('\n').slice(-2).join(' '));
    klien.mulai();
    try {
      await klien.minta('initialize', {
        processId: process.pid,
        rootUri: folder ? folder.uri.toString() : null,
        capabilities: {},
      });
    } catch (galat) {
      this.laporkanGagal(galat.message + (klien.stderrTerakhir ? ' - ' + klien.stderrTerakhir.trim().split('\n').slice(-1)[0] : ''));
      return;
    }
    klien.beritahu('initialized', {});
    this.dokumenSatunusa().forEach((d) => this.bukaDokumen(d));
  }

  laporkanGagal(rincian) {
    this.log.appendLine('Server bahasa gagal: ' + rincian);
    if (this.peringatanDitampilkan) return;
    this.peringatanDitampilkan = true;
    vscode.window.showWarningMessage(
      'Server bahasa Satunusa tidak berjalan (' + rincian + '). Pewarnaan sintaks tetap aktif, tetapi garis merah ' +
      'dan perbaikan cepat tidak tersedia. Pastikan Python terpasang dan paket Satunusa tersedia ' +
      '(pip install -e . di folder proyek, atau isi pengaturan "satunusa.jalurProyek").');
  }

  siapKirim() {
    return this.klien && this.klien.hidup;
  }

  bukaDokumen(d) {
    if (d.languageId !== ID_BAHASA || !this.siapKirim()) return;
    this.klien.beritahu('textDocument/didOpen', {
      textDocument: { uri: d.uri.toString(), languageId: ID_BAHASA, version: d.version, text: d.getText() },
    });
  }

  ubahDokumen(d) {
    if (d.languageId !== ID_BAHASA || !this.siapKirim()) return;
    this.klien.beritahu('textDocument/didChange', {
      textDocument: { uri: d.uri.toString(), version: d.version },
      contentChanges: [{ text: d.getText() }],
    });
  }

  tutupDokumen(d) {
    if (d.languageId !== ID_BAHASA) return;
    this.diagLsp.delete(d.uri.toString());
    this.koleksi.delete(d.uri);
    if (this.siapKirim()) this.klien.beritahu('textDocument/didClose', { textDocument: { uri: d.uri.toString() } });
  }

  simpanDokumen(d) {
    if (d.languageId !== ID_BAHASA || !this.siapKirim()) return;
    this.klien.beritahu('textDocument/didSave', { textDocument: { uri: d.uri.toString() } });
  }

  terimaDiagnostik(params) {
    this.diagLsp.set(params.uri, params.diagnostics);
    this.koleksi.set(vscode.Uri.parse(params.uri), params.diagnostics.map(keDiagnostik));
  }

  async aksiPerbaikan(dokumen, rentang, konteks) {
    if (!this.siapKirim()) return [];
    const uri = dokumen.uri.toString();
    const rentangLsp = keRentangLsp(rentang);
    const relevan = (this.diagLsp.get(uri) || []).filter((d) => bersinggungan(d.range, rentangLsp));
    if (relevan.length === 0) return [];
    const params = { textDocument: { uri: uri }, range: rentangLsp, context: { diagnostics: relevan } };
    if (konteks && konteks.only) params.context.only = [konteks.only.value];
    let aksi;
    try {
      aksi = await this.klien.minta('textDocument/codeAction', params);
    } catch (galat) {
      this.log.appendLine('codeAction gagal: ' + galat.message);
      return [];
    }
    const terlihat = this.koleksi.get(dokumen.uri) || [];
    return (aksi || []).map((a) => {
      const hasil = new vscode.CodeAction(a.title, vscode.CodeActionKind.QuickFix);
      const sunting = new vscode.WorkspaceEdit();
      Object.keys((a.edit && a.edit.changes) || {}).forEach((u) => {
        a.edit.changes[u].forEach((e) => sunting.replace(vscode.Uri.parse(u), keRentang(e.range), e.newText));
      });
      hasil.edit = sunting;
      hasil.isPreferred = a.isPreferred === true;
      hasil.diagnostics = terlihat.filter((d) => (a.diagnostics || []).some((x) => x.message === d.message));
      return hasil;
    });
  }

  async hover(dokumen, posisi) {
    if (!this.siapKirim()) return undefined;
    let hasil;
    try {
      hasil = await this.klien.minta('textDocument/hover', {
        textDocument: { uri: dokumen.uri.toString() },
        position: { line: posisi.line, character: posisi.character },
      });
    } catch (galat) {
      this.log.appendLine('hover gagal: ' + galat.message);
      return undefined;
    }
    if (!hasil || !hasil.contents) return undefined;
    const isi = typeof hasil.contents === 'string' ? hasil.contents : hasil.contents.value;
    return new vscode.Hover(new vscode.MarkdownString(isi), hasil.range ? keRentang(hasil.range) : undefined);
  }

  async lengkapi(dokumen, posisi) {
    if (!this.siapKirim()) return undefined;
    let hasil;
    try {
      hasil = await this.klien.minta('textDocument/completion', {
        textDocument: { uri: dokumen.uri.toString() },
        position: { line: posisi.line, character: posisi.character },
      });
    } catch (galat) {
      this.log.appendLine('autocomplete gagal: ' + galat.message);
      return undefined;
    }
    const daftar = Array.isArray(hasil) ? hasil : ((hasil && hasil.items) || []);
    return new vscode.CompletionList(daftar.map(keButirLengkap), false);
  }

  async hentikan() {
    if (this.klien) await this.klien.hentikan();
    this.klien = null;
  }

  async mulaiUlang() {
    await this.hentikan();
    this.peringatanDitampilkan = false;
    this.diagLsp.clear();
    this.koleksi.clear();
    await this.mulaiServer();
  }
}

let ekstensiAktif = null;

function activate(konteks) {
  const e = new Ekstensi(konteks);
  ekstensiAktif = e;
  const langganan = konteks.subscriptions;
  langganan.push(e.koleksi, e.log);
  langganan.push(vscode.workspace.onDidOpenTextDocument((d) => e.bukaDokumen(d)));
  langganan.push(vscode.workspace.onDidChangeTextDocument((ev) => e.ubahDokumen(ev.document)));
  langganan.push(vscode.workspace.onDidCloseTextDocument((d) => e.tutupDokumen(d)));
  langganan.push(vscode.workspace.onDidSaveTextDocument((d) => e.simpanDokumen(d)));
  langganan.push(vscode.languages.registerCodeActionsProvider(
    { language: ID_BAHASA },
    { provideCodeActions: (dokumen, rentang, konteksAksi) => e.aksiPerbaikan(dokumen, rentang, konteksAksi) },
    { providedCodeActionKinds: [vscode.CodeActionKind.QuickFix] }));
  langganan.push(vscode.languages.registerHoverProvider(
    { language: ID_BAHASA },
    { provideHover: (dokumen, posisi) => e.hover(dokumen, posisi) }));
  langganan.push(vscode.languages.registerCompletionItemProvider(
    { language: ID_BAHASA },
    { provideCompletionItems: (dokumen, posisi) => e.lengkapi(dokumen, posisi) },
    '.'));
  langganan.push(vscode.commands.registerCommand('satunusa.mulaiUlangServer', () => e.mulaiUlang()));
  if (vscode.workspace.onDidGrantWorkspaceTrust) {
    langganan.push(vscode.workspace.onDidGrantWorkspaceTrust(() => { if (!e.klien) e.siap = e.mulaiServer(); }));
  }
  e.siap = e.mulaiServer().catch((galat) => e.laporkanGagal(galat.message));
  return e;
}

async function deactivate() {
  if (ekstensiAktif) await ekstensiAktif.hentikan();
  ekstensiAktif = null;
}

module.exports = { activate, deactivate, _uji: { KlienLsp, Ekstensi, bersinggungan, keDiagnostik, keButirLengkap } };
