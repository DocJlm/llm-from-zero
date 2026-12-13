"""Inspect three pinned diagrams in native Chromium SVG documents. No server outside loopback."""
from pathlib import Path
from importlib import import_module
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import hashlib
import json
import math
import re
import sys
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REPO = 'datawhalechina/all-in-rag'
COMMIT = '583a61b09869bc3afc4552289171f6ec188f2c76'
NAME = 'rag-svg-20261213'
WORK = ROOT / '.references/rag-figures-20261213'
SOURCE = ROOT / '.references' / REPO
PATHS = ['docs/chapter1/images/1_1_1.svg', 'docs/chapter1/images/1_1_3.svg', 'docs/chapter9/images/9_1_1.svg']


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def acquire():
    manifest = json.loads((HERE.parent/'manifests/datawhalechina--all-in-rag.json').read_bytes())
    assert manifest['repository'] == REPO and manifest['commit'] == COMMIT
    rows = {r['path']:r for r in manifest['files']}
    data, inputs = {}, []
    for path in PATHS:
        meta = rows[path]
        raw = (SOURCE/path).read_bytes()
        blob = hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
        assert meta['sha256'] == sha(raw) and meta['blob_sha'] == blob and meta['bytes'] == len(raw)
        assert not re.search(rb'(?i)<script|<iframe|<object|<!entity|javascript:|\son\w+=', raw)
        doc = ET.fromstring(raw)
        for el in doc.iter():
            for k, v in el.items():
                if k.rsplit('}',1)[-1] in ('src','href'):
                    assert v.startswith(('#','data:image/'))
        name = Path(path).stem
        data['/'+name+'.svg'] = raw
        width, height = [math.ceil(float(doc.get(axis).removesuffix('px'))) for axis in ('width','height')]
        inputs.append(dict(name=name, path=path, width=width, height=height, blob=blob, sha256=sha(raw),
                           identical=[p for p,r in rows.items() if p != path and r['blob_sha'] == blob]))
    return data,inputs


def render(cli):
    WORK.mkdir(exist_ok=True)
    payload, inputs = acquire()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == '/blank':
                self.send_response(200)
                self.send_header('Content-Type','text/html')
                self.end_headers()
                self.wfile.write(b'<!doctype html><body></body>')
                return
            if self.path == '/favicon.ico':
                self.send_response(204)
                self.end_headers()
                return
            if self.path not in payload:
                return self.send_error(404)
            body = payload[self.path]
            self.send_response(200)
            self.send_header('Content-Type','image/svg+xml')
            self.send_header('Content-Length',str(len(body)))
            self.send_header('Content-Security-Policy',"default-src 'none'; style-src 'unsafe-inline'; img-src data:; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(body)

    sys.path.insert(0,str(HERE.parent/'first-edition-review'))
    script = HERE / (NAME+'.js')
    with ThreadingHTTPServer(('127.0.0.1',0),Handler) as server:
        runner = WORK / 'inspect.js'
        config = dict(base=f'http://127.0.0.1:{server.server_port}/',dir=WORK.as_posix(),inputs=inputs)
        runner.write_text(script.read_text('utf8').replace('__CONFIG__',json.dumps(config)),encoding='utf8')
        worker = Thread(target=server.serve_forever,daemon=True)
        worker.start()
        try:
            result = import_module('kimi-sparse').exercise(cli,runner)
        finally:
            server.shutdown()
            worker.join()
    assert result['seen'] == [p[1:] for p in payload]
    out = dict(commit=COMMIT, repository=REPO, script=sha(script.read_bytes()), errors=result['errors'], files=[])
    for record, visit in zip(inputs,result['visits'],strict=True):
        assert record['name'] == visit['name']
        name = visit['name']
        (WORK/(name+'.json')).write_text(json.dumps(visit,ensure_ascii=False,indent=2),encoding='utf8')
        resources = visit['resources']
        labels = visit['labels']
        source = ET.fromstring(payload['/'+name+'.svg'])
        if name == '1_1_1':
            gifs = []
            import base64
            import io
            from PIL import Image
            media = [(n,v) for n in source.iter() for k,v in n.items()
                     if k.endswith('href') and v.startswith('data:image/gif;')]
            for (node,src),frames in zip(media,visit['motion'],strict=True):
                raw = base64.b64decode(src.split(',')[1])
                with Image.open(io.BytesIO(raw)) as im:
                    assert len(frames) == im.n_frames
                    ms = []
                    for j,(num,width,height,duration) in enumerate(frames):
                        im.seek(j)
                        assert j == num and im.size == (width,height)
                        assert duration == im.info['duration']*1000
                        ms.append(im.info['duration'])
                    gifs.append(dict(frames=len(frames),sha256=sha(raw),ms=sum(ms),size=im.size,
                                     origin=[node.get('x'),node.get('y')]))
            assert len(gifs) == 3
            record['gifs'] = gifs
        expected = [''.join(el.itertext()).strip() for el in source.iter() if el.tag.endswith('}foreignObject')]
        assert expected == [l['text'] for l in labels]
        assert len(expected) == visit['counts']['foreignObject'] and all(min(l['rect'][2:])>0 for l in labels)
        out['files'].append(dict(**record,counts=visit['counts'],decoded=sum(r['decoded'] for r in resources),
                                 with_area=sum(bool(r.get('visibleBox')) for r in resources),
                                 text_digest=sha(json.dumps(expected,ensure_ascii=False).encode()),
                                 screenshot=sha((WORK/(name+'.png')).read_bytes())))
    print(out)
    assert not result['errors'] and len(inputs) == 3
    (HERE.parent/'manifests'/(NAME+'.json')).write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')


if __name__ == '__main__':
    render(sys.argv[1])
