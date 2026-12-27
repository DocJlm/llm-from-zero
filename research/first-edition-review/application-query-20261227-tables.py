"""Check the release manifest regression against both variants of the frozen download table.

Supply a detached, verified reader checkout as the only argument. Only the current retrieval exercise and its new digests are overlaid.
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
patch=import_module('application-query-20261227')
SELF=Path(__file__).resolve()
BASE=SELF.parent.relative_to(pack.ROOT).as_posix()+'/'
TEST='tests/reader-revisions.test.mjs'
CHART='docs/public/labs/archive-checksums.txt'
VERSION=BASE+'reader-revision-index-20261214.json'
LAB='docs/public/labs/157-warehouse-route/'
PIN='de249894e7f72ee4a9b7424277d11fbca2a48464'


def check(reader,outputs,program):
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=reader).decode().strip()==PIN
    assert not subprocess.check_output(['git','remote'],cwd=reader)
    previous=patch.original(pack.PLAN)
    public=(reader/pack.PLAN).read_bytes()
    table=json.loads(outputs[pack.INDEX])
    assert json.loads(previous)['release']==json.loads(public)['release']
    assert sum(a!=b for a,b in zip(json.loads(previous)['history'],json.loads(public)['history'],strict=True))==4
    assert pack.sha(public)=='b16c7641f170a70534c0b25f96c20a13b5b7f3ca7ab8b1c68c0c54e6f2a7f343'
    result=dict(oldReader=PIN,oldAuthor=patch.BASE,test=pack.sha(program),index=pack.sha(outputs[pack.INDEX]),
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
        put(pack.REVIEW,patch.original(pack.REVIEW))
        put(patch.REPORT,outputs[patch.REPORT])
        chart=(reader/CHART).read_text('utf8')
        for row in table:
            earlier=row.get('retired',[])
            if not earlier:
                assert chart.count(row['current'])==1
                continue
            assert len(earlier)==1 and chart.count(earlier[0])==1
            chart=chart.replace(earlier[0],row['current'])
        put(CHART,chart.encode())
        for label,old,metadata in [('author',previous,patch.original(VERSION)),('reader',public,(reader/VERSION).read_bytes())]:
            current=json.loads(old)
            current['release']=json.loads(outputs[pack.PLAN])['release']
            raw=pack.encode(current)
            assert (raw==outputs[pack.PLAN])==(label=='author')
            put(VERSION,metadata)
            sums='docs/public/labs/121-small-lm-project/SHA256SUMS.txt'
            put(sums,patch.original(sums) if label=='author' else (reader/sums).read_bytes())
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
    evidence=check(Path(sys.argv[1]).resolve(strict=True),patch.outputs(),pack.local(TEST))
    out=SELF.with_suffix('.json')
    if not out.exists():
        out.write_bytes(pack.encode(evidence))
    assert json.loads(out.read_bytes())==evidence
    print(evidence)
