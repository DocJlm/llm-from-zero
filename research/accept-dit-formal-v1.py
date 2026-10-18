"""Bind formal1614 review/build/browser evidence; never run model experiments."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PARENT = '0a94b8d386e805413bd9980239581a4c579de3ae'
LAB = 'labs/110-diffusion-transformer/'
UI = 'docs/.vitepress/theme/'
CAP = 'output/playwright/dit1614-formal/'
CANDIDATE = 'research/reading/multimodal-dit-course-candidate.md'
FORMAL = 'docs/zh-cn/course/16-multimodal/diffusion-transformer.md'
PREVIOUS = 'docs/zh-cn/course/16-multimodal/latent-image-generation.md'
COMPONENT = UI + 'components/DiffusionTransformerLab.vue'
UTILS = UI + 'utils/dit.mjs'
TEST = 'tests/dit-interactions.test.mjs'
OUT = 'research/dit-formal-acceptance-v1.json'
assert not (ROOT / OUT).exists()


def raw(p):
    return (ROOT / p).read_bytes()


def read(p):
    return json.loads(raw(p))


def sha(b):
    return hashlib.sha256(b).hexdigest()


def ident(p):
    b = raw(p)
    return dict(path=p, bytes=len(b), sha256=sha(b))


def verify(row):
    assert ident(row['path']) == {k: row[k] for k in ('path', 'bytes', 'sha256')}, row['path']


def verify_bytes(b, row):
    assert len(b) == row['bytes'] and sha(b) == row['sha256'], row['path']


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)


def old(p):
    return git('show', PARENT + ':' + p)


def paths(*args):
    return set(filter(None, git(*args).decode('utf-8').split('\0')))


assert git('rev-parse', 'HEAD').decode().strip() == PARENT
assert not git('diff', '--cached', '--name-only')
mutable = {'HANDOFF.md', 'research/implementation-log.md', 'research/curriculum-multimodal.md',
           'research/reading/multimodal-dit-intake-v1.md', LAB + 'README.md', CANDIDATE,
           PREVIOUS, UI + 'data/catalog.json', COMPONENT, UTILS, TEST}
prior_name = 'research/dit-interactions-acceptance-v1.json'
prior = read(prior_name)
preserved = {r['path']: r for r in prior['files'] + prior['prior_bound_files_preserved'] + [ident(prior_name)]
             if r['path'] not in mutable}
for r in preserved.values():
    verify(r)
assert raw('research/implementation-log.md').startswith(old('research/implementation-log.md'))

# Only candidate maintenance metadata changed; the complete reviewed body is unchanged.
strip_status = lambda b: re.sub('^> 制作状态：[^\r\n]*\r?\n\r?\n'.encode(), b'', b, count=1, flags=re.M)
assert strip_status(raw(CANDIDATE)) == raw(FORMAL) == strip_status(old(CANDIDATE))
verify_bytes(old(CANDIDATE), prior['candidate'])
assert raw(PREVIOUS) == old(PREVIOUS).replace(b'related:\n', b'related:\n  - course-diffusion-transformer\n', 1)
catalog_old = {p['id']: p for p in json.loads(old(UI + 'data/catalog.json'))}
catalog = read(UI + 'data/catalog.json')
catalog_new = {p['id']: p for p in catalog}
assert len(catalog_new) == len(catalog) == 246
assert set(catalog_new) - set(catalog_old) == {'course-diffusion-transformer'}
assert set(catalog_old) - set(catalog_new) == set()
assert [p for p in catalog_old if catalog_old[p] != catalog_new[p]] == ['course-latent-image-generation']
old_prev = catalog_old['course-latent-image-generation']
new_prev = catalog_new['course-latent-image-generation']
assert new_prev == {**old_prev, 'related': ['course-diffusion-transformer'] + old_prev['related']}
assert sum(p['kind'] != 'navigation' for p in catalog) == 239

# The only product changes are inside the guidance function and guidance template.
for marker, side in [(b'export function cfgAndSampling(', 0), (b'export function teachingRecord(', 1)]:
    assert raw(UTILS).split(marker, 1)[side] == old(UTILS).split(marker, 1)[side]
guidance_start = '    <template v-else>\n      <p>给定条件噪声'.encode()
assert raw(COMPONENT).split(guidance_start, 1)[0] == old(COMPONENT).split(guidance_start, 1)[0]
assert raw(COMPONENT).split(b'    <footer>', 1)[1] == old(COMPONENT).split(b'    <footer>', 1)[1]
test_pattern = rb"test\('(?:CFG channel|sampling tail)[\s\S]*?\n\}\)"
assert len(re.findall(test_pattern, raw(TEST))) == 2
assert re.sub(test_pattern, b'', raw(TEST)) == re.sub(test_pattern, b'', old(TEST))
numeric = read('research/dit-cfg-entry-check-v1.json')
assert numeric['exit_code'] == 0 and '# tests 2' in numeric['stdout'] and '# pass 2' in numeric['stdout'] and '# fail 0' in numeric['stdout']
assert numeric['model_runs'] == numeric['network_calls'] == 0 and not numeric['old_model_checks_rerun']
assert '--test-name-pattern' in numeric['command']
for r in numeric['sources']:
    verify(r)
for p in [COMPONENT, UTILS, TEST]:
    row = next(r for r in prior['files'] if r['path'] == p)
    verify_bytes(old(p), row)

review = read('research/reading/multimodal-dit-author-review-full-v1.json')
assert review['whole_chapter_read'] and not review['independent_review'] and review['prior_sections_unchanged']
assert sum(r.get('subsections', 0) for r in review['coverage']) == 110
assert sum(r.get('answers', 0) for r in review['coverage']) == 6
assert review['finding']['body_corrections'] == 0 and review['finding']['component_CFG_boundary_corrected']
verify_bytes(old(CANDIDATE), review['candidate_at_review'])
verify(review['formal']); verify(review['prior_part'])
verify(review['finding']['note']); verify(review['finding']['targeted_tests'])
body = raw(CANDIDATE)[raw(CANDIDATE).index('## 1. 同一份带噪潜数组'.encode()):]
assert sha(body) == review['candidate_body_sha256']

static = read('research/dit-formal-static-v1.json')
assert not static['warnings'] and not static['formal_page_absent']
assert (static['completed_sections'], static['main_subsections'], static['worked_exercises'], static['math'],
        static['display_math'], static['tables'], static['sources']) == (8, 110, 6, 568, 96, 9, 24)
assert static['interaction_modes'] == ['patch', 'attention', 'modulation', 'gradient', 'budget', 'guidance']
for key in ['formal', 'component', 'utils']:
    verify(static[key])
build = read(CAP + 'build.json')
assert build['exit_code'] == 0 and build['source_identities_unchanged']
for r in build['sources']:
    verify(r)
assert sha(raw(CAP + 'build.log')) == build['log_sha256']
assert b'Catalog: 239 articles, 7 navigation pages' in raw(CAP + 'build.log') and b'build complete' in raw(CAP + 'build.log')

phases = {}
for phase, count in [('init', None), ('layout', 5), ('interactions', 14), ('reading', 5), ('search', 3), ('navigation', 9), ('sidebar-capture', 1)]:
    r = read(CAP + phase + '.json'); phases[phase] = r
    assert r['cli_exit_code'] == 0 and not any(r['diagnostics'].values()), phase
    if phase == 'init':
        assert r['url'] == 'http://127.0.0.1:4184/llm-from-zero/zh-cn/course/16-multimodal/diffusion-transformer'
        assert r['title'] == '把去噪网络换成Transformer | 零基础入门大模型'
        assert r['modes'] == static['interaction_modes']
    else:
        assert r['passed'], phase
    if count is not None:
        assert len(r['checks']) == count, phase
    assert b'### Result' in raw(CAP + phase + '-cli.txt')
    assert raw(CAP + phase + '.js')
    for p in r.get('shots', []):
        assert raw(p).startswith(b'\x89PNG\r\n\x1a\n')
horizontal = phases['layout']['checks'][3]['mobileKeyboardHorizontal']
assert len(horizontal) == 48 and all(r['moved'] > 0 for r in horizontal)
assert phases['reading']['checks'][1]['favoritePersisted']
bookmark = phases['reading']['checks'][1]['bookmark']
assert bookmark['before']['y'] == bookmark['after']['y'] == 20000
assert phases['search']['checks'][1]['resultsChanged']
assert 60 < phases['search']['checks'][2]['anchor']['top'] < 300
assert phases['sidebar-capture']['checks'][0]['animationCompleted']
assert phases['sidebar-capture']['checks'][0]['sidebarState']['right'] <= 0
screens = read(CAP + 'screenshot-review-v1.json')
assert screens['inspected_count'] == len(screens['all_inspected_images']) == 28
assert screens['accepted_count'] == len(screens['accepted_images']) == 27
assert len(list((ROOT / CAP).glob('*.png'))) == 28
for r in screens['all_inspected_images'] + screens['accepted_images'] + screens['sources']:
    verify(r)
assert {r['path'] for r in screens['all_inspected_images']} - {r['path'] for r in screens['accepted_images']} == {CAP + 'mobile-sidebar-fixed.png'}
assert not screens['superseded'][0]['product_code_changed']
life = read(CAP + 'lifecycle-v1.json')
assert life['browser_closed'] and life['preview_stopped'] and not life['other_processes_stopped'] and not life['public_deployment']
assert life['preview_pid'] == 29644 and life['preview_exit_code'] == 1 and life['build_exit_code'] == 0
assert 'preview.config.mjs' in life['verified_command'] and '4184' in life['verified_command']

for name, count in [('b-plan-v1.json', 419), ('c-plan-v1.json', 54), ('d-plan-v1.json', 660)]:
    plan = read(LAB + name)
    assert len(plan['jobs']) == count and all(j['status'] == 'not_started' and j['actual_results'] is None for j in plan['jobs'])
bindings = read(LAB + 'd-bindings-v1.json')
assert not bindings['B_gate']['runtime_satisfied'] and all(not g['runtime_satisfied'] for g in bindings['C_gates'])
for link in re.findall(r'\]\(([^)#]+)(?:#[^)]*)?\)', raw(LAB + 'README.md').decode('utf-8')):
    if not link.startswith(('http://', 'https://')):
        assert (ROOT / LAB / link).exists(), link
suffix = raw('HANDOFF.md').split('下方保留历史迁移记录。'.encode(), 1)[1]
assert len(suffix) == 12558 and sha(suffix) == '1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'

new = {FORMAL} | {'research/' + p for p in [
    'accept-dit-formal-v1.py', 'dit-formal-receipt-correction-v1.json', 'check-dit-formal-v1.mjs', 'dit-cfg-entry-check-v1.json', 'dit-formal-static-v1.json',
    'reading/multimodal-dit-author-review-full-v1.json', 'reading/multimodal-dit-cfg-entry-errata-v1.md',
    'reading/multimodal-dit-formal-v1.md', 'run-dit-formal-browser-phase-v1.py', 'run-dit-formal-build-v1.py']}
captures = {p.relative_to(ROOT).as_posix() for p in (ROOT / CAP).iterdir() if p.is_file()}
assert len(captures) == 54
new |= captures
assert paths('ls-files', '--others', '--exclude-standard', '-z') == new
assert paths('diff', '--name-only', '-z') == mutable
files = sorted(new | mutable)
report = {
 'created_at': datetime.now(timezone.utc).isoformat(), 'parent': PARENT, 'goal_status': 'active',
 'previous_goal_turn_classification': 'progress', 'current_goal_turn_classification': 'progress',
 'scope': 'formal1614 integration, full author reread, corrected CFG entry boundary, and bounded whole-page browser verification',
 'candidate': ident(CANDIDATE), 'formal': ident(FORMAL), 'formal1614': True,
 'body_preserved_from_parent': True, 'previous_page_related_only': True, 'catalog_one_new_page_only': True,
 'author_review': ident('research/reading/multimodal-dit-author-review-full-v1.json'),
 'main_subsections_read': 110, 'answers_read': 6, 'independent_review': False,
 'errata': ident('research/reading/multimodal-dit-cfg-entry-errata-v1.md'),
 'targeted_numeric': ident('research/dit-cfg-entry-check-v1.json'), 'targeted_numeric_tool': 'cd4cb6',
 'two_changed_tests_passed': 2, 'unchanged_eight_tests_rerun': False, 'old_erroneous_evidence_preserved_and_superseded': True,
 'static': ident('research/dit-formal-static-v1.json'), 'static_tool': '16aea0',
 'build': ident(CAP + 'build.json'), 'build_terminal_tool': 'e814e0', 'build_exit_code': 0,
 'build_elapsed_seconds': build['elapsed_seconds'], 'build_inputs_match_current_files': True,
 'browser': {k: ident(CAP + k + '.json') for k in phases},
 'browser_tools': {'init': '5920bb', 'layout': 'e3f293', 'interactions': '975c9c',
                   'reading_result_readback': '3658a6', 'search': '388037', 'navigation': 'f4ad1c', 'sidebar_capture': '55716c'},
 'browser_function_checks': 36, 'capture_followup_checks': 1, 'mobile_horizontal_keyboard_moves': 48,
 'screenshots': ident(CAP + 'screenshot-review-v1.json'), 'screenshots_inspected': 28, 'screenshots_accepted': 27,
 'cleanup': ident(CAP + 'lifecycle-v1.json'), 'active_build_sessions': 0, 'active_preview_sessions': 0,
 'private_repo_check_tool': '605a20', 'site_content_pages': 239, 'site_navigation_pages': 7,
 'new_source_reading': 'cached sample_ddp.py selected CFG-entry lines only; no new full reading credit',
 'new_full_paper_or_Datawhale_credit': False, 'model_jobs_started': 0, 'runtime_satisfied': False, 'public_release': False,
 'pending': ['independent1615 flow matching unit', 'remaining multimodal and part17',
             'model families, paper/blog readings, Datawhale reading gaps, complete book acceptance and public repo/Pages'],
 'handoff_history': {'bytes': len(suffix), 'sha256': sha(suffix)},
 'prior_bound_files_preserved': list(preserved.values()), 'files': [ident(p) for p in files],
 'staged_validation': {'expected_files_with_receipt': len(files)+1, 'require_index_exact_bytes': True}}
(ROOT / OUT).write_bytes((json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode('utf-8'))
print(json.dumps({'accepted': True, 'formal1614': True, 'files_including_receipt': len(files)+1,
                  'prior_files_preserved': len(preserved), 'browser_checks': 36, 'capture_followup': 1,
                  'screens_inspected': 28, 'screens_accepted': 27, 'site_pages': 239}, ensure_ascii=False))
