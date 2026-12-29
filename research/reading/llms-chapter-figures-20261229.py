"""Map the chapter 4 and 5 repository WebPs to their actual embedding cells."""
from argparse import ArgumentParser
from hashlib import sha1,sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from concurrent.futures import ThreadPoolExecutor
import json
import os
import re
import time
from io import BytesIO

HERE=Path(__file__).resolve()
ROOT=HERE.parents[2]
MAN=ROOT/'research/manifests'
OUT=MAN/(HERE.stem+'.json')
REPO='datawhalechina/llms-from-scratch-cn'
PIN='0c6bdb805bfc7b5bd5f23b641daf81d126e16c25'
PREV=MAN/'greedy-rounding-20261229.json'


def sha(data):
    return sha256(data).hexdigest()


def blob(data):
    return sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()


def review(work,fetch):
    book=json.loads((MAN/'datawhalechina--llms-from-scratch-cn.json').read_bytes())
    prev=json.loads(PREV.read_bytes())
    assert book['commit']==prev['commit']==PIN and book['repository']==REPO
    listed={x['path']:x for x in book['files']}
    images={k:v for k,v in listed.items() if k.lower().endswith('.webp')}
    assert len(images)==20
    used={}
    notebooks={}
    for ch in ['ch04','ch05']:
        name=f'Codes/{ch}/01_main-chapter-code/{ch}.ipynb'
        raw=(ROOT/'.references'/REPO/name).read_bytes()
        assert len(raw)==listed[name]['bytes'] and blob(raw)==listed[name]['blob_sha']
        cells=json.loads(raw)['cells']
        notebooks[ch]=dict(path=name,sha256=sha(raw),cells=len(cells))
        for i,c in enumerate(cells):
            for rel in re.findall(r'src="((?:figures|images)/[^"]+\.webp)"',''.join(c['source'])):
                path=name.rsplit('/',1)[0]+'/'+rel
                assert path in images and path not in used and c['cell_type']=='markdown'
                used[path]=i
    assert [k.rsplit('/',1)[1] for k in images if k not in used]==['use-gpt.webp']
    def one(key):
        meta=images[key]
        if fetch:
            from PIL import Image
            url=f'https://raw.githubusercontent.com/{REPO}/{PIN}/{key}'
            with urlopen(url,timeout=30) as req:
                assert req.status==200
                raw=req.read(meta['bytes']+1)
            assert len(raw)==meta['bytes'] and blob(raw)==meta['blob_sha']
            with Image.open(BytesIO(raw)) as pic:
                assert pic.format=='WEBP' and getattr(pic,'n_frames',1)==1
                pic.load()
                dimensions=list(pic.size)
            fingerprint=sha(raw)
            (work/Path(key).name).write_bytes(raw)
        else:
            item=json.loads(OUT.read_bytes())['images'][key]
            dimensions,fingerprint=item['size'],item['sha256']
        if key in prev['inputs']:
            assert prev['inputs'][key]['sha256']==fingerprint
        return dict(cell=used.get(key),bytes=meta['bytes'],git=meta['blob_sha'],sha256=fingerprint,size=dimensions,
                    prior=key in prev['inputs'])
    with ThreadPoolExecutor(max_workers=3) as workers:
        result=dict(zip(images,workers.map(one,images),strict=True))
    assert sum(r['prior'] for r in result.values())==3
    return dict(commit=PIN,notebooks=notebooks,images=result,program=sha(HERE.read_bytes()),prior=sha(PREV.read_bytes()),
                ranUpstream=False,additionalTutorials=0)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    cli=ArgumentParser()
    cli.add_argument('--fetch',action='store_true')
    cli.add_argument('--record',action='store_true')
    cli.add_argument('--hold',action='store_true')
    opts=cli.parse_args()
    if opts.hold or opts.record:
        assert opts.fetch
    folder=Path(os.environ['LOCALAPPDATA'])/'llm-from-zero'
    with TemporaryDirectory(dir=folder,prefix='chapter-webp-') as directory:
        print(Path(directory).name,flush=True)
        data=review(Path(directory),opts.fetch)
        print([(Path(n).name,r['cell'],r['size']) for n,r in data['images'].items()],flush=True)
        if opts.hold:
            for _ in range(600):
                if (Path(directory)/'done').exists():break
                time.sleep(1)
    assert not Path(directory).exists()
    if opts.record:
        assert not OUT.exists()
        OUT.write_bytes((json.dumps(data,indent=2,ensure_ascii=False)+'\n').encode())
    assert data==json.loads(OUT.read_bytes())
    print('released',sum(r['bytes'] for r in data['images'].values()))
