"""Screen all intermediate author blobs after the last full rehearsal. This does not build reader history."""
from collections import Counter,defaultdict
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from part17_reader_zip import ROOT,HERE,read,write,digest

SELF=Path(__file__).resolve()
p=import_module('branches-edition-20261227-project')
BASE=p.PIN
TIP='b43ab6a4c0fdb1632345657084e8b5737a2a519c'
EARLIER=HERE/'branches-edition-20261227.json'


def main():
    earlier=read(EARLIER)
    assert earlier['build']['projection']['private']==BASE and earlier['temporaryRemoved']
    delta=p.history.transitions(p.git(ROOT,*p.history.RAW[:-1],BASE+'..'+TIP))
    assert len(delta)==8 and [r for r,c in delta]==p.git(ROOT,'rev-list','--reverse',BASE+'..'+TIP).decode().splitlines()
    origins=defaultdict(set)
    chain={}
    counts=Counter()
    prev=BASE
    for rev,rows in delta:
        assert p.git(ROOT,'rev-parse',rev+'^').decode().strip()==prev
        prev=rev
        for path,before,old,after,oid in rows:
            assert after=='100644' and oid!=p.trial.ZERO and path!=p.MANIFEST
            if path in chain:
                assert chain[path]==old
            chain[path]=oid
            origins[oid].add(path)
            counts[path.split('/')[0]]+=1
    assert set(counts)=={'HANDOFF.md','docs','research','tests','scripts'}
    assert sum(counts.values())==65
    private=p.prev.source.needles(p.prev.source.contact())
    with TemporaryDirectory() as folder:
        work=Path(folder)
        blobs,stats=p.trial.delta(work,delta,{},set())
        print(len(origins),len(chain),stats,flush=True)
        flags=read(work/'delta-fields.json')
        print(flags[:3],flush=True)
        assert not flags and not stats['field_files']
        assert set(origins)==set(blobs)
        mapped=[]
        for oid,file in blobs.items():
            raw=file.read_bytes()
            assert not p.prev.source.matched(raw,private)
            if p.trial.identify('blob',raw)!=oid:
                assert origins[oid]=={'HANDOFF.md'}
                mapped.append(dict(source=oid,after=digest(file)))
        assert stats['new_handoffs']==len(mapped)==1
    assert not Path(folder).exists()
    assert set(chain)==set(p.git(ROOT,'diff','--name-only',BASE,TIP).decode().splitlines())
    record=dict(driver=digest(SELF),prior=digest(EARLIER),privateStart=BASE,privateEnd=TIP,
                earlierReader=earlier['source'],revisions=[[r,len(items)] for r,items in delta],
                touched=len(chain),byRoot=counts,checks=stats,masked=mapped,
                manifestChanged=False,temporaryRemoved=True,projected=False,uploaded=False)
    out=SELF.with_suffix('.json')
    if not out.exists():write(out,record)
    assert read(out)==record


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    main()
