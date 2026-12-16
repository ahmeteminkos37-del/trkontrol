import tempfile
import unittest
from pathlib import Path

from trkontrol import ayar, denetle, dis, karsilastir, oku
from trkontrol.__main__ import main


class Regresyon(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.kok = Path(d.name)

    def test_json(self):
        m = '{"yada":"yada","b":"{yada}"}'
        self.assertEqual([m[i:j] for i,j in oku.parcalar(m, ".json")], ["yada"])

    def test_bom(self):
        f = self.kok / "a.json"
        f.write_bytes('\ufeff{"x":"ORJİNAL"}\r\n'.encode())
        self.assertEqual(main([str(f), "--duzelt", "--hizli"]), 0)
        self.assertEqual(f.read_bytes(), '\ufeff{"x":"ORİJİNAL"}\r\n'.encode())

    def test_eszamanli(self):
        f = self.kok / "a.md"
        f.write_bytes(b"son")
        with self.assertRaises(ValueError):
            dis.kaydet(f, "ilk", "yeni")
        self.assertEqual(f.read_bytes(), b"son")

    def test_yinelenen(self):
        f = self.kok / "a.md"
        f.touch()
        self.assertEqual(list(ayar.dosyalar([f, self.kok], ayar.yukle(), oku.UZANTILAR)), [f])

    def test_ayar(self):
        f = self.kok / "a.toml"
        f.write_text('[onem]\nyazim="yok"')
        with self.assertRaises(ValueError):
            ayar.yukle(f)

    def test_yaml(self):
        f = self.kok / "a.yaml"
        f.write_text("x: [")
        self.assertEqual(main([str(f), str(f), "--karsilastir"]), 2)

    def test_degisken(self):
        self.assertIn("hata", [s for s,_ in karsilastir.md("Hi {name}", "Merhaba")])

    def test_ai_kod(self):
        f = self.kok / "a.md"
        f.write_bytes(b"`yada`")
        dis.ai_duzelt(f, lambda _: "e", lambda _: [{"eski":"yada","yeni":"ya da"}])
        self.assertEqual(f.read_bytes(), b"`yada`")

    def test_temel_koruma(self):
        f = self.kok / "a.md"
        f.write_bytes(b"yada")
        with self.assertRaises(SystemExit):
            main([str(f), "--temel-yaz", str(f)])
        self.assertEqual(f.read_bytes(), b"yada")
