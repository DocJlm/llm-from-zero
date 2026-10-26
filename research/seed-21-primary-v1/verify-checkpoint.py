"""Read-only independent checkpoint checks; writes a fresh verification report."""
from pathlib import Path
import ast
import hashlib
import json
import re
import subprocess
from urllib.parse import unquote

R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
BASE = 'c889cafb14f823aa0a993264bdb9ef3122e5a2ea'
allowed = {'HANDOFF.md','research/first-edition-remaining-20261021.md',
           'research/implementation-log.md','research/model-source-inbox.json'}

def read(rel):
    return json.loads((R/rel).read_bytes())

manifest = read('research/manifests/seed-21-primary-v1.json')
records = manifest['primary_sources'] + manifest['derived_files']
assert len(records) == 163
for row in records:
    raw = (R/row['path']).read_bytes()
    assert len(raw) == row['bytes'], row['path']
    assert hashlib.sha256(raw).hexdigest() == row['sha256'], row['path']
assert not subprocess.check_output(['git','ls-files','.references'],cwd=R).strip()
changed = set(subprocess.check_output(['git','diff','--name-only',BASE],cwd=R,text=True).splitlines())
assert changed == allowed, changed
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    old = (D/'before'/rel).read_bytes()
    new = (R/rel).read_bytes()
    at = old.index(b'\n') + 1
    assert new.startswith(old[:at]) and new.endswith(old[at:])
assert (R/'research/implementation-log.md').read_bytes().startswith((D/'before/research/implementation-log.md').read_bytes())
old = read('research/seed-21-primary-v1/before/research/model-source-inbox.json')
new = read('research/model-source-inbox.json')
for obj in (old,new):
    obj['families'] = [x for x in obj['families'] if x['family']!='Seed']
assert old == new
summary = read('research/seed-21-primary-v1/reading-summary.json')
assert summary['text_pages'] == list(range(1,74))
expected_original = list(range(2,12))+[13]+list(range(17,25))+[26,27,28]+list(range(30,38))+list(range(50,68))+list(range(70,74))
assert summary['original_pages'] == expected_original and len(expected_original)==52
assert summary['figures_viewed'] == list(range(1,39))
assert summary['tables_viewed'] == list(range(1,12))
assert summary['new_full_research_paper_credit'] == summary['new_Datawhale_credit'] == 0
assert summary['model_calls'] == summary['training_runs'] == 0
assert not summary['whole_goal_complete'] and not summary['public_release']
assert (R/'research/reading/seed-21-primary-v1.jsonl').read_bytes() == (D/'reading-progress.jsonl').read_bytes()
journal = [json.loads(x) for x in (D/'reading-progress.jsonl').read_text(encoding='utf-8').splitlines()]
assert len(journal)==78
# Compare against independently stated rational answers, not the producer function.
a = read('research/seed-21-primary-v1/arithmetic-v1.json')
examples = a['authored_counterexamples']
assert a['exhaustive_binary_matrices']==512
checks = [
    (examples['same_mean_different_reliability']['stable_metrics']['mean'],2,3),
    (examples['same_mean_different_reliability']['unstable_metrics']['mean'],2,3),
    (examples['same_mean_different_reliability']['stable_metrics']['any'],2,3),
    (examples['same_mean_different_reliability']['unstable_metrics']['any'],1,1),
    (examples['same_mean_different_reliability']['stable_metrics']['all'],2,3),
    (examples['same_mean_different_reliability']['unstable_metrics']['all'],0,1),
    (examples['unequal_rubrics']['pooled_rubric_rate'],13,20),
    (examples['unequal_rubrics']['mean_task_ratio'],49,80),
    (examples['program_thresholds']['mean_test_pass_rate'],33,40),
    (examples['program_thresholds']['fully_passed_task_rate'],1,8),
    (examples['program_thresholds']['at_least_95_percent_task_rate'],1,4),
    (examples['aggregate_alignment']['per_task_agreement'],0,1),
    (examples['validation_selection']['selected_heldout'],3,5),
    (examples['safety_gate']['safe_score'],21,25),
    (examples['safety_gate']['unsafe_score'],0,1)]
for value,numerator,denominator in checks:
    assert (value['numerator'],value['denominator'])==(numerator,denominator)
assert a['source_arithmetic']['figure6_category_calls']==59
assert a['source_arithmetic']['figure18_probes']==241
assert a['source_arithmetic']['figure19_validation_precision_gate_95']==[False,False,False]
assert a['source_script_sha256']==hashlib.sha256((D/'arithmetic-evidence.py').read_bytes()).hexdigest()
mds = [R/'research/reading/seed-21-primary-v1.md',D/'teaching-brief.md',D/'adoption-next.md']
links = []
for p in mds:
    txt = p.read_text(encoding='utf-8')
    assert '\ufffd' not in txt
    for target in re.findall(r'\]\(([^)]+)\)',txt):
        if target.startswith(('https://','http://','#')):
            continue
        relative = unquote(target.split('#',1)[0])
        assert (p.parent/relative).is_file(), (p,target)
        links.append({'source':p.relative_to(R).as_posix(),'target':target})
for p in D.glob('*.py'):
    ast.parse(p.read_text(encoding='utf-8'),filename=str(p))
assert len(list((R/'docs/zh-cn').rglob('*.md')))==382
preserved = read('research/seed-21-primary-v1/preservation-check.json')
assert [preserved[x]['files_checked'] for x in ['Lab159','Lab158','Lab157']]==[128,287,228]
assert (preserved['seed_modern_sources'],preserved['seed_modern_derived'],preserved['seed_2x_previous_source_and_derived_records'])==(45,97,320)
result = {'status':'passed','source_and_derived_hashes':163,'journal_records':78,
    'original_pages':52,'exact_counterexample_values_checked':len(checks),'local_markdown_links_checked':len(links),
    'old_tracked_changes_only':sorted(changed),'old_maintenance_bytes_preserved':True,
    'non_Seed_inbox_preserved':True,'formal_markdown_files':382,'public_release':False,
    'checkpoint_v1_failed_before_writes':'Legacy derived records have no kind; optional key handling repaired in v2',
    'current_successful_checkpoint_log':'checkpoint-v2.log','site_rebuild':False}
with (D/'verification-v1.json').open('x',encoding='utf-8',newline='\n') as f:
    json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(result,ensure_ascii=False,indent=2))
