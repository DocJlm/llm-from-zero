"""Accept authored section8/answers and the read-only entry; keep model jobs unexecuted."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PARENT = '643167c684147441d16c99f4f5b0a43b57e98c6e'
LAB = 'labs/110-diffusion-transformer/'
CANDIDATE = 'research/reading/multimodal-dit-course-candidate.md'
OUT = 'research/dit-section8-acceptance-v1.json'
assert not (ROOT / OUT).exists()


def read(p):
    return json.loads((ROOT / p).read_bytes())


def ident(p):
    b = (ROOT / p).read_bytes()
    return {'path': p, 'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()}


def verify(row):
    assert ident(row['path']) == {k: row[k] for k in ('path', 'bytes', 'sha256')}, row['path']


def verify_bytes(b, row):
    assert len(b) == row['bytes'] and hashlib.sha256(b).hexdigest() == row['sha256'], row['path']


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)


assert git('rev-parse', 'HEAD').decode().strip() == PARENT
assert not git('diff', '--cached', '--name-only')
mutable = {'HANDOFF.md', 'research/implementation-log.md', 'research/curriculum-multimodal.md',
           'research/reading/multimodal-dit-intake-v1.md', LAB + 'README.md', CANDIDATE}
prior_name = 'research/dit-d-design-acceptance-v1.json'
prior = read(prior_name)
preserved = {r['path']: r for r in prior['files'] + prior['prior_bound_files_preserved'] + [ident(prior_name)]
             if r['path'] not in mutable}
for row in preserved.values():
    verify(row)
assert (ROOT / 'research/implementation-log.md').read_bytes().startswith(git('show', PARENT + ':research/implementation-log.md'))
old_candidate = git('show', PARENT + ':' + CANDIDATE)
verify_bytes(old_candidate, prior['candidate_unchanged'])
current = (ROOT / CANDIDATE).read_bytes()
anchor = '## 1. 同一份带噪潜数组'.encode('utf-8')
assert current.split(anchor, 1)[1].split(b'\n## 8.', 1)[0] == old_candidate.split(anchor, 1)[1]

static1 = read('research/dit-section8-static-v1.json')
static2 = read('research/dit-section8-static-v2.json')
verify(static2['candidate'])
for s in [static1, static2]:
    assert s['sections1_7_body_preserved'] and s['worked_exercises'] == 6 and s['subsections'] == 110
    assert s['math'] == 568 and s['display_math'] == 96 and s['tables'] == 9 and s['sources'] == 24
    assert not s['warnings'] and s['formal_page_absent'] and not s['browser_or_full_site_build']
correction_name = 'research/dit-section8-author-correction-v1.json'
correction = read(correction_name)
verify_bytes(current, correction['candidate_after'])
after = correction['after'].encode('utf-8'); before = correction['before'].encode('utf-8')
assert current.count(after) == 1
reconstructed = current.replace(after, before, 1)
verify_bytes(reconstructed, correction['candidate_before'])
verify_bytes(reconstructed, static1['candidate'])
assert not correction['numeric_checks_rerun']
failures = []
for n in [2, 1]:
    name = f'research/dit-section8-static-failure-v{n}.json'
    fail = read(name); failures.append(ident(name))
    assert fail['exit_code'] == 1 and not fail['strict_policy_relaxed']
    assert ident(fail['script']['path'])['sha256'] == fail['script']['sha256']
    verify_bytes(reconstructed, fail['new_candidate'])
    change = fail['repair']; old = change['before'].encode('utf-8'); new = change['after'].encode('utf-8')
    assert reconstructed.count(new) == 1 and not change['arithmetic_values_changed'] and not change['numeric_reexecution']
    reconstructed = reconstructed.replace(new, old, 1)
    verify_bytes(reconstructed, fail['candidate'])
script1 = (ROOT / 'research/check-dit-section8-v1.mjs').read_bytes()
script2 = (ROOT / 'research/check-dit-section8-v2.mjs').read_bytes()
assert script2 == script1.replace(b'research/dit-section8-static-v1.json', b'research/dit-section8-static-v2.json', 1)

finite_name = 'research/dit-answers-check-v1.json'
finite = read(finite_name)
assert finite['passed'] and finite['check_count'] == 9 and all(c['passed'] for c in finite['checks'])
for row in finite['sources']:
    if row['path'] == CANDIDATE:
        verify_bytes(reconstructed, row)
    else:
        verify(row)
assert not finite['old_numerical_scripts_rerun']
assert all(finite[k] == 0 for k in ['model_runs', 'optimizer_steps', 'GPU_calls', 'network_calls'])
index = read(LAB + 'a-evidence-v1.json')
assert len(index['records']) == 5 and index['saved_completed_checks'] == 35 and index['saved_failures'] == 1
for record in index['records']:
    verify(record['source'])
    old = read(record['source']['path'])
    assert len(old['checks']) == record['completed_checks']
    assert old['passed'] == record['saved_report_passed']
    assert len(old.get('failures', [])) == record['saved_failures']
assert sum(not r['saved_report_passed'] for r in index['records']) == 1

for name, count in [('b-plan-v1.json', 419), ('c-plan-v1.json', 54), ('d-plan-v1.json', 660)]:
    plan = read(LAB + name)
    assert len(plan['jobs']) == count
    assert all(j['status'] == 'not_started' and j['actual_results'] is None for j in plan['jobs'])
bindings = read(LAB + 'd-bindings-v1.json')
assert bindings['B_gate']['definition_resolved'] and not bindings['B_gate']['runtime_satisfied']
assert all(g['definition_resolved'] and not g['runtime_satisfied'] for g in bindings['C_gates'])
assert not bindings['runtime_executor_present']
assert not (ROOT / 'docs/zh-cn/course/16-multimodal/diffusion-transformer.md').exists()
for p in [LAB + 'README.md', LAB + 'A_GUIDE_V1.md']:
    for link in re.findall(r'\]\(([^)#]+)(?:#[^)]*)?\)', (ROOT / p).read_text(encoding='utf-8')):
        if not link.startswith(('http://', 'https://')):
            assert (ROOT / p).parent.joinpath(link).exists(), (p, link)
marker = '下方保留历史迁移记录。'.encode('utf-8')
suffix = (ROOT / 'HANDOFF.md').read_bytes().split(marker, 1)[1]
assert len(suffix) == 12558 and hashlib.sha256(suffix).hexdigest() == '1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'

new = {LAB + x for x in ['A_GUIDE_V1.md', 'a-evidence-v1.json', 'a_read_evidence.py']}
new |= {'research/' + x for x in ['check-dit-section8-v1.mjs', 'check-dit-section8-v2.mjs',
                                  'dit-section8-static-v1.json', 'dit-section8-static-v2.json',
                                  'dit-section8-static-failure-v1.json', 'dit-section8-static-failure-v2.json',
                                  'dit-section8-author-correction-v1.json', 'check-dit-answers-v1.py',
                                  'dit-answers-check-v1.json', 'accept-dit-section8-v1.py']}
note_name = 'research/reading/multimodal-dit-section8-v1.md'
new.add(note_name)
untracked = set(git('ls-files', '--others', '--exclude-standard', '-z').decode('utf-8').strip('\0').split('\0'))
changed = set(git('diff', '--name-only', '-z').decode('utf-8').strip('\0').split('\0'))
assert untracked == new, {'unexpected': sorted(untracked-new), 'missing': sorted(new-untracked)}
assert changed == mutable, {'unexpected': sorted(changed-mutable), 'missing': sorted(mutable-changed)}
files = sorted(new | mutable)
report = {
    'created_at': datetime.now(timezone.utc).isoformat(), 'parent': PARENT, 'goal_status': 'active',
    'previous_goal_turn_classification': 'progress', 'current_goal_turn_classification': 'progress',
    'scope': 'A reader entry and eight-section candidate with six worked answers; no formal page acceptance',
    'candidate': ident(CANDIDATE), 'static': ident('research/dit-section8-static-v2.json'),
    'finite': ident(finite_name), 'finite_first_tool': '9cc590', 'static_passed_tools': ['d4fe23', '9a1929'],
    'author_review_tools': ['dbc4db', '178fe8', '35b356'], 'note': ident(note_name),
    'reader': {'index': ident(LAB + 'a-evidence-v1.json'), 'reports': 5, 'saved_completed_cases': 35,
               'preserved_failures': 1, 'saved_all_reports_passed': False, 'old_checks_rerun': False},
    'completed_sections': 8, 'main_subsections': 110, 'worked_exercises': 6, 'finite_check_count': 9,
    'sections1_7_preserved': True, 'prior_checks_rerun': False, 'whole_chapter_reread': False,
    'independent_review': False, 'new_source_reading': False, 'new_Datawhale_credit': False,
    'static_failures_preserved': failures, 'wording_correction': ident(correction_name),
    'reverse_reconstruction_of_numeric_input_and_static_attempts_verified': True,
    'new_frontend': False, 'new_build_or_browser': False, 'site_content_pages': 238, 'site_navigation_pages': 7,
    'model_jobs_started': 0, 'runtime_satisfied': False, 'public_release': False,
    'pending': ['six interactive demonstrations', 'full chapter reread and formal1614 with site/browser acceptance',
                'remaining book and complete first-edition public release'],
    'handoff_history': {'bytes': len(suffix), 'sha256': hashlib.sha256(suffix).hexdigest()},
    'prior_bound_files_preserved': list(preserved.values()), 'files': [ident(p) for p in files],
    'staged_validation': {'expected_files_with_receipt': len(files)+1, 'require_index_exact_bytes': True}}
(ROOT / OUT).write_bytes((json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode('utf-8'))
print(json.dumps({'accepted': True, 'prior_files_preserved': len(preserved), 'files_including_receipt': len(files)+1,
                  'sections': 8, 'worked_answers': 6, 'model_jobs_started': 0}, ensure_ascii=False))
