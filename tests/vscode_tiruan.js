'use strict';
// Modul `vscode` tiruan secukupnya untuk menguji extension.js tanpa VS Code.

class Position {
  constructor(line, character) { this.line = line; this.character = character; }
}
class Range {
  constructor(a, b, c, d) {
    if (a instanceof Position) { this.start = a; this.end = b; }
    else { this.start = new Position(a, b); this.end = new Position(c, d); }
  }
}
class Uri {
  constructor(s) { this._s = s; }
  static parse(s) { return new Uri(s); }
  static file(p) { return new Uri('file://' + p); }
  toString() { return this._s; }
  get fsPath() { return this._s.replace(/^file:\/\//, ''); }
}
const DiagnosticSeverity = { Error: 0, Warning: 1, Information: 2, Hint: 3 };
class Diagnostic {
  constructor(range, message, severity) { this.range = range; this.message = message; this.severity = severity; }
}
const CodeActionKind = { QuickFix: { value: 'quickfix' } };
class CodeAction {
  constructor(title, kind) { this.title = title; this.kind = kind; }
}
class WorkspaceEdit {
  constructor() { this.entri = []; }
  replace(uri, range, teks) { this.entri.push({ uri: uri.toString(), range, teks }); }
}
class MarkdownString {
  constructor(value) { this.value = value; }
}
class Hover {
  constructor(isi, range) { this.isi = isi; this.contents = [isi]; this.range = range; }
}
class CompletionItem {
  constructor(label, kind) { this.label = label; this.kind = kind; }
}
class CompletionList {
  constructor(items, isIncomplete) { this.items = items; this.isIncomplete = !!isIncomplete; }
}
// nilai enum VS Code (mulai dari 0)
const CompletionItemKind = { Text: 0, Method: 1, Function: 2, Constructor: 3, Field: 4, Variable: 5, Class: 6,
  Interface: 7, Module: 8, Property: 9, Keyword: 13, Constant: 20 };
class KoleksiDiagnostik {
  constructor(nama) { this.nama = nama; this.peta = new Map(); this.dibuang = false; }
  set(uri, daftar) { this.peta.set(uri.toString(), daftar); }
  get(uri) { return this.peta.get(uri.toString()); }
  delete(uri) { this.peta.delete(uri.toString()); }
  clear() { this.peta.clear(); }
  dispose() { this.dibuang = true; }
}

function peristiwa() {
  const penangan = [];
  return {
    pasang: (fn) => { penangan.push(fn); return { dispose() {} }; },
    picu: (arg) => penangan.forEach((fn) => fn(arg)),
    jumlah: () => penangan.length,
  };
}

function buatVscode(konfigurasi, opsi) {
  opsi = opsi || {};
  const buka = peristiwa(), ubah = peristiwa(), tutup = peristiwa(), simpan = peristiwa(), percaya = peristiwa();
  const perintah = new Map();
  const peringatan = [];
  const kunciDibaca = new Set();
  const log = [];
  const vscode = {
    Position, Range, Uri, DiagnosticSeverity, Diagnostic, CodeActionKind, CodeAction, WorkspaceEdit,
    MarkdownString, Hover, CompletionItem, CompletionList, CompletionItemKind,
    workspace: {
      textDocuments: [],
      workspaceFolders: undefined,
      isTrusted: opsi.isTrusted === undefined ? true : opsi.isTrusted,
      getConfiguration: () => ({
        get: (kunci, bawaan) => { kunciDibaca.add(kunci); return kunci in konfigurasi ? konfigurasi[kunci] : bawaan; },
      }),
      onDidOpenTextDocument: buka.pasang,
      onDidChangeTextDocument: ubah.pasang,
      onDidCloseTextDocument: tutup.pasang,
      onDidSaveTextDocument: simpan.pasang,
      onDidGrantWorkspaceTrust: percaya.pasang,
    },
    languages: {
      koleksi: [],
      penyedia: null,
      createDiagnosticCollection(nama) { const k = new KoleksiDiagnostik(nama); vscode.languages.koleksi.push(k); return k; },
      registerHoverProvider(selektor, penyedia) {
        vscode.languages.penyediaHover = penyedia;
        return { dispose() {} };
      },
      registerCompletionItemProvider(selektor, penyedia, ...pemicu) {
        vscode.languages.penyediaLengkap = penyedia;
        vscode.languages.pemicuLengkap = pemicu;
        return { dispose() {} };
      },
      registerCodeActionsProvider(selektor, penyedia, metadata) {
        vscode.languages.penyedia = penyedia;
        vscode.languages.selektor = selektor;
        vscode.languages.metadata = metadata;
        return { dispose() {} };
      },
    },
    window: {
      createOutputChannel: () => ({ appendLine: (t) => log.push(t), dispose() {} }),
      showWarningMessage: (pesan) => { peringatan.push(pesan); return Promise.resolve(undefined); },
    },
    commands: {
      registerCommand: (nama, fn) => { perintah.set(nama, fn); return { dispose() {} }; },
    },
    // bantuan untuk tes
    _uji: { buka, ubah, tutup, simpan, percaya, perintah, peringatan, kunciDibaca, log },
  };
  return vscode;
}

function buatDokumen(uriTeks, teks, bahasa) {
  const doc = { uri: Uri.parse(uriTeks), languageId: bahasa || 'satunusa', version: 1, teks };
  doc.getText = () => doc.teks;
  return doc;
}

module.exports = { buatVscode, buatDokumen, Range, Position };
