"""Select the exact inputs shipped to the reader without expanding the sparse checkout."""
from contextlib import contextmanager
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
from part11_proof import HERE,ROOT,digest,git,read,sha

SELF=Path(__file__).resolve()
PIN='b0a11b4219e435f3e2e84fb51f1f6d1ce200c469'
ZIP='docs/public/labs/training-systems/training-systems.zip'
PREFIX='training-systems/'
RECEIPT=HERE/'part12-replay-67-70-20261229'
LABS={67:'67-training-profiling',68:'68-activation-recompute',69:'69-kernel-tiles',70:'70-attention-tiles'}
DECODER='labs/28-transformer-block/decoder.py'
DESIGN='research/reading/training-systems-'
EXTRA={67:['profiler-design.md'],68:['recompute-design.md'],
       69:['triton-design.md','triton-freeze.json'],
       70:['flash-attention-'+n+'.md' for n in ('notes','design','independent-design-review','execution-design')]}
CHANGES={'recover_trace.py','results/export-probe-v1/report.json','results/export-probe-v1/trace.json',
         'results/reference-v1/report.json','results/trace-recovery-v1/report.json',
         *('results/trace-recovery-v1/'+label+'/'+file for label in ('T4','T8') for file in ('recovered-S5.pt','trace.json'))}


def lab(n):
    return 'labs/'+LABS[n]+'/'


def key(value):
    return sha(json.dumps(value,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode())


@contextmanager
def unpack(*numbers):
    data=git(PIN,ZIP)
    assert sha(data)=='21835666ec3e2e5c4d149c3d0a17f09a46cda7e2fbc662d618e50b17af7fd5ae'
    assert sha(data)+'  '+ZIP.removeprefix('docs/public/') in git(PIN,'docs/public/labs/archive-checksums.txt').decode().splitlines()
    extra={DESIGN+p for n in numbers for p in EXTRA[n]}
    if set(numbers)&{67,68}:extra.add(DECODER)
    archive=dict(path=ZIP,sha256=sha(data),bytes=len(data))
    changed=set()
    paths={}
    with TemporaryDirectory(prefix='cpu-systems-') as folder,ZipFile(BytesIO(data)) as z:
        root=Path(folder).resolve()
        assert len(z.namelist())==len(set(z.namelist()))==175 and not z.testzip()
        for item in z.infolist():
            name=item.filename.removeprefix(PREFIX)
            if item.is_dir() or (name not in extra and not name.startswith(tuple(map(lab,numbers)))):continue
            p=(root/name).resolve()
            assert item.filename==PREFIX+name and p.is_relative_to(root) and not p.exists()
            blob=z.read(item)
            if blob!=git(PIN,name):changed.add(name)
            paths[name]=sha(blob)
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(blob)
        assert changed==({lab(67)+k for k in CHANGES} if 67 in numbers else set())
        assert extra<=set(paths) and len(paths)==len(extra)+sum({67:23,68:10,69:9,70:8}[n] for n in numbers)
        yield root,archive,paths
    assert not root.exists()


def record(n):
    driver=RECEIPT.with_suffix('.py')
    file=RECEIPT.with_suffix('.json')
    prior=read(file)
    assert prior['released'] and prior['driver']==digest(driver) and prior['bundle']==digest(SELF)
    with unpack(n) as (top,archive,sources):
        assert prior['archive']==archive and all(prior['sources'][k]==v for k,v in sources.items())
        saved=read(top/lab(n)/'results/reference-v1/report.json')
        assert key(saved)==prior['runs'][str(n)]['reference']
    return dict(pin=PIN,replay=digest(file),bundle=digest(SELF),archive=archive,sources=sources),saved
