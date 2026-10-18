"""Accept Lab110 D design and evidence identities; never execute model jobs."""
from pathlib import Path
from datetime import datetime, timezone
import ast
import hashlib
import json
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
LAB = 'labs/110-diffusion-transformer/'
PARENT = 'af6384c2390e0e8c9dbec5b29d1e6a828561c1dc'
OUT = ROOT / 'research/dit-d-design-acceptance-v1.json'
assert not OUT.exists()


def read(p):
    return json.loads((ROOT / p).read_text(encoding='utf-8'))


def ident(p):
    b = (ROOT / p).read_bytes()
    return {'path': p, 'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()}


def verify(row):
    assert ident(row['path']) == {k: row[k] for k in ('path', 'bytes', 'sha256')}, row['path']


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)


assert git('rev-parse', 'HEAD').decode().strip() == PARENT
assert not git('diff', '--cached', '--name-only')
mutable = {'HANDOFF.md', 'research/implementation-log.md', 'research/curriculum-multimodal.md',
           'research/reading/multimodal-dit-intake-v1.md', LAB + 'README.md'}
prior_name = 'research/dit-c-design-acceptance-v1.json'
prior = read(prior_name)
preserved = {r['path']: r for r in prior['files'] + prior['prior_bound_files_preserved'] + [ident(prior_name)]
             if r['path'] not in mutable}
for row in preserved.values():
    verify(row)
verify(prior['candidate_unchanged'])
assert (ROOT / 'research/implementation-log.md').read_bytes().startswith(
    git('show', PARENT + ':research/implementation-log.md'))
for p, marker in [('research/curriculum-multimodal.md', '> 2026-10-18 Lab110 C完整设计'),
                  ('research/reading/multimodal-dit-intake-v1.md', '> 2026-10-18 Lab110 C完整设计已形成')]:
    marker = marker.encode('utf-8')
    assert (ROOT / p).read_bytes().split(marker, 1)[1] == git('show', PARENT + ':' + p).split(marker, 1)[1]

check_name = LAB + 'results/d-design-first-v1/report.json'
check = read(check_name)
assert ident(check_name)['sha256'] == 'fc9acdd2d9c4d57076e7051ef0eb437e8730ce9c73602a53657d41ed4bd69ffe'
for row in check['sources'] + check['artifacts']:
    verify(row)
assert check['passed'] and len(check['checks']) == 13 and all(c['passed'] for c in check['checks'])
assert not check['Torch_imported'] and not check['old_checks_rerun']
assert all(check[k] == 0 for k in ['model_runs', 'optimizer_steps', 'process_groups', 'CUDA_calls', 'network_requests'])
assert len([p for p in (ROOT / LAB / 'results/d-design-first-v1').iterdir() if p.is_file()]) == 14

plan = read(LAB + 'd-plan-v1.json')
profiles = read(LAB + 'd-profiles-v1.json')
bindings = read(LAB + 'd-bindings-v1.json')
resources = read(LAB + 'd-resources-v1.json')
for row in bindings['sources']:
    verify(row)
assert len(plan['jobs']) == 660 and len(plan['aliases']) == 66
assert all(j['status'] == 'not_started' and j['actual_results'] is None for j in plan['jobs'])
assert plan['all_status_not_started'] and plan['actual_results'] is None
assert len(profiles['training_configs']) == 126 and len(profiles['models']) == 16
assert len(profiles['environments']) == 11 and not profiles['runtime_verified']
assert sum(c['precision'] == 'fp32' for c in profiles['training_configs']) == 96
assert all(e['runtime_available'] is None for e in profiles['environments'])
assert bindings['B_gate']['definition_resolved'] and not bindings['B_gate']['runtime_satisfied']
assert {g['id'] for g in bindings['C_gates']} == {
    'D-C-inference-resource-preflight', 'D-C-evaluation-resource-preflight'}
assert all(g['definition_resolved'] and not g['runtime_satisfied'] for g in bindings['C_gates'])
assert not bindings['runtime_executor_present'] and not bindings['old_B_C_files_modified']
assert not bindings['C_bootstrap_environment_instances']['CPU_P_requires_GPU']
assert bindings['C_bootstrap_environment_instances']['H_requires_CUDA_NCCL']
assert all(resources[k] is None for k in ['VAE_actual_parameter_count', 'measured_CPU_RSS',
                                        'measured_CUDA_allocated', 'measured_CUDA_reserved', 'hardware_time', 'cloud_cost'])
assert plan['totals']['new_full_trainings'] == 62 and plan['totals']['new_full_updates'] == 243000
assert plan['totals']['unique_B_plus_D_full_updates'] == 581301
assert plan['totals']['diagnostic_optimizer_updates'] == 30096
assert all(plan['totals'][k] == 0 for k in ['actual_optimizer_updates', 'actual_model_images', 'actual_GPU_runs'])

ledger_name = 'research/reading/multimodal-dit-d-resources-v1-ledger.json'
ledger = read(ledger_name)
for row in [ledger['note'], ledger['supplement'], ledger['finite_report']] + ledger['previous_reading_reused']:
    verify(row)
for row in ledger['adopted_docs']:
    verify(row['cached_source_reused'])
    assert not row['live_HTML_identity_claimed']
assert len(ledger['adopted_docs']) == 4 and not ledger['whole_HTML_or_library_read']
assert not ledger['new_Datawhale_full_read_credit'] and ledger['new_full_source_files'] == ledger['new_paper_pages'] == 0
assert ledger['supplement_is_jointly_required'] and ledger['finite_report_not_claimed_to_verify_new_supplement']
assert not ledger['independent_review'] and ledger['finite_execution_tool'] == '53e5df'
assert ledger['finite_exit_code'] == 0 and ledger['results_read_tool'] == 'd5dee5'

