"""Audit already disclosed Lab57 output and corrupted copies; never retune recipes."""
import argparse
from copy import deepcopy
from fractions import Fraction as F
from hashlib import sha256
import importlib
import json
import os
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / 'labs/57-model-merging'
FORMAL = LAB / 'results/reference-v1'
READING = ROOT / 'research/reading'
SOURCE_SHA = {
    'mechanisms.py': '2fb3df4f6343fb3e198d42f48eeba655d86750dae38b76cc2694a446995c2432',
    'protocol.py': '4f944884ea7fc766bf6a83976495cc28a0b9ebbf6ef08c5efd8844f37fd6ecdb',
    'run_lab.py': '734d19f823df2aa2cb3784e1e227ab15d6e6302afe5a08012879813728c6d29e',
    'verify_saved.py': '783295368ffa2fba60011bd20e4fa714485f23e595feca0f0c6774e32c7e7636',
    'fixture.json': '69c1a10f927ed068d09b71b19804308a66cefdf32ed4ee8e98fcdaafa530fe54',
}
CASES = [
    ('source_origin', 'selection.json', ['source_models', 0, 'origin'], 'claimed_real_training', 0),
    ('extra_source_key', 'selection.json', ['source_models', 0, 'unexpected'], True, 0),
    ('merged_parameter', 'selection.json', ['candidate_models', 'uniform', 'parameters', 0], '123/7', 0),
    ('dare_mask', 'selection.json', ['candidate_models', 'dare-ta-seed5701', 'recipe', 'mask_record', 'keep_masks', 0, 0], 'flip', 0),
    ('selection_order', 'selection.json', ['selection', 'candidate_order'], 'append_seed5702', 0),
    ('greedy_alias', 'selection.json', ['greedy', 'score_alias'], 'base', 0),
    ('missing_gate_identity', 'started.json', ['selected_state_sha256'], 'delete', 0),
    ('gate_source_hash', 'started.json', ['source_identities', 0, 'sha256'], '0' * 64, 0),
    ('holdout_row_logit', 'holdout.json', ['results', 0, 'scores', 'target', 'rows', 0, 'logits', 1], '100', 12),
    ('holdout_summary_CE', 'holdout.json', ['results', 0, 'scores', 'target', 'mean_cross_entropy'], 'add_0.01', 12),
    ('holdout_extra_key', 'holdout.json', ['unexpected'], True, 12),
]


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def dump(path, obj):
    with Path(path).open('x', encoding='utf-8', newline='\n') as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write('\n')


