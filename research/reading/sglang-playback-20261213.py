"""Observe actual looping playback of the two original, opaque, animated GIFs."""
from collections import defaultdict
from pathlib import Path
from importlib import import_module
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from threading import Thread
from PIL import Image
from hashlib import sha256
import json
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = ROOT/'.references/sglang-routes-20261213'
MANIFEST = HERE.parent/'manifests/datawhalechina--zero-to-sglang.json'
sys.path.insert(0,str(HERE.parent/'first-edition-review'))


def digest(data):
    return sha256(data).hexdigest()


def exercise(work,cli):
    work.mkdir(parents=True,exist_ok=False)
    manifest=json.loads(MANIFEST.read_bytes())
    assert manifest['commit']=='d8f92c94c82e143606df316b85484370abe7502e'
    clips, expected, payloads=[], {}, {}
    for item in manifest['files']:
        if not item['path'].endswith('.gif'):
            continue
        path=ROOT/'.references'/manifest['repository']/item['path']
        name=path.stem
        payloads['/'+path.name]=path.read_bytes()
        assert digest(payloads['/'+path.name])==item['sha256']
        payloads['/'+name]=('<!doctype html><meta charset="utf-8"><title>review</title>'
          '<body style="margin:0;overflow:hidden"><img style="display:block" alt="" src="/'+path.name+'"></body>').encode()
        frames=[]
        with Image.open(path) as im:
            assert im.info['loop']==0 and im.format=='GIF'
            for i in range(im.n_frames):
                im.seek(i)
                assert im.convert('RGBA').getextrema()[-1]==(255,255)
                frames.append((im.info['duration'],digest(im.convert('RGB').tobytes())))
            clips.append(dict(name=name,width=im.width,height=im.height,period=sum(m for m,h in frames),
                              rounds=2 if im.n_frames==12 else 3))
        expected[name]=frames
    assert len(clips)==2

    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):
            pass

        def do_GET(self):
            if self.path=='/favicon.ico':
                self.send_response(204)
                self.end_headers()
                return
            if self.path not in payloads:
                return self.send_error(404)
            data=payloads[self.path]
            self.send_response(200)
            self.send_header('Content-Type','image/gif' if self.path.endswith('.gif') else 'text/html')
            self.send_header('Content-Length',str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    js=HERE/'sglang-playback-20261213.js'
    with ThreadingHTTPServer(('127.0.0.1',0),Handler) as server:
        task=dict(base=f'http://127.0.0.1:{server.server_port}/',dir=work.as_posix(),clips=clips)
        file=work/'run.js'
        file.write_text(js.read_text('utf8').replace('__CONFIG__',json.dumps(task)),encoding='utf8')
        worker=Thread(target=server.serve_forever,daemon=True)
        worker.start()
        try:
            session=import_module('kimi-sparse').exercise(cli,file)
        finally:
            server.shutdown()
            worker.join()
    assert not session['errors']
    (work/'session.json').write_text(json.dumps(session),encoding='utf8')
    results=[]
    for run,cfg in zip(session['runs'],clips,strict=True):
        name=run['name']
        assert cfg['name']==name
        frames=expected[name]
        by_image=defaultdict(list)
        for i,(_,h) in enumerate(frames):
            by_image[h].append(i)
        observed=set()
        previous=None
        sequence=[]
        for fn,start,end in run['sample']:
            assert Path(fn).name==fn and fn.startswith(name+'-')
            with Image.open(work/fn) as image:
                assert image.size==(cfg['width'],cfg['height'])
                h=digest(image.convert('RGB').tobytes())
                assert h in by_image, (name,fn)
            observed.add(h)
            if h!=previous:
                sequence.append((by_image[h][0],start,fn))
                previous=h
        assert len(observed)>1
        missed=sorted(i for h,indices in by_image.items() if h not in observed for i in indices)
        (work/(name+'-sequence.json')).write_text(json.dumps(sequence),encoding='utf8')
        results.append(dict(**cfg,frames=len(frames),unique_rgb=len(by_image),
                             unique_matched=len(observed),unmatched_indices=missed,
                             samples=len(run['sample']),duration_ms=run['sample'][-1][2],
                             frame_table=digest(json.dumps(frames).encode()),
                             changes=len(sequence)-1,sequence_sha256=digest(json.dumps(sequence).encode())))
    print(results)
    report=dict(commit=manifest['commit'],source=digest(MANIFEST.read_bytes()),player=digest(js.read_bytes()),
                checker=digest(Path(__file__).read_bytes()),results=results,network='loopback')
    (work/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')


if __name__=='__main__':
    assert __debug__ and Path(sys.argv[1]).name==sys.argv[1] and sys.argv[1].startswith('take-')
    exercise(CACHE/sys.argv[1],sys.argv[2])
