"""Freeze root-approved design identity; this is not a lab execution result."""
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research/reading/distillation-lab-design-freeze.json'
PRODUCTS = [
    'research/distillation-lab-design-prepare-v2.py',
    'research/reading/distillation-lab-design-fixture-v2.json',
    'research/reading/distillation-lab-design-static-v2.json',
    'research/reading/distillation-lab-design-contract.md',
    'research/distillation-lab-design-freeze.py',
    'research/distillation-lab-design-prepare.py',
    'research/reading/distillation-lab-design-fixture.json',
    'research/reading/distillation-lab-design-static.json',
]
DEPENDENCIES = ['research/reading/distillation-primary-freeze.json']


def entry(path):
    data = (ROOT / path).read_bytes()
    return {'path': path, 'bytes': len(data), 'sha256': sha256(data).hexdigest()}


def main():
    assert sys.argv[1:] in ([], ['--verify'])
    fixture = json.loads((ROOT / PRODUCTS[1]).read_text(encoding='utf-8'))
    static = json.loads((ROOT / PRODUCTS[2]).read_text(encoding='utf-8'))
    assert entry(PRODUCTS[1])['sha256'] == static['fixture_sha256'] == '19f926edf08d1e3e83c58ad4511c351764819db0c293ed08d04cb276a3d15dc8'
    assert entry(PRODUCTS[0])['sha256'] == static['script_sha256']
    assert entry(DEPENDENCIES[0])['sha256'] == fixture['research_dependency']['sha256']
    assert fixture['predictor']['parameter_count'] == 34
    assert len(fixture['features']) * len(fixture['features'][0]) == 30
    assert len(fixture['branches']) == fixture['update']['total_SGD_updates'] == 6
    assert fixture['finite_differences']['total_coordinates'] == 448
    proposed = json.loads((ROOT / PRODUCTS[6]).read_text(encoding='utf-8'))
    assert entry(PRODUCTS[6])['sha256'] == '80ac6d43046c404b95d200b1327b69b151f67b455c96559164c31abee7a60201'
    for key in proposed:
        if key not in ('schema', 'status', 'finite_differences'):
            assert proposed[key] == fixture[key], f'Fixed data/budget changed: {key}'
    for key, value in proposed['finite_differences'].items():
        if key != 'freeze_state_measure_and_sampled_prefixes_at_base':
            assert fixture['finite_differences'][key] == value
    assert 'recompute' in fixture['finite_differences']['state_measure_by_branch']['expected_full_forward_KL']
    payload = {
        'schema': 'distillation-lab-design-freeze-v1',
        'status': 'root-approved-design-frozen-before-implementation',
        'products': [entry(p) for p in PRODUCTS],
        'dependencies': [entry(p) for p in DEPENDENCIES],
        'actual_execution': ['Initialized and saved 34 specified numeric values with local random.Random(5601)',
                             'Verified static shapes, positive normalized teacher table, teacher joint products and budget counts'],
        'planned_not_executed': {'student_parameters': 34, 'input_coordinates': 30,
                                'independent_one_step_branches': 6, 'gradient_objectives': 7,
                                'FD_coordinates': 448, 'scalar_FD_forward_evaluations': 896},
        'not_done': ['Predictor instantiation/forward', 'Student sampling outputs', 'Network loss/gradients',
                     'SGD update', 'Lab56 files or final chapter', 'New training/measurement claims',
                     'Changes to existing freeze, docs/labs or Git'],
        'next': 'Root approved the contract; implementation and complete candidate chapter may start after design freeze identity is handed off',
    }
    encoded = json.dumps(payload, ensure_ascii=False, indent=2) + '\n'
    if OUT.exists():
        assert OUT.read_text(encoding='utf-8') == encoded, 'Proposal identity changed; refuse overwrite'
        status = 'verified_existing'
    else:
        assert sys.argv[1:] != ['--verify']
        OUT.write_text(encoded, encoding='utf-8')
        status = 'created'
    print(json.dumps({'status': status, 'products': len(PRODUCTS), 'dependencies': len(DEPENDENCIES),
                      'freeze_sha256': entry(OUT.relative_to(ROOT).as_posix())['sha256']}))


if __name__ == '__main__':
    main()
