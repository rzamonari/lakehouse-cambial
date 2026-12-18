from pathlib import Path
import struct
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Imagens(unittest.TestCase):
    def test_telas_do_readme(self):
        readme = (ROOT / "README.md").read_text(encoding="utf8")
        telas = set()
        for nome in ("cotacoes", "caixa", "estimativas"):
            caminho = f"docs/images/{nome}.png"
            with self.subTest(tela=nome):
                self.assertIn(f"]({caminho})", readme)
                png = (ROOT / caminho).read_bytes()
                self.assertTrue(png.startswith(bytes.fromhex("89504E470D0A1A0A")))
                largura, altura = struct.unpack(">II", png[16:24])
                self.assertGreaterEqual(largura, 1200)
                self.assertGreaterEqual(altura, 800)
                telas.add(png)
        self.assertEqual(len(telas), 3)
