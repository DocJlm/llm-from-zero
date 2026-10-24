"""CLI recovery at five denoising/request boundaries, then full continuation."""
from pathlib import Path
import argparse, json, subprocess, sys, time
import torch
from protocol import ROOT, write_json, file_sha
from runtime_data import Data
import checkpoint as ck
import generation

def compare(left, right):
    if isinstance(left, torch.Tensor):
        assert isinstance(right, torch.Tensor) and left.dtype == right.dtype and left.shape == right.shape and torch.equal(left, right)
        return 1
    assert type(left) is type(right)
    if isinstance(left, dict):
        assert set(left) == set(right)
        return sum(compare(left[k], right[k]) for k in left)
    if isinstance(left, (list, tuple)):
        assert len(left) == len(right)
        return sum(compare(a, b) for a, b in zip(left, right))
    assert left == right
    return 0

def compare_states(left, right, left_root, right_root, data_root, teacher, s):
    # A relative ASCII save path and an absolute Unicode save path can give
    # PyTorch ZIPs different archive roots. Keep every real file digest; verify
    # both containers before comparing their complete loaded numerical payloads.
    generation.validate_state(left, Data(data_root, 'generate'), teacher, s, left_root)
    generation.validate_state(right, Data(data_root, 'generate'), teacher, s, right_root)
    a, b = ck.clone(left), ck.clone(right)
    a.pop('payload_sha256', None)
    b.pop('payload_sha256', None)
    variants = []
    raw_tensors = 0
    assert len(a['completed']) == len(b['completed'])
    for ra, rb in zip(a['completed'], b['completed']):
        pa, pb = Path(left_root)/ra['raw_file'], Path(right_root)/rb['raw_file']
        xa = torch.load(pa, map_location='cpu', weights_only=True)
        xb = torch.load(pb, map_location='cpu', weights_only=True)
        raw_tensors += compare(xa, xb)
        if ra['raw_file_sha256'] != rb['raw_file_sha256']:
            variants.append({'id': ra['id'], 'left_file_sha256': ra['raw_file_sha256'], 'right_file_sha256': rb['raw_file_sha256'],
                             'verified_loaded_payload_equal': True, 'raw_sha256': ra['raw_sha256']})
        ra['raw_file_sha256'] = 'verified-tensor:'+ra['raw_sha256']
        rb['raw_file_sha256'] = 'verified-tensor:'+rb['raw_sha256']
    count = compare(a, b)
    return {'semantic_payload_equal': True, 'state_tensor_leaves_compared': count,
            'committed_raw_tensor_leaves_compared': raw_tensors, 'canonical_payload_sha256': ck.identity(a),
            'container_variations': variants, 'all_original_container_hashes_verified': True,
            'normalization': 'Only verified completed raw_file_sha256 fields and their dependent top-level payload seal; no numerical, RNG, config, cursor, PNG or other metadata fields excluded'}

