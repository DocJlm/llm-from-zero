"""Make the Lab86 explanation searchable again. Preserve every previous digest."""
from importlib import import_module
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
import argparse
import json
import subprocess
import sys

pack=import_module('application-packs-20261227')
SELF=Path(__file__).resolve()
ROOT=pack.ROOT
BASE='0c3f713b8b94502ca9ab081d367c033104253bfc'
ZIP='docs/public/labs/application-retrieval/application-retrieval.zip'
CHAPTER=pack.LESSONS+'limited-tools.md'
UI='docs/.vitepress/theme/data/recall-denominator.json'
REPORT=SELF.relative_to(ROOT).with_suffix('.json').as_posix()
sha=pack.sha


def original(path):
    return subprocess.check_output(['git','show',BASE+':'+path],cwd=ROOT)


def outputs(read=pack.local):
    def snapshot(name):
        return read(name) if name==CHAPTER else original(name)
    index=json.loads(original(pack.INDEX))
    row,=[item for item in index if 'docs/public/'+item['path']==ZIP]
    old=original(ZIP)
    assert len(old)==row['bytes'] and sha(old)==row['current']
    replacement,_,raw=pack.rebuild('application-retrieval',snapshot)
    key='application-retrieval/'+CHAPTER
    with ZipFile(BytesIO(old)) as before,ZipFile(BytesIO(raw)) as after:
        assert before.namelist()==after.namelist() and len(before.infolist())==1238
        assert [k for k in before.namelist() if before.read(k)!=after.read(k)]==[key]
        assert before.read(key)==original(CHAPTER) and after.read(key)==read(CHAPTER)
    compare=[]
    for page in [original(CHAPTER),read(CHAPTER)]:
        one=page.decode().split('{#replay-card-inputs}')[1].split('\n### 8.2')[0]
        assert '暂存' in one
        compare.append('版本检查' in one)
    assert compare==[False,True]
    previous=row['current']
    assert row['previous']==replacement['previous']
    row.update(current=sha(raw),bytes=len(raw),retired=[previous])
    out={ZIP:raw,pack.INDEX:pack.encode(index)}
    plan=json.loads(original(pack.PLAN))
    entry,=[item for item in plan['release'] if item['path']==row['path']]
    assert entry['sha256']==previous and entry['bytes']==len(old)
    entry.update(sha256=sha(raw),bytes=len(raw))
    out[pack.PLAN]=pack.encode(plan)
    for path in (pack.GUIDE,UI):
        prior=original(path)
        assert prior.count(previous.encode())==1
        out[path]=prior.replace(previous.encode(),sha(raw).encode())
    guide,=[line for line in out[pack.GUIDE].decode().splitlines() if sha(raw) in line]
    out[REPORT]=pack.encode(dict(base=BASE,previous=previous,current=sha(raw),previousBytes=len(old),
        bytes=len(raw),changed=key,identical=1237,lesson=sha(read(CHAPTER)),index=sha(out[pack.INDEX]),
        guide=sha(out[pack.GUIDE]),update=guide,plan=sha(out[pack.PLAN]),ui=sha(out[UI])))
    return out


def verify_reader_commands():
    current=json.loads(pack.local(REPORT))
    old=json.loads(original('research/first-edition-review/lab-interpreters-20261227.json'))
    helpers=import_module('lab-interpreters-20261227')
    assert helpers.PINS['application-retrieval']==current['previous']
    helpers.PINS['application-retrieval']=current['current']
    result=helpers.check(helpers.DOCS)
    assert result['matrix']==old['matrix'] and result['cases']==old['cases']
    assert result['docs']['limited-tools.md']==current['lesson']
    old_recall=json.loads(original('research/first-edition-review/application-recall-20261227.json'))
    recall=import_module('application-recall-20261227').check(False)
    assert recall['sameCases']==64 and recall['replay']==old_recall['replay']
    assert recall['currentUI']==current['ui']
    summary=dict(package=current['current'],lesson=current['lesson'],cases=result['cases'],matrix=result['matrix'],
                 recall=recall,temporaryReleased=result['temporaryReleased'])
    log=SELF.with_name(SELF.stem+'-rerun.json')
    if not log.exists():log.write_bytes(pack.encode(summary))
    assert json.loads(log.read_bytes())==summary
    print('Fixed inputs',len(result['cases']),result['matrix']['summary']['matches'],recall['sameCases'])


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    parser=argparse.ArgumentParser()
    parser.add_argument('--write',action='store_true')
    parser.add_argument('--replay',action='store_true')
    options=parser.parse_args()
    result=outputs()
    if options.write:
        for k,v in result.items():
            path=ROOT/k
            if path.exists() and path.read_bytes()!=v:
                assert k!=REPORT and path.read_bytes()==original(k),k
            if k==ZIP and not path.exists():
                raise RuntimeError('Open the sparse ZIPs first')
        for k,v in result.items():(ROOT/k).write_bytes(v)
    assert all(pack.local(k)==v for k,v in result.items())
    print(sha(result[ZIP]),len(result[ZIP]))
    if options.replay:verify_reader_commands()
