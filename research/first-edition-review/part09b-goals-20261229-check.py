"""Check objectives 903 and 904 against the fixed CPU trace and the local VitePress build."""
from importlib import import_module
from unittest.mock import patch
from hashlib import sha256
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile
import json
import math
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PREFIX = 'part09b-goals-20261229'
REVISION = '9ab0279e0baa9851c269623de28c46c8f03eeb24'
NODE = 'node --test --test-reporter=tap --test-concurrency=2 tests/second-block.test.mjs tests/compare-lengths.test.mjs tests/course-directory.test.mjs tests/lab-directory.test.mjs'.split()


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
    ordered = sorted((c for c in catalog if c['kind'] == 'course' and c['order'] in (903,904)),
                     key=lambda c: c['order'])
    assert [c['order'] for c in ordered] == list(range(903, 905))
    expected = []
    for page in ordered:
        path = 'docs/zh-cn/' + page['slug'] + '.md'
        assert path in inputs
        raw = (ROOT / path).read_text('utf8')
        goals = re.split(r'\n\S',raw.split('goals:\n')[1],maxsplit=1)[0].splitlines()
        assert goals == ['  - ' + g for g in page['goals']], path
        for number, goal in enumerate(page['goals'], 1):
            expected.append((f"[{page['order']}.{number}](../../{path})", goal))
    assert table == expected and len(table) == 8


def check(lab,site):
    assert not site['errors'] and not site['uploaded'] and site['fixtureOnly']
    assert lab['released'] and site['released']
    pack=lab['archive']
    art='docs/.vitepress/theme/data/second-block.json'
    names=set(site['inputs']) | set(lab['pages']) | {pack['path'],'labs/43-attention-positions/attention_positions.py'}
    names.update('research/first-edition-review/'+PREFIX+suffix
                 for suffix in ('-labs.py','-labs.json','-site.py','-site.js','-site.json'))
    names.update(k for k in NODE if k.startswith('tests/'))
    # Use the same sparse Git reader on the new fixed author revision.
    first=import_module('part09a-goals-20261229-check')
    with patch.object(first,'REVISION',REVISION):
        files=dict(first.frozen_files(names))
    sha=lambda raw:sha256(raw).hexdigest()
    for entries in (lab['pages'],site['inputs']):
        assert all(sha(files[key])==value for key,value in entries.items())
    assert sha(files['research/first-edition-review/'+PREFIX+'-labs.py'])==lab['driver']
    archive=files[pack['path']]
    assert sha(archive)==pack['sha256'] and len(archive)==pack['bytes']
    with ZipFile(BytesIO(archive)) as z:
        assert z.testzip() is None
        path='labs/43-attention-positions/attention_positions.py'
        assert files[path]==z.read('architecture-experiments/'+path) and sha(files[path])==lab['source']
        raw=z.read('architecture-experiments/labs/43-attention-positions/runs/2026-09-20-cpu-v1/report.json')
        assert sha(raw)==lab['report']
        report=json.loads(raw)
    assert len(lab['listings'])==7
    assert lab['cases']==json.loads(files[art]) and len(lab['cases'])==32
    assert len(site['states'])==136 and len(site['visits'])==8 and len(site['links'])==4
    assert lab['group']['permuted']<2e-16 and round(lab['group']['unmatched'],6)==0.873580
    for g in lab['group']['gradients'].values():
        assert g['sumError']<3e-15 and g['meanError']>.1
        assert math.isclose(sum(g['first']),g['total'],abs_tol=1e-14)
    assert [s['scale'] for s in lab['runs']]==[1,2]
    for s in lab['runs']:
        assert s['count']==64 and max(s['maxErrors'].values())<4e-15
        assert s['detached']['output']<1e-15 and s['detached']['input']>1 and s['detached']['v']>1.7
    for row in lab['cases']:
        pos,head=row['position'],row['head']
        assert row['kv']==head//2 and row['last']==(pos-3 if row['mode']=='mask' else pos)
        if row['mode']=='standard':
            expected=report['probabilities'][0][head][pos][:5]
            assert [round(x,9) for x in expected]==row['probabilities']
    for width in (320,1280):
        assert sorted(k for w,k,path,n,h in site['links'] if w==width and
                      'docs/public/'+path==pack['path'] and n==len(archive) and h==pack['sha256'])==[903,904]
        for size in (17,22):
            assert [k for w,p,k,d in site['visits'] if w==width and p==size and d<=1]==[903,904]
            rows=[[k,'exercise',size==17] for k in (903,904)]
            rows.extend([904,r['mode'],r['position'],r['head'],r['last']] for r in lab['cases'])
            assert [s[2:] for s in site['states'] if s[:2]==[width,size]]==rows


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    site,lab=map(read,('site','labs'))
    check_ledger((HERE/(PREFIX+'.md')).read_text('utf8'),set(site['inputs']) & set(lab['pages']))
    check(lab,site)
    if '--node' in sys.argv:
        subprocess.run(NODE,cwd=ROOT,check=True)
    print('903-904, 8 goals, 7 snippets, 128 chunking checks, 8 views, 136 states, 4 downloads')
