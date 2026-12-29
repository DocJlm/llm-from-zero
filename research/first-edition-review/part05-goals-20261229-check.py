"""Audit the 27 Part V tasks, receipts and small Git blobs without extracting archives."""
from hashlib import sha256
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile
from tempfile import TemporaryDirectory
import json
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PREFIX = 'part05-goals-20261229'
REVISION = '8675fbb6f9d15fb40dfd73b910e8bad68a2da9c0'
NODE = 'node --test --test-reporter=spec tests/window-scores.test.mjs tests/animal-prefixes.test.mjs tests/tied-tables.test.mjs tests/greedy-rounding.test.mjs tests/sampling.test.mjs tests/math-rendering.test.mjs'.split()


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
    ordered = sorted((c for c in catalog if c['kind'] == 'course' and 500 < c['order'] < 600),
                     key=lambda c: c['order'])
    assert [c['order'] for c in ordered] == list(range(501, 507))
    expected = []
    for page in ordered:
        path = 'docs/zh-cn/' + page['slug'] + '.md'
        assert path in inputs
        raw = (ROOT / path).read_text('utf8')
        goals = re.split(r'\n\S',raw.split('goals:\n')[1],maxsplit=1)[0].splitlines()
        assert goals == ['  - ' + g for g in page['goals']], path
        for number, goal in enumerate(page['goals'], 1):
            expected.append((f"[{page['order']}.{number}](../../{path})", goal))
    assert table == expected and len(table) == 27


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
    if name=='research/first-edition-review/parts05-06-replay.py':
        # This batch only used command, module, verify_labs and check_text.
        # Keep the original full-file hash and also verify the current source
        # outside the two Part VI listing readers changed in 6efcf85b2.
        frozen=subprocess.check_output(['git','show',REVISION+':'+name],cwd=ROOT)
        def used(raw):
            import ast
            lines=raw.splitlines(keepends=True)
            functions=[node for node in ast.parse(raw).body if isinstance(node,ast.FunctionDef)
                       and node.name in ('verify_listings','decoder_fragments')]
            assert len(functions)==2
            for node in reversed(functions):
                del lines[node.lineno-1:node.end_lineno]
            return b''.join(lines)
        assert used(p.read_bytes())==used(frozen)
        return frozen
    if p.is_file():
        return p.read_bytes()
    state=subprocess.check_output(['git','ls-files','-t','--',name],cwd=ROOT)
    assert state.decode().strip()=='S '+name
    return subprocess.check_output(['git','show',':'+name],cwd=ROOT)


def inputs(records):
    names={'research/first-edition-review/parts05-06-bundles.json','labs/21-language-objectives/verify_step.py'}
    for record in records:
        assert record['released']
        for path,h in record['inputs'].items():
            assert sha256(current(path)).hexdigest()==h,path
            names.add(path)
    for path in HERE.glob(PREFIX+'-*'):
        if path.resolve()!=Path(__file__).resolve() and path.suffix in {'.py','.json','.js'}:
            names.add(path.relative_to(ROOT).as_posix())
    check_git(names | {arg for arg in NODE if arg.startswith('tests/')})


def downloads(labs, archives):
    meta=json.loads((HERE/'parts05-06-bundles.json').read_bytes())[0]
    raw=current(meta['path'])
    assert sha256(raw).hexdigest()==labs['package']==meta['sha256']
    assert len(raw)==labs['bytes']==54223
    with ZipFile(BytesIO(raw)) as z:
        assert z.testzip() is None and len(z.namelist())==labs['members']==24
        for name,h in meta['members'].items():
            blob=z.read('text-language/'+name)
            assert sha256(blob).hexdigest()==h
            if name!='START.txt':
                assert current(name)==blob,name
            else:
                assert [l for l in blob.decode().splitlines() if l.startswith('python ')]==labs['starter']['commands']
    assert labs['runtime']['torch']=='2.8.0+cpu' and labs['runtime']['numpy']=='2.5.3'
    assert [(row['number'], row['checks']) for row in labs['labs']]==[(20,20),(21,22),(23,23)]
    assert labs['shifted']==170
    report=labs['starter']
    assert report['sourceUnchanged'] and len(set(report['rejected']))==9 and len(report['commands'])==6
    r=report['recomputed']
    assert r['valid_targets']==13 and r['input_bos_count']==3 and r['parameter_count']==1566
    assert r['loss_before']>r['loss_after']>r['uniform_loss']
    replay=labs['sourceReplay']
    assert [r['matches'] for r in replay['files']]==[12,12]
    assert len({r['sha256'] for r in replay['files']})==2
    assert archives['sameNotices'] and (archives['active'],archives['history'],archives['tests'])==(201,20,11)


def run_checks(samples,site):
    assert [p['order'] for p in samples['pages']]==list(range(501,507))
    assert [len(p['runs']) for p in samples['pages']]==[7,2,7,6,2,5]
    assert [(p['order'],i,k) for p in samples['pages'] for i,_,k,_ in p['runs'] if k]==[(504,3,1)]
    assert samples['borders']==dict(allCuts=13,flushRejected=True,split=[257,32,257],whole=[258,257],
                                    priority=[97,257],longest=[258,99])
    cases=samples['scoring']['scenarios']
    assert samples['scoring']['rounding']['cases']==12 and samples['scoring']['priorZip']!=samples['package']
    assert [c['stats']['valid_tokens'] for c in cases]==[8,8,8,6]
    assert [c['missing_text_positions'] for c in cases]==[[],[],[],[4,8]]
    assert site['fixtureOnly'] and not site['errors'] and not site['uploaded']
    assert (len(site['visits']),len(site['states']),len(site['links']))==(24,192,14)
    for width in (320,1280):
        assert sum(w==width and name=='labs/text-language/text-language.zip' and n==54223
                   for w,_,name,n in site['links'])==7
        for px in (17,22):
            assert {n for w,s,n,x in site['visits'] if x<=1 and w==width and s==px}==set(range(501,507))
            rows=[v[2:] for v in site['states'] if v[:2]==[width,px]]
            assert [sum(row[0]==n for row in rows) for n in range(502,507)]==[6,4,3,3,32]
            windows=[]
            for case in cases:
                table={r['position']:r['nll'] for r in case['rows']}
                for i in range(1,9):
                    windows.append([506,case['stride'],i,format(case['stats']['perplexity'],'.6f'),table.get(i)])
            assert [v for v in rows if v[0]==506]==windows


def unicode_cases():
    source=HERE/'part05-graphemes.mjs'
    with TemporaryDirectory(dir=ROOT/'research',prefix='segments-') as tmp:
        script=Path(tmp)/source.name
        script.write_bytes(source.read_bytes())
        subprocess.run(['node',str(script)],cwd=ROOT,check=True,timeout=60)
        assert json.loads(script.with_suffix('.json').read_bytes())==json.loads(source.with_suffix('.json').read_bytes())
    assert not Path(tmp).exists()


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    site,samples,labs,archives=map(read, ('site','examples','labs','archives'))
    check_ledger((HERE/(PREFIX+'.md')).read_text('utf8'),site['inputs'].keys() & samples['inputs'].keys())
    inputs([site,samples,labs,archives])
    assert labs['package']==samples['package']
    downloads(labs,archives)
    run_checks(samples,site)
    if '--unicode' in sys.argv:
        unicode_cases()
    if '--node' in sys.argv:
        subprocess.run(NODE,cwd=ROOT,check=True)
    print('6 lessons, 27 goals, 28 listings plus one expected ValueError, 65 lab tests, 24 views, 192 states, 14 downloads')
