"""Exercise the reader ZIP and the worked examples in the evaluation chapters."""
import argparse
from contextlib import redirect_stdout
import csv
from fractions import Fraction as F
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
COURSE = HERE.parents[1] / 'docs/zh-cn/course/14-evaluation-reliability'


def read(path):
    return json.loads(path.read_bytes())


def run_reader(archive, tmp):
    with ZipFile(archive) as z:
        assert z.testzip() is None
        z.extractall(tmp)
    work = tmp / 'evaluation-reliability'
    def run(script, *args, success=True):
        p = subprocess.run([sys.executable,'-B','-X','utf8',script,*args],cwd=work,capture_output=True)
        assert (p.returncode == 0) == success, p.stderr.decode('utf8','replace')
        return (p.stdout + p.stderr).decode('utf8')
    script = 'research/first-edition-review/part14-score-sheet.py'
    sheet = json.loads(run(script))
    assert sheet['total'] == dict(planned=12,complete=11,passed=3,effective=3)
    assert (sheet['micro'],sheet['macro']) == ('1/4','2/9')
    changed = work / 'research/first-edition-review/part14-cpu-sheet/E07.json'
    r = read(changed)
    r['body'] = r['body'].replace('2.4','2.5')
    changed.write_text(json.dumps(r), encoding='utf8')
    assert 'answer changed' in run(script, success=False)
    lab = 'labs/83-text-code-scoring/'
    tests = run(lab+'test_scoring.py')
    target = 'my-runs/report.json'
    run(lab+'run_lab.py','--out',target)
    assert 'already exists' in run(lab+'run_lab.py','--out',target,success=False)
    old, new = (read(work/p) for p in [lab+'results/reference-v1/report.json',target])
    for key in ['python','created_utc']:
        del new[key],old[key]
    assert new == old
    fixture = read(work/'research/reading/retention-review-fixture.json')
    stats = read(work/'research/retention-review-statistical-check-v2.json')
    delta = {}
    for task, counts in fixture['paired_tasks'].items():
        n = sum(counts.values())
        delta[task] = F(counts['after_only'] - counts['before_only'], n)
        assert str(delta[task]) == stats['paired_metrics'][task]['net_accuracy_change']['fraction']
    return dict(sheet=sheet,rejected_changed_answer=True,scoring_tests=tests.strip(),refused_overwrite=True,
                score_report_fields_matched=list(new),paired_delta={k:str(v) for k,v in delta.items()})


def check_chapters():
    text = (COURSE/'scoring-text-and-code.md').read_text('utf8')
    blocks = re.findall(r'```python\n(.*?)\n```',text,re.S)
    assert len(blocks) == 6
    env = dict(prediction=' 北京 ',reference='北京')
    assert not eval(compile(blocks[0],'<exact>','eval'),env)
    assert eval(compile(blocks[1],'<strip>','eval'),env)
    with redirect_stdout(StringIO()) as out:
        exec(compile(blocks[2],'<overlap>','exec'),env)
    assert out.getvalue().strip() == '2/3 1 4/5'
    env.update(predicted=['学','习'], reference=['习','学'])
    exec(compile(blocks[3],'<lcs>','exec'),env)
    assert env['table'][-1][-1] == 1
    for part in blocks[4:]:
        exec(compile(part,'<fixed functions>','exec'),env)
    xs = [2,-3,0,2,1]
    assert env['comprehension'](xs) == env['append_loop'](xs) == [2,0,2,1]
    assert env['positive_only_bug'](xs) == [2,2,1] and env['sorted_unique_bug'](xs) == [0,1,2]
    main = (COURSE/'calibrating-confidence.md').read_text('utf8')
    data = list(csv.DictReader(StringIO(re.search(r'```csv\n(.*?)\n```',main,re.S)[1])))
    points = [(F(r['p']),int(r['y'])) for r in data]
    brier = sum((p-y)**2 for p,y in points)/len(points)
    groups = [[(p,y) for p,y in points if (p < F(1,2)) == left] for left in [True,False]]
    ece = sum(abs(sum(p-y for p,y in g)) for g in groups)/len(points)
    assert brier == F(87,400) and ece == F(1,8)
    # Independently check the paper examples in 1409, 1411 and 1412.
    gradient = 2*(5-3)
    assert [5 - rate*gradient for rate in [F(1,4),F(1,10),-F(1,4)]] == [4,F(23,5),6]
    readout = lambda abc: 2*abc[0]+abc[1]
    assert readout([1,1,1]) == readout([1,1,-1]) == 3
    a,b = F(3,5),F(4,5)
    decode = lambda f: [f[0]+a*f[2], f[1]+b*f[2]]
    assert decode([0,0,1]) == decode([a,b,0]) == [a,b] and a*a+b*b == 1
    return dict(executed_blocks=len(blocks),brier=str(brier),ece=str(ece),gradient=gradient,
                unchanged_readout=3,equal_decodings=[str(a),str(b)])


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('archive',type=Path)
    args = parser.parse_args()
    with TemporaryDirectory(prefix='llm0-evaluation-check-') as d:
        result = dict(archive_sha256=sha256(args.archive.read_bytes()).hexdigest(),
                      reader=run_reader(args.archive,Path(d)),chapter_examples=check_chapters())
    (HERE/'part14-reader-check.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print(result)
