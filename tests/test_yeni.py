import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from trkontrol import denetle, ayar, karsilastir, oku, dis


class EkTest(unittest.TestCase):
    def test_dil(self):
        for s, hedef in [("Geldinmi", "Geldin mi"), ("Bende geldim", "Ben de"),
                         ("Diyorki", "Diyor ki"), ("ve ve", "ve"), ("biliyormusun", "biliyor musun")]:
            with self.subTest(s=s):
                bs = denetle.denetle("a", s, ".md", ayar.yukle(), yazim=False)
                self.assertEqual([b.yeni for b in bs], [hedef])
                self.assertEqual(denetle.uygula(s, bs), s)

    def test_dogru(self):
        for s in ["Bende bir kitap var.", "Geldin mi?", "Evdeki kedi", "Güle güle", "Oda temiz."]:
            self.assertFalse(denetle.denetle("a", s, ".md", ayar.yukle(), yazim=False))

    def test_anahtar(self):
        a = '{"a.b":"{x}", "a":{"b":"y"}}'
        self.assertTrue(list(karsilastir.yapili(a, a.replace("{x}", "{z}"), json.loads)))

    def test_capa(self):
        s = "x: &yada orjinal\ny: *yada"
        bs = denetle.denetle("a", s, ".yaml", ayar.yukle(), yazim=False)
        self.assertEqual(denetle.uygula(s, bs), s.replace("orjinal", "orijinal"))

    def test_coklu(self):
        with tempfile.TemporaryDirectory() as d:
            a,b = Path(d)/"a.yaml",Path(d)/"b.yaml"
            a.write_text("x: 1\n---\ny: 2")
            b.write_text("x: 1")
            self.assertEqual(len(karsilastir.kontrol(a,b)),1)
            b.write_text("a: &x [*x]")
            with self.assertRaises(ValueError):
                karsilastir.kontrol(a,b)

    def test_gemini(self):
        with patch.dict("os.environ", GEMINI_API_KEY="test"), patch.object(dis, "_gonder", return_value={"candidates":[{"content":{"parts":[{"text":' [{"eski":"a","yeni":"b"}]'}]}}]}) as g:
            self.assertEqual(dis.gemini("a")[0]["yeni"],"b")
            self.assertIn(dis.MODEL, g.call_args.args[0])

    @unittest.skipUnless(__import__("sys").platform == "win32", "Windows Tk")
    def test_gui(self):
        from trkontrol import gui
        import time
        root = gui.tk.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        p = gui.Pencere(root)
        self.addCleanup(p.havuz.shutdown)
        def bekle():
            son = time.monotonic()+6
            while p.durum.get().startswith("Denetleniyor") and time.monotonic()<son:
                root.update()
                time.sleep(.01)
        with tempfile.TemporaryDirectory() as d:
            f = Path(d)/"test.md"
            f.write_text("yada")
            p.yol.set(str(f))
            p.basla()
            bekle()
            self.assertEqual(len(p.liste.get_children()), 1)
            p.liste.selection_set("0")
            p.goster()
            with patch.object(gui.messagebox,"askyesno",return_value=True):
                p.uygula()
            bekle()
            self.assertEqual(f.read_text(),"ya da")
            self.assertFalse(p.liste.get_children())