def run(data_root, runs, out, arm, condition, adopt_active0=None):
    data_root, runs, out = Path(data_root).resolve(), Path(runs).resolve(), Path(out).resolve()
    out.mkdir(parents=True, exist_ok=False)
    ck.setup(152, 2)
    teacher_path = runs/f'train-{arm}-continuous-v1/checkpoint.pt'
    baseline_root = runs/f'generate-{arm}-{condition}-v1'
    teacher = ck.load(teacher_path, 'training152-v1')
    short_reference = ck.load(baseline_root/'checkpoints/step-000016.pt', 'generation152-v1')
    final_reference = ck.load(baseline_root/'state.pt', 'generation152-v1')
    assert short_reference['active'] is None and short_reference['request_index'] == 2
    assert final_reference['request_index'] == 8 and final_reference['total_steps'] == 64
    s = generation.settings(152, condition, 'diagnostic', 2)
    commands, cases = [], []
    physical = {'model_forwards': 0, 'requests_started': 0, 'requests_completed': 0}
    adopted = dict(physical)

    def execute(label, extra):
        destination = out/label
        command = [sys.executable, '-B', '-X', 'utf8', str(ROOT/'generate.py'), '--data', str(data_root),
                   '--checkpoint', str(teacher_path), '--condition', condition, '--selection', 'diagnostic',
                   '--seed', '152', '--threads', '2', '--out', str(destination)] + extra
        started = time.perf_counter()
        with (out/(label+'.log')).open('xb') as stream:
            process = subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT)
        status = {'command': command, 'exit_code': process.returncode, 'seconds': time.perf_counter()-started}
        write_json(out/(label+'.status.json'), status)
        if process.returncode:
            raise RuntimeError('generation child failed: '+label)
        summary = json.loads((destination/'summary.json').read_bytes())
        for k in physical:
            physical[k] += summary['physical_counters'][k]
        audit = json.loads((destination/'read-audit.json').read_bytes())
        assert audit and all(e['allowed'] and not e['write'] and e['role'] == 'generate' and not e['path'].startswith('private/') for e in audit)
        commands.append({'label': label, 'exit_code': 0, 'physical_counters': summary['physical_counters'], 'data_reads': len(audit), 'executed_in_this_checker': True})
        print(label+' completed', flush=True)
        return destination

    boundaries = [('active0', 0, 'after_begin'), ('step1', 1, 'after_begin'), ('step7', 7, 'after_begin'),
                  ('committed8', 8, 'before_next'), ('begun8', 8, 'after_begin')]
    for label, stop, boundary in boundaries:
        if label == 'active0' and adopt_active0 is not None:
            prior = Path(adopt_active0).resolve()
            paused, resumed = prior/'pause-active0', prior/'resume-active0'
            for name, directory in [('pause-active0', paused), ('resume-active0', resumed)]:
                assert json.loads((prior/(name+'.status.json')).read_bytes())['exit_code'] == 0
                summary = json.loads((directory/'summary.json').read_bytes())
                for key in adopted:
                    adopted[key] += summary['physical_counters'][key]
                audit = json.loads((directory/'read-audit.json').read_bytes())
                assert all(e['allowed'] and not e['write'] and e['role'] == 'generate' and not e['path'].startswith('private/') for e in audit)
                commands.append({'label': name, 'exit_code': 0, 'physical_counters': summary['physical_counters'],
                                 'data_reads': len(audit), 'executed_in_this_checker': False, 'adopted_directory': str(directory)})
        else:
            paused = execute('pause-'+label, ['--stop-after', str(stop), '--pause-boundary', boundary])
        checkpoint = ck.load(paused/'state.pt', 'generation152-v1')
        generation.validate_state(checkpoint, Data(data_root, 'generate'), teacher, s, paused)
        if label == 'committed8':
            assert checkpoint['request_index'] == 1 and checkpoint['active'] is None
        elif label == 'begun8':
            assert checkpoint['request_index'] == 1 and checkpoint['active']['step'] == 0
        else:
            assert checkpoint['request_index'] == 0 and checkpoint['active']['step'] == stop
        if label != 'active0' or adopt_active0 is None:
            resumed = execute('resume-'+label, ['--resume', str(paused/'state.pt'), '--stop-after', '16', '--pause-boundary', 'before_next'])
        value = ck.load(resumed/'state.pt', 'generation152-v1')
        equality = compare_states(value, short_reference, resumed, baseline_root, data_root, teacher, s)
        for record, reference in zip(value['completed'], short_reference['completed']):
            assert {k: v for k, v in record.items() if k != 'raw_file_sha256'} == {k: v for k, v in reference.items() if k != 'raw_file_sha256'}
            for name, sha in zip(record['prediction']['frames'], record['prediction']['frame_sha256']):
                assert file_sha(resumed/name) == file_sha(baseline_root/name) == sha
        cases.append({'pause': label, 'stop_after': stop, 'pause_boundary': boundary,
                      'resumed_to_steps': 16, 'completed_requests': 2, 'state_comparison': equality,
                      'payload_sha256': value['payload_sha256'], 'adopted_successful_child_runs': label == 'active0' and adopt_active0 is not None})
    # Use an actual automatic request-boundary checkpoint. This also checks that
    # the CLI locates committed outputs above the checkpoints/ subdirectory.
    final = execute('resume-automatic-to-full', ['--resume', str(baseline_root/'checkpoints/step-000016.pt')])
    restored = ck.load(final/'state.pt', 'generation152-v1')
    final_comparison = compare_states(restored, final_reference, final, baseline_root, data_root, teacher, s)
    total_physical = {k: physical[k]+adopted[k] for k in physical}
    assert total_physical['model_forwards'] == 5*16 + (64-16)
    report = {'passed': True, 'arm': arm, 'condition': condition, 'boundary_cases': cases,
              'partial_resume_scope': 'Five pauses each resume to two committed requests, while keeping all eight frozen requests in state',
              'automatic_checkpoint_full_resume': {'from_steps': 16, 'to_steps': 64, 'requests': 8,
                                                    'state_comparison': final_comparison,
                                                    'payload_sha256': restored['payload_sha256']},
              'physical_counters': total_physical, 'new_physical_counters': physical, 'adopted_physical_counters': adopted,
              'commands': commands, 'command_count': len(commands),
              'optimizer_updates': 0, 'quality_samples_are_repeats_of_primary_run': True}
    write_json(out/'report.json', report)
    print({k: report[k] for k in ['passed', 'arm', 'condition', 'physical_counters', 'command_count']})

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--data', required=True)
    parser.add_argument('--runs', required=True)
    parser.add_argument('--out', required=True)
    parser.add_argument('--arm', choices=['text', 'replace', 'concat'], required=True)
    parser.add_argument('--condition', choices=['correct', 'mirror'], required=True)
    parser.add_argument('--adopt-active0')
    args = parser.parse_args()
    run(args.data, args.runs, args.out, args.arm, args.condition, args.adopt_active0)
