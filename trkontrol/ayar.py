"""trkontrol.toml ayarları."""
import fnmatch
import pathlib
try:
    import tomllib
except ImportError:  # Python < 3.11
    import tomli as tomllib

SEVIYE = {"bilgi": 0, "uyari": 1, "hata": 2}
VARSAYILAN = {
    "haric": ["node_modules/*", ".git/*", ".github/*"],
    "yoksay": ["react", "jsx", "hook", "props", "state", "render", "effect", "framework",
               "sandbox", "input", "prop", "todo", "loglama", "loglayabil", "memoizasyon", "implementasyon", "portal", "önbellekle", "metodlar", "ref", "context", "reducer", "server", "bundler", "transition"],
    "terimler": {"bileşen": ["component", "komponent"], "bağımlılık": ["dependency"]},
    "onem": {"yazim": "hata", "olasi": "uyari", "dilbilgisi": "uyari", "terim": "bilgi", "karsilastir": "uyari"},
}


def liste(v):
    return isinstance(v, list) and all(isinstance(x, str) and x.strip() for x in v)


def yukle(yol=None):
    ayar = {k: (v.copy() if hasattr(v, "copy") else v) for k, v in VARSAYILAN.items()}
    yol = pathlib.Path(yol or "trkontrol.toml")
    if yol.exists():
        kullanici = tomllib.loads(yol.read_text(encoding="utf-8"))
        bilinmeyen = set(kullanici) - set(ayar)
        if bilinmeyen:
            raise ValueError(f"bilinmeyen ayar: {', '.join(sorted(bilinmeyen))}")
        for anahtar, deger in kullanici.items():
            if anahtar in ("terimler", "onem"):
                if not isinstance(deger, dict):
                    raise ValueError(f"{anahtar} tablo olmalı")
                if anahtar == "onem":
                    if any(k not in ayar["onem"] or not isinstance(v, str) or v not in SEVIYE
                           for k, v in deger.items()):
                        raise ValueError("geçersiz kural veya önem seviyesi")
                elif any(not k.strip() or not liste(v) for k, v in deger.items()):
                    raise ValueError("geçersiz terim listesi")
            elif not liste(deger):
                raise ValueError(f"{anahtar} metin listesi olmalı")
            if anahtar in ("haric", "yoksay"):
                ayar[anahtar] = ayar[anahtar] + deger
            else:
                ayar[anahtar].update(deger)
    return ayar


def haric_mi(yol, ayar):
    s = pathlib.Path(yol).as_posix()
    return any(fnmatch.fnmatch(s, d) or fnmatch.fnmatch(s, "*/" + d) for d in ayar["haric"])


def dosyalar(yollar, ayar, uzantilar):
    gorulen = set()
    for y in map(pathlib.Path, yollar):
        if not y.exists():
            raise FileNotFoundError(f"bulunamadı: {y}")
        adaylar = [y] if y.is_file() else sorted(f for f in y.rglob("*") if f.is_file())
        for f in adaylar:
            goreli = f if y.is_file() else f.relative_to(y)
            if f.suffix in uzantilar and not haric_mi(goreli, ayar):
                if f.is_symlink():
                    raise ValueError(f"sembolik bağlantı atlanmalı: {f}")
                if f.resolve() not in gorulen:
                    gorulen.add(f.resolve())
                    yield f
