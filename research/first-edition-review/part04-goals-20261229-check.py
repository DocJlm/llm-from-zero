"""Audit the 56 Part IV tasks, receipts and small Git blobs without extracting archives."""
from hashlib import sha256
from pathlib import Path
import json
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PREFIX = 'part04-goals-20261229'
REVISION = '5963b0d8e1459685183b83bece4fbfd31fe2211b'
NODE = 'node --test --test-reporter=spec tests/xor-weights.test.mjs tests/record-pairing.test.mjs tests/math-rendering.test.mjs tests/math-lean.test.mjs'.split()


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
    ordered = sorted((c for c in catalog if c['kind'] == 'course' and 400 < c['order'] < 500),
                     key=lambda c: c['order'])
    assert [c['order'] for c in ordered] == list(range(401, 414))
    expected = []
    for page in ordered:
        path = 'docs/zh-cn/' + page['slug'] + '.md'
        assert path in inputs
        raw = (ROOT / path).read_text('utf8')
        goals = raw.split('goals:\n')[1].split('\nsources:')[0].splitlines()
        assert goals == ['  - ' + g for g in page['goals']], path
        for number, goal in enumerate(page['goals'], 1):
            expected.append((f"[{page['order']}.{number}](../../{path})", goal))
    assert table == expected and len(table) == 56


def check_git(names):
    entries = sorted(names)
    request = ''.join(REVISION + ':' + name + '\n' for name in entries).encode()
    result = subprocess.check_output(['git', 'cat-file', '--batch'], input=request, cwd=ROOT)
    for name in entries:
        header, result = result.split(b'\n', 1)
        oid, kind, count = header.split()
        assert kind == b'blob'
        end = int(count)
        assert result[:end] == (ROOT / name).read_bytes() and result[end:end+1] == b'\n', name
        result = result[end+1:]
    assert not result


def check_inputs(site, examples, labs):
    names = set()
    for evidence in [site, examples, labs]:
        for name, checksum in evidence['inputs'].items():
            assert sha256((ROOT / name).read_bytes()).hexdigest() == checksum, name
            names.add(name)
    for path in HERE.glob(PREFIX + '-*'):
        if path.resolve() != Path(__file__).resolve() and path.suffix in {'.js', '.json', '.py'}:
            names.add(path.relative_to(ROOT).as_posix())
    check_git(names | {arg for arg in NODE if arg.startswith('tests/')})
    archive = 'docs/public/labs/neural-networks/neural-networks-v1.zip'
    for rev in ('HEAD', REVISION):
        data = subprocess.check_output(['git', 'show', rev + ':' + archive], cwd=ROOT)
        assert sha256(data).hexdigest() == labs['archive_sha256'] and len(data) == labs['bytes']
    if (ROOT / archive).exists():
        assert data == (ROOT / archive).read_bytes()


def check_cases(cases, examples):
    for receipt in (cases, examples):
        assert receipt['python'] == '3.12.14' and receipt['torch'] == '2.8.0+cpu'
    assert examples['numpy'] == '2.5.3'
    rows = examples['rows']
    assert len(set((n,i) for n,i,*_ in rows)) == len(rows) == 61
    assert {n for n,*_ in rows} == set(range(401,414))
    assert sum(label=='sameOutput' for n,i,label,v in rows) == 52
    assert sum(label=='newOutput' for n,i,label,v in rows) == 2
    assert {label for n,i,label,v in rows} == {'sameOutput','newOutput','timing','shared','allocation',
                                               'generator','differentShapeAndType','axes','fixedBudget'}
    for name,h in examples['inputs'].items():
        if not name.endswith('.md'):
            continue
        raw = (ROOT / name).read_text('utf8')
        n = int(re.search(r'^order: (\d+)$',raw,re.M)[1])
        assert len(re.findall('^'+chr(96)*3+'python$',raw,re.M)) == sum(order==n for order,*_ in rows)
    assert len(cases['weights']) == 4 and cases['weights'][-1]['scores'] == [-1,1,1,0]
    regression = cases['regression']
    assert regression['history'] == 100 and regression['final']['step'] == 99
    assert abs(regression['swapped'] - 5.593125) < 1e-12
    assert len(regression['moments']) == 7
    for mean,var,q in regression['moments']:
        assert abs(q-mean**2-var) < 1e-11
    assert len(cases['updates']) == 4 and max(r['maxError'] for r in cases['updates']) < 2e-15
    assert cases['batches']['shapes'] == [[[3],[3]],[[],[1]]]
    assert [round(x,6) for x in cases['batches']['ce']] == [0.287682,0.693147]
    mode = cases['mode']
    assert mode['mixedModeRestored'] and mode['gradientAndRngUnchanged'] and mode['nextLr'] == [.005,.01]
    assert [round(x,6) for x in mode['weights']] == [1.,.2] and mode['bytes'] == [972,736]


