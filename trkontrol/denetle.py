"""Yazım, olası yazım ve terim denetimleri."""
import bisect
import collections
import dataclasses
import re

from wordfreq import zipf_frequency

from . import dil, oku

KURALLAR = {
    "herşey": "her şey", "birşey": "bir şey", "hiçbirşey": "hiçbir şey", "bir çok": "birçok",
    "hiç bir": "hiçbir", "yada": "ya da", "orjinal": "orijinal", "yanlız": "yalnız",
    "yalnış": "yanlış", "herkez": "herkes", "süpriz": "sürpriz", "dökümantasyon": "dokümantasyon",
    "pekçok": "pek çok", "şuan": "şu an", "değilmi": "değil mi",
}
KURAL_RE = re.compile(r"(?<![\w/#.-])(" + "|".join(sorted(KURALLAR, key=len, reverse=True)) + r")(?![\w/-])", re.I)
KELIME = re.compile(r"(?<![\w'’./#@-])[a-zçğıöşü]{4,}(?![\w'’@-]|\.\w)")
INGILIZCE = re.compile(r"\b(the|and|is|are|to|of|with|you|this|that|for|in)\b", re.I)


@dataclasses.dataclass
class Bulgu:
    dosya: str
    satir: int
    kural: str
    eski: str
    yeni: str
    bas: int
    son: int

    @property
    def mesaj(self):
        ad = {"yazim": "yazım", "olasi": "olası yazım", "dilbilgisi": "dil bilgisi", "terim": "terim"}[self.kural]
        return f"{ad}: '{self.eski}' -> '{self.yeni}'"

    @property
    def kimlik(self):  # satır numarasından bağımsız
        return f"{self.dosya}|{self.kural}|{self.eski.lower()}"


def turkce_mi(satir):
    """İngilizce kalmış satırlarda yazım denetimi yapılmaz."""
    ingilizce = len(INGILIZCE.findall(satir))
    return ingilizce < 3 or len(re.findall("[çğışöüİ]", satir)) > ingilizce


def buyuk(yeni, eski):
    if eski.isupper():
        return yeni.replace("i", "İ").upper()
    if not eski[0].isupper():
        return yeni
    return {"i": "İ", "ı": "I"}.get(yeni[0], yeni[0].upper()) + yeni[1:]


def derlem(metinler):
    """(metin, uzantı) çiftlerinden kelime sıklığı."""
    sayac = collections.Counter()
    for metin, uzanti in metinler:
        for bas, son in oku.parcalar(metin, uzanti):
            sayac.update(KELIME.findall(metin[bas:son]))
    return sayac


# Yalnızca öneri üretir. Eşleşen sözcüğün son ünlüsü soru ekini belirler.
SORU = re.compile(
    r"\b(geldi|gitti|bitti|oldu|yaptı|var|yok|doğru|hazır|güzel|olur|mümkün|"
    r"gördün|geldin|yaptın|ister|bilir|biliyor|çalışıyor|istiyor|görüyor|"
    r"okudun|gelecek|geliyor|gördü|anladın|emin|uygun|iyi|tamam|açık|kapalı|"
    r"duydun|yeterli|gerekli|önemli|okuyor|anlıyor|yapabilir|gelebilir|"
    r"bekliyor|yapacak|buldun|bitirdin|yazdın|aldın|sevdin|gittin|gelir)"
    r"([ \t]*)(m[ıiuü](?:s[ıiuü]n(?:[ıiuü]z)?|y[ıiuü]m|y[ıiuü]z)?)\b", re.I)


def soru_eki(m):
    kok, _, ek = m.groups()
    uyum = dict(zip("aıeiouöü", "ııiiuuüü"))
    ses = next(uyum[c] for c in reversed(kok.translate(str.maketrans("İI", "iı")).lower()) if c in uyum)
    ek = re.sub("[ıiuü]", ses, ek.lower().replace("i\u0307", "i"))
    if kok.isupper():
        ek = ek.replace("i", "İ").upper()
    return kok + " " + ek


