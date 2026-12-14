"""Compare native SVG with its image embedding and enumerate the nested animation streams."""
import base64
from collections import Counter
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from importlib import import_module
from io import BytesIO
import json
from pathlib import Path
import sys
from threading import Thread
from xml.etree import ElementTree as ET

from PIL import Image,ImageChops,ImageDraw
import systems_detached_media as cache
import systems_media_evidence as media

D = media.D
sys.path.insert(0,str(D.parent/'first-edition-review'))
WORK = cache.cache_root()/'previews'/'rag-native-figures-20261214'
NAME = Path(__file__).stem
FIGURES = [dict(id=2104,width=1319,height=742),dict(id=2106,width=591,height=363)]


def frames(data,number):
    with Image.open(BytesIO(data)) as im:
        t = []
        hashes = []
        if im.n_frames>1:
            grid = Image.new('RGB',(10*112,((im.n_frames+9)//10)*119),'#eeeeee')
            draw = ImageDraw.Draw(grid)
        for i in range(im.n_frames):
            im.seek(i)
            t.append(im.info.get('duration',0))
            rgba = im.convert('RGBA')
            hashes.append(media.digest(rgba.tobytes()))
            if im.n_frames>1:
                rgba.thumbnail((108,100),Image.Resampling.LANCZOS)
                x,y = (i%10)*112,(i//10)*119
                grid.paste(rgba,(x+(112-rgba.width)//2,y+(100-rgba.height)//2),rgba)
                draw.text((x+41,y+99),str(i),fill='black')
        if im.n_frames>1:
            grid.save(WORK/f'grid-{number}.png')
        return dict(number=number,format=im.format,size=im.size,sha256=media.digest(data),frames=im.n_frames,
                    milliseconds=sum(t),delays=Counter(t),unique=len(set(hashes)),
                    order=media.digest(json.dumps(hashes).encode()))


def render(cli,files):
    class Figure(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path not in files:
                self.send_error(404)
                return
            kind,body = files[self.path]
            self.send_response(200)
            self.send_header('Content-Type',kind+'; charset=utf-8')
            self.send_header('Content-Security-Policy',"default-src 'none'; img-src 'self' data:; style-src 'unsafe-inline'")
            self.send_header('Content-Length',str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        def log_message(self,*args):
            pass
    js = Path(__file__).with_suffix('.js')
    runner = WORK/'view.js'
    with ThreadingHTTPServer(('127.0.0.1',0),Figure) as server:
        addr = f'http://127.0.0.1:{server.server_port}'
        config = dict(base=addr,work=WORK.as_posix(),figures=FIGURES)
        runner.write_text(js.read_text('utf8').replace('__CONFIG__',json.dumps(config)),'utf8')
        t = Thread(target=server.serve_forever,daemon=True)
        t.start()
        try:
            outcome = import_module('kimi-sparse').exercise(cli,runner)
        finally:
            server.shutdown()
            t.join()
    assert outcome['errors']==[]
    return outcome


def run(cli):
    WORK.mkdir(exist_ok=True)
    corpus = media.Corpus()
    reports = {}
    files = {}
    for config in FIGURES:
        i = config['id']
        r = corpus.media[i]
        row = media.rows(D/r['ledger'])[r['ledger_line']-1]
        assert row['status']==r['reading_status']=='partial' and row['path']==r['path']
        raw = media.verified(r)
        assert media.digest(raw)==row['sha256']
        root = ET.fromstring(raw)
        assert not any(el.tag.lower().endswith('script') for el in root.iter())
        embedded = [n.attrib['{http://www.w3.org/1999/xlink}href'] for n in root.iter() if n.tag.endswith('}image')]
        assert all(s.startswith(('data:image/png;base64,','data:image/gif;base64,')) for s in embedded)
        decoded = [frames(base64.b64decode(src.split(',',1)[1]),j) for j,src in enumerate(embedded,1)]
        labels = [''.join(n.itertext()).strip() for n in root.iter() if n.tag.endswith('}foreignObject')]
        print(i,len(decoded),[(s['number'],s['frames'],s['milliseconds']) for s in decoded if s['frames']>1])
        reports[i] = dict(source=r['path'],commit=r['commit'],sha256=media.digest(raw),git=r['blob_sha'],
                          previous=r['ledger'],line=r['ledger_line'],labels=labels,embedded=decoded)
        files[f'/{i}/native']=('image/svg+xml',raw)
        files[f'/{i}/img']=('text/html',f'<!doctype html><meta charset=utf-8><style>body{{margin:0}}</style><img src="/{i}/native">'.encode())
    outcome = render(cli,files)
    for trial in outcome['result']:
        i = trial['id']
        print(i,trial['mode'],trial['bounds'],trial['images'],len(trial['labels']),trial['animations'])
        assert trial['bounds']==[0,0,*trial['viewport']]
        if trial['mode']=='native':
            assert trial['images']==len(reports[i]['embedded'])
            assert [''.join(x['text'].split()) for x in trial['labels']]==[''.join(t.split()) for t in reports[i]['labels']]
        shots = [WORK/f for f in trial['snapshots']]
        a,b = [Image.open(f).convert('RGB') for f in shots]
        delta = ImageChops.difference(a,b)
        trial['changed_bounds'] = delta.getbbox()
        trial['changed_pixels'] = sum(any(c) for c in delta.getdata())
        trial['snapshots'] = {f.name:media.digest(f.read_bytes()) for f in shots}
        print('different',trial['changed_pixels'])
    result = dict(figures=reports,browser=outcome,previous_status_preserved=True,scope='two local render modes',
                  sources={p.name:media.digest(p.read_bytes()) for p in (
                      Path(__file__),Path(__file__).with_suffix('.js'),media.TABLE,Path(media.__file__))})
    (media.MAN/(NAME+'.json')).write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())


def verify():
    record = media.read(media.MAN/(NAME+'.json'))
    assert record['previous_status_preserved'] and not record['browser']['errors']
    assert record['sources']=={p.name:media.digest(p.read_bytes()) for p in (
        Path(__file__),Path(__file__).with_suffix('.js'),media.TABLE,Path(media.__file__))}
    trials = record['browser']['result']
    assert [(row['id'],row['mode']) for row in trials]==[(i,k) for i in (2104,2106) for k in ('native','img')]
    corpus = media.Corpus()
    for i,size,total in [(2104,21,17),(2106,8,7)]:
        row = record['figures'][str(i)]
        src = media.verified(corpus.media[i])
        assert media.digest(src)==row['sha256']
        refs = [n.attrib['{http://www.w3.org/1999/xlink}href'] for n in ET.fromstring(src).iter()
                if n.tag.endswith('}image')]
        assert len(refs)==size and len(row['labels'])==total
        for entry,ref in zip(row['embedded'],refs,strict=True):
            assert media.digest(base64.b64decode(ref.split(',',1)[1]))==entry['sha256']
        assert [(v['frames'],v['milliseconds'],v['unique']) for v in row['embedded'] if v['frames']>1]==(
            [(120,4010,80),(50,1660,50),(130,4330,89)] if i==2104 else [])
        for sample in (s for s in trials if s['id']==i):
            assert len(sample['snapshots'])==2 and (sample['changed_pixels']>0)==(i==2104)
            if sample['mode']=='native':
                assert len(sample['labels'])==total and sample['images']==size
            for name,expected in sample['snapshots'].items():
                assert media.digest((WORK/name).read_bytes())==expected
    print('Local receipts and source objects matched')


if __name__=='__main__':
    with cache.detached():
        if len(sys.argv)>1:
            run(sys.argv[1])
        verify()
