"""Compare the 54 historical Python listings by content and check both added examples."""
from hashlib import sha256
from importlib import import_module
from pathlib import Path
import json
import math
import re
import statistics
import subprocess
import sys

SELF = Path(__file__).resolve()
HERE = SELF.parent
ROOT = HERE.parents[1]
SOURCE = 'a0a86e03cb64b7e4948f48fa2775100feacd21cc'
LABEL = '002b06e7aa54fdf1206f298bb96e069c90bb088e'
PAGES = ROOT/'docs/zh-cn/course/04-neural-networks'


def read(rev, path):
    return subprocess.check_output(['git', 'show', rev + ':' + path.relative_to(ROOT).as_posix()], cwd=ROOT)


def blocks(raw):
    text = raw.decode('utf8').replace('\r\n', '\n')
    return {i:code for i, (lang,code) in enumerate(re.findall(r'^`{3}([^\n]*)\n(.*?)^`{3}', text, re.S|re.M))
            if lang == 'python'}


def inventory():
    src = HERE/'part04-cpu.json'
    assert read(SOURCE, src) == src.read_bytes()
    baseline = json.loads(src.read_bytes())
    original = {}
    labels = {}
    for row in baseline['pages']:
        n = row['number']
        p = PAGES/(row['chapter'] + '.md')
        orig = read(SOURCE, p)
        now = read(LABEL, p)
        assert sha256(orig).hexdigest() == row['sha256'], n
        a, b = blocks(orig), blocks(now)
        assert [r['fence'] for r in row['runs']] == list(a)
        assert len(set(b.values())) == len(b)
        old = {next(j for j in b if b[j] == a[r['fence']]): r for r in row['runs']}
        assert sorted(old) == list(old)
        labels[n] = dict(sha256=sha256(now).hexdigest(), unchangedPage=orig==now, oldFences=[
            old[i]['fence'] if i in old else None for i in b])
        original[n] = (b, old)
    assert [(n, j) for n, (b, old) in original.items() for j in b if j not in old] == [(403,4),(407,4)]
    return labels, original


def check_result(n, j, text, old):
    if n==413 and j in old and old[j]['fence']==6:
        assert text.startswith('每组折算的一次前向微秒数： ')
        line, med, shape = text.splitlines()
        values = json.loads(line.split('： ')[1])
        assert len(values)==5 and all(math.isfinite(t) and t>0 for t in values)
        assert math.isclose(float(med.split('： ')[1]), statistics.median(values), rel_tol=1e-12)
        assert shape == '结果检查： torch.Size([288, 3])'
        return 'timing'
    if j in old:
        assert old[j]['stdout']==text, (n, j, old[j]['stdout'][:200], text[:200])
        return 'sameOutput'
    if n==403:
        assert [float(x) for x in text.splitlines()]==[8,4]
    else:
        assert n==407
        expected = []
        for order in [[0,1,2,3],[0,1,3,2]]:
            residuals = [-1,-1,0,-1]
            total = sum(residuals[i]**2 for i in order[:3])
            expected.append([order[-1],3,total,total/3,total/4])
        assert [[float(x) for x in line.split()] for line in text.splitlines()]==expected
    return 'newOutput'


def replay():
    runner = import_module('part04-cpu')
    assert sys.version_info[:2]==(3,12)
    assert runner.numpy.__version__=='2.5.3' and runner.torch.__version__=='2.8.0+cpu'
    labels, original = inventory()
    pages = runner.check_pages()
    rows = []
    for page in pages:
        n = page['number']
        assert page['sha256']==labels[n]['sha256'], n
        b, old = original[n]
        assert [r['fence'] for r in page['runs']]==list(b)
        for row in page['runs']:
            j, text = row['fence'], row['stdout']
            assert not row['stderr'], (n,j,row['stderr'][:140])
            status = check_result(n,j,text,old)
            rows.append([n,j,status,sha256(text.encode()).hexdigest() if status=='sameOutput' else text])
    return dict(reference=SOURCE, inspected=LABEL, inputs={str(k):v for k,v in labels.items()},
                python=sys.version.split()[0], torch=runner.torch.__version__, numpy=runner.numpy.__version__,
                device=str(runner.torch.tensor(0).device), rows=rows)


def verify(data):
    labels, original = inventory()
    assert data['reference']==SOURCE and data['inspected']==LABEL
    assert data['inputs']=={str(k):v for k,v in labels.items()}
    assert data['torch']=='2.8.0+cpu' and data['numpy']=='2.5.3' and data['device']=='cpu'
    expected = [(n,j) for n,(b,old) in original.items() for j in b]
    assert len(expected)==56 and [(n,j) for n,j,*_ in data['rows']]==expected
    for n,j,status,value in data['rows']:
        old = original[n][1]
        if status=='sameOutput':
            assert value == sha256(old[j]['stdout'].encode()).hexdigest()
        else:
            assert check_result(n,j,value,old)==status
    assert sum(r[2]=='sameOutput' for r in data['rows'])==53
    assert [(n,j) for n,j,status,value in data['rows'] if status=='timing'] == [(413,7)]
    print('54 prior, two additions, 53 identical outputs, one timing check')
    for row in data['rows']:
        if row[2]=='newOutput':
            print(row)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    out = SELF.with_suffix('.json')
    if '--replay' in sys.argv:
        report = replay()
        verify(report)
        if '--record' in sys.argv:
            out.write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
    else:
        verify(json.loads(out.read_bytes()))