DIL_KURALLARI = [
    (re.compile(r"\b(her|bir|hiçbir)şey(i|in|e|den|ler|lere|leri|imiz|iniz|le)\b", re.I), r"\1 şey\2"),
    (re.compile(r"\b(her)[ \t]+hangi[ \t]+bir\b", re.I), r"\1hangi bir"),
    (re.compile(r"\b(bir)[ \t]+kaç\b", re.I), r"\1kaç"),
    (re.compile(r"\b(iki|üç|dört|beş|altı|yedi|sekiz|dokuz|on)[ \t]+(kitap|kişi|öğrenci|dosya|kalem|çocuk)(?:lar|ler)\b", re.I), r"\1 \2"),
    (re.compile(r"\b(hem|ne)[ \t]+(\w+),[ \t]+\1\b", re.I), r"\1 \2 \1"),
    (re.compile(r"\b(tabii|halbuki|çünkü|sanki|belki)[ \t]+\1\b", re.I), r"\1"),
    (re.compile(r"\b(iyi|tabii|farz et|tut|sanıyorum|anlaşılıyor)ki\b", re.I), r"\1 ki"),
    (re.compile(r"\b(ben|sen|biz|siz|onlar|o)(de|da)\b(?=\s+(?:geldim|geldin|geldi|geldik|geldiniz|geldiler|istiyorum|istiyor|katılıyorum|katılıyor|düşünüyorum)\b)", re.I), r"\1 \2"),
    (re.compile(r"\b(diyor|dedi|öyle|belli|demek|kaldı|neyse|yeter)ki\b", re.I), r"\1 ki"),
    (re.compile(r"\b(bu|şu|bir|ve|ama|için|olarak|ile|veya|birçok|sonra|ancak|fakat)[ \t]+\1\b", re.I), r"\1"),
]


def denetle(dosya, metin, uzanti, ayar, sayac=None, yazim=True):
    sayac = sayac if sayac is not None else derlem([(metin, uzanti)])
    satirlar = metin.split("\n")
    satir_bas = [0] + [m.end() for m in re.finditer("\n", metin)]
    yoksay = {k.lower() for k in ayar["yoksay"]}
    sonuc = []
    for bas, son in oku.parcalar(metin, uzanti):
        parca = metin[bas:son]

        def ekle(kural, m, yeni):
            konum = bas + m.start()
            no = bisect.bisect_right(satir_bas, konum)
            onceki = satirlar[no - 2] if no > 1 else ""
            if "trkontrol: yoksay" in satirlar[no - 1] + onceki or m[0].lower() in yoksay:
                return
            sonuc.append(Bulgu(str(dosya), no, kural, m[0], yeni, konum, bas + m.end()))

        for m in KURAL_RE.finditer(parca):
            eski = m[0].replace("İ", "i").lower()
            if eski in KURALLAR:
                ekle("yazim", m, buyuk(KURALLAR[eski], m[0]))
        ilk = bisect.bisect_right(satir_bas, bas) - 1
        if not turkce_mi(satirlar[ilk]):
            continue
        for m in SORU.finditer(parca):
            yeni = soru_eki(m)
            if yeni != m[0]:
                ekle("dilbilgisi", m, yeni)
        for desen, kalip in DIL_KURALLARI:
            for m in desen.finditer(parca):
                ekle("dilbilgisi", m, m.expand(kalip))
        for dogru, yanlislar in ayar["terimler"].items():
            for y in yanlislar:
                for m in re.finditer(rf"(?<![\w/.-]){re.escape(y)}(?![\w-])", parca, re.I):
                    ekle("terim", m, dogru)
        if not yazim:
            continue
        for m in KELIME.finditer(parca):
            k = m[0]
            if (k in {"boole", "linterini", "linterin", "linterler", "proplarını", "proplardan",
                      "propları", "propların", "reproya", "loglar", "loglanır", "önekiyle"}
                    or (m.start() == 0 and bas and metin[bas-1] in "*_" and k in {"ndan", "nden", "dan", "den"})
                    or len(k) > 48 or k in yoksay or k in KURALLAR or sayac[k] >= 3 or dil.taniyor(k)
                    or any(k.startswith(j) for j in yoksay if len(j) >= 5)):
                continue
            if not re.search("[çğışöü]", k) and zipf_frequency(k, "en") >= 2.5:
                continue  # İngilizce teknik kelime
            oneri = dil.oner(k, sayac)
            # yalnızca son harfte ayrışıyorsa hata değil, ek farkıdır (implementasyon/implementasyonu)
            if oneri and not (oneri.startswith(k[:-1]) and abs(len(oneri) - len(k)) <= 1):
                ekle("olasi", m, oneri)
    return sonuc


def uygula(metin, bulgular):
    """Yalnızca kesin yazım kurallarını uygular."""
    sonuc = []
    konum = 0
    for b in sorted(bulgular, key=lambda b: b.bas):
        if b.kural == "yazim":
            if b.bas < konum or metin[b.bas:b.son] != b.eski:
                raise ValueError("çakışan veya eski düzeltme")
            sonuc.extend((metin[konum:b.bas], b.yeni))
            konum = b.son
    return "".join(sonuc) + metin[konum:]

