"""Test two download tables from Git without copying the complete author and reader trees."""
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

earlier = import_module('application-query-20261227-tables')
pack = earlier.pack
ROOT, PLAN = pack.ROOT, pack.PLAN
TEST, VERSION, CHART, LAB, BASE = earlier.TEST, earlier.VERSION, earlier.CHART, earlier.LAB, earlier.BASE
SELF = Path(__file__).resolve()
LATEST = 'd75ad3b2fdb8eab29bbc6cabde5d5e34decf82c5'
SOURCE = '3512d94d04a509729e5b2090aba5237a1083bed2'
SUM = 'docs/public/labs/121-small-lm-project/SHA256SUMS.txt'
PROOF = BASE+'cache-workbook-20261227.json'


def at(where,revision,path):
    return subprocess.check_output(['git','show',revision+':'+path],cwd=where)


def now(path):
    return at(ROOT,LATEST,path)


def check(archive):
    audit = json.loads(now(BASE+'application-query-20261227-tables.json'))
    info = json.loads(now(PROOF))
    assert audit['oldReader'] == earlier.PIN and audit['oldAuthor'] == earlier.patch.BASE
    assert info['base'] == earlier.patch.BASE
    earlierRows = at(archive,SOURCE,PLAN)
    sep = b'  "history": ['
    history = earlierRows.split(sep)[1]
    old = earlier.patch.original(PLAN)
    previous = old.split(sep)[0]+sep+history
    assert pack.sha(previous) == audit['variants']['reader']['previous']
    assert pack.sha(old) == audit['variants']['author']['previous']
    middle = at(ROOT,info['intermediatePin'],PLAN)
    assert pack.sha(middle) == audit['variants']['author']['updated']
    assert pack.sha(middle.split(sep)[0]+sep+history) == audit['variants']['reader']['updated']
    final = now(PLAN)
    projected = final.split(sep)[0]+sep+history
    assert pack.sha(final) == info['plan']
    assert old.split(sep)[1] == middle.split(sep)[1] == final.split(sep)[1]
    editor,reader = [json.loads(x) for x in (final,projected)]
    assert editor['release'] == reader['release']
    changes = [a['path'] for a,b in zip(editor['history'],reader['history'],strict=True) if a!=b]
    assert len(changes) == 4
    versions = json.loads(now(pack.INDEX))
    retrieval, = [r for r in versions if r['current']==info['current']]
    assert retrieval['retired'] == [info['previous'],info['intermediate']]
    for before,after in ((old,middle),(middle,final)):
        pair, = [(x,y) for x,y in zip(json.loads(before)['release'],json.loads(after)['release'],strict=True) if x!=y]
        assert pair[0]['path'] == pair[1]['path'] == retrieval['path']
        assert set(k for k in pair[0] if pair[0][k]!=pair[1][k]) == {'sha256','bytes'}
    record = dict(author=LATEST,readerInput=earlier.PIN,historySource=SOURCE,test=pack.sha(now(TEST)),
                  driver=pack.sha(SELF.read_bytes()),differingHistoricalRows=changes,variants={})
    keys = {TEST,PLAN,VERSION,CHART,pack.INDEX,pack.REVIEW,PROOF,SUM}
    keys.update(BASE+x+'.json' for x in ('plot-labels-20261227','reader-paths-20261214',
                                        'lab122-reader-revision-20261214'))
    keys.update(['docs/zh-cn/resources/index.md','labs/124-research-reporting/project-walk/sources.json',
                 'labs/123-assistant-research/paragraphs.json','docs/public/labs/133-index-pool/indexpool-v1.zip',
                 LAB+'source-manifest.json',LAB+'source-manifest-v2.json',
                 'docs/public/labs/122-capability-project/capability-project-v2.zip'])
    for rev in ('v2','v3'):
        name=LAB+'download-manifest-'+rev+'.json'
        keys.add(name)
        keys.update(k['path'] for k in json.loads(now(name))['assets'])
    keys.update(json.loads(now(VERSION))['files'])
    keys.update('docs/public/'+r['path'] for r in versions)
    with TemporaryDirectory(prefix='book-table-') as name:
        temp = Path(name)
        for key in sorted(keys):
            path = temp/key
            assert path.resolve().is_relative_to(temp)
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(now(key))
        record.update(files=len(keys),bytes=sum((temp/key).stat().st_size for key in keys))
        print(len(keys),record['bytes'],flush=True)
        for mode,raw in [('author',final),('reader',projected)]:
            if mode=='reader':
                for key in (VERSION,SUM):
                    (temp/key).write_bytes(at(archive,SOURCE,key))
                (temp/PLAN).write_bytes(raw)
            assert (temp/PLAN).read_bytes() == raw
            sidecar = pack.sha((temp/VERSION).read_bytes())
            assert sidecar == audit['variants'][mode]['index']
            for key,r in json.loads((temp/VERSION).read_bytes())['files'].items():
                if key==SUM:
                    assert pack.sha((temp/SUM).read_bytes()) == r['reader']
            run = subprocess.run(['node','--test',TEST],cwd=temp,capture_output=True,timeout=150)
            if run.returncode:
                print(run.stdout.decode('utf8','replace')[:1800],run.stderr.decode('utf8','replace')[:350])
                raise RuntimeError(mode,run.returncode)
            assert all('# '+s in run.stdout.decode().splitlines() for s in
                       ('tests 3','pass 3','fail 0','skipped 0','cancelled 0','todo 0'))
            record['variants'][mode]=dict(previous=audit['variants'][mode]['previous'],
                 intermediate=audit['variants'][mode]['updated'],updated=pack.sha(raw),index=sidecar,tests=3)
            print(mode,pack.sha(raw),flush=True)
    assert not temp.exists()
    return dict(record,released=True,uploaded=False)


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=2:
        raise SystemExit('Pass the path to the local archive containing the previously checked reader history')
    result=check(Path(sys.argv[1]).resolve(strict=True))
    path=SELF.with_suffix('.json')
    if not path.exists():
        path.write_bytes(pack.encode(result))
    assert json.loads(path.read_bytes())==result