marker = '下方保留历史迁移记录。'.encode('utf-8')
suffix = (ROOT / 'HANDOFF.md').read_bytes().split(marker, 1)[1]
assert len(suffix) == 12558 and hashlib.sha256(suffix).hexdigest() == '1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
assert not (ROOT / 'docs/zh-cn/course/16-multimodal/diffusion-transformer.md').exists()
assert not (ROOT / LAB / 'results/d-runs-v1').exists()
spec = (ROOT / LAB / 'D_SPEC_V1.md').read_text(encoding='utf-8')
assert len(re.findall(r'^## \d+\.', spec, flags=re.M)) == 15
assert ident(LAB + 'D_SPEC_V1.md')['sha256'] == '9b7bf98d3724ef1157cc61cc9c8cd6b699d1e38c7644fd4d141b15e4049277e6'
for file in [LAB + 'README.md', LAB + 'D_SPEC_V1.md', LAB + 'D_NUMERIC_DETAILS_V1.md']:
    p = ROOT / file
    for link in re.findall(r'\]\(([^)#]+)(?:#[^)]*)?\)', p.read_text(encoding='utf-8')):
        if not link.startswith(('http://', 'https://')):
            assert (p.parent / link).exists(), (file, link)
for file in [LAB + 'd_design.py', LAB + 'd_verify_design.py', 'research/accept-dit-d-design-v1.py']:
    ast.parse((ROOT / file).read_text(encoding='utf-8'), filename=file)

new = {LAB + x for x in ['D_SPEC_V1.md', 'D_NUMERIC_DETAILS_V1.md', 'd-profiles-v1.json', 'd-plan-v1.json',
                         'd-resources-v1.json', 'd-bindings-v1.json', 'd_design.py', 'd_verify_design.py']}
new |= {p.relative_to(ROOT).as_posix() for p in (ROOT / LAB / 'results/d-design-first-v1').iterdir() if p.is_file()}
new |= {'research/reading/multimodal-dit-d-resources-v1.md', ledger_name, 'research/accept-dit-d-design-v1.py'}
untracked = set(git('ls-files', '--others', '--exclude-standard', '-z').decode('utf-8').strip('\0').split('\0'))
changed = set(git('diff', '--name-only', '-z').decode('utf-8').strip('\0').split('\0'))
assert untracked == new, {'unexpected': sorted(untracked - new), 'missing': sorted(new - untracked)}
assert changed == mutable, {'unexpected': sorted(changed - mutable), 'missing': sorted(mutable - changed)}
files = sorted(new | mutable)
report = {
    'created_at': datetime.now(timezone.utc).isoformat(), 'parent': PARENT, 'goal_status': 'active',
    'previous_goal_turn_classification': 'progress', 'current_goal_turn_classification': 'progress',
    'scope': 'Lab110 D CPU/multi-GPU, recovery, inference and evaluation resource design',
    'D_design_complete': True, 'D_runtime_verified': False,
    'candidate_unchanged': prior['candidate_unchanged'], 'B_C_frozen_design_and_results_preserved': True,
    'reading': {'ledger': ident(ledger_name), 'record_tool': 'e690c8', 'adopted_document_sections': 4,
                'new_full_source_files': 0, 'new_full_paper_credit': False, 'new_full_Datawhale_credit': False},
    'D': {'spec': ident(LAB + 'D_SPEC_V1.md'), 'numeric_details': ident(LAB + 'D_NUMERIC_DETAILS_V1.md'),
          'profiles': ident(LAB + 'd-profiles-v1.json'), 'plan': ident(LAB + 'd-plan-v1.json'),
          'bindings': ident(LAB + 'd-bindings-v1.json'), 'resources': ident(LAB + 'd-resources-v1.json'),
          'numeric_details_jointly_required': True, 'jobs': 660, 'training_configurations': 126,
          'B_training_aliases': 66, 'all_not_started': True, 'actual_results': None,
          'B_C_cross_D_definitions_resolved': True, 'runtime_gate_satisfied': False,
          'combined_B_C_D_jobs': 1133, 'virtual_roots': 1, 'totals': plan['totals']},
    'finite_checks': {'report': ident(check_name), 'execution_tool': '53e5df', 'results_read_tool': 'd5dee5',
                      'groups': 13, 'Torch_imported': False, 'model_runs': 0, 'optimizer_steps': 0,
                      'process_groups': 0, 'GPU_runs': 0, 'network_requests': 0, 'old_checks_rerun': False,
                      'new_numeric_details_not_claimed_previously_tested': True},
    'author_review': {'note': ident('research/reading/multimodal-dit-d-resources-v1.md'),
                     'full_spec_tools': ['85dbb7', '739360', '2e2bbb'],
                     'supplement_and_note_tool': 'b1c854', 'independent_review': False},
    'formal_1614': False, 'site_content_pages': 238, 'site_navigation_pages': 7,
    'frontend_changed': False, 'full_site_build_run': False, 'browser_review_run': False,
    'new_model_training': False, 'gpu_used': False, 'public_release': False,
    'pending': ['A reader entry and section8', 'six full answers and six interactions',
                'full chapter and formal site acceptance', 'remaining book and public release'],
    'handoff_history': {'bytes': len(suffix), 'sha256': hashlib.sha256(suffix).hexdigest()},
    'prior_bound_files_preserved': list(preserved.values()), 'files': [ident(p) for p in files],
    'staged_validation': {'expected_files_with_receipt': len(files) + 1, 'require_index_exact_bytes': True}}
OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8', newline='\n')
print(json.dumps({'accepted': True, 'prior_files_preserved': len(preserved), 'files_including_receipt': len(files) + 1,
                  'D_design_complete': True, 'runtime_gate': False, 'all_jobs_not_started': True}, ensure_ascii=False))
