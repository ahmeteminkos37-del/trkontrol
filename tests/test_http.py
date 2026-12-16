"""İki istemcinin HTTP gönderimini yalnızca yerel sunucuda sınar."""
import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from trkontrol import dis, denetle, ayar


class Servis(unittest.TestCase):
    def test_http(self):
        gelen = []

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                gelen.append((self.path, self.headers, json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b'{"candidates":[{"content":{"parts":[{"text":"[]"}]}}]}')

        with HTTPServer(("127.0.0.1", 0), Handler) as http, TemporaryDirectory() as d:
            worker = Thread(target=http.serve_forever, daemon=True)
            worker.start()
            gercek = dis._gonder
            def yerel(url, veri, headers):
                return gercek(f"http://127.0.0.1:{http.server_port}/" + url.split("/",3)[3], veri, headers)
            olay = Path(d)/"event.json"
            olay.write_text('{"pull_request":{"number":3,"head":{"sha":"abc"}}}')
            try:
                with patch.object(dis, "os", environ=dict( GITHUB_EVENT_PATH=str(olay), GITHUB_REPOSITORY="a/b",
                                GITHUB_TOKEN="demo", GEMINI_API_KEY="ornek")), patch.object(dis, "_gonder", yerel):
                    self.assertEqual(dis.gemini("abc"), [])
                    bs = denetle.denetle("a.md","yada",".md",ayar.yukle(),yazim=False)
                    self.assertEqual(dis.pr_yorumla(bs,lambda _:["yada"],yerel),1)
                    def red(*args):
                        raise HTTPError("test",403,"izin yok",{},None)
                    with self.assertRaises(ValueError):
                        dis.pr_yorumla(bs,lambda _:["yada"],red)
            finally:
                http.shutdown()
                worker.join()
        self.assertEqual(gelen[0][0],"/v1beta/models/gemini-3.8-flash:generateContent")
        self.assertEqual(gelen[0][1]["x-goog-api-key"],"ornek")
        self.assertEqual(gelen[1][0],"/repos/a/b/pulls/3/comments")
        self.assertEqual(gelen[1][1]["authorization"],"Bearer demo")
        self.assertIn("ya da",gelen[1][2]["body"])
