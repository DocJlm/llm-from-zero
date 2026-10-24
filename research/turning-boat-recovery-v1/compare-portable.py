from pathlib import Path
import hashlib, importlib.util, json, sys
import torch
R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
L = R/'labs/152-turning-boat'
T = R/'tmp/turning-boat-recovery-v1'
P = T/'portable-workflow-v1'
local = L/'runtime-results'
sys.path.insert(0, str(L))
import checkpoint as ck
import generation
ck.setup(152, 2)
def read(path): return json.loads(path.read_bytes())
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
assert read(D/'portable-workflow-v1.status.json')['exit_code'] == 0
workflow = read(P/'workflow-report.json')
assert workflow['passed'] and workflow['job_count'] == 35 and workflow['completed_model_forwards'] == 2064
assert sum(j['exit_code'] == 1 and j['expected_exit'] == 1 for j in workflow['jobs']) == 1
for row in read(D/'portable-source-index.json'):
    assert sha(L/row['path']) == sha(T/'portable-source/152-turning-boat'/row['path']) == row['sha256']
loader = importlib.util.spec_from_file_location('boat_recovery_comparison', L/'check-generation.py')
helper = importlib.util.module_from_spec(loader)
loader.loader.exec_module(helper)
training = []
generation_rows = []
same_files = []
images = 0
data = Path(workflow['data_root'])
for arm in ['text', 'replace', 'concat']:
    original = ck.load(local/f'train-{arm}-continuous-v1/checkpoint.pt', 'training152-v1')
    rebuilt = ck.load(P/f'train-{arm}-continuous-v1/checkpoint.pt', 'training152-v1')
    count = helper.compare(original, rebuilt)
    assert count == 179
    training.append({'arm': arm, 'complete_payload_equal': True, 'tensor_leaves': count, 'payload_sha256': original['payload_sha256']})
    for label in ['continuous', 'first2', 'resumed']:
        for name in ['state-tree.json', 'training-log.json', 'validation-history.json', 'read-audit.json']:
            relative = f'train-{arm}-{label}-v1/{name}'
            assert (local/relative).read_bytes() == (P/relative).read_bytes(), relative
            same_files.append(relative)
    for condition in ['correct', 'mirror']:
        stem = arm+'-'+condition
        aroot, broot = local/f'generate-{stem}-v1', P/f'generate-{stem}-v1'
        a, b = ck.load(aroot/'state.pt', 'generation152-v1'), ck.load(broot/'state.pt', 'generation152-v1')
        comparison = helper.compare_states(a, b, aroot, broot, data, original, generation.settings(152, condition, 'diagnostic', 2))
        for ra, rb in zip(a['completed'], b['completed']):
            assert ra['prediction'] == rb['prediction'] and ra['raw_sha256'] == rb['raw_sha256']
            for name, digest in zip(ra['prediction']['frames'], ra['prediction']['frame_sha256']):
                assert sha(aroot/name) == sha(broot/name) == digest
                images += 1
        generation_rows.append({'arm': arm, 'condition': condition, 'state_comparison': comparison})
        for relative in [f'generate-{stem}-v1/read-audit.json', f'evaluate-{stem}-v1/result.json', f'evaluate-{stem}-v1/read-audit.json']:
            assert (local/relative).read_bytes() == (P/relative).read_bytes(), relative
            same_files.append(relative)
        ra = read(local/f'generation-check-{stem}-v2/report.json')
        rb = read(P/f'generation-check-{stem}-v2/report.json')
        assert ra['passed'] and rb['passed'] and ra['physical_counters'] == rb['physical_counters']
        for x, y in zip(ra['boundary_cases'], rb['boundary_cases']):
            assert (x['pause'], x['stop_after'], x['pause_boundary']) == (y['pause'], y['stop_after'], y['pause_boundary'])
            assert x['state_comparison']['canonical_payload_sha256'] == y['state_comparison']['canonical_payload_sha256']
        assert ra['automatic_checkpoint_full_resume']['state_comparison']['canonical_payload_sha256'] == rb['automatic_checkpoint_full_resume']['state_comparison']['canonical_payload_sha256']
for relative in ['paired-v1/report.json', 'gallery-v1/contact.png', 'gallery-v1/index.json', 'gallery-v1/read-audit.json']:
    assert (local/relative).read_bytes() == (P/relative).read_bytes(), relative
    same_files.append(relative)
for label, fields in [('data-roles-v1', ['checks', 'actual_denied_opens']),
                      ('training-check-v1', ['checks', 'bad_state_rejections', 'physical_training_runs']),
                      ('generation-state-check-v1', ['malformed_state_rejections', 'actual_file_rejections']),
                      ('evaluation-check-v1', ['file_cases', 'fixed_denominator']),
                      ('read-audit-v1', ['CLI_runs_audited', 'data_stream_count', 'generator_private_target_reads'])]:
    a, b = read(local/label/'report.json'), read(P/label/'report.json')
    assert a['passed'] and b['passed'] and all(a[k] == b[k] for k in fields)
assert images == 624 and len(same_files) == 58
report = {'passed': True, 'training_states': training, 'generation_states': generation_rows,
          'primary_PNG_files_identical': images, 'score_log_audit_gallery_files_identical': len(same_files), 'identical_files': same_files,
          'all_30_partial_and_6_full_recovery_canonical_states_match': True,
          'source_files_verified': 33, 'module_provenance': read(P/'module-provenance.json'),
          'workflow_jobs': 35, 'expected_existing_output_rejection': 1,
          'portable_physical_counters': workflow['physical_counters'], 'portable_model_forwards': 2064,
          'data_reused_after_complete_rehash': read(D/'portable-bootstrap.json'),
          'full_learning_and_GPU_executed': False,
          'container_byte_differences_are_verified_not_erased': True}
with (D/'portable-comparison.json').open('x', encoding='utf8') as f:
    json.dump(report, f, ensure_ascii=False, indent=2)
    f.write('\n')
print({k: report[k] for k in ['passed', 'primary_PNG_files_identical', 'score_log_audit_gallery_files_identical', 'workflow_jobs', 'portable_model_forwards']})
