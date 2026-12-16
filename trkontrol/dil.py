"""Zemberek ile Türkçe ek çözümleme ve yazım önerisi."""
import difflib
import functools
import logging
import warnings
import typing
import sys

HARFLER = "abcçdefgğhıijklmnoöprsştuüvyz"


@functools.lru_cache(maxsize=1)
def _cozumleyici():
    onceki = logging.root.manager.disable
    # ANTLR 4.8, Python 3.13'te kaldırılan typing.io.TextIO adını kullanıyor.
    uyum = sys.version_info >= (3, 13) and "typing.io" not in sys.modules
    try:
        logging.disable(logging.INFO)
        if uyum:
            sys.modules["typing.io"] = typing
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            from zemberek import TurkishMorphology
        return TurkishMorphology.create_with_defaults()
    finally:
        if uyum:
            sys.modules.pop("typing.io", None)
        logging.disable(onceki)


@functools.lru_cache(maxsize=200_000)
def taniyor(kelime):
    return bool(list(_cozumleyici().analyze(kelime)))


def _komsular(k):
    """Tek düzenleme uzaklığındaki adaylar, en olası hata türü önce."""
    for i in range(len(k) - 1):
        yield 0, k[:i] + k[i + 1] + k[i] + k[i + 2:]  # yer değiştirme
    for i in range(len(k) + 1):
        for h in HARFLER:
            yield 2, k[:i] + h + k[i:]  # eksik harf
    for i in range(len(k)):
        yield 1, k[:i] + k[i + 1:]  # fazla harf
        for h in HARFLER:
            yield 3, k[:i] + h + k[i + 1:]  # yanlış harf


def oner(kelime, sayac):
    """Öneri yoksa None. Önce projede sık geçen, sonra hata türüne göre seçer."""
    adaylar = {}
    for tur, aday in _komsular(kelime):
        if aday != kelime and (sayac[aday] >= 2 or taniyor(aday)):
            adaylar.setdefault(aday, tur)
    if not adaylar:  # iki harflik hatalar: yalnızca projede sık geçen kelimelere bak
        sik = [w for w, n in sayac.items() if n >= 3 and abs(len(w) - len(kelime)) <= 2 and w[:2] == kelime[:2]]
        yakin = difflib.get_close_matches(kelime, sik, n=1, cutoff=0.86)
        return yakin[0] if yakin else None

    def puan(aday):
        sona_uzaklik = next((i for i, (x, y) in enumerate(zip(kelime, aday)) if x != y), len(aday))
        return (-min(sayac[aday], 50), adaylar[aday], -sona_uzaklik, aday)

    return min(adaylar, key=puan)
