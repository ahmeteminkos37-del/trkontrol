"""Masaüstü belge okuma ve karşılaştırmalı metin düzenleme."""
from pathlib import Path
import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from tkinter.scrolledtext import ScrolledText
from . import dis, denetle, ayar, oku

BELGE = {".pdf", ".docx", ".txt"}


def oku_belge(f):
    if f.suffix.lower() == ".docx":
        from docx import Document
        from docx.table import Table
        satir = []
        for blok in Document(f).iter_inner_content():
            if isinstance(blok, Table):
                satir.extend(" | ".join(c.text for c in r.cells) for r in blok.rows)
            else:
                satir.append(blok.text)
        s = "\n".join(satir)
    elif f.suffix.lower() == ".pdf":
        from pypdf import PdfReader
        s = "\n\n".join(p.extract_text() or "" for p in PdfReader(f).pages)
    else:
        return f.read_bytes().decode("utf8")
    if not s.strip():
        raise ValueError("Metin çıkarılamadı. Taranmış belgeler için OCR gerekir.")
    return s


class Editor:
    def __init__(self, app, metin="", dosya=None):
        self.app, self.dosya = app, dosya
        w = self.w = tk.Toplevel(app.root)
        w.title("trkontrol   /   Metin atölyesi")
        w.geometry("990x760")
        w.minsize(770, 590)
        self.mod = tk.StringVar(value="Anlatım")
        self.key = tk.StringVar(value=getattr(app, "anahtar", os.getenv("GEMINI_API_KEY","")))
        self.ozet = tk.StringVar(value="Metninizi yapıştırın veya bir belge açın.")
        bar = ttk.Frame(w, padding=10)
        bar.pack(fill="x")
        for ad, fn in [("Belge aç",self.ac),("Kopyala",self.kopyala),("Farklı kaydet",self.kaydet),("Geri al",self.geri)]:
            ttk.Button(bar,text=ad,command=fn).pack(side="left",padx=3)
        ttk.Button(bar,text="Yerel denetle",command=self.yerel).pack(side="right")
        def alan(ad, h):
            ttk.Label(w,text=ad,foreground="#006b63").pack(anchor="w",padx=14)
            t = ScrolledText(w,height=h,wrap="word",undo=True,font=("Segoe UI",11),padx=8,pady=5)
            t.pack(fill="both",expand=True,padx=14,pady=4)
            return t
        self.kaynak = alan("Kaynak metin  •  Yalnızca çeviri modunda gönderilir", 2)
        self.t = alan("Düzenlenecek Türkçe metin", 6)
        self.t.insert("1.0",metin)
        self.t.edit_reset()
        self.t.tag_configure("bul",background="#ffe3ab")
        bar = ttk.Frame(w,padding=10)
        bar.pack(fill="x")
        ttk.Combobox(bar,textvariable=self.mod,values=list(dis.MODLAR),state="readonly",width=18).pack(side="left")
        ttk.Label(bar,text="  Gemini API anahtarı  ").pack(side="left")
        ttk.Entry(bar,textvariable=self.key,show="•").pack(side="left",expand=True,fill="x")
        self.ai = ttk.Button(bar,text="Gemini 3.8 Flash ile incele",command=self.gonder)
        self.ai.pack(side="left",padx=6)
        ttk.Label(w,textvariable=self.ozet,wraplength=740).pack(anchor="w",padx=14)
        self.l = ttk.Treeview(w,columns=("Önce","Sonra"),show="headings",height=5)
        for ad in self.l["columns"]:
            self.l.heading(ad,text=ad)
        self.l.pack(fill="both",expand=True,padx=14,pady=5)
        self.l.bind("<<TreeviewSelect>>",self.sec)
        self.detay = ScrolledText(w,height=4,wrap="word",state="disabled")
        self.detay.pack(fill="x",padx=14)
        ttk.Button(w,text="Seçili öneriyi metne uygula",command=self.uygula).pack(anchor="e",padx=14,pady=8)
        self.t.focus_set()

    def metin(self):
        return self.t.get("1.0","end-1c")

    def ac(self):
        f = filedialog.askopenfilename(parent=self.w,filetypes=[("Belgeler","*.docx *.pdf *.txt *.md")])
        if f:
            try:
                Editor(self.app,oku_belge(Path(f)),Path(f))
            except Exception as e:
                messagebox.showerror("Belge okunamadı",str(e),parent=self.w)

    def geri(self):
        try:
            self.t.edit_undo()
        except tk.TclError:
            pass

    def kopyala(self):
        self.w.clipboard_clear()
        self.w.clipboard_append(self.metin())
        self.ozet.set("Metin panoya kopyalandı.")

    def kaydet(self):
        f = filedialog.asksaveasfilename(parent=self.w,defaultextension=".txt",filetypes=[("Metin","*.txt"),("Yeni Word belgesi","*.docx")])
        if not f:
            return
        try:
            p = Path(f)
            if self.dosya and p.resolve()==self.dosya.resolve():
                raise ValueError("Kaynak belgeyi korumak için yeni bir ad seçin.")
            if p.suffix.lower()==".docx":
                from docx import Document
                d=Document()
                for satir in self.metin().splitlines():
                    d.add_paragraph(satir)
                with p.open("xb") as fp:
                    d.save(fp)
            elif p.suffix.lower()==".txt":
                with p.open("x",encoding="utf8") as fp:
                    fp.write(self.metin())
            else:
                raise ValueError("Yeni .txt veya .docx dosyası seçin.")
            self.ozet.set("Kaydedildi • "+f)
        except Exception as e:
            messagebox.showerror("Yeni dosya adı seçin",str(e),parent=self.w)

    def yerel(self):
        s=self.metin()
        try:
            bs=denetle.denetle("metin",s,".md",ayar.yukle(),yazim=False)
            self.liste(s,[(b.bas,b.eski,b.yeni,b.mesaj) for b in bs])
        except Exception as e:
            self.ozet.set(str(e))

    def gonder(self):
        s=self.metin()
        src=self.kaynak.get("1.0","end-1c") if self.mod.get()=="Çeviri" else ""
        if not self.key.get().strip():
            self.ozet.set("Google AI Studio anahtarını girin. Yalnızca bu oturumda tutulur.")
            return
        if not messagebox.askyesno("Tek Gemini isteği",f"{len(s)+len(src)} karakter Google’a gönderilecek. Ücret doğabilir. Ücretsiz katmanda veriler ürün geliştirmede kullanılabilir. Gizli içerik göndermeyin. Devam edilsin mi?",parent=self.w):
            return
        self.app.anahtar=self.key.get().strip()
        self.ai.configure(state="disabled")
        self.ozet.set("Gemini yanıtı bekleniyor…")
        islem=self.app.havuz.submit(dis.gemini,s,self.mod.get(),src,self.app.anahtar)
        def al():
            if not islem.done():
                self.w.after(150,al)
                return
            self.ai.configure(state="normal")
            try:
                if s!=self.metin():
                    raise ValueError("Metin değişti. Eski öneriler uygulanmadı.")
                aralik=list(oku.parcalar(s,".md"))
                sonuc=[]
                for o in islem.result():
                    i=s.index(o["eski"])
                    if any(a<=i and i+len(o["eski"])<=b for a,b in aralik):
                        sonuc.append((i,o["eski"],o["yeni"],str(o.get("neden",""))))
                self.liste(s,sonuc)
            except Exception as e:
                self.ozet.set(f"Gemini • {e}")
        al()

    def liste(self,s,rows):
        self.s,self.rows=s,rows
        self.l.delete(*self.l.get_children())
        self.t.tag_remove("bul","1.0","end")
        self.detay.configure(state="normal")
        self.detay.delete("1.0","end")
        self.detay.configure(state="disabled")
        for i,(_,a,b,_) in enumerate(rows):
            self.l.insert("","end",iid=str(i),values=(a,b))
        self.ozet.set(f"{len(rows)} uygulanabilir öneri • Ayrıntı için satırı seçin.")

    def sec(self,event=None):
        if not self.l.selection():
            return
        i,a,b,n=self.rows[int(self.l.selection()[0])]
        self.t.tag_remove("bul","1.0","end")
        self.t.tag_add("bul",f"1.0+{i}c",f"1.0+{i+len(a)}c")
        self.t.see(f"1.0+{i}c")
        self.detay.configure(state="normal")
        self.detay.delete("1.0","end")
        self.detay.insert("end",f"− {a}\n+ {b}\n{n}")
        self.detay.configure(state="disabled")

    def uygula(self):
        if not self.l.selection():
            return
        if self.s!=self.metin():
            self.ozet.set("Metin değişti. Yeniden denetleyin.")
            return
        i,a,b,_=self.rows[int(self.l.selection()[0])]
        self.t.edit_separator()
        self.t.replace(f"1.0+{i}c",f"1.0+{i+len(a)}c",b)
        self.t.edit_separator()
        self.liste(self.metin(),[(j+(len(b)-len(a) if j>=i+len(a) else 0),x,y,n)
            for j,x,y,n in self.rows if j+len(x)<=i or j>=i+len(a)])
