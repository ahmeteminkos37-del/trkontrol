"""Komut satırı."""
import argparse
import subprocess
import yaml
import os
import pathlib
import sys

from . import __version__, ayar as ayarlar, denetle, dis, karsilastir, oku


def _yaz(a, seviye, dosya, satir, mesaj):
    if a.github:
        tur = {"hata": "error", "uyari": "warning", "bilgi": "notice"}[seviye]
        dosya = dosya.replace("%", "%25").replace(",", "%2C").replace(":", "%3A").replace("\r", "%0D").replace("\n", "%0A")
        temiz = mesaj.replace("%", "%25").replace("\n", " ").replace("\r", " ")
        print(f"::{tur} file={dosya},line={satir}::{temiz}")
    else:
        print(f"{dosya}:{satir}: [{seviye}] {mesaj}")


def kontrol(a, ayar):
    metinler = {}
    for f in ayarlar.dosyalar(a.yollar, ayar, oku.UZANTILAR):
        try:
            metin = f.read_bytes().decode("utf-8")
            list(oku.parcalar(metin, f.suffix))
            metinler[f] = metin
        except Exception as h:  # bozuk dosya diğerlerini durdurmasın
            print(f"okunamadı: {f}: {type(h).__name__}", file=sys.stderr)
            a.bozuk = True
    ek = ayarlar.dosyalar([a.derlem], ayar, oku.UZANTILAR) if a.derlem else []
    gorulen = {f.resolve() for f in metinler}
    havuz = [(m, f.suffix) for f, m in metinler.items()]
    for f in ek:
        if f.resolve() in gorulen:
            continue
        try:
            m = f.read_text(encoding="utf-8")
            list(oku.parcalar(m, f.suffix))
            havuz.append((m, f.suffix))
        except Exception:
            pass
    sayac = denetle.derlem(havuz)
    temel = set()
    if a.temel_yaz:
        hedef = pathlib.Path(a.temel_yaz)
        if hedef.resolve() in gorulen or hedef.is_symlink() or hedef.suffix.lower() in oku.UZANTILAR:
            raise ValueError("temel için ayrı bir .txt dosyası kullanın")
    if a.temel:
        temel = set(pathlib.Path(a.temel).read_text(encoding="utf-8").splitlines())
    tum = []
    for f, metin in metinler.items():
        bulgular = denetle.denetle(f.as_posix(), metin, f.suffix, ayar, sayac, not a.hizli)
        bulgular = [b for b in bulgular if b.kimlik not in temel]
        if a.duzelt:
            yeni = denetle.uygula(metin, bulgular)
            if yeni != metin:
                dis.kaydet(f, metin, yeni)
        tum += bulgular
        if a.ai:
            if not dis.ai_duzelt(f):
                a.bozuk = True
    if a.temel_yaz:
        pathlib.Path(a.temel_yaz).write_text("\n".join(sorted({b.kimlik for b in tum})), encoding="utf-8")
    if a.pr:
        oku_satir = lambda d: pathlib.Path(d).read_bytes().decode("utf-8").split("\n")
        try:
            print(f"{dis.pr_yorumla(tum, oku_satir)} PR yorumu gönderildi")
        except (ValueError, OSError, KeyError) as exc:
            print(f"PR hatası: {exc}", file=sys.stderr)
            a.bozuk = True
    return [(ayar["onem"][b.kural], b.dosya, b.satir, b.mesaj) for b in tum], len(metinler)


