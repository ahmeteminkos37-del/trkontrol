"""Yerel masaüstü arayüzü."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from tkinter.scrolledtext import ScrolledText

from .editor import Editor, BELGE, oku_belge
from . import ayar, oku, denetle, dis


def tara(yol, hizli):
    kurallar = ayar.yukle()
    kaynak, hatalar = {}, []
    for f in ayar.dosyalar([yol], kurallar, oku.UZANTILAR | BELGE):
        try:
            s = oku_belge(f)
            list(oku.parcalar(s, ".md" if f.suffix in BELGE else f.suffix))
            kaynak[f] = s
        except Exception as exc:
            hatalar.append(f"{f} • {exc}")
    sayac = denetle.derlem((s, ".md" if f.suffix in BELGE else f.suffix) for f, s in kaynak.items())
    bulgular = [b for f, s in kaynak.items() for b in
                denetle.denetle(f, s, ".md" if f.suffix in BELGE else f.suffix, kurallar, sayac, not hizli)]
    return kaynak, bulgular, hatalar


class Pencere:
    def __init__(self, root):
        self.root = root
        root.title("trkontrol  •  Türkçe metin denetimi")
        root.geometry("980x660")
        root.minsize(720, 480)
        root.protocol("WM_DELETE_WINDOW", self.kapat)
        self.havuz = ThreadPoolExecutor(max_workers=1)
        self.hizli = tk.BooleanVar(value=True)
        self.yol = tk.StringVar()
        self.durum = tk.StringVar(value="Bir dosya veya klasör seçin.")
        cerceve = ttk.Frame(root, padding=20)
        cerceve.pack(fill="both", expand=True)
        ttk.Label(cerceve, text="trkontrol", font=("Segoe UI", 22, "bold"),
                  foreground="#006b63").pack(anchor="w")
        ttk.Label(cerceve, text="Yerel denetim   /   Word · PDF · TXT · Markdown · JSON · YAML · PO").pack(anchor="w")
        bar = ttk.Frame(cerceve)
        bar.pack(fill="x", pady=14)
        ttk.Entry(bar, textvariable=self.yol, state="readonly").pack(side="left", expand=True, fill="x")
        self.tuslar = []
        for ad, fn in [("Metin ve Gemini", lambda: Editor(self)), ("Dosya", lambda: self.sec(False)), ("Klasör", lambda: self.sec(True)),
                       ("Denetle", self.basla)]:
            btn = ttk.Button(bar, text=ad, command=fn)
            btn.pack(side="left", padx=3)
            self.tuslar.append(btn)
        ttk.Checkbutton(cerceve, text="Hızlı tarama (Zemberek kapalı)", variable=self.hizli).pack(anchor="w")
        ttk.Label(cerceve, textvariable=self.durum, wraplength=660).pack(anchor="w", pady=8)
        tablo = ttk.Frame(cerceve)
        tablo.pack(fill="both", expand=True)
        self.liste = ttk.Treeview(tablo, columns=("Dosya", "Satır", "Öneri"), show="headings")
        for ad, gen in zip(self.liste["columns"], (210, 55, 445)):
            self.liste.heading(ad, text=ad)
            self.liste.column(ad, width=gen, stretch=ad != "Satır")
        kaydir = ttk.Scrollbar(tablo, command=self.liste.yview)
        kaydir.pack(side="right", fill="y")
        self.liste.configure(yscrollcommand=kaydir.set)
        self.liste.pack(fill="both", expand=True)
        self.liste.bind("<<TreeviewSelect>>", self.goster)
        self.metin = ScrolledText(cerceve, height=6, wrap="word", state="disabled")
        self.metin.pack(fill="x", pady=10)
        self.duzelt = ttk.Button(cerceve, text="Seçili yazım düzeltmesini incele",
                                 command=self.uygula, state="disabled")
        self.duzelt.pack(side="right")
        self.ac = ttk.Button(cerceve, text="Metin kopyasını düzenle", command=self.kopya, state="disabled")
        self.ac.pack(side="left")

    def kopya(self):
        if self.liste.selection():
            f = Path(self.bulgular[int(self.liste.selection()[0])].dosya)
            Editor(self, self.kaynak[f], f)


    def kapat(self):
        self.havuz.shutdown(wait=False, cancel_futures=True)
        self.root.destroy()

    def sec(self, klasor):
        yol = filedialog.askdirectory() if klasor else filedialog.askopenfilename(
            filetypes=[("Belgeler", "*.docx *.pdf *.txt *.md *.json *.yaml *.yml *.po")])
        if yol:
            self.yol.set(yol)
            self.basla()

    def basla(self):
        if not self.yol.get():
            return
        self.liste.delete(*self.liste.get_children())
        self.goster()
        for b in self.tuslar:
            b.configure(state="disabled")
        self.durum.set("Denetleniyor…")
        self.islem = self.havuz.submit(tara, self.yol.get(), self.hizli.get())
        self.root.after(80, self.bitir)

    def bitir(self):
        if not self.islem.done():
            self.root.after(80, self.bitir)
            return
        for b in self.tuslar:
            b.configure(state="normal")
        try:
            self.kaynak, self.bulgular, hatalar = self.islem.result()
        except Exception as exc:
            self.durum.set(str(exc))
            return
        for i, b in enumerate(self.bulgular):
            self.liste.insert("", "end", iid=str(i), values=(Path(b.dosya).name, b.satir, b.mesaj))
        self.durum.set(f"{len(self.kaynak)} dosya   •   {len(self.bulgular)} bulgu   •   {len(hatalar)} okuma hatası")
        if hatalar:
            messagebox.showwarning("Okunamayan dosyalar", "\n".join(hatalar[:10]))

    def goster(self, event=None):
        self.ac.configure(state="disabled")
        self.duzelt.configure(state="disabled")
        self.metin.configure(state="normal")
        self.metin.delete("1.0", "end")
        if self.liste.selection():
            b = self.bulgular[int(self.liste.selection()[0])]
            self.metin.insert("end", b.dosya + "\n" + self.kaynak[Path(b.dosya)].split("\n")[b.satir-1])
            if Path(b.dosya).suffix in BELGE | {".md"}:
                self.ac.configure(state="normal")
            if b.kural == "yazim" and Path(b.dosya).suffix not in BELGE:
                self.duzelt.configure(state="normal")
        self.metin.configure(state="disabled")

    def uygula(self):
        b = self.bulgular[int(self.liste.selection()[0])]
        f = Path(b.dosya)
        eski = self.kaynak[f]
        yeni = denetle.uygula(eski, [b])
        if messagebox.askyesno("Dosyaya kaydet", f"{f} • {b.satir}. satır\n\n{b.eski} → {b.yeni}\n\nDeğişiklik kaydedilsin mi?"):
            try:
                dis.kaydet(f, eski, yeni)
            except (OSError, ValueError) as exc:
                messagebox.showerror("Kaydedilemedi", str(exc))
            self.basla()


def main():
    root = tk.Tk()
    Pencere(root)
    root.mainloop()


if __name__ == "__main__":
    main()
