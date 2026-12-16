"""Çeviriyi İngilizce aslıyla karşılaştırır."""
import collections
import json
import pathlib
import re
import subprocess

import polib
import yaml
from markdown_it import MarkdownIt

DEGISKEN = re.compile(r"\{\{?\s*\w+\s*\}?\}|%\(\w+\)[sd]|%[sd]|\$\{\w+\}")


def _md_ozet(metin):
    bloklar, kodlar, baglantilar, paragraflar = 0, collections.Counter(), collections.Counter(), []
    for t in MarkdownIt("commonmark").parse(metin):
        if t.type == "fence":
            bloklar += 1
        elif t.type == "inline":
            for c in t.children or []:
                if c.type == "code_inline":
                    kodlar[c.content] += 1
                elif c.type == "link_open":
                    baglantilar[c.attrGet("href")] += 1
            paragraflar.append(t.content.strip())
    basliklar = set(re.findall(r"^#{1,6} .*?\{/\*([\w-]+)\*/\}", metin, re.M))
    return bloklar, kodlar, baglantilar, paragraflar, basliklar


def md(asil, ceviri):
    a, c = _md_ozet(asil), _md_ozet(ceviri)
    if _degiskenler(" ".join(a[3])) != _degiskenler(" ".join(c[3])):
        yield "hata", "Markdown değişkenleri uyuşmuyor"
    for x in sorted(a[4] - c[4]):
        yield "hata", f"eksik bölüm: {x}"
    if a[0] != c[0]:
        yield "hata", f"kod bloğu sayısı farklı: {a[0]} / {c[0]}"
    for x in sorted(a[2] - c[2]):
        if not x.startswith("#"):
            yield "uyari", f"eksik/bozuk bağlantı: {x}"
    for x in sorted(a[1] - c[1]):
        yield "bilgi", f"eksik satır içi kod: {x}"
    asillar = {p for p in a[3] if len(p.split()) > 8}
    for p in c[3]:
        if p in asillar:
            yield "uyari", f"çevrilmemiş: {p[:60]}..."


def _duzlestir(veri, on=(), aktif=None):
    aktif = set() if aktif is None else aktif
    if isinstance(veri, (dict, list)):
        if id(veri) in aktif:
            raise ValueError("döngüsel YAML başvurusu")
        aktif = aktif | {id(veri)}
        if not veri:
            yield on, veri
    if isinstance(veri, dict):
        for k, v in veri.items():
            yield from _duzlestir(v, on + (("key", k),), aktif)
    elif isinstance(veri, list):
        for i, v in enumerate(veri):
            yield from _duzlestir(v, on + (("index", i),), aktif)
    else:
        yield on, veri


def _degiskenler(s):
    return sorted(re.sub(r"\s", "", x) for x in DEGISKEN.findall(s))


def _ad(yol):
    return "$" + "".join(f"[{k}]" if t == "index" else f"[{str(k)!r}]" for t, k in yol)


def yapili(asil, ceviri, yukleyici):
    a, c = dict(_duzlestir(yukleyici(asil))), dict(_duzlestir(yukleyici(ceviri)))
    for k, v in a.items():
        if k not in c:
            yield "hata", f"eksik anahtar: {_ad(k)}"
        elif type(v) is not type(c[k]):
            yield "hata", f"veri türü farklı: {_ad(k)}"
        elif isinstance(v, str):
            if not isinstance(c[k], str) or _degiskenler(v) != _degiskenler(c[k]):
                yield "hata", f"değişken uyuşmuyor: {_ad(k)}"
            elif v == c[k] and len(v.split()) > 3:
                yield "uyari", f"çevrilmemiş: {_ad(k)}"
    for k in sorted(c.keys() - a.keys(), key=repr):
        yield "bilgi", f"aslında olmayan anahtar: {_ad(k)}"


def po(metin):
    for e in polib.pofile(metin):
        if e.obsolete:
            continue
        ciftler = ([(e.msgid_plural, v) for v in e.msgstr_plural.values()] if e.msgid_plural
                   else [(e.msgid, e.msgstr)])
        if "fuzzy" in e.flags:
            yield "uyari", f"onay bekliyor (fuzzy): {e.msgid[:60]}"
        for asil, ceviri in ciftler:
            if not ceviri:
                yield "uyari", f"çevrilmemiş: {e.msgid[:60]}"
            elif _degiskenler(asil) != _degiskenler(ceviri):
                yield "hata", f"değişken uyuşmuyor: {e.msgid[:60]}"


def kontrol(asil, ceviri):
    oku = lambda y: pathlib.Path(y).read_text(encoding="utf-8-sig")
    uzanti = pathlib.Path(ceviri).suffix
    if uzanti == ".po":
        return list(po(oku(ceviri)))
    if uzanti == ".md":
        return list(md(oku(asil), oku(ceviri)))
    if uzanti == ".json":
        return list(yapili(oku(asil), oku(ceviri), json.loads))
    return list(yapili(oku(asil), oku(ceviri), lambda s: list(yaml.safe_load_all(s))))


def _git(kok, *arg):
    r = subprocess.run(["git", "-C", str(kok), *arg], capture_output=True, text=True, check=True)
    return r.stdout.strip()


def eskimis(asil_kok, ceviri_kok, goreli):
    """Çevirinin son değişikliğinden sonra aslına gelen commit sayısı (tam git geçmişi gerekir)."""
    for kok in (asil_kok, ceviri_kok):
        if _git(kok, "rev-parse", "--is-shallow-repository") == "true":
            raise ValueError("--guncellik için tam git geçmişi gerekir (git fetch --unshallow)")
    zaman = _git(ceviri_kok, "log", "-1", "--format=%ct", "--", goreli)
    if not zaman:
        return 0
    return int(_git(asil_kok, "rev-list", "--count", f"--since={int(zaman) + 1}", "HEAD", "--", goreli))
