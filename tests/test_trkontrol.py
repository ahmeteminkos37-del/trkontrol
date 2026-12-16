import json
import os
import pathlib
import subprocess
import tempfile
import unittest
from unittest import mock

from trkontrol import __main__ as cli, ayar, denetle, dis, karsilastir, oku

AYAR = ayar.yukle("olmayan.toml")


def metinler(metin, uzanti):
    return "|".join(metin[b:s] for b, s in oku.parcalar(metin, uzanti))


def bul(metin, uzanti=".md"):
    return denetle.denetle("d" + uzanti, metin, uzanti, AYAR)


class Okuma(unittest.TestCase):
    def test_md_kod_blogu_ve_baslik_bilgisi_atlanir(self):
        m = "---\ntitle: a\n---\nmetin\n\n- madde\n\n      ```js\n      yada\n      ```\n"
        self.assertNotIn("yada", metinler(m, ".md"))

    def test_json_ic_ice_ve_anahtar(self):
        m = '{"yada": {"x": ["yada bu", "{yada}"]}}'
        self.assertEqual(metinler(m, ".json"), "yada bu")

    def test_yaml_cok_satirli(self):
        m = "a:\n  b: |\n    yada bu\n  c: &d orjinal\n  e: *d\n"
        yeni = denetle.uygula(m, bul(m, ".yaml"))
        self.assertEqual(yeni, "a:\n  b: |\n    ya da bu\n  c: &d orijinal\n  e: *d\n")

    def test_po_yalnizca_msgstr(self):
        m = 'msgid ""\n"yada"\nmsgstr ""\n"yada "\n"yada"\n'
        self.assertEqual(metinler(m, ".po").count("yada"), 2)


class Denetim(unittest.TestCase):
    def test_duzeltme_dosyayi_korur(self):
        m = "Yada `yada` [yada](/yada)\r\n"
        self.assertEqual(denetle.uygula(m, bul(m)), "Ya da `yada` [ya da](/yada)\r\n")

    def test_ek_analizi_ve_oneri(self):
        b = bul("Bu biçimlendirmenizi foksiyonun içine koyun.")
        self.assertEqual([(x.eski, x.yeni) for x in b], [("foksiyonun", "fonksiyonun")])

    def test_satir_ici_susturma(self):
        self.assertEqual(bul("<!-- trkontrol: yoksay -->\nyada"), [])

    def test_ingilizce_satir(self):
        self.assertEqual(bul("This is the component that you want to use."), [])


class Karsilastirma(unittest.TestCase):
    def test_md(self):
        s = [m for _, m in karsilastir.md("## A {/*a*/}\n[x](/a)", "[x](/b)")]
        self.assertEqual(len(s), 2)

    def test_json_ic_ice(self):
        s = karsilastir.yapili('{"a":{"b":"Hi {n}","c":"x"}}', '{"a":{"b":"Selam {m}"}}', json.loads)
        self.assertEqual(len(list(s)), 2)

    def test_po_cogul(self):
        m = 'msgid "%d file"\nmsgid_plural "%d files"\nmsgstr[0] "%d dosya"\nmsgstr[1] "dosya"\n'
        self.assertEqual([s for s, _ in karsilastir.po(m)], ["hata"])


class Komut(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.addCleanup(self.d.cleanup)
        self.kok = pathlib.Path(self.d.name)

    def test_temel_dosyasi_eski_bulguyu_susturur(self):
        (self.kok / "a.md").write_text("yada", encoding="utf-8")
        temel = str(self.kok / "temel.txt")
        a = [str(self.kok / "a.md"), "--basarisiz", "hata"]
        self.assertEqual(cli.main(a), 1)
        cli.main(a + ["--temel-yaz", temel])
        self.assertEqual(cli.main(a + ["--temel", temel]), 0)

    def test_bozuk_dosya(self):
        (self.kok / "a.json").write_text("{", encoding="utf-8")
        self.assertEqual(cli.main([str(self.kok)]), 2)

    def test_eksik_ceviri_dosyasi(self):
        (self.kok / "en").mkdir()
        (self.kok / "tr").mkdir()
        (self.kok / "en/a.md").write_text("a", encoding="utf-8")
        with mock.patch("builtins.print") as p:
            cli.main(["--karsilastir", str(self.kok / "en"), str(self.kok / "tr")])
        self.assertIn("çeviri dosyası yok", str(p.call_args_list))

    def test_guncellik(self):
        def git(k, *a, zaman="2020-01-01T00:00:00"):
            env = {**os.environ, "GIT_COMMITTER_DATE": zaman}
            subprocess.run(["git", "-C", str(k), "-c", "user.name=t", "-c", "user.email=t@t", *a],
                           check=True, capture_output=True, env=env)
        for ad, zaman in (("tr", "2020-01-01T00:00:00"), ("en", "2021-01-01T00:00:00")):
            k = self.kok / ad
            k.mkdir()
            (k / "a.md").write_text("a", encoding="utf-8")
            git(k, "init", "-q")
            git(k, "add", ".")
            git(k, "commit", "-qm", "x", zaman=zaman)
        self.assertEqual(karsilastir.eskimis(self.kok / "en", self.kok / "tr", "a.md"), 1)

    def test_pr_onerisi(self):
        olay = self.kok / "olay.json"
        olay.write_text('{"pull_request":{"number":1,"head":{"sha":"abc"}}}', encoding="utf-8")
        giden = []
        env = {"GITHUB_EVENT_PATH": str(olay), "GITHUB_REPOSITORY": "a/b", "GITHUB_TOKEN": "t"}
        with mock.patch.dict(os.environ, env):
            n = dis.pr_yorumla(bul("x\nyada orjinal"), lambda d: ["x", "yada orjinal"],
                               lambda u, g, b: giden.append(g))
        self.assertEqual(n, 1)
        self.assertIn("```suggestion\nya da orijinal\n```", giden[0]["body"])

    def test_ai_onaysiz_uygulamaz(self):
        f = self.kok / "a.md"
        f.write_text("eski söz", encoding="utf-8")
        model = lambda p: [{"eski": "eski", "yeni": "yeni"}]
        dis.ai_duzelt(f, sor=lambda s: "", model=model)
        self.assertEqual(f.read_text(encoding="utf-8"), "eski söz")
        dis.ai_duzelt(f, sor=lambda s: "e", model=model)
        self.assertEqual(f.read_text(encoding="utf-8"), "yeni söz")


if __name__ == "__main__":
    unittest.main()
