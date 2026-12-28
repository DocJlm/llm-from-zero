from pathlib import Path
from tempfile import TemporaryDirectory
import sys

from part17_reader_zip import ROOT,HERE,digest,read,write
from lab_archive_20261228 import PIN,source,extract,call,sha,save

SELF=Path(__file__).resolve()
import json
import numpy as np

BASE='142-music-hierarchy'


def inspect(work):
    pack=extract(work,BASE,BASE+'/music-hierarchy-v1.zip',prefix=BASE+'/',keep=lambda p:Path(p).suffix in ('.py','.json','.jsonl'))
    call(work,'fit-codebooks.py','--data','data-v1','--output','new')
    def compare(name):
        old=work/'codebooks-v1'/name
        new=work/'new'/name
        a,b=[read(f) if name.endswith('.json') else list(map(json.loads,f.read_bytes().splitlines())) for f in [old,new]]
        assert type(a)==type(b)
        diffs={}
        def visit(path,left,right):
            assert type(left)==type(right)
            if isinstance(left,list):
                assert len(left)==len(right)
                for x,y in zip(left,right):visit(path,x,y)
            elif isinstance(left,dict):
                assert set(left)==set(right)
                for k in left:visit(path+'/'+k,left[k],right[k])
            elif left!=right:
                stat=diffs.setdefault(path,dict(count=0))
                stat['count']+=1
                if isinstance(left,float):
                    stat['maxAbs']=max(stat.get('maxAbs',0),abs(left-right))
                    assert np.isfinite(left) and np.isfinite(right)
        visit('',a,b)
        print(name,diffs,flush=True)
        return dict(old=digest(old),new=digest(new),differences=diffs)
    return dict(pack=pack,comparison={n:compare(n) for n in ('codebooks.json','codes.jsonl','quantization.json')})


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    with TemporaryDirectory(prefix='book-fitting-') as w:r=inspect(Path(w).resolve())
    assert not Path(w).exists()
    item=dict(python=sys.version.split()[0],numpy=np.__version__,program=digest(SELF),helper=digest(HERE/'lab_archive_20261228.py'),
              author=PIN,results=r,released=True)
    out=SELF.with_name('fit-compare-'+np.__version__.replace('.','-')+'-20261228.json')
    if out.exists():assert read(out)==item
    else:write(out,item)
