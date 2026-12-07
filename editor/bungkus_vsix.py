"""Membungkus ekstensi VS Code menjadi berkas .vsix (susunan yang sama dengan hasil 'vsce package').

    python editor/bungkus_vsix.py        ->  editor/satunusa-<versi>.vsix
"""
import json
import os
import sys
import zipfile
from xml.sax.saxutils import escape

FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vscode-satunusa")

CONTENT_TYPES = (
    '<?xml version="1.0" encoding="utf-8"?>\n'
    '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
    '<Default Extension=".json" ContentType="application/json"/>'
    '<Default Extension=".vsixmanifest" ContentType="text/xml"/>'
    '<Default Extension=".md" ContentType="text/markdown"/>'
    "</Types>\n"
)


def manifest(pkg, ada_readme):
    kategori = ",".join(pkg.get("categories", []))
    kata_kunci = ",".join(pkg.get("keywords", []))
    aset_readme = ('\n\t\t\t<Asset Type="Microsoft.VisualStudio.Services.Content.Details" '
                   'Path="extension/readme.md" Addressable="true" />') if ada_readme else ""
    return f'''<?xml version="1.0" encoding="utf-8"?>
\t<PackageManifest Version="2.0.0" xmlns="http://schemas.microsoft.com/developer/vsx-schema/2011" xmlns:d="http://schemas.microsoft.com/developer/vsx-schema-design/2011">
\t\t<Metadata>
\t\t\t<Identity Language="en-US" Id="{escape(pkg['name'])}" Version="{escape(pkg['version'])}" Publisher="{escape(pkg['publisher'])}" />
\t\t\t<DisplayName>{escape(pkg.get('displayName', pkg['name']))}</DisplayName>
\t\t\t<Description xml:space="preserve">{escape(pkg.get('description', ''))}</Description>
\t\t\t<Tags>{escape(kata_kunci)}</Tags>
\t\t\t<Categories>{escape(kategori)}</Categories>
\t\t\t<GalleryFlags>Public</GalleryFlags>
\t\t\t<Properties>
\t\t\t\t<Property Id="Microsoft.VisualStudio.Code.Engine" Value="{escape(pkg['engines']['vscode'])}" />
\t\t\t\t<Property Id="Microsoft.VisualStudio.Code.ExtensionDependencies" Value="" />
\t\t\t\t<Property Id="Microsoft.VisualStudio.Code.ExtensionPack" Value="" />
\t\t\t\t<Property Id="Microsoft.VisualStudio.Code.ExtensionKind" Value="workspace,ui" />
\t\t\t\t<Property Id="Microsoft.VisualStudio.Code.LocalizedLanguages" Value="" />
\t\t\t\t<Property Id="Microsoft.VisualStudio.Services.GitHubFlavoredMarkdown" Value="true" />
\t\t\t\t<Property Id="Microsoft.VisualStudio.Services.Content.Pricing" Value="Free" />
\t\t\t</Properties>
\t\t</Metadata>
\t\t<Installation>
\t\t\t<InstallationTarget Id="Microsoft.VisualStudio.Code" />
\t\t</Installation>
\t\t<Dependencies/>
\t\t<Assets>
\t\t\t<Asset Type="Microsoft.VisualStudio.Code.Manifest" Path="extension/package.json" Addressable="true" />{aset_readme}
\t\t</Assets>
\t</PackageManifest>
'''


def bangun(tujuan=None):
    with open(os.path.join(FOLDER, "package.json"), encoding="utf-8") as f:
        pkg = json.load(f)
    if tujuan is None:
        tujuan = os.path.join(os.path.dirname(FOLDER), f"{pkg['name']}-{pkg['version']}.vsix")
    berkas = []
    for dir_, _, nama_nama in os.walk(FOLDER):
        for nama in sorted(nama_nama):
            jalan = os.path.join(dir_, nama)
            rel = os.path.relpath(jalan, FOLDER).replace(os.sep, "/")
            berkas.append((jalan, "extension/" + ("readme.md" if rel == "README.md" else rel)))
    berkas.sort(key=lambda b: b[1])
    with zipfile.ZipFile(tujuan, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", CONTENT_TYPES)
        z.writestr("extension.vsixmanifest", manifest(pkg, any(a == "extension/readme.md" for _, a in berkas)))
        for jalan, arsip in berkas:
            z.write(jalan, arsip)
    return tujuan


if __name__ == "__main__":
    print("Ditulis:", bangun(sys.argv[1] if len(sys.argv) > 1 else None))
