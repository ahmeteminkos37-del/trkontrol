import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
from trkontrol import dis


class Gemini(unittest.TestCase):
    def test_modlar(self):
        for mode in dis.MODLAR:
            result = [{"eski":"yada","yeni":"ya da"}, {"eski":"olmayan","yeni":"hata"}]
            data={"candidates":[{"content":{"parts":[{"text":json.dumps(result)}]}}]}
            with patch.object(dis,"_gonder",return_value=data) as g:
                self.assertEqual(dis.gemini("yada",mode,"or","demo"),result[:1])
                self.assertIn(dis.MODLAR[mode],g.call_args.args[1]["systemInstruction"]["parts"][0]["text"])
                self.assertEqual(g.call_count,1)

    def test_kota(self):
        with patch.object(dis,"_gonder") as g:
            with self.assertRaises(ValueError):
                dis.gemini("a"*12001)
            with self.assertRaises(ValueError):
                dis.gemini("metin","Çeviri")
            g.assert_not_called()


@unittest.skipUnless(__import__("sys").platform=="win32","Windows")
class Belgeler(unittest.TestCase):
    def test_karisik(self):
        from docx import Document
        from trkontrol import gui
        with TemporaryDirectory() as d:
            p=Path(d)
            doc=Document()
            doc.add_paragraph("yada")
            doc.add_table(rows=1,cols=1).cell(0,0).text="orjinal"
            doc.save(p/"a.docx")
            (p/"b.txt").write_text("yada")
            (p/"c.pdf").write_bytes(b"broken")
            kay,bs,err=gui.tara(d,True)
            self.assertEqual((len(kay),len(bs),len(err)),(2,3,1))

    def test_pdf(self):
        from trkontrol import gui
        from pypdf import PdfWriter
        from pypdf.generic import NameObject,DictionaryObject,DecodedStreamObject
        with TemporaryDirectory() as d:
            f=Path(d)/"test.pdf"
            w=PdfWriter()
            p=w.add_blank_page(width=300,height=300)
            font=DictionaryObject({NameObject("/Type"):NameObject("/Font"),NameObject("/Subtype"):NameObject("/Type1"),NameObject("/BaseFont"):NameObject("/Helvetica")})
            p[NameObject("/Resources")]=DictionaryObject({NameObject("/Font"):DictionaryObject({NameObject("/F1"):font})})
            stream=DecodedStreamObject()
            stream.set_data(b"BT /F1 12 Tf 30 100 Td (yada) Tj ET")
            p[NameObject("/Contents")]=w._add_object(stream)
            w.write(f)
            self.assertEqual(gui.tara(f,True)[1][0].yeni,"ya da")

    def test_editor(self):
        from trkontrol import gui
        root=gui.tk.Tk()
        root.withdraw()
        app=gui.Pencere(root)
        self.addCleanup(app.kapat)
        e=gui.Editor(app,"yada ve orjinal")
        e.w.withdraw()
        e.yerel()
        for _ in range(2):
            e.l.selection_set("0")
            e.uygula()
        self.assertEqual(e.metin(),"ya da ve orijinal")
        e.geri()
        self.assertEqual(e.metin(),"ya da ve orjinal")
