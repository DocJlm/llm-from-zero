"""Audit the 17 Part VII tasks, receipts and small Git blobs without extracting archives."""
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
PREFIX = 'part07-goals-20261229'
REVISION = '981f9550d13ee137c8d84d9abf8773c003f6a8db'
NODE = 'node --test --test-concurrency=1 --test-reporter=spec tests/evaluation-steps.test.mjs tests/training-rates.test.mjs tests/evaluation-units.test.mjs tests/window-scores.test.mjs tests/math-rendering.test.mjs'.split()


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
    ordered = sorted((c for c in catalog if c['kind'] == 'course' and 700 < c['order'] < 800),
                     key=lambda c: c['order'])
    assert [c['order'] for c in ordered] == list(range(701, 705))
    expected = []
    for page in ordered:
        path = 'docs/zh-cn/' + page['slug'] + '.md'
        assert path in inputs
        raw = (ROOT / path).read_text('utf8')
        goals = re.split(r'\n\S',raw.split('goals:\n')[1],maxsplit=1)[0].splitlines()
        assert goals == ['  - ' + g for g in page['goals']], path
        for number, goal in enumerate(page['goals'], 1):
            expected.append((f"[{page['order']}.{number}](../../{path})", goal))
    assert table == expected and len(table) == 17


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
    assert not site['errors'] and (len(site['visits']),len(site['states']),len(site['links']))==(16,96,8)
    for files in [lab['inputs'],site['inputs']]:
        for key,h in files.items():
            assert sha256(current(key)).hexdigest()==h,key
    meta=json.loads((HERE/'part07-bundle.json').read_bytes())
    raw=current(meta['archive'])
    assert sha256(raw).hexdigest()==lab['package']==meta['sha256']
    assert len(raw)==meta['bytes']==lab['bytes']==6426579
    names=set(lab['inputs']) | set(site['inputs']) | {meta['archive']}
    with ZipFile(BytesIO(raw)) as z:
        assert len(z.namelist())==lab['members']==len(meta['members'])==46
        for name,h in meta['members'].items():
            data=z.read('first-training/'+name)
            assert sha256(data).hexdigest()==h
            if name!='START.txt':
                assert data==current(name),name
                names.add(name)
        report=json.loads(z.read('first-training/labs/30-first-lm-training/outputs/formal-20260920/report.json'))
    for suffix in ('-labs.py','-labs.json','-site.py','-site.js','-site.json'):
        names.add((HERE/(PREFIX+suffix)).relative_to(ROOT).as_posix())
    check_git(names | {p for p in NODE if p.startswith('tests/')})
    assert lab['runs']==[3,3,2,2] and lab['sameStdout'] and lab['sameNonListingFields']
    assert lab['tests']=={'30-first-lm-training':26,'32-training-upgrade':21}
    assert lab['torch']=='2.8.0+cpu' and not lab['cuda'] and lab['matched_samples']==6
    assert lab['resumed']==[2,30,31,0] and lab['last_micro']==[4,4,4,2]
    assert sum(row[2] for row in lab['first'])==94
    points=json.loads(current('docs/.vitepress/theme/data/first-evaluations.json'))
    assert points==[dict(step=x['step'],training=x['train']['mean_nll'],validation=x['validation']['mean_nll'])
                    for x in report['evaluations']]
    assert [c['winner'] for c in lab['choices']]==[60,80,100]
    for width in (320,1280):
        assert sorted(k for w,k,path,n,h in site['links'] if w==width and path=='labs/first-training/first-training.zip'
                      and n==len(raw) and h==lab['package'])==list(range(701,705))
        for px in (17,22):
            assert sorted(k for w,s,k,x in site['visits'] if x<=1 and w==width and s==px)==list(range(701,705))
            expected=[]
            for k in range(701,705):
                expected.append([k,'exercise',px==17])
                if k==702:
                    expected.extend([702,c['interval'],i] for c in lab['choices'] for i in c['steps'])
            assert [v[2:] for v in site['states'] if v[:2]==[width,px]]==expected


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    site,lab=map(read,('site','labs'))
    check_ledger((HERE/(PREFIX+'.md')).read_text('utf8'),set(site['inputs']) & set(lab['inputs']))
    verify(lab,site)
    if '--node' in sys.argv:
        subprocess.run(NODE,cwd=ROOT,check=True)
    print('4 lessons, 17 goals, 10 snippets, 47 lab tests, 16 views, 96 states, 8 downloads')
