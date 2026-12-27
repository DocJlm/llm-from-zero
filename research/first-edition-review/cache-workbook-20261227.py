"""Update only the embedded Lab86 reading, retaining both prior release digests."""
from importlib import import_module
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile
import json
import subprocess
import sys

source=import_module('application-query-20261227')
pack=source.pack
ROOT=pack.ROOT
SELF=Path(__file__).resolve()
REPORT=SELF.relative_to(ROOT).with_suffix('.json').as_posix()
BASE='cffe7c6cb8876de7530789b8e7c2f6490971deeb'
ZIP,UI=source.ZIP,source.UI


def prior(path):
    return subprocess.check_output(['git','show',BASE+':'+path],cwd=ROOT)


def rebuild():
    contents=source.outputs()
    changed=json.loads(contents.pop(source.REPORT))
    before=prior(ZIP)
    previous=pack.sha(before)
    assert previous=='4bdabcee827f95533458ca5af7710d77e32d8192d26699ddad4c30b63f3408e4'
    with ZipFile(BytesIO(before)) as a,ZipFile(BytesIO(contents[ZIP])) as b:
        assert a.namelist()==b.namelist() and len(b.infolist())==1238
        keys=[k for k in a.namelist() if a.read(k)!=b.read(k)]
        assert keys==[changed['changed']]
        assert a.read(keys[0])==prior(source.CHAPTER)
        assert b.read(keys[0])==pack.local(source.CHAPTER)
    rows=json.loads(contents[pack.INDEX])
    current,=[r for r in rows if r['current']==changed['current']]
    current['retired'].append(previous)
    contents[pack.INDEX]=pack.encode(rows)
    changed.update(intermediate=previous,intermediatePin=BASE,intermediateBytes=len(before),
                   index=pack.sha(contents[pack.INDEX]))
    contents[REPORT]=pack.encode(changed)
    return contents


def rerun():
    note=json.loads(pack.local(REPORT))
    earlier=json.loads(prior('research/first-edition-review/application-query-20261227-rerun.json'))
    helper=import_module('lab-interpreters-20261227')
    assert helper.PINS['application-retrieval']==note['previous']
    helper.PINS['application-retrieval']=note['current']
    cases=helper.check(helper.DOCS)
    assert cases['temporaryReleased'] and cases['docs']['limited-tools.md']==note['lesson']
    assert cases['matrix']==earlier['matrix'] and cases['cases']==earlier['cases']
    check=import_module('application-recall-20261227').check(False)
    assert check['replay']==earlier['recall']['replay'] and check['sameCases']==64
    assert check['currentUI']==note['ui'] and check['released']
    proof=dict(current=note['current'],lesson=note['lesson'],matrix=cases['matrix'],cases=cases['cases'],
               fourRows=check,temporaryReleased=True)
    out=SELF.with_name(SELF.stem+'-commands.json')
    if not out.exists():out.write_bytes(pack.encode(proof))
    assert json.loads(out.read_bytes())==proof
    print('replayed',len(proof['cases']),proof['matrix']['summary']['matches'],check['sameCases'])


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    files=rebuild()
    if sys.argv[1:]==['--write']:
        for p,b in files.items():
            path=ROOT/p
            if path.exists() and path.read_bytes()!=b:
                assert p!=REPORT and path.read_bytes()==prior(p),p
        assert (ROOT/ZIP).exists()
        for p,b in files.items():(ROOT/p).write_bytes(b)
    for p,b in files.items():assert pack.local(p)==b,p
    print(pack.sha(files[ZIP]),len(files[ZIP]))
    if sys.argv[1:]==['--replay']:rerun()