def mutation(obj, path, value):
    cursor = obj
    for part in path[:-1]:
        cursor = cursor[part]
    key = path[-1]
    before = deepcopy(cursor.get(key)) if isinstance(cursor, dict) else deepcopy(cursor[key])
    if value == 'delete':
        del cursor[key]
    elif value == 'flip':
        cursor[key] = 1 - cursor[key]
    elif value == 'append_seed5702':
        cursor[key].append('dare-ta-seed5702')
    elif value == 'add_0.01':
        cursor[key] += 0.01
    else:
        cursor[key] = value
    after = deepcopy(cursor.get(key)) if isinstance(cursor, dict) else deepcopy(cursor[key])
    return {'path': path, 'before': before, 'after': after}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    assert not args.output.exists(), 'Preserve existing independent record'
    for name, expected in SOURCE_SHA.items():
        assert digest(LAB / name) == expected, ('Source changed', name)
    originals = sorted(p for p in FORMAL.rglob('*') if p.is_file())
    original_shas = {str(p.relative_to(ROOT)).replace('\\', '/'): digest(p) for p in originals}
    selection_bytes = (FORMAL / 'holdout/selection.json').read_bytes()
    assert selection_bytes == (FORMAL / 'validation/selection.json').read_bytes()
    assert sha256(selection_bytes).hexdigest() == '51f2533ba3b674bab9a9a428f00299153d189c828f31be047e270b19f978dd53'
    assert digest(FORMAL / 'holdout/holdout.json') == '86b5ab291cab69b99f356b8cb35ac9d62aa2c90f5a7fed51fb5751f939d73de4'
    documents = {name: json.loads((FORMAL / 'holdout' / name).read_text(encoding='utf-8')) for name in ('selection.json', 'started.json', 'holdout.json')}
    selection, held = documents['selection.json'], documents['holdout.json']

    # Derive the declared choice from saved per-sample predictions, not reported summaries.
    metrics = {}
    for record in selection['validation_evaluations']:
        vals = {}
        for task, task_score in record['scores'].items():
            rows = task_score['rows']
            assert all(row['correct'] == (row['prediction'] == row['label']) for row in rows)
            accuracy = F(sum(row['prediction'] == row['label'] for row in rows), len(rows))
            groups = sorted({row['group'] for row in rows})
            group_values = [F(sum(row['prediction'] == row['label'] for row in rows if row['group'] == g), sum(row['group'] == g for row in rows)) for g in groups]
            macro = sum(group_values, F(0)) / len(groups)
            assert accuracy == F(task_score['accuracy']) and macro == F(task_score['macro_accuracy'])
            vals[task] = {'accuracy': accuracy, 'macro': macro}
        metrics[record['candidate_id']] = vals
    metrics['greedy'] = metrics[selection['greedy']['score_alias']]
    floor = metrics['base']['retention']['accuracy'] - F(1, 8)
    best, best_value = None, None
    for name in selection['selection']['candidate_order']:
        if metrics[name]['retention']['accuracy'] < floor:
            continue
        value = metrics[name]['target']['macro']
        if best is None or value > best_value:
            best, best_value = name, value
    assert best == selection['selection']['selected_id'] == 'ties-keep1of3-lambda1of2'
    assert len(selection['validation_evaluations']) == 25
    assert len(selection['selection']['candidate_order']) == 17
    assert len(held['results']) == 12
    assert not any(f'seed{s}' in name for name in selection['selection']['candidate_order'] for s in (5702, 5703, 5704))
    assert not any(f'seed{s}' in name for name in held['suite'] for s in (5702, 5703, 5704))

    sys.path.insert(0, str(LAB))
    protocol = importlib.import_module('protocol')
    verifier = importlib.import_module('verify_saved')
    original_score = protocol.score
    phases = []

    def count_score(candidate, fixture, phase):
        phases.append(phase)
        return original_score(candidate, fixture, phase)

    protocol.score = count_score
    cases = []
    prior_cwd = Path.cwd()
    research_root = (ROOT / 'research').resolve()
    # Resolve and verify the temporary cleanup target stays under authorized research.
    with tempfile.TemporaryDirectory(prefix='merging-lab-independent-audit-', dir=research_root) as temp:
        target = Path(temp).resolve()
        assert target.is_relative_to(research_root) and target != research_root
        try:
            os.chdir(target)  # Foreign working directory within the allocated path.
            baseline = verifier.verify(FORMAL / 'holdout')
            assert phases.count('validation') == 25 and phases.count('holdout') == 12
            baseline_calls = {kind: phases.count(kind) for kind in ('validation', 'holdout')}
            for name, filename, path, change, expected_holdout in CASES:
                phases.clear()
                docs = deepcopy(documents)
                patch = mutation(docs[filename], path, change)
                directory = target / name
                directory.mkdir()
                dump(directory / 'selection.json', docs['selection.json'])
                # Rebind every downstream file hash. Rejection must not rely on a stale chain alone.
                docs['started.json']['selection_sha256'] = digest(directory / 'selection.json')
                dump(directory / 'started.json', docs['started.json'])
                docs['holdout.json']['selection_sha256'] = digest(directory / 'selection.json')
                docs['holdout.json']['gate_sha256'] = digest(directory / 'started.json')
                dump(directory / 'holdout.json', docs['holdout.json'])
                try:
                    verifier.verify(directory)
                except ValueError as exc:
                    assert phases.count('holdout') == expected_holdout
                    cases.append({'name': name, 'changed_file': filename, 'patch': patch, 'rebound_all_downstream_hashes': True, 'rejected': True, 'error': str(exc), 'calls': {kind: phases.count(kind) for kind in ('validation', 'holdout')}})
                else:
                    raise AssertionError('Tampered report accepted: ' + name)
        finally:
            os.chdir(prior_cwd)
            protocol.score = original_score
            # Explicit containment check before TemporaryDirectory performs recursive cleanup.
            assert target.resolve().is_relative_to(research_root) and target.resolve() != research_root
    assert original_shas == {str(p.relative_to(ROOT)).replace('\\', '/'): digest(p) for p in originals}
    for name, expected in SOURCE_SHA.items():
        assert digest(LAB / name) == expected
    result = {
        'status': 'passed', 'date': '2026-09-20',
        'baseline_saved_replay': baseline, 'baseline_scoring_calls': baseline_calls,
        'independent_selection_from_saved_rows': {'selected': best, 'target_macro': str(best_value), 'retention_floor': str(floor), 'counts': [25, 17, 12], 'scope': 'Declared order and constraints; no alternative candidate or new parameter evaluated.'},
        'tamper_count': len(cases), 'tamper_cases': cases,
        'formal_files_unchanged': True, 'formal_file_identities': original_shas,
        'source_identities': SOURCE_SHA, 'script_sha256': digest(__file__),
        'limits': ['Post-disclosure deterministic integrity replay, not a fresh heldout experiment or independent LLM quality measure.', 'Temporary modified copies removed after verified contained cleanup; exact patches recorded here.', 'Core private numerical audit frozen separately; this does not replace a second independent implementation of all report logits.'],
    }
    dump(args.output, result)
    print(json.dumps({'status': 'passed', 'baseline_replay': True, 'tamper_rejections': len(cases), 'formal_files_unchanged': True, 'output_sha256': digest(args.output)}))


if __name__ == '__main__':
    main()
