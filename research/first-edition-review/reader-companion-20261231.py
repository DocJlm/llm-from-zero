"""Use the actual predecessor from this reader history for the old Lab155 download exercise."""
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from unittest.mock import patch
import sys
from part17_reader_zip import read,write,digest

current=import_module('reader-probes-20261231')
legacy=current.past.before.suite.prior.legacy
site=current.site
SELF=Path(__file__).resolve()
EXPECTED='17f5419701916c55aa65846616bf4e79e203aac547218a50a834928782701846'


def run(work,cli):
    repo,mark,stage=site.locate(work,True)
    site.build.change.isolation(work/'incoming.git')
    case=read(repo/legacy.TABLE)[1]
    path=case['path']
    assert path=='labs/155-doorway-world/doorway-assets-v1.zip' and case['previous']==EXPECTED
    key='docs/public/'+path
    tip=mark['source']
    newer,old=site.git(repo,'log','--format=%H',tip,'--',key).decode().splitlines()
    assert old=='bae4bb8ab38e84f3afa087773b0d5f029d5d6796'
    assert not site.git(repo,'merge-base','--is-ancestor',old,newer)
    raw=site.git(repo,'show',old+':'+key)
    assert sha256(raw).hexdigest()==EXPECTED
    assert site.git(repo,'show',newer+':'+key)==site.git(repo,'show',tip+':'+key)
    assert digest(stage/'release'/Path(path).name)==case['current']==digest(repo/key)
    # The predecessor must come from this immutable receiver, without adding external object stores.
    with patch.object(legacy.site.driver.source.rec,'READER',old):
        current.run(work,cli,['notices'])
    assert (work/'output/playwright/notices/renamed.zip').read_bytes()==raw
    proof=read(work/'browser-notices.json')
    assert proof['tip']==tip and proof['manifest']==mark['manifest']
    assert not proof['visits']['errors']
    site.build.change.isolation(work/'incoming.git')
    out=work/'reader-companion.json'
    row=dict(author=mark['private'],reader=tip,manifest=mark['manifest'],path=path,
             before=old,after=newer,previous=EXPECTED,latest=case['current'],program=digest(SELF))
    if out.exists():assert row==read(out)
    else:write(out,row)
    current.run(work,cli,['features'])


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    run(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))
