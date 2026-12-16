"""Windows başlatıcısı ve paket içi çevrimdışı doğrulama."""
import sys
import traceback
from pathlib import Path
from tempfile import TemporaryDirectory


def dogrula():
    from trkontrol import gui
    root = gui.tk.Tk()
    root.withdraw()
    app = gui.Pencere(root)
    root.update()
    with TemporaryDirectory() as d:
        f = Path(d) / "örnek.md"
        f.write_text("Bu biçimlendirmenizi foksiyonun içine koyun. Geldinmi?", "utf8")
        _, bs, hatalar = gui.tara(f, False)
        if hatalar or not {"fonksiyonun", "Geldin mi"} <= {b.yeni for b in bs}:
            raise RuntimeError(str((bs, hatalar)))
        from docx import Document
        from pypdf import PdfReader
        doc = Document()
        doc.add_paragraph("yada")
        doc.save(Path(d)/"a.docx")
        if not gui.tara(d, True)[1]:
            raise RuntimeError("Belge testi")
        editor=gui.Editor(app,"yada")
        editor.yerel()
        editor.l.selection_set("0")
        editor.uygula()
        if editor.metin() != "ya da":
            raise RuntimeError("Editör testi")
    app.kapat()


if __name__ == "__main__":
    if sys.argv[1:] == ["--oz-test"]:
        try:
            dogrula()
        except Exception:
            Path("oz-test.log").write_text(traceback.format_exc(), "utf8")
            sys.exit(1)
        Path("oz-test.log").write_text("OK: Tk, Zemberek, Word, PDF modülü, editör, soru eki", "utf8")
    else:
        from trkontrol.gui import main
        main()
