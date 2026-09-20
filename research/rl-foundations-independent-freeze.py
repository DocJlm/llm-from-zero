"""Freeze this review, keeping the original author identity through two archives."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
READING=ROOT/'research/reading'
PREFIX='rl-foundations-independent-'
FREEZE=READING/(PREFIX+'freeze.json')


def digest(p):return sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def item(p):return {'path':p.relative_to(ROOT).as_posix(),'bytes':p.stat().st_size,'sha256':digest(p)}
def write(p,data):
    with p.open('x',encoding='utf-8') as f:json.dump(data,f,ensure_ascii=False,indent=2);f.write('\n')


def create():
    if FREEZE.exists():raise FileExistsError(FREEZE)
    historical=load(READING/'rl-foundations-course-freeze.json')
    source_entries=[]
    full_names={'policy.py','oracle.py','checks.py','run_lab.py','verify_saved.py','README.md','fixture.json',
                'rl-foundations-course-lab58-design.md','rl-foundations-course-execution.md',
                'rl-foundations-course-handoff.md','learning-from-scores.md','policy-gradients-from-expectations.md'}
    for original in historical['products']+historical['dependencies']:
        path=original['path']
        if path in ['labs/58-policy-gradient-tree/'+x for x in ('README.md','verify_saved.py')]:
            actual=READING/'rl-foundations-independent-original'/Path(path).name
        else:actual=ROOT/path
        assert digest(actual)==original['sha256'] and actual.stat().st_size==original['bytes'],path
        if actual.name in full_names:scope='full_text_read'
        elif '/outputs/cpu-formal-v1/' in path:scope='programmatic_complete_parse_and_bounded_numeric_or_identity_comparison_not_manual_every_float'
        else:scope='identity_only_not_full_read'
        source_entries.append({**item(actual),'original_path':path,'read_scope':scope})
    for name in ('README.md','verify_saved.py'):
        source_entries.append({**item(ROOT/'labs/58-policy-gradient-tree'/name),
                               'read_scope':'root_repaired_version_full_text_read_and_targeted_recheck'})
    source_entries.append({**item(READING/'rl-foundations-course-freeze.json'),'read_scope':'full_manifest_and_all_identity_checks'})
    write(READING/(PREFIX+'reading.json'),{
        'date':'2026-09-20','status':'independent_review_completed_after_targeted_root_repair',
        'sources':source_entries,
        'additional_selected_text':'Formal 1101 state-definition line and formal 1102 EOS/reduction paragraphs read only; not full second reading of final site pages.',
        'upstream_reading':'No new Williams/Spinning Up source reading; original research freeze identity only.',
        'source_code_count':5,'author_products_count':26,'author_dependency_count':1})
    artifacts=[]
    for folder in (ROOT/'research',READING):
        artifacts += [p for p in folder.glob(PREFIX+'*') if p.is_file() and p!=FREEZE]
    artifacts += list((READING/'rl-foundations-independent-original').glob('*'))
    write(FREEZE,{'schema':'rl-foundations-independent-review-v1','date':'2026-09-20',
                  'status':'two_findings_repaired_and_independently_rechecked_no_remaining_blocker',
                  'products':[item(p) for p in sorted(artifacts)],
                  'sources':[{k:e[k] for k in ('path','bytes','sha256')} for e in source_entries],
                  'scope':'Independent read/math/audit only, no optimizer updates or site acceptance; preserves pre-repair copies and results.'})
    verify()


def verify():
    data=load(FREEZE)
    for entry in data['products']+data['sources']:
        p=ROOT/entry['path']
        assert digest(p)==entry['sha256'] and p.stat().st_size==entry['bytes'],entry['path']
    print(json.dumps({'status':'verified','products':len(data['products']),'sources':len(data['sources']),
                      'freeze_sha256':digest(FREEZE)}))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--verify',action='store_true');args=p.parse_args()
    verify() if args.verify else create()
