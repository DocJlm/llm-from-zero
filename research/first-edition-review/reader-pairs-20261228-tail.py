"""Recheck earlier transfer boundaries and measure the remaining objects, read-only in the sender."""
from collections import Counter
from importlib import import_module
from pathlib import Path
import sys
from part17_reader_zip import HERE,read,write,digest

SELF=Path(__file__).resolve()
base=import_module('reader-pairs-20261228-project')
packer=import_module('edition-local-packs-20261226')
trial,git=base.trial,base.git


def test(work,root):
    meta=read(work/'tail.json')
    assert meta['private']==base.PIN
    tip=meta['source']
    assert root.parent==work.parent and root.name.startswith('unpack-')
    assert not git(root,'remote') and git(root,'rev-parse','HEAD').decode().strip()==tip
    last=read(Path(packer.__file__).with_suffix('.json'))
    assert last['program']==digest(Path(packer.__file__))
    assert last['ranges']==len(last['batches'])==17
    ids=git(root,'rev-list','--reverse',tip).decode().splitlines()
    assert len(ids)==meta['commits']==1925
    current=set()
    end=None
    offset=0
    for record in last['batches']:
        check=record['source']
        assert check['before']==end
        end=check['last']
        count=check['counts']['commit']
        assert ids[offset+count-1]==end and trial.summary(ids[offset:offset+count])==check['sequence']
        offset+=count
        upto=packer.reachable(root,end,None)
        assert current<upto and trial.summary(upto-current)==check['objects']
        current=upto
    assert end==last['tip'] and len(current)==last['objects'] and offset==last['commits']
    total=packer.reachable(root,tip,None)
    assert current<total and trial.summary(total)==meta['reachable']
    unique=total-current
    assert unique.isdisjoint(current)
    rows=git(root,'cat-file','--batch-check=%(objectname) %(objecttype) %(objectsize)',
             data=('\n'.join(sorted(total))+'\n').encode()).decode().splitlines()
    catalog={h:(k,int(n)) for h,k,n in map(str.split,rows)}
    assert catalog.keys()==total
    assert {k for k in unique if catalog[k][0]=='commit'}==set(ids[offset:])
    sizes=[catalog[k][1] for k in unique if catalog[k][0]=='blob']
    assert max(sizes)<100*1024**2 and sum(sizes)<=packer.BOUND
    largest_object=max(n for _,n in catalog.values())
    assert largest_object<100_000_000
    actual=packer.pack(work,root,tip,end,unique,current,catalog)
    counts=Counter(catalog[h][0] for h in unique)
    assert actual['records']==len(unique)+actual['repeated']
    result=dict(source=tip,private=base.PIN,program=digest(SELF),previous=digest(Path(packer.__file__).with_suffix('.json')),
        reusedBoundaries=last['ranges'],priorTip=end,added=counts,newBytes=sum(sizes),largest=max(sizes),
        extra=actual,ids=trial.summary(unique),repackedEarlier=False,uploaded=False,
        largestReachableObject=largest_object,
        overDecimalMB=sum(n>1_000_000 for kind,n in catalog.values() if kind=='blob'))
    print(counts,sum(sizes),actual,flush=True)
    write(work/'last-pack.json',result)


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    base.repo.last.shell()
    test(*(Path(x).resolve(strict=True) for x in sys.argv[1:]))