def karsilastirma(a, ayar):
    asil, ceviri = map(pathlib.Path, a.yollar)
    uz = oku.UZANTILAR
    if not asil.exists() or not ceviri.exists() or asil.is_file() != ceviri.is_file():
        raise ValueError("iki mevcut dosya veya iki mevcut klasör gerekli")
    if ceviri.is_file():
        if a.guncellik or ceviri.suffix not in uz or asil.suffix != ceviri.suffix:
            raise ValueError("aynı biçimde iki dosya gerekli, güncellik için klasör kullanın")
        ciftler = [(asil, ceviri)]
        eksikler = []
    else:
        ciftler = [(asil / f.relative_to(ceviri), f) for f in ayarlar.dosyalar([ceviri], ayar, uz)]
        eksikler = [f for f in ayarlar.dosyalar([asil], ayar, uz)
                    if not (ceviri / f.relative_to(asil)).exists()]
    sonuc = [("uyari", f.as_posix(), 1, "çeviri dosyası yok") for f in eksikler]
    for x, y in ciftler:
        if not x.exists() and y.suffix != ".po":
            continue
        try:
            sonuc += [(s, y.as_posix(), 1, m) for s, m in karsilastir.kontrol(x, y)]
            if a.guncellik and not ceviri.is_file():
                n = karsilastir.eskimis(asil, ceviri, y.relative_to(ceviri).as_posix())
                if n:
                    sonuc.append(("uyari", y.as_posix(), 1, f"eskimiş olabilir: aslında {n} yeni commit"))
        except (ValueError, OSError, yaml.YAMLError, RecursionError) as h:
            if a.guncellik and "git" in str(h):
                raise
            print(f"okunamadı: {y}: {h}", file=sys.stderr)
            a.bozuk = True
    return sonuc, len(ciftler)


def main(argv=None):
    p = argparse.ArgumentParser(prog="trkontrol", description="Türkçe çeviri ve doküman kontrolü")
    p.add_argument("--version", action="version", version=__version__)
    p.add_argument("yollar", nargs="+", help="dosya/klasör; --karsilastir ile: <ingilizce> <turkce>")
    for ad, yardim in (("karsilastir", "aslıyla karşılaştır"), ("guncellik", "eskimiş çevirileri bul"),
                       ("duzelt", "kesin yazım hatalarını düzelt"), ("ai", "onaylı Gemini düzeltmesi"),
                       ("hizli", "Zemberek denetimini atla"), ("github", "GitHub Actions çıktısı"),
                       ("pr", "PR'a öneri yorumu yaz")):
        p.add_argument("--" + ad, action="store_true", help=yardim)
    p.add_argument("--ayar", help="ayar dosyası (varsayılan: trkontrol.toml)")
    p.add_argument("--derlem", help="kelime sıklığı için ek Türkçe klasör")
    p.add_argument("--temel", help="bu dosyadaki bilinen bulguları gösterme")
    p.add_argument("--temel-yaz", help="mevcut bulguları temel dosyasına yaz")
    p.add_argument("--seviye", choices=list(ayarlar.SEVIYE), default="bilgi", help="en düşük önem")
    p.add_argument("--basarisiz", choices=list(ayarlar.SEVIYE), help="bu önemde bulgu varsa çıkış kodu 1")
    a = p.parse_args(argv)
    a.bozuk = False
    if (a.karsilastir or a.guncellik) and len(a.yollar) != 2:
        p.error("karşılaştırma için iki yol gerekir: <ingilizce> <turkce>")
    if a.ai and "GEMINI_API_KEY" not in os.environ:
        p.error("--ai için GEMINI_API_KEY gerekli")
    if a.ayar and not pathlib.Path(a.ayar).is_file():
        p.error("ayar dosyası bulunamadı")
    if sum((a.ai, a.pr, a.duzelt)) > 1:
        p.error("--ai, --pr ve --duzelt ayrı kullanılmalı")
    if (a.karsilastir or a.guncellik) and any((a.ai, a.pr, a.duzelt, a.temel, a.temel_yaz, a.derlem)):
        p.error("karşılaştırma ile uyumsuz seçenek")
    try:
        ayar = ayarlar.yukle(a.ayar)
        sonuc, dosya = (karsilastirma if a.karsilastir or a.guncellik else kontrol)(a, ayar)
    except (ValueError, OSError, subprocess.CalledProcessError, KeyError, EOFError) as h:
        p.error(str(h))
    esik = ayarlar.SEVIYE[a.seviye]
    gorunen = [s for s in sonuc if ayarlar.SEVIYE[s[0]] >= esik]
    for s in gorunen:
        _yaz(a, *s)
    print(f"\n{dosya} dosya, {len(gorunen)} bulgu")
    if a.bozuk:
        return 2
    if a.basarisiz and any(ayarlar.SEVIYE[s[0]] >= ayarlar.SEVIYE[a.basarisiz] for s in sonuc):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
