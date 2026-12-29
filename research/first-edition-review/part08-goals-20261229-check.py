"""Audit the 24 Part VIII tasks, receipts and small Git blobs without extracting archives."""
from hashlib import sha256
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile
import json
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PREFIX = 'part08-goals-20261229'
REVISION = '0f28f15e773160dea13aecfbf220dbaa53e3cd9c'
NODE = 'node --test --test-concurrency=1 --test-reporter=spec tests/mixture-budget.test.mjs tests/parallel-cards.test.mjs tests/gradient-shrink.test.mjs tests/math-rendering.test.mjs'.split()


def read(label):
    return json.loads((HERE / (PREFIX + '-' + label + '.json')).read_bytes())


def check_ledger(source, inputs):
    table = []
    for line in source.splitlines():
        if not line.startswith('| ['):
            continue
        item, goal, task, answer = line[2:-2].split(' | ')
        assert len(task) >= 9 and len(answer) >= 18, item
        table.append((item, goal))
    for link in re.findall(r'\]\(([^)]+)\)', source):
        assert link.startswith('https://') or (HERE / link).is_file(), link
    catalog = json.loads((ROOT / 'docs/.vitepress/theme/data/catalog.json').read_bytes())
    ordered = sorted((c for c in catalog if c['kind'] == 'course' and 800 < c['order'] < 900),
                     key=lambda c: c['order'])
    assert [c['order'] for c in ordered] == list(range(801, 807))
    expected = []
    for page in ordered:
        path = 'docs/zh-cn/' + page['slug'] + '.md'
        assert path in inputs
        raw = (ROOT / path).read_text('utf8')
        goals = re.split(r'\n\S',raw.split('goals:\n')[1],maxsplit=1)[0].splitlines()
        assert goals == ['  - ' + g for g in page['goals']], path
        for number, goal in enumerate(page['goals'], 1):
            expected.append((f"[{page['order']}.{number}](../../{path})", goal))
    assert table == expected and len(table) == 24


def frozen_files(names):
    # Match the published author revision, index and any checked-out working files.
    # Read sparse files directly from Git, without populating the checkout.
    def git(*args, data=None):
        return subprocess.check_output(['git',*args],input=data,cwd=ROOT)
    index={}
    for item in git('ls-files','--stage','-t','-z').decode().split('\0')[:-1]:
        meta,name=item.split('\t',1)
        if name in names:
            flag,mode,key,stage=meta.split()
            assert flag in {'H','S'} and stage=='0' and mode in {'100644','100755'}
            index[name]=flag,key
    assert index.keys()==names
    out=BytesIO(git('cat-file','--batch',data=''.join(f'{REVISION}:{name}\n' for name in index).encode()))
    for name,(flag,key) in index.items():
        oid,kind,n=out.readline().decode().split()
        assert kind=='blob' and key==oid,name
        blob=out.read(int(n))
        assert out.read(1)==b'\n'
        path=ROOT/name
        if flag=='H' or path.exists():
            assert path.read_bytes()==blob,name
        yield name,blob
    assert out.read()==b''


def verify(lab, site):
    assert site['released'] and lab['released'] and site['fixtureOnly'] and not site['uploaded']
    assert not site['errors'] and (len(site['visits']),len(site['states']),len(site['links']))==(24,152,14)
    packed={}
    archives={}
    for info in lab['archives']:
        path=info['path']
        raw,=dict(frozen_files({path})).values()
        assert len(raw)==info['bytes'] and sha256(raw).hexdigest()==info['sha256']
        archives[path.removeprefix('docs/public/')]=info
        with ZipFile(BytesIO(raw)) as z:
            assert z.testzip() is None and len(set(z.namelist()))==len(z.namelist())==info['members']
            for name in z.namelist():
                relative=name.removeprefix('data-pretraining/')
                if relative=='START.txt':
                    continue
                assert relative not in packed
                packed[relative]=sha256(z.read(name)).hexdigest()
    assert len(packed)==92
    names=set(lab['inputs']) | set(site['inputs']) | set(packed)
    for suffix in ('-labs.py','-labs.json','-site.py','-site.js','-site.json'):
        names.add((HERE/(PREFIX+suffix)).relative_to(ROOT).as_posix())
    files=dict(frozen_files(names | {p for p in NODE if p.startswith('tests/')}))
    for group in [lab['inputs'],site['inputs'],packed]:
        for name,h in group.items():
            assert sha256(files[name]).hexdigest()==h,name
    assert lab['tests']==[19,21,22] and lab['cards']['tests']==6 and lab['reportsEqual']
    assert lab['listings']==[2,3,2,3,2,2] and lab['versions']['rejected']=='report.json'
    assert (lab['python'],lab['torch'],lab['patch'])==('3.12.10','2.8.0+cpu','3.12.14')
    assert lab['versions']['changes']['report.json']['unicode_version']==['15.0.0','15.1.0']
    assert lab['masks']==[[3],[0,1,2,3]] and lab['updates']['steps']==560
    assert lab['updates']['resumeBranches']==4 and lab['provenance']['counts']==[[43,48],[31,39],[1,75]]
    assert len(lab['table'])==3 and [row[4] for row in lab['table']['desired_tokens']]==[1,64,65,99,124]
    for width in (320,1280):
        for path,info in archives.items():
            hits=sorted(k for w,k,name,n,h in site['links'] if w==width and path==name
                        and n==info['bytes'] and h==info['sha256'])
            assert hits==([802] if 'parallel-pairs' in path else list(range(801,807)))
        for px in (17,22):
            assert sorted(k for w,s,k,x in site['visits'] if x<=1 and w==width and s==px)==list(range(801,807))
            expected=[]
            for k in range(801,807):
                expected.append([k,'exercise',px==17])
                if k==802:
                    for i,(n,d) in enumerate(lab['provenance']['counts']):
                        expected.extend([802,'cut',i,t,n*100>=d*t] for t in (85,n*100//d,n*100//d+1))
                    expected.extend([802,'cards',i] for i in range(8))
                if k==803:
                    expected.extend([803,plan,n] for plan in lab['table'] for n in [1,77,78,194,256])
            assert [v[2:] for v in site['states'] if v[:2]==[width,px]]==expected


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    site,lab=map(read,('site','labs'))
    check_ledger((HERE/(PREFIX+'.md')).read_text('utf8'),set(site['inputs']) & set(lab['inputs']))
    verify(lab,site)
    if '--node' in sys.argv:
        subprocess.run(NODE,cwd=ROOT,check=True)
    print('6 lessons, 24 goals, 14 snippets, 62 + 6 lab tests, 24 views, 152 states, 14 downloads')
