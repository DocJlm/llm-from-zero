"""Check author changes since the last independent reader build, without creating a new checkout."""
from collections import Counter
from importlib import import_module
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from hashlib import sha256
import sys,json,re
from part17_reader_zip import ROOT,HERE,read,digest,write

SELF=Path(__file__).resolve()
PIN='795d1b7b48c5b2bae9ee40a8ea8f267db8c9c71c'
BASE='74c70ea118b83b32f10cd46ed88f89a154404cf3'
START='160ef73cc2c80309f50e2bfddfc9dce87560ad49'
m=import_module('reader-ten-20261229-resume')

def git(*args):
    return m.git(ROOT,*args)

def get(path,commit=PIN):
    return git('show',commit+':'+path)

def review_hits(fields):
    # Match each entire checked file. A new revision or an additional match needs its own review.
    course='research/first-edition-review/part15c-goals-20261230-labs.json'
    archive='docs/public/labs/model-family-experiments/model-family-experiments.zip'
    routing='model-family-experiments/labs/46-llama-routing/mechanisms.py'
    scores='model-family-experiments/labs/48-olmo-rl/runs/2026-09-20-cpu-v1/report.json'
    expected={(course,''):(398,3,'6bd8dacf5034c006ddc4f5e2d6a0299e72c314ff516ad90f19bd69ddddfdf8a8'),
              (archive,routing):(149,1,'69b74ce18b361c9965efaea504c4725574386e646e6eaa110976d99c87875a70'),
              (archive,scores):(333,11,'b8ce26077b7170a768d86047bc54be2ce47c497b7ebb8b23c98eee1ed01c92f9')}
    assert len(fields)==len(expected)
    check=next(v for name,terms,v in m.trial.history.scan.CHECKS if name=='literal_assignment')
    out=[]
    for item in fields:
        path,=item['paths']
        child,=item['member'] or ['']
        first,count,ref=expected.pop((path,child))
        assert item['hits']==[['literal_assignment',first]]
        data=get(path)
        if child:
            with ZipFile(BytesIO(data)) as src:data=src.read(child)
        assert sha256(data).hexdigest()==ref
        hits=list(check.finditer(data.lower()))
        assert len(hits)==count
        for hit in hits:
            value=hit.group().split(b':')[-1].strip().strip(b'"')
            if child==routing:
                assert value==b'selected_indices.shape' and data[hit.end():].startswith(b'[1]')
            elif child==scores:
                assert re.fullmatch(rb'-?[0-9]+\.[0-9]+',value) and -1<float(value)<1
            else:
                assert value in (b'4.0000000000000001',b'4.000000000000001',b'3.9999999999999999')
        out.append(dict(path=path,member=child,first=first,sha256=ref,occurrences=count))
    assert not expected
    return sorted(out,key=lambda row:(row['path'],row['member']))


def scan(tmp):
    old=read(HERE/'reader-ten-20261229.json')
    assert old['released'] and not old['uploaded'] and old['replay']['program']==digest(m.SELF)
    assert m.link.PIN==old['replay']['author']==BASE and old['replay']['reader']==START
    changes=m.h.his.transitions(git(*m.h.his.RAW[:-1],BASE+'..'+PIN))
    assert len(changes)==242 and changes[-1][0]==PIN
    rows=[r for _,chunk in changes for r in chunk]
    assert len(rows)==1530 and Counter(r[3] for r in rows)=={'100644':1529,'000000':1}
    blocked,_=m.h.verify.verify()
    assert len(blocked)==34
    files,stats=m.trial.delta(tmp,changes,{},blocked)
    print('inspected',stats,flush=True)
    assert stats['field_files']==3
    fields=review_hits(read(tmp/'delta-fields.json'))
    for item in fields:
        path=item['path']
        assert {oid for n,_,_,mode,oid in rows if n==path}=={git('rev-parse',PIN+':'+path).decode().strip()}
    assert len(files)==stats['objects']==1527 and stats['bytes']==179504219
    masked=set()
    deleted=[]
    for name,_,_,mode,oid in rows:
        assert name.startswith(('docs/','research/','tests/','HANDOFF.md','scripts/','labs/'))
        if mode=='000000':
            deleted.append(name)
            continue
        if m.trial.identify('blob',files[oid].read_bytes())!=oid:
            assert name=='HANDOFF.md'
            masked.add(oid)
    assert len(masked)==stats['new_handoffs']==115
    paths=sorted(set(r[0] for r in rows))
    groups=Counter(k.split('/')[0] for k in paths)
    final=git('diff','--no-renames','--name-only',BASE,PIN).decode().splitlines()
    assert len(final)==1285 and set(final)<=set(paths)
    return dict(stats=stats,reviewed=fields,changes=len(rows),authorCommits=len(changes),excluded=len(blocked),
                finalPaths=len(final),distinctPaths=len(paths),areas=dict(groups),deleted=deleted,
                packages=[k for k in paths if k.endswith('.zip')])

def packages(changed):
    chart='docs/public/labs/archive-checksums.txt'
    sizes='docs/.vitepress/zip-sizes.json'
    def table(pin):
        return {k:h for h,k in (line.split() for line in get(chart,pin).decode().splitlines() if line)}
    previous=table(BASE)
    now=table(PIN)
    entries=json.loads(get(sizes))
    assert len(entries)==len(now)==len(previous)==201
    assert now.keys()==previous.keys()
    assert sorted('docs/public/'+k for k in now if previous[k]!=now[k])==changed
    out={}
    for name in changed:
        raw=get(name)
        path=name.removeprefix('docs/public/')
        checksum=sha256(raw).hexdigest()
        assert checksum==now[path]
        with ZipFile(BytesIO(raw)) as z:
            assert z.testzip() is None and len(set(z.namelist()))==len(z.namelist())
            members=[f for f in z.infolist() if not f.is_dir()]
            assert all(not f.filename.startswith('/') and '\\' not in f.filename and '..' not in Path(f.filename).parts for f in members)
            actual=dict(download=len(raw),unpacked=sum(f.file_size for f in members),files=len(members))
            assert entries[checksum]==actual
        out[path]=dict(sha256=checksum,previous=previous[path],**actual)
    assert len(out)==3
    return out

def main():
    if not __debug__:raise ValueError('Enable assertions')
    with TemporaryDirectory(dir=ROOT/'tmp',prefix='reader-17-delta-') as folder:
        result=scan(Path(folder))
    assert not Path(folder).exists()
    print('temporary inputs released',flush=True)
    fresh=packages(result['packages'])
    data=dict(base=BASE,reader=START,author=PIN,driver=digest(SELF),delta=result,packages=fresh,released=True,uploaded=False,readerBuilt=False)
    dest=SELF.with_suffix('.json')
    if '--record' in sys.argv:
        assert not dest.exists()
        write(dest,data)
    assert data==read(dest)
    print(result['areas'],result['deleted'],len(fresh),'packages checked')
if __name__=='__main__':
    main()
