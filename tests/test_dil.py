import unittest
from trkontrol import ayar, denetle


def tara(s):
    return denetle.denetle("test.md", s, ".md", ayar.yukle(), yazim=False)


class Dil(unittest.TestCase):
    def test_soru(self):
        for eski, yeni in [("Okudunmu", "Okudun mu"), ("Gördün mü", None),
                           ("Geldi mı", "Geldi mi"), ("Açıkmı", "Açık mı"),
                           ("Güzelmi", "Güzel mi"), ("Yapabilir misin", None),
                           ("İyi misiniz", None), ("Gelecekmi", "Gelecek mi"),
                           ("GÖRDÜNMÜ", "GÖRDÜN MÜ"), ("Gittinmi", "Gittin mi")]:
            with self.subTest(eski=eski):
                self.assertEqual([b.yeni for b in tara(eski)], [yeni] if yeni else [])

    def test_koruma(self):
        for s in ["yada@example.org", "www.yada.com", "https://a.org/yada",
                  r"C:\yada\dosya", "Bir şeyler", "Hiç kimse", "Öteki", "Daha çok daha iyi.",
                  "Ben de geldim.", "Güle güle", "Bende kaldı.", "Sanki", "Oda geniş.",
                  "İyi ki geldin.", "Geldim.", "Birdenbire", "O da geldi.", "Her şeyden"]:
            with self.subTest(s=s):
                self.assertFalse(tara(s))

    def test_oneri(self):
        for s, yeni in [("İyiki","İyi ki"), ("Bir kaç","Birkaç"), ("Her hangi bir","Herhangi bir"),
                        ("herşeyden","her şeyden"), ("iki kitaplar","iki kitap")]:
            with self.subTest(s=s):
                bs = tara(s)
                self.assertEqual([b.yeni for b in bs], [yeni])
                self.assertEqual(denetle.uygula(s, bs), s)
