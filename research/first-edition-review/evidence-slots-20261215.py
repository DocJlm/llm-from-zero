"""Verify the two H08 views and the third-slot counterfactual using the unmodified download."""
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import re
import sys
import subprocess

from part17_reader_zip import ROOT,HERE,digest,read,write

LAB = 'labs/92-rag-evaluation/'
COURSE = 'docs/zh-cn/course/15-applications/retrieval-answer-evaluation.md'
FILES = [COURSE, 'docs/.vitepress/theme/components/EvidenceSlots.vue',
         'docs/.vitepress/theme/utils/evidence-slots.mjs', 'tests/evidence-slots.test.mjs']


def check(root):
    package = 'labs/application-retrieval/application-retrieval.zip'
    archive = ROOT/'docs/public'/package
    h, = [line.split()[0] for line in (ROOT/'docs/public/labs/archive-checksums.txt').read_text().splitlines()
          if line.split()[1] == package]
    assert digest(archive) == h
    with ZipFile(archive) as z:
        for name in z.namelist():
            assert name.startswith('application-retrieval/')
            target = (root/name).resolve()
            assert target.is_relative_to(root)
            if not name.endswith('/'):
                target.parent.mkdir(exist_ok=True,parents=True)
                with target.open('xb') as f:
                    f.write(z.read(name))
        entries = len(z.namelist())
    base = root/'application-retrieval'
    for name in ['evaluate.py','metric-cases.json']:
        assert digest(base/LAB/name) == digest(ROOT/LAB/name)
    def run(*args):
        command = [sys.executable,'-B','-I','-S','-X','utf8',*args]
        p = subprocess.run(command,cwd=base,capture_output=True,timeout=120)
        assert p.returncode == 0, p.stderr[-400:]
        return p
    checks = run('-m','unittest','discover','-s',LAB,'-p','test_evaluate.py','-v')
    assert checks.stderr.strip().endswith(b'OK')
    tests = int(re.search(rb'Ran (\d+) tests',checks.stderr).group(1))
    run(LAB+'evaluate.py','--output','results/my-run')
    report = read(base/LAB/'results/my-run/report.json')
    reference = read(base/LAB/'results/reference-v1/report.json')
    # The reader ZIP has its own path-adjusted inputs and records their actual hashes.
    original = read(ROOT/LAB/'results/reference-v1/report.json')
    different = {k for k in original if original[k] != reference[k]}
    assert original.keys() == reference.keys()
    assert different == {'input_file_hashes','source_file_hashes','artifacts'}
    bindings = {}
    for k in sorted(different):
        old, new = next((a,b) for a,b in zip(original[k],reference[k],strict=True) if a!=b)
        assert sum(a!=b for a,b in zip(original[k],reference[k])) == 1
        assert old | {'sha256':new['sha256']} == new
        for directory, item in [(ROOT,old),(base,new)]:
            file = directory/item['path']
            assert file.stat().st_size == item['bytes'] and digest(file) == item['sha256']
        bindings[k] = dict(path=old['path'], original=old['sha256'], reader=new['sha256'])
    assert not report['model_execution']
    for field in ['math_cases','math_policy_variants','case_results']:
        assert report[field] == reference[field]
    rows = {}
    for label, field in [('H08','math_cases'),('H08_group_first_then_cutoff','math_policy_variants')]:
        item, = [r for r in report[field] if r['case_id']==label]
        row, = [r for r in item['results'] if r['k']==2]
        rows[label] = dict(ids=row['ranking_prefix'], recall=row['recall']['fraction'])
    assert rows['H08'] == dict(ids=['A','A_copy'],recall='2/3')
    assert rows['H08_group_first_then_cutoff'] == dict(ids=['G1','G3'],recall='1/2')
    # Use the same Python scorer on both rankings. Never write over the frozen exercise.
    extra = run('-c',"""
import sys, json
sys.path.insert(0,'labs/92-rag-evaluation')
import evaluate as e
h, = [c for c in e.read(e.LAB/'metric-cases.json')['cases'] if c['case_id']=='H08']
e.validate_math(h)
g = h['groups']
grade = {g[k]:v for k,v in h['grades'].items()}
summary = {}
for end in ('D','B'):
    ranking = h['ranking'][:2]+[end]
    record = e.score_ranking(h['grades'],ranking,2)
    item = dict(record=record['recall']['fraction'])
    for key, raw in [('cut_first',ranking[:2]),('group_first',ranking)]:
        unique = list(dict.fromkeys(g[x] for x in raw))
        row = e.score_ranking(grade,unique,2)
        item[key] = dict(ids=row['ranking_prefix'],hits=row['hits'],denominator=row['relevant_total'])
    summary[end] = item
print(json.dumps(summary))
""")
    comparison = json.loads(extra.stdout)
    for label in ['D','B']:
        row = comparison[label]
        assert row['record'] == '2/3'
        assert row['cut_first'] == dict(ids=['G1'],hits=1,denominator=2)
        assert row['group_first'] == dict(ids=['G1','G3' if label=='D' else 'G2'],
                                         hits=1 if label=='D' else 2,denominator=2)
    return dict(archive=h,entries=entries,tests=tests,report_matches=['math_cases','math_policy_variants','case_results'],
                recorded=rows,comparison=comparison,changed_hash_fields=bindings,model_execution=False,
                inputs={n:digest(ROOT/n) for n in FILES},script=digest(Path(__file__)))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    with TemporaryDirectory() as td:
        result = check(Path(td).resolve())
    write(Path(__file__).with_suffix('.json'),result)
    print(result['tests'],result['recorded'],result['comparison'])
