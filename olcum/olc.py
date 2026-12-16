"""Sentetik ölçüm: gerçek metne bilinen harf hataları eklenir, kaçının yakalandığı sayılır.
Kullanım: python olcum/olc.py <turkce-dokuman-klasoru>"""
import pathlib
import random
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from trkontrol import ayar, denetle, dil, oku  # noqa: E402


def boz(k, r):
    i = r.randrange(1, len(k) - 1)
    tur = r.choice(["sil", "ekle", "degistir", "takas"])
    h = r.choice(dil.HARFLER)
    return {"sil": k[:i] + k[i + 1:], "ekle": k[:i] + h + k[i:], "degistir": k[:i] + h + k[i + 1:],
            "takas": k[:i] + k[i + 1] + k[i] + k[i + 2:]}[tur]


def hazirla(dosyalar, tohum=1, dosya_basina=5):
    r = random.Random(tohum)
    for f in dosyalar:
        metin = f.read_text(encoding="utf-8")
        adaylar = []
        for bas, son in oku.parcalar(metin, f.suffix):
            satir = metin[metin.rfind("\n", 0, bas) + 1:metin.find("\n", bas)]
            if denetle.turkce_mi(satir) and re.search("[çğışöü]", satir):
                adaylar += [(bas + m.start(), m[0]) for m in denetle.KELIME.finditer(metin[bas:son])
                            if len(m[0]) >= 6 and dil.taniyor(m[0])]
        secilen, ekilen = sorted(r.sample(adaylar, min(dosya_basina, len(adaylar))), reverse=True), []
        for konum, kelime in secilen:
            bozuk = boz(kelime, r)
            if bozuk != kelime:
                metin = metin[:konum] + bozuk + metin[konum + len(kelime):]
                fark = len(bozuk) - len(kelime)
                ekilen = [(i + fark, b, k) for i, b, k in ekilen]
                ekilen.append((konum, bozuk, kelime))
        yield f, metin, ekilen


def olc(kok, sinir=40):
    a = ayar.yukle("yok.toml")
    hepsi = sorted(pathlib.Path(kok).rglob("*.md"))
    adaylar = [f for f in hepsi if "reference" in f.parts] or hepsi
    secili = random.Random(7).sample(adaylar, min(len(adaylar), sinir))
    havuz = denetle.derlem((f.read_text(encoding="utf-8"), ".md") for f in hepsi if f not in secili)
    veri = list(hazirla(secili))
    sayac = havuz + denetle.derlem((m, ".md") for _, m, _ in veri)
    toplam = yakalanan = dogru_oneri = diger = kelime = 0
    for f, metin, ekilen in veri:
        bulgu = {(b.bas, b.eski): b.yeni for b in denetle.denetle(f, metin, ".md", a, sayac) if b.kural in ("yazim", "olasi")}
        bozuklar = {(i,b) for i,b,_ in ekilen}
        for i, bozuk, asil in ekilen:
            toplam += 1
            yakalanan += (i, bozuk) in bulgu
            dogru_oneri += bulgu.get((i, bozuk)) == asil
        diger += len(set(bulgu) - bozuklar)
        kelime += len(metin.split())
    if not toplam:
        raise SystemExit("Ölçülebilecek hata üretilemedi")
    print(f"dosya={len(veri)} eklenen_hata={toplam} yakalanan={yakalanan} ({yakalanan / toplam:.1%}) "
          f"dogru_oneri={dogru_oneri} ({dogru_oneri / toplam:.1%}) diger_bulgu={diger} kelime={kelime}")


if __name__ == "__main__":
    olc(sys.argv[1])
