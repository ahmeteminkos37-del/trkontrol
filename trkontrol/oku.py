"""Dosyalardan çevrilebilir metnin konumlarını (başlangıç, bitiş) çıkarır.
Konumlar korunduğu için düzeltmeler dosyanın geri kalanını bozmaz."""
import json
import re

import yaml
from markdown_it import MarkdownIt

UZANTILAR = {".md", ".json", ".yaml", ".yml", ".po"}
MASKE = re.compile(
    r"(?P<ticks>`+)(?!`).*?(?P=ticks)(?!`)|`[^`\n]*`|<!--.*?-->|<[^>\n]*>|\]\([^)\n]*\)|https?://[^\s)\"']+|\{\{?[^{}\n]*\}?\}"
    r"|[\w.+-]+@[\w.-]+\.\w+|www\.[^\s<>]+|(?:[A-Za-z]:\\|/)[^\s<>]+"
    r"|%\(\w+\)[sd]|%[sd]|\$\{\w+\}|\\u[0-9a-fA-F]{4}|\\.", re.S)


def _satir_baslari(metin):
    konum = [0]
    konum += [m.end() for m in re.finditer("\n", metin)]
    return konum + [len(metin)]


def _md(metin):
    bas = _satir_baslari(metin)
    atla = set()
    on = re.match(r"---\r?\n.*?\n---\r?\n", metin, re.S)
    if on:  # front matter
        atla.update(range(metin[:on.end()].count("\n")))
    for t in MarkdownIt("commonmark").parse(metin):
        if t.type in ("fence", "code_block") and t.map:
            atla.update(range(*t.map))
    for no in range(len(bas) - 1):
        if no not in atla:
            yield bas[no], bas[no + 1]


def _json(metin):
    json.loads(metin)  # bozuk dosyada hata ver
    for m in re.finditer(r'"(?:[^"\\]|\\.)*"', metin):
        if not re.compile(r"\s*:").match(metin, m.end()):  # anahtar değil, değer
            yield m.start() + 1, m.end() - 1


def _yaml(metin):
    def gez(dugum, gorulen):
        if id(dugum) in gorulen:
            return
        gorulen.add(id(dugum))
        if isinstance(dugum, yaml.ScalarNode):
            if dugum.tag.endswith(":str"):
                yield sinirlar.get(dugum.end_mark.index, dugum.start_mark.index), dugum.end_mark.index
        elif isinstance(dugum, yaml.MappingNode):
            for _, deger in dugum.value:
                yield from gez(deger, gorulen)
        else:
            for oge in dugum.value:
                yield from gez(oge, gorulen)

    # Etiket ve çapa adlarını metne dahil etme.
    sinirlar = {t.end_mark.index: t.start_mark.index
                for t in yaml.scan(metin, Loader=yaml.SafeLoader)
                if isinstance(t, yaml.tokens.ScalarToken)}
    for kok in yaml.compose_all(metin, Loader=yaml.SafeLoader):
        yield from gez(kok, set())


def _po(metin):
    msgstr = baslik = False
    konum = 0
    for satir in metin.splitlines(keepends=True):
        if satir.startswith("msgid "):
            baslik = satir.strip() == 'msgid ""'
        if satir.startswith("msgstr"):
            msgstr = True
        elif not satir.startswith('"'):
            msgstr = False
            if satir.startswith("msgid "):
                pass
        elif not msgstr:
            baslik = False  # çok satırlı msgid, başlık değil
        if msgstr and not baslik and '"' in satir:
            yield konum + satir.index('"') + 1, konum + satir.rindex('"')
        konum += len(satir)


def parcalar(metin, uzanti):
    """Maskelenmemiş metin aralıklarını döndürür."""
    okuyucu = {".md": _md, ".json": _json, ".yaml": _yaml, ".yml": _yaml, ".po": _po}[uzanti]
    kayma = int(metin.startswith("\ufeff"))
    metin = metin[kayma:]
    maskeler = [m.span() for m in MASKE.finditer(metin)] if uzanti == ".md" else []
    i = 0
    for bas, son in okuyucu(metin):
        if uzanti != ".md":
            maskeler = [m.span() for m in MASKE.finditer(metin, bas, son)]
            i = 0
        while i < len(maskeler) and maskeler[i][1] <= bas:
            i += 1
        j = i
        while j < len(maskeler) and maskeler[j][0] < son:
            if maskeler[j][0] > bas:
                yield bas + kayma, maskeler[j][0] + kayma
            bas = max(bas, maskeler[j][1])
            j += 1
        if bas < son:
            yield bas + kayma, son + kayma
