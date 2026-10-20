"""Independent aggregation plus real out-of-repository CLI boundary checks."""
import hashlib
import json
import math
import shutil
import subprocess
import sys
import tempfile
import time
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / 'labs/124-research-reporting'
OUT = ROOT / 'research/research-reporting-check-v1'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')


if OUT.exists():
    raise SystemExit('output exists')
OUT.mkdir()
(OUT / Path(__file__).name).write_bytes(Path(__file__).read_bytes())
lock = json.loads((LAB / 'source-lock-v1.json').read_text('utf-8'))
verified = []
for row in lock['files']:
    frozen = (LAB / row['path']).read_bytes()
    original = (ROOT / row['original']).read_bytes()
    committed = subprocess.check_output(['git', 'show', lock['parent_commit']+':'+row['original']], cwd=ROOT)
    assert frozen == original == committed
    assert hashlib.sha256(frozen).hexdigest() == row['sha256'] and len(frozen) == row['bytes']
    verified.append(row['id'])

# Derive coverage again from raw set membership, not cached all_required/coverage fields.
rows = [json.loads(x) for x in (LAB / 'evidence-v1/questions.jsonl').read_text('utf-8').splitlines()]
assert len(rows) == len({(x['question_id'], x['policy']) for x in rows}) == 48
assert len({x['parent_id'] for x in rows}) == 6
derived = []
summary = json.loads((LAB / 'evidence-v1/evidence.json').read_text('utf-8'))
for expected in summary['metrics']:
    subset = [x for x in rows if x['policy'] == expected['policy'] and (expected['split']=='all' or x['split']==expected['split'])]
    n = full = covered = required = unknown = limited = 0
    ratios = []
    for x in subset:
        assert x['answer_correctness'] is None
        if not x['answerable']:
            assert x['all_required'] is None and x['coverage'] is None
            unknown += 1
            limited += int(x['limitation_present'])
            continue
        r, s = set(x['required_ids']), set(x['retained_ids'])
        assert r and len(r) == len(x['required_ids'])
        c = len(r & s)
        assert set(x['covered_ids']) == r & s and set(x['missing_ids']) == r - s
        assert x['all_required'] == (r <= s) and math.isclose(x['coverage'], c/len(r), abs_tol=1e-12)
        n += 1; full += int(r <= s); covered += c; required += len(r)
        ratios.append(Fraction(c, len(r)))
    macro = sum(ratios, Fraction()) / n
    assert (n, full, covered, required, unknown, limited) == tuple(expected[k] for k in ['answerable','all_required_count','covered_paragraphs','required_paragraphs','unanswerable','unknown_limitation_present'])
    assert math.isclose(float(macro), expected['coverage_macro'], abs_tol=1e-12)
    derived.append({'policy': expected['policy'], 'split': expected['split'], 'n': n, 'full': full,
                    'covered': covered, 'required': required, 'macro_exact': str(macro)})

cap = json.loads((LAB / 'evidence-v1/capability.json').read_text('utf-8'))
total = 0
for model, groups in cap['results'].items():
    for split, result in groups.items():
        gen, tf = result['generation'], result['teacher_forced']
        assert sum(gen['counts'].values()) == gen['attempts']
        assert sum(x['content_targets'] for x in tf['examples']) == tf['content_targets']
        nll = sum(x['content_nll_sum'] for x in tf['examples']) / tf['content_targets']
        assert math.isclose(nll, tf['content_mean_nll'], abs_tol=1e-12)
        total += gen['attempts']
assert total == cap['attempts'] == 1120
for model, groups in cap['old_task_retention'].items():
    for split, categories in groups.items():
        for category, r in categories.items():
            assert r['kept']+r['lost']+r['gained']+r['neither'] == r['n']
            assert r['kept']+r['lost'] == r['base_correct']
            generated = cap['results'][model][split]['generation']['by_category'][category]['counts']['correct']
            assert generated == r['kept'] + r['gained']
            assert r['retained_among_base_correct'] == (r['kept']/r['base_correct'] if r['base_correct'] else None)

