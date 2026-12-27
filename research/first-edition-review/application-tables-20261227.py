"""Check the release manifest regression against both variants of the frozen download table.

Supply a detached, verified reader checkout as the only argument. Only the two
attachment fields and the workbook files for the new exercise are overlaid.
The projected history entries and the archived per-variant sidecar stay intact.
"""
from hashlib import sha256
from importlib import import_module
from pathlib import Path
import json
import subprocess
import sys
from tempfile import TemporaryDirectory


pack=import_module('application-packs-20261227')
SELF=Path(__file__).resolve()
BASE=SELF.parent.relative_to(pack.ROOT).as_posix()+'/'
TEST='tests/reader-revisions.test.mjs'
CHART='docs/public/labs/archive-checksums.txt'
VERSION=BASE+'reader-revision-index-20261214.json'
LAB='docs/public/labs/157-warehouse-route/'
PIN='9c729d4dc193be37a0960fa3cfce0e6193f285d8'


def check(reader,outputs,program):
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=reader).decode().strip()==PIN
    assert not subprocess.check_output(['git','remote'],cwd=reader)
    previous=pack.original(pack.PLAN)
    public=(reader/pack.PLAN).read_bytes()
    table=json.loads(outputs[pack.INDEX])
    assert json.loads(previous)['release']==json.loads(public)['release']
    assert sum(a!=b for a,b in zip(json.loads(previous)['history'],json.loads(public)['history'],strict=True))==4
    assert pack.sha(public)=='295b1fdf19bdcde32ee0c51bda1fdc718108fa090c62b6db67f5a20edb8f5df5'
    result=dict(oldReader=PIN,oldAuthor=pack.ORIGIN,test=pack.sha(program),index=pack.sha(outputs[pack.INDEX]),
                variants={})
    with TemporaryDirectory(prefix='book-ver-') as tmp:
        target=Path(tmp)
        def put(name,raw):
            path=target/name
            assert path.resolve().is_relative_to(target)
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(raw)
        keys=[BASE+k+'.json' for k in ('plot-labels-20261227','reader-paths-20261214',
                                      'lab122-reader-revision-20261214')]
        keys+=['docs/zh-cn/resources/index.md','labs/124-research-reporting/project-walk/sources.json',
               'labs/123-assistant-research/paragraphs.json','docs/public/labs/133-index-pool/indexpool-v1.zip',
               LAB+'source-manifest.json',LAB+'source-manifest-v2.json']
        for v in ('v2','v3'):
            name=LAB+'download-manifest-'+v+'.json'
            keys.append(name)
            keys.extend(k['path'] for k in json.loads((reader/name).read_bytes())['assets'])
        keys.extend(json.loads((reader/VERSION).read_bytes())['files'])
        keys+=['docs/public/labs/122-capability-project/capability-project-v2.zip']
        keys+=['docs/public/'+r['path'] for r in table]
        for key in sorted(set(keys)-{pack.PLAN}):
            raw=outputs[key] if key in outputs else (reader/key).read_bytes()
            put(key,raw)
        put(TEST,program)
        put(pack.INDEX,outputs[pack.INDEX])
        put(pack.REVIEW,outputs[pack.REVIEW])
        chart=(reader/CHART).read_text('utf8')
        for row in table:
            assert chart.count(row['previous'])==1
            chart=chart.replace(row['previous'],row['current'])
        put(CHART,chart.encode())
        for label,old,metadata in [('author',previous,pack.original(VERSION)),('reader',public,(reader/VERSION).read_bytes())]:
            current=json.loads(old)
            current['release']=json.loads(outputs[pack.PLAN])['release']
            raw=pack.encode(current)
            assert (raw==outputs[pack.PLAN])==(label=='author')
            put(VERSION,metadata)
            sums='docs/public/labs/121-small-lm-project/SHA256SUMS.txt'
            put(sums,pack.original(sums) if label=='author' else (reader/sums).read_bytes())
            put(pack.PLAN,raw)
            run=subprocess.run(['node','--test',TEST],cwd=target,capture_output=True,timeout=240)
            if run.returncode:
                print(run.stdout.decode('utf8','replace')[:1500],run.stderr.decode('utf8','replace')[:300])
                raise ValueError(label,run.returncode)
            lines=run.stdout.decode().splitlines()
            assert all('# '+s in lines for s in ('tests 3','pass 3','fail 0','skipped 0','cancelled 0'))
            result['variants'][label]=dict(previous=pack.sha(old),index=pack.sha(metadata),updated=pack.sha(raw),tests=3)
    assert not target.exists()
    return dict(result,released=True)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    evidence=check(Path(sys.argv[1]).resolve(strict=True),pack.outputs(),pack.local(TEST))
    out=SELF.with_suffix('.json')
    if not out.exists():
        out.write_bytes(pack.encode(evidence))
    assert json.loads(out.read_bytes())==evidence
    print(evidence)
