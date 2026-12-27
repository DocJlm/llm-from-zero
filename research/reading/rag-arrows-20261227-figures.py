"""Inspect unmodified RAG figures locally via Playwright CLI. No external page assets."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import import_module
from io import BytesIO
from pathlib import Path
from threading import Thread
import json
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"first-edition-review"))
from xml.etree.ElementTree import fromstring

from PIL import Image
from part17_reader_zip import ROOT, read, digest, write

SELF = Path(__file__).resolve()
SRC = import_module("datawhale-sites-20261227")
CLI = import_module("kimi-sparse")
PIN = "583a61b09869bc3afc4552289171f6ec188f2c76"


def check(folder, cli):
    from base64 import b64decode
    lines = SELF.with_name("systems-media-context-coverage.jsonl").read_text("utf-8-sig").splitlines()
    doc = SRC.files()["all-in-rag"]
    assets, details = {}, {}
    for line in [2104,2106,2159,2163]:
        row = json.loads(lines[line-1])
        assert row["commit"] == doc["commit"] == PIN and row["reading_status"]=="partial"
        path = row["path"]
        record, = [f for f in doc["files"] if f["path"]==path]
        raw = SRC.load(doc,record)
        assert SRC.sha(raw) == row["sha256"]
        info = dict(path=path, sha256=SRC.sha(raw), line=line)
        if path.endswith(".svg"):
            svg = fromstring(raw)
            assert not any(n.tag.endswith("}script") for n in svg.iter())
            assets["/"+str(line)] = "image/svg+xml", raw
            info["images"] = []
            for el in svg.iter():
                if not el.tag.endswith("}image"):
                    continue
                ref, = [v for k,v in el.attrib.items() if k.endswith("href")]
                assert ref.startswith("data:image/")
                body = b64decode(ref.split(",",1)[1])
                with Image.open(BytesIO(body)) as picture:
                    meta = dict(format=picture.format, width=picture.width, height=picture.height,
                                frames=picture.n_frames, sha256=SRC.sha(body))
                    if picture.n_frames > 1:
                        hashes = set()
                        meta["ms"] = 0
                        for frame in range(picture.n_frames):
                            picture.seek(frame)
                            hashes.add(SRC.sha(picture.convert("RGBA").tobytes()))
                            meta["ms"] += picture.info["duration"]
                        meta["distinctRGBA"] = len(hashes)
                    info["images"].append(meta)
        else:
            assert path.endswith(".webp")
            assets["/"+str(line)] = "image/webp", raw
        details[str(line)] = info

    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):
            pass
        def do_GET(self):
            if self.path == "/favicon.ico":
                self.send_response(204)
                self.end_headers()
                return
            if self.path not in assets:
                return self.send_error(404)
            typ, body = assets[self.path]
            self.send_response(200)
            self.send_header("Content-Type", typ)
            self.send_header("Content-Length",str(len(body)))
            self.send_header("Content-Security-Policy", "default-src 'none'; img-src 'self' data:; style-src 'unsafe-inline'")
            self.end_headers()
            self.wfile.write(body)

    with ThreadingHTTPServer(("127.0.0.1",0),Handler) as srv:
        thread = Thread(target=srv.serve_forever, daemon=True)
        thread.start()
        try:
            cfg = dict(base="http://127.0.0.1:"+str(srv.server_port), folder=folder.as_posix())
            template = SELF.with_suffix(".js")
            js = folder/"figures.js"
            js.write_text(template.read_text("utf8").replace("__CONFIG__",json.dumps(cfg)), "utf8")
            observed = CLI.exercise(str(cli), js)
        finally:
            srv.shutdown()
            thread.join()
    assert not observed["outside"]
    for key, expected in [("2104",17),("2106",7),("2163",0),("2159",0)]:
        visit = observed["views"][key]
        assert len(visit["labels"]) == expected and not visit["hidden"]
        if key=="2163":
            assert visit["captions"]==1412
        info = details[key]
        item = folder/("rag-"+key+".png")
        assert item.is_file()
        info.update(visit, capture=digest(item))
    return dict(commit=PIN, observed=details, driver=digest(SELF), browser=digest(template))


if __name__=="__main__":
    if not __debug__: raise RuntimeError("Enable assertions")
    work = Path(sys.argv[1]).resolve(strict=True)
    result = check(work, Path(sys.argv[2]).resolve(strict=True))
    out = work/"rag-figures.json"
    write(out,result)
    print([(n,len(v["labels"]),v["captions"]) for n,v in result["observed"].items()])
