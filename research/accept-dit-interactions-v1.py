"""Accept six analytic interactions and bounded browser evidence, not formal1614."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PARENT = 'ee5d7a41d1c7bfba4d37afec0615c10278c7825a'
LAB = 'labs/110-diffusion-transformer/'
UI = 'docs/.vitepress/theme/'
CAP = 'output/playwright/dit1614/'
CANDIDATE = 'research/reading/multimodal-dit-course-candidate.md'
COMPONENT = UI + 'components/DiffusionTransformerLab.vue'
OUT = 'research/dit-interactions-acceptance-v1.json'
assert not (ROOT / OUT).exists()


def read(p):
    return json.loads((ROOT / p).read_bytes())


def ident(p):
    b = (ROOT / p).read_bytes()
    return {'path': p, 'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()}


def verify(row):
    assert ident(row['path']) == {k: row[k] for k in ('path', 'bytes', 'sha256')}, row['path']


def byte_identity(b, row):
    assert len(b) == row['bytes'] and hashlib.sha256(b).hexdigest() == row['sha256']


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)


assert git('rev-parse', 'HEAD').decode().strip() == PARENT
assert not git('diff', '--cached', '--name-only')
mutable = {'HANDOFF.md', 'research/implementation-log.md', 'research/curriculum-multimodal.md',
           'research/reading/multimodal-dit-intake-v1.md', LAB + 'README.md', CANDIDATE, UI + 'index.js'}
prior_name = 'research/dit-section8-acceptance-v1.json'
prior = read(prior_name)
preserved = {r['path']: r for r in prior['files'] + prior['prior_bound_files_preserved'] + [ident(prior_name)]
             if r['path'] not in mutable}
for row in preserved.values():
    verify(row)
assert (ROOT / 'research/implementation-log.md').read_bytes().startswith(git('show', PARENT + ':research/implementation-log.md'))

old = git('show', PARENT + ':' + CANDIDATE)
byte_identity(old, prior['candidate'])
current = (ROOT / CANDIDATE).read_bytes()
anchor = '## 1. 同一份带噪潜数组'.encode('utf-8')
without_components = re.sub(rb'<DiffusionTransformerLab mode="[a-z]+" />\n\n', b'', current)
assert without_components.split(anchor, 1)[1] == old.split(anchor, 1)[1]
assert current.split('> 制作状态：'.encode('utf-8'), 1)[0] == old.split('> 制作状态：'.encode('utf-8'), 1)[0]
theme = (ROOT / UI / 'index.js').read_bytes()
for addition in [b"\nimport DiffusionTransformerLab from './components/DiffusionTransformerLab.vue'",
                 b"\n    app.component('DiffusionTransformerLab', DiffusionTransformerLab)"]:
    assert theme.count(addition) == 1
    theme = theme.replace(addition, b'', 1)
assert theme == git('show', PARENT + ':' + UI + 'index.js')

static1, static2, static3 = [read(f'research/dit-interactions-static-v{n}.json') for n in [1, 2, 3]]
for s in [static1, static2, static3]:
    assert s['previous_body_preserved_except_six_insertions'] and not s['vue_compilation_errors'] and not s['warnings']
    assert (s['math'], s['display_math'], s['subsections'], s['worked_exercises'], s['tables'], s['sources']) == (568, 96, 110, 6, 9, 24)
    assert s['interaction_modes'] == ['patch', 'attention', 'modulation', 'gradient', 'budget', 'guidance']
    verify(s['utils']); verify(s['data'])
verify(static3['candidate']); verify(static3['component'])
status = read('research/dit-interactions-candidate-status-v1.json')
assert ident(CANDIDATE)['sha256'] == status['new_sha256']
prior_candidate = current.replace(status['after'].encode('utf-8'), status['before'].encode('utf-8'), 1)
assert hashlib.sha256(prior_candidate).hexdigest() == status['original_sha256']
byte_identity(prior_candidate, static1['candidate']); byte_identity(prior_candidate, static2['candidate'])

component = (ROOT / COMPONENT).read_bytes()
caption = read('research/dit-interactions-caption-correction-v1.json')
assert hashlib.sha256(component).hexdigest() == caption['new_sha256']
assert not caption['calculation_or_controls_changed']
component2 = component.replace(caption['after'].encode('utf-8'), caption['before'].encode('utf-8'), 1)
assert hashlib.sha256(component2).hexdigest() == caption['original_sha256']
byte_identity(component2, static2['component'])
visual_correction = read('research/dit-interactions-visual-corrections-v1.json')
assert hashlib.sha256(component2).hexdigest() == visual_correction['new_sha256']
component1 = component2
for change in reversed(visual_correction['changes']):
    after, before = change['after'].encode('utf-8'), change['before'].encode('utf-8')
    assert component1.count(after) == 1
    component1 = component1.replace(after, before, 1)
assert hashlib.sha256(component1).hexdigest() == visual_correction['original_sha256']
byte_identity(component1, static1['component'])
assert visual_correction['utils_data_and_numeric_tests_unchanged']

numeric1 = read('research/dit-interactions-numeric-v1.json')
numeric2 = read('research/dit-interactions-numeric-v2.json')
assert numeric1['exit_code'] == 1 and '# tests 10' in numeric1['stdout'] and '# pass 9' in numeric1['stdout'] and '# fail 1' in numeric1['stdout']
assert '+ -0' in numeric1['stdout'] and not numeric1['old_numerical_scripts_rerun']
assert numeric2['exit_code'] == 0 and '# tests 1' in numeric2['stdout'] and '# pass 1' in numeric2['stdout'] and '# fail 0' in numeric2['stdout']
assert '--test-name-pattern' in numeric2['command'] and numeric2['model_runs'] == 0
correction = read('research/dit-interactions-test-correction-v1.json')
test = (ROOT / 'tests/dit-interactions.test.mjs').read_bytes()
assert hashlib.sha256(test).hexdigest() == correction['corrected_sha256'] == numeric2['test_sha256']
initial_test = test.replace(correction['after'].encode(), correction['before'].encode(), 1)
assert hashlib.sha256(initial_test).hexdigest() == correction['original_sha256']
assert not correction['product_code_changed'] and correction['only_failed_case_will_run']
for row in numeric1['sources']:
    if row['path'] == 'tests/dit-interactions.test.mjs':
        byte_identity(initial_test, row)
    else:
        verify(row)
examples = read(UI + 'data/dit-examples.json')
assert len(examples['models']) == 7 and len(examples['sources']) == 8
for row in examples['sources']:
    verify(row)

controls = read(CAP + 'controls-v1.json')
visual1 = read(CAP + 'visual-v1.json')
visual2 = read(CAP + 'visual-final.json')
final_caption = read(CAP + 'caption-final.json')
assert controls['passed'] and len(controls['checks']) == 33 and controls['cli_exit_code'] == 0
assert not visual1['passed'] and 'Switch to dark theme' in visual1['error'] and len(visual1['checks']) == 5
assert visual2['passed'] and len(visual2['checks']) == 10 and final_caption['passed'] and len(final_caption['checks']) == 2
for report in [controls, visual1, visual2, final_caption]:
    assert not any(report['diagnostics'].values())
assert {s['mode'] for s in visual2['scrolls']} == {'attention', 'modulation', 'gradient', 'guidance'}
assert all(s['after'] > s['before']['left'] for s in visual2['scrolls'])
assert all(c['ratio'] >= 4.5 for theme in visual2['contrasts'] for c in theme['samples'])
screens = read(CAP + 'screenshot-review-v1.json')
assert screens['inspected_count'] == len(screens['all_inspected_images']) == 35
assert screens['accepted_count'] == len(screens['accepted_images']) == 17
assert not screens['formal1614_page_reviewed']
for row in screens['sources'] + screens['all_inspected_images'] + screens['accepted_images'] + screens['resolved_findings']:
    verify(row)
assert {r['path'] for r in screens['accepted_images']} <= {r['path'] for r in screens['all_inspected_images']}
assert len(list((ROOT / CAP).glob('*.png'))) == 35

fixture = read('research/dit-local-preview-v1.json')
assert not fixture['public_release']
for row in fixture['files']:
    b = (ROOT / fixture['root'] / row['fixture_path']).read_bytes()
    byte_identity(b, row); assert b == row['source'].encode('utf-8')
life = read(CAP + 'lifecycle-v1.json')
assert life['browser_closed'] and life['preview_stopped'] and not life['other_processes_stopped'] and not life['public_deployment']
assert life['preview_pid'] == 14204 and 'tmp/dit-preview' in life['verified_command'] and '5184' in life['verified_command']
builds = []
for n, component_bytes in [(1, component1), (2, component2), (3, component)]:
    build = read(CAP + f'build-v{n}.json'); builds.append(build)
    assert build['exit_code'] == 0 and build['source_identities_unchanged']
    for row in build['sources']:
        if row['path'] == COMPONENT:
            byte_identity(component_bytes, row)
        else:
            verify(row)
    log = (ROOT / CAP / f'build-v{n}.log').read_bytes()
    assert hashlib.sha256(log).hexdigest() == build['log_sha256']
    assert b'Catalog: 238 articles, 7 navigation pages' in log and b'build complete' in log
assert not (ROOT / 'docs/zh-cn/course/16-multimodal/diffusion-transformer.md').exists()

for name, count in [('b-plan-v1.json', 419), ('c-plan-v1.json', 54), ('d-plan-v1.json', 660)]:
    plan = read(LAB + name)
    assert len(plan['jobs']) == count and all(j['status'] == 'not_started' and j['actual_results'] is None for j in plan['jobs'])
bindings = read(LAB + 'd-bindings-v1.json')
assert not bindings['B_gate']['runtime_satisfied'] and all(not g['runtime_satisfied'] for g in bindings['C_gates'])
for link in re.findall(r'\]\(([^)#]+)(?:#[^)]*)?\)', (ROOT / LAB / 'README.md').read_text(encoding='utf-8')):
    if not link.startswith(('http://', 'https://')):
        assert (ROOT / LAB / link).exists(), link
marker = '下方保留历史迁移记录。'.encode('utf-8')
suffix = (ROOT / 'HANDOFF.md').read_bytes().split(marker, 1)[1]
assert len(suffix) == 12558 and hashlib.sha256(suffix).hexdigest() == '1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'

new = {COMPONENT, UI + 'utils/dit.mjs', UI + 'data/dit-examples.json', 'tests/dit-interactions.test.mjs'}
new |= {'research/' + n for n in ['check-dit-interactions-v1.mjs', 'dit-interactions-candidate-status-v1.json',
    'dit-interactions-caption-correction-v1.json', 'dit-interactions-numeric-v1.json', 'dit-interactions-numeric-v2.json',
    'dit-interactions-static-v1.json', 'dit-interactions-static-v2.json', 'dit-interactions-static-v3.json',
    'dit-interactions-test-correction-v1.json', 'dit-interactions-visual-corrections-v1.json', 'dit-local-preview-v1.json',
    'export-dit-interactions-v1.py', 'run-dit-integration-build-v1.py', 'run-dit-integration-build-v2.py',
    'run-dit-integration-build-v3.py', 'accept-dit-interactions-v1.py', 'reading/multimodal-dit-interactions-v1.md']}
capture_files = [p.relative_to(ROOT).as_posix() for p in (ROOT / CAP).iterdir() if p.is_file()]
assert len(capture_files) == 57
new |= set(capture_files)
untracked = set(git('ls-files', '--others', '--exclude-standard', '-z').decode('utf-8').strip('\0').split('\0'))
changed = set(git('diff', '--name-only', '-z').decode('utf-8').strip('\0').split('\0'))
assert untracked == new, {'unexpected': sorted(untracked-new), 'missing': sorted(new-untracked)}
assert changed == mutable, {'unexpected': sorted(changed-mutable), 'missing': sorted(mutable-changed)}
files = sorted(new | mutable)
report = {
    'created_at': datetime.now(timezone.utc).isoformat(), 'parent': PARENT, 'goal_status': 'active',
    'previous_goal_turn_classification': 'progress', 'current_goal_turn_classification': 'progress',
    'scope': 'six analytic Vue interactions, local controls/layout/visual verification, and author reread sections1-3',
    'candidate': ident(CANDIDATE), 'component': ident(COMPONENT), 'static': ident('research/dit-interactions-static-v3.json'),
    'numeric_first': ident('research/dit-interactions-numeric-v1.json'), 'numeric_continuation': ident('research/dit-interactions-numeric-v2.json'),
    'numeric_tools': ['cc12ae', '0fbb19'], 'first_passed_cases': 9, 'only_failed_case_continued_passed': 1,
    'initial_negative_zero_assertion_failure_preserved': True, 'numeric_product_code_changed_for_test': False,
    'static_tools': ['3e122e', '7ef3fe', 'd887dd'], 'controls': ident(CAP + 'controls-v1.json'), 'controls_tool': '74ed72',
    'controls_passed': 33, 'visual_first_failure': ident(CAP + 'visual-v1.json'), 'visual_final': ident(CAP + 'visual-final.json'),
    'visual_final_tool': 'd62709', 'visual_passed': 10, 'caption_followup': ident(CAP + 'caption-final.json'),
    'caption_followup_tool': '605b46', 'screenshots': ident(CAP + 'screenshot-review-v1.json'),
    'screenshots_inspected': 35, 'screenshots_accepted': 17, 'reverse_identity_reconstruction_verified': True,
    'author_review': {'sections': [1, 2, 3], 'subsections': 37, 'tools': ['0a094a', 'b6a00c', '1732cb'],
                      'remaining': ['sections4-8', 'six answers in continuous full-chapter review'], 'body_corrections': 0},
    'build': ident(CAP + 'build-v3.json'), 'build_terminal_tool': '31fb93', 'build_exit_code': 0,
    'build_elapsed_seconds': builds[-1]['elapsed_seconds'], 'build_inputs_match_current_files': True,
    'cleanup': {'record': ident(CAP + 'lifecycle-v1.json'), 'preview_terminal_tool': '4cc270',
                'preview_exit_code': 1, 'reason': 'intentional stop after browser checks', 'active_build_sessions': 0},
    'private_repo_check_tool': '766385', 'new_technical_document_reading': 'Vue official adopted fragments only',
    'new_full_paper_or_Datawhale_credit': False, 'independent_review': False, 'formal1614': False,
    'site_content_pages': 238, 'site_navigation_pages': 7, 'model_jobs_started': 0, 'runtime_satisfied': False, 'public_release': False,
    'pending': ['continue author reread from section4', 'formal1614 integration and complete page/browser verification',
                'remaining book, sources and complete first-edition public release'],
    'handoff_history': {'bytes': len(suffix), 'sha256': hashlib.sha256(suffix).hexdigest()},
    'prior_bound_files_preserved': list(preserved.values()), 'files': [ident(p) for p in files],
    'staged_validation': {'expected_files_with_receipt': len(files)+1, 'require_index_exact_bytes': True}}
(ROOT / OUT).write_bytes((json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode('utf-8'))
print(json.dumps({'accepted': True, 'prior_files_preserved': len(preserved), 'files_including_receipt': len(files)+1,
                  'interaction_modes': 6, 'controls': 33, 'author_reread_sections': 3, 'formal1614': False}, ensure_ascii=False))
