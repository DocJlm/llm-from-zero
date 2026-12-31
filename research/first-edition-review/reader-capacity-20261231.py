"""Account for the full receipt, shared objects and deployed bytes without sending or keeping a second pack."""
from collections import Counter
from importlib import import_module
from pathlib import Path
import sys
from part17_reader_zip import HERE,ROOT,digest,read,write

history=import_module('reader-history-20261231')
SELF=Path(__file__).resolve()
OUT=SELF.with_suffix('.json')


def compare(work):
    dest=work/'incoming.git'
    record=read(work/'update.json')
    assert record['fullIndependent'] and record['strict'] and not record['uploaded']
    assert record['private']==history.PIN and record['program']==digest(history.SELF)
    history.isolation(dest)
    private=history.run.p.repo.reachable(ROOT,record['private'])
    public=history.run.p.repo.reachable(dest,record['candidate'])
    items=history.trial.inventory(dest)
    assert public==items.keys() and history.trial.summary(public)==record['reachable']
    assert len(public)==record['received']
    only=public-private
    intersection=public & private
    def profile(group):
        counts,totals=Counter(),Counter()
        for oid in group:
            kind,size=items[oid]
            counts[kind]+=1
            totals[kind]+=size
        return dict(count=len(group),ids=history.trial.summary(group),objects=counts,bytes=totals)
    split=dict(common=profile(intersection),readerOnly=profile(only))
    assert split['readerOnly']['objects']['commit']==record['commits']
    assert history.git(dest,'rev-parse','HEAD').decode().strip()==record['candidate']
    # These extents are specific to the measured pack. A delta can depend on objects in the other set.
    pack,=(dest/'objects/pack').glob('*.pack')
    idx=pack.with_suffix('.idx')
    assert idx.stat().st_nlink==pack.stat().st_nlink==1 and digest(idx)==record['index']
    raw=history.git(dest,'show-index',data=idx.read_bytes())
    entries=sorted((int(offset),key) for offset,key,*_ in (row.split() for row in raw.decode().splitlines()))
    assert len(entries)==len(public) and {key for _,key in entries}==public
    assert entries[0][0]==12 and pack.stat().st_size==record['bytes']
    extents=Counter()
    offsets=[o for o,_ in entries[1:]]+[record['bytes']-20]
    for (here,key),end in zip(entries,offsets,strict=True):
        assert here<end
        extents['readerOnly' if key in only else 'common']+=end-here
    assert sum(extents.values())+32==record['bytes']
    largest=max(size for kind,size in items.values() if kind=='blob')
    result=dict(author=record['private'],reader=record['candidate'],program=digest(SELF),pack=record['pack'],
                bytes=record['bytes'],extents=extents,largest=largest,privateCount=len(private),
                privateIDs=history.trial.summary(private),**split,uploaded=False)
    write(work/'measured-capacity.json',result)
    print('read',result['bytes'],dict(extents),len(only),largest,flush=True)


def check(report,update,build):
    assert report['program']==digest(SELF) and report['author']==history.PIN==update['private']
    assert report['reader']==update['candidate']==build['source']
    assert report['pack']==update['pack'] and report['bytes']==update['bytes']
    assert not report['uploaded'] and not build['uploaded'] and update['fullIndependent']
    assert report['bytes']==sum(report['extents'].values())+32
    assert report['common']['count']+report['readerOnly']['count']==update['received']
    assert report['common']['count']<report['privateCount']
    assert 'commit' not in report['common']['objects']
    for name in ('readerOnly','common'):
        group=report[name]
        assert sum(group['objects'].values())==group['count'] and set(group['objects'])==set(group['bytes'])
    assert (Counter(report['readerOnly']['objects'])+Counter(report['common']['objects']))==update['packed']
    prepared=build['transport']['prepared']
    assert report['deployed']==prepared['tree_deployed']==build['transport']['read_back']
    assert report['release']==prepared['trees']['release'] and report['package']==prepared['gzip_bytes']
    assert report['deployed']['bytes']<10**9 and report['bytes']>2*1024**3
    assert report['largest']<100*1024**2 and report['package']<2*1024**3
    print('deployed',report['deployed']['bytes'],'package',report['package'],'largest blob',report['largest'])


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    if len(sys.argv)==1:
        receipt=read(HERE/'reader-receipt-20261231.json')
        check(read(OUT),receipt['update'],receipt['build'])
    else:
        work=Path(sys.argv[1]).resolve(strict=True)
        if sys.argv[2:] == ['objects']:
            compare(work)
        else:
            assert sys.argv[2:]==['site']
            build=read(work/'build.json')
            prepared=build['transport']['prepared']
            info=dict(**read(work/'measured-capacity.json'),deployed=prepared['tree_deployed'],
                      release=prepared['trees']['release'],package=prepared['gzip_bytes'])
            check(info,read(work/'update.json'),build)
            assert not OUT.exists()
            write(OUT,info)
