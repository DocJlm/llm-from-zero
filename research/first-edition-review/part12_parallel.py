"""Isolate the frozen reader inputs for Labs 71–76. Never write into the sparse checkout."""
from contextlib import contextmanager
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from part11_proof import HERE,ROOT,git,read,digest,sha
import json

SELF=Path(__file__).resolve()
PIN='070a483597554221e1665076f924a7e065c5216b'
ZIP='docs/public/labs/training-systems/training-systems.zip'
SHA='21835666ec3e2e5c4d149c3d0a17f09a46cda7e2fbc662d618e50b17af7fd5ae'
PREFIX='training-systems/'
TOPICS={71:'collectives',72:'ddp',73:'sharding',74:'tensor-parallel',75:'pipeline',76:'expert-parallel'}
LABS={71:'71-distributed-collectives',72:'72-data-parallel-training',73:'73-sharded-training-state',
      74:'74-tensor-context-parallel',75:'75-pipeline-schedules',76:'76-expert-dispatch'}
REPLAY=HERE/'part12-parallel-replay-20261230'


def lab(n):
    return 'labs/'+LABS[n]+'/'


def report(n):
    return 'results/reference-linux-v1/run.json' if n==72 else 'results/reference-v1/report.json'


def key(data):
    return sha(json.dumps(data,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode())


@contextmanager
def unpack(n,archive_file=None):
    raw=git(PIN,ZIP) if archive_file is None else Path(archive_file).read_bytes()
    assert sha(raw)==SHA and len(raw)==2689923
    if archive_file is None:
        assert SHA+'  '+ZIP[12:] in git(PIN,'docs/public/labs/archive-checksums.txt').decode().splitlines()
    archive=dict(path=ZIP,bytes=len(raw),sha256=SHA)
    with TemporaryDirectory(prefix='cpu-collective-') as d, ZipFile(BytesIO(raw)) as z:
        top=Path(d).resolve()
        assert len(set(z.namelist()))==len(z.namelist())==175 and not z.testzip()
        sources={}
        for name in z.namelist():
            assert name.startswith(PREFIX)
            path=name[len(PREFIX):]
            if not path.startswith((lab(n),'research/reading/training-systems-'+TOPICS[n]+'-')):continue
            out=(top/path).resolve()
            assert out.is_relative_to(top) and not out.exists()
            blob=z.read(name)
            out.parent.mkdir(parents=True,exist_ok=True)
            out.write_bytes(blob)
            sources[path]=sha(blob)
        assert lab(n)+'run_lab.py' in sources and lab(n)+report(n) in sources
        yield top,archive,sources
    assert not top.exists()


def record(n):
    path=REPLAY.with_name(REPLAY.name+f'-{n}.json')
    result=read(path)
    assert result['driver']==digest(REPLAY.with_suffix('.py')) and result['bundle']==digest(SELF)
    assert result['released'] and result['pin']==PIN and result['lab']==n
    with unpack(n) as (top,archive,sources):
        old=read(top/lab(n)/report(n))
        assert sources==result['sources'] and archive==result['archive'] and key(old)==result['reference']
    return dict(pin=PIN,replay=digest(path),bundle=digest(SELF),archive=archive,sources=sources),old