def check_labs(labs):
    assert labs['released'] and labs['members'] == 34 and len(labs['newOrChanged']) == 5
    assert labs['numpy'] == '2.5.3' and labs['torch'] == '2.8.0+cpu'
    assert list(labs['checks'].values()) == [23,27,27,19,19]
    assert labs['defaultSummaryFields'].keys() == labs['checks'].keys()
    assert labs['cut'] == 17 and labs['widget_rows_verified'] == 48
    assert labs['lab16HistoryEqual'] and labs['resumed']['resumed_steps'] == [4,5,6]
    assert len(labs['padding']) == 4 and all(abs(a-v['both'])<1e-12 for _,_,a,v in labs['padding'])
    assert labs['precisionMatchesPrior'] and labs['normalizationChecked']
    assert labs['equal_model_optimizer_best_and_history'] and labs['historyMatchesPrior']
    assert labs['held_out_absent_during_training'] and labs['wrongSelectedStepRejected']
    assert len(labs['tested_rejections']) == 5
    assert [(r['last'],r['selected'],r['changed']) for r in labs['selection'] if r['verified']] == [
        (17,11,48), (48,11,49)]
    assert labs['validationAndTest'] == dict(selected=11,hits=5,total=6,majority=2)


def check_site(site, labs, cases):
    assert site['fixtureOnly'] and site['released'] and not site['errors'] and not site['uploaded']
    assert (len(site['visits']),len(site['states']),len(site['links'])) == (52,104,16)
    archive = 'labs/neural-networks/neural-networks-v1.zip'
    trace = json.loads((ROOT/'docs/.vitepress/theme/data/topic-storage.json').read_bytes())['trace']
    for w in [320,1280]:
        assert len({src for width,src in site['images'] if width==w}) == 4
        assert sum(width==w and path==archive and size==labs['bytes'] for width,_,path,size in site['links']) == 8
        for px in [17,22]:
            assert {k for a,b,k,x in site['visits'] if (a,b)==(w,px) and x<=1} == set(range(401,414))
            observed = [r[2:] for r in site['states'] if r[:2]==[w,px]]
            expected = []
            for row in cases['weights']:
                for i,z in enumerate(row['scores']):
                    expected.append([401,row['doubled'],row['transposed'],i,z,(z>=0)!=(i in (1,2))])
            for step in [10,11,13,17,48]:
                item = trace[step-1]
                expected.extend([[411,step,False,item['selected'],0],[411,step,True,step,item['changed']]])
            assert observed == expected


if __name__ == '__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    site, examples, labs, cases = map(read, ('site','examples','labs','cases'))
    check_ledger((HERE / (PREFIX + '.md')).read_text('utf8'), site['inputs'].keys() & examples['inputs'].keys())
    check_inputs(site, examples, labs)
    check_cases(cases, examples)
    check_labs(labs)
    check_site(site, labs, cases)
    if '--node' in sys.argv:
        subprocess.run(NODE, cwd=ROOT, check=True)
    print('13 lessons, 56 goals, 61 listings, 115 lab tests, 52 page checks, 104 states, 16 downloads')
