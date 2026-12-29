"""Audit the 24 Part VI tasks, receipts and small Git blobs without extracting archives."""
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
PREFIX = 'part06-goals-20261229'
REVISION = '6efcf85b2d1658e7b330bcacc51af5a8d77c3a57'
NODE = 'node --test --test-concurrency=1 --test-reporter=spec tests/head-layout.test.mjs tests/attention.test.mjs tests/decoder-calls.test.mjs tests/attention-budget.test.mjs tests/attention-entries.test.mjs tests/math-rendering.test.mjs'.split()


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
    ordered = sorted((c for c in catalog if c['kind'] == 'course' and 600 < c['order'] < 700),
                     key=lambda c: c['order'])
    assert [c['order'] for c in ordered] == list(range(601, 607))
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


def check_git(names):
    entries = sorted(names)
    request = ''.join(REVISION + ':' + name + '\n' for name in entries).encode()
    result = subprocess.check_output(['git', 'cat-file', '--batch'], input=request, cwd=ROOT)
    for name in entries:
        header, result = result.split(b'\n', 1)
        oid, kind, count = header.split()
        assert kind == b'blob'
        end = int(count)
        assert result[:end] == current(name) and result[end:end+1] == b'\n', name
        result = result[end+1:]
    assert not result


def current(name):
    p=ROOT/name
    if p.is_file():
        return p.read_bytes()
    state=subprocess.check_output(['git','ls-files','-t','--',name],cwd=ROOT)
    assert state.decode().strip()=='S '+name
    return subprocess.check_output(['git','show',':'+name],cwd=ROOT)


def verify(lab, site):
    assert site['released'] and lab['released'] and site['fixtureOnly'] and not site['uploaded']
    assert not site['errors'] and (len(site['visits']),len(site['states']),len(site['links']))==(24,96,12)
    for files in [lab['sources'],site['inputs'],{r['file']:r['sha256'] for r in lab['pages']}]:
        for key,h in files.items():
            assert sha256(current(key)).hexdigest()==h,key
    meta=json.loads((HERE/'parts05-06-bundles.json').read_bytes())[1]
    raw=current(meta['path'])
    assert sha256(raw).hexdigest()==lab['package']==meta['sha256']
    assert len(raw)==meta['bytes']==lab['bytes']==37632
    names=set(lab['sources']) | set(site['inputs']) | {meta['path']}
    with ZipFile(BytesIO(raw)) as z:
        assert len(z.namelist())==lab['members']==len(meta['members'])==16
        for name,h in meta['members'].items():
            data=z.read('transformer-basics/'+name)
            assert sha256(data).hexdigest()==h
            if name!='START.txt':
                assert data==current(name),name
                names.add(name)
    for suffix in ('-labs.py','-labs.json','-site.py','-site.js','-site.json'):
        names.add((HERE/(PREFIX+suffix)).relative_to(ROOT).as_posix())
    check_git(names | {p for p in NODE if p.startswith('tests/')})
    assert [(p['order'],p['goals'],p['exercises']) for p in lab['pages']]==[(n,4,6) for n in range(601,607)]
    assert lab['codes']==[2,1,1,2,2,8] and lab['fragments']['blocks']==6
    assert list(map(len,lab['listings']))==[1,1,1,2,1,2]
    assert [p['checks'] for p in lab['labs']]==[22,26,24]
    assert lab['cache']==dict(full=[10,15,20],upper_left=10,explicit=20)
    d=lab['decoder']
    assert d['logits']==56 and d['forbidden_max']==0 and d['min_visible_norm']>0
    assert (d['copied'],d['tied'])==(1936,1880) and abs(d['mean']-lab['fragments']['nll'])<1e-12
    assert lab['torch']=='2.8.0+cpu' and lab['mask']['valid_targets']==[2,4]
    for width in (320,1280):
        assert sorted(k for w,k,path,n,h in site['links'] if w==width and path=='labs/transformer-basics/transformer-basics.zip'
                      and n==len(raw) and h==lab['package'])==list(range(601,607))
        for px in (17,22):
            assert sorted(k for w,s,k,x in site['visits'] if x<=1 and w==width and s==px)==list(range(601,607))
            expected=[[602,c['mode'],c['changed'],i] for c in lab['attention'] for i in range(3)]
            expected.extend([603,c['direct'],c['changed']] for c in lab['layouts'])
            expected.extend([k,'open',px==17] for k in (605,606))
            assert [v[2:] for v in site['states'] if v[:2]==[width,px]]==expected


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    site,lab=map(read, ('site','labs'))
    check_ledger((HERE/(PREFIX+'.md')).read_text('utf8'),set(site['inputs']) & {r['file'] for r in lab['pages']})
    verify(lab,site)
    if '--node' in sys.argv:
        subprocess.run(NODE,cwd=ROOT,check=True)
    print('6 lessons, 24 goals, 16 snippets, 72 lab tests, 56 logits, 24 views, 96 states, 12 downloads')
