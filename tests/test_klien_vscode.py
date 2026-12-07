"""Menjalankan tes klien VS Code (JavaScript) dari suite utama; dilewati bila Node.js tidak tersedia."""
import os
import shutil
import subprocess
import sys
import unittest

AKAR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NODE = shutil.which("node")


def versi_utama_node():
    if not NODE:
        return 0
    try:
        keluaran = subprocess.run([NODE, "--version"], capture_output=True, text=True, timeout=20).stdout.strip()
        return int(keluaran.lstrip("v").split(".")[0])
    except (OSError, ValueError, subprocess.SubprocessError):
        return 0


@unittest.skipUnless(versi_utama_node() >= 18, "butuh Node.js 18 atau lebih baru (node --test)")
class UjiKlienVsCode(unittest.TestCase):
    def test_sintaks_extension_js(self):
        p = subprocess.run([NODE, "--check", os.path.join(AKAR, "editor", "vscode-satunusa", "extension.js")],
                           capture_output=True, text=True, timeout=60)
        self.assertEqual(p.returncode, 0, p.stderr)

    def test_klien_terhadap_server_python_asli(self):
        env = dict(os.environ, PYTHON_UJI=sys.executable, AKAR_PROYEK=AKAR)
        p = subprocess.run([NODE, "--test", os.path.join(AKAR, "tests", "uji_klien.js")],
                           capture_output=True, text=True, env=env, cwd=AKAR, timeout=300)
        self.assertEqual(p.returncode, 0, p.stdout[-4000:] + p.stderr[-2000:])
        self.assertIn("# fail 0", p.stdout)
        self.assertRegex(p.stdout, r"# pass (\d+)")


if __name__ == "__main__":
    unittest.main()