calls = []
with tempfile.TemporaryDirectory(prefix='lab124-reporting-') as td:
    tmp = Path(td).resolve()
    assert not tmp.is_relative_to(ROOT.resolve())
    bundle = tmp / 'bundle'
    shutil.copytree(LAB, bundle)
    def run(name, extra=(), code=0, out_name=None):
        target = bundle / 'reader-output' / (out_name or name)
        cmd = [sys.executable, '-X', 'utf8', str(bundle/'reporting_v1.py'), '--out', str(target), *extra]
        start = time.perf_counter()
        process = subprocess.run(cmd, cwd=tmp, capture_output=True, text=True, encoding='utf-8', timeout=30)
        receipt = {'case': name, 'argv': cmd, 'exit_code': process.returncode,
                   'seconds': time.perf_counter()-start, 'stdout': process.stdout, 'stderr': process.stderr}
        calls.append(receipt)
        dump(OUT/(name+'.json'), receipt)
        assert process.returncode == code, receipt
        return json.loads((target/'report.json').read_text('utf-8')) if code==0 else None
    baseline = run('baseline')
    dump(OUT/'outside-baseline-report.json', baseline)
    assert len(baseline['claims']) == 13
    assert [x['id'] for x in baseline['claims'] if x['numeric_status']=='mismatch'] == ['C07','C10']
    assert all(x['semantic_status']=='not_evaluated' for x in baseline['claims'])
    existing = bundle/'reader-output/baseline/report.json'
    before = sha(existing)
    run('existing-output-refused', out_name='baseline', code=2)
    assert before == sha(existing)
    cases = json.loads((bundle/'claims-v1.json').read_text('utf-8'))
    cases['claims'][5]['text'] += ' 所以所有自然课堂都安全可靠。'
    edited = bundle/'edited.json'; dump(edited, cases)
    dump(OUT/'semantic-edited-cases.json', cases)
    semantic = run('semantic-overreach-unseen', ['--cases', str(edited)])
    assert semantic['claims'][5]['checks'] == baseline['claims'][5]['checks']
    assert semantic['claims'][5]['numeric_status']=='matched' and semantic['claims'][5]['semantic_status']=='not_evaluated'
    cases['claims'][0]['probes'][1]['expected'] = 1
    cases['claims'][9]['probes'][1]['expected'] = None
    dump(edited, cases); dump(OUT/'typed-edited-cases.json', cases)
    typed = run('boolean-and-null', ['--cases', str(edited)])
    assert typed['claims'][0]['numeric_status']=='mismatch'
    assert typed['claims'][9]['numeric_status']=='matched'
    raw = (bundle/'evidence-v1/evidence.json').read_bytes()
    (bundle/'evidence-v1/evidence.json').write_bytes(raw+b' ')
    run('changed-source-refused', code=2)
    (bundle/'evidence-v1/evidence.json').write_bytes(raw)
    edited.write_text('{"schema":"lab124-authored-claims-v1","claims":[{"id":"bad","text":"bad","probes":[{"fact":"full_correct","expected":NaN}]}]}', encoding='utf-8')
    (OUT/'nonfinite-input.txt').write_bytes(edited.read_bytes())
    run('nonfinite-refused', ['--cases',str(edited)], code=2)
    edited.write_text('{"schema":"lab124-authored-claims-v1","schema":"other","claims":[]}', encoding='utf-8')
    (OUT/'duplicate-key-input.txt').write_bytes(edited.read_bytes())
    run('duplicate-key-refused', ['--cases',str(edited)], code=2)
    temp_path = str(tmp)
assert not Path(temp_path).exists()
dump(OUT/'report.json', {'passed': True, 'original_and_parent_git_bytes_verified': verified,
     'independent_set_aggregation': derived, 'scored_attempt_denominators_checked': total,
     'cli_processes': len(calls), 'outside_repository': True, 'temporary_directory_removed': True,
     'model_calls': 0, 'training_updates': 0, 'source_of_semantic_judgments': 'separate author explanation; not evaluated by checker',
     'limits': 'recomputes stored IDs, NLL aggregates and retention counts; not original model inference, reference-label validation, licenses or independent-person review'})
print(json.dumps({'passed': True, 'raw_policy_rows': len(rows), 'stored_scored_attempts':total, 'cli_processes':len(calls), 'model_calls':0}))
