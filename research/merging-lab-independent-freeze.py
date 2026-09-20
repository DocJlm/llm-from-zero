"""Freeze the post-disclosure Lab57 independent audit and prior phase identity."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'research/reading/merging-lab-independent-freeze.json'
PRODUCTS = [
    'research/merging-lab-independent-saved-check.py',
    'research/merging-lab-independent-freeze.py',
    'research/reading/merging-lab-independent-saved-results.json',
    'research/reading/merging-lab-independent-handoff.md',
]
SOURCES = [
    ('research/reading/merging-lab-independent-core-freeze.json', 'verified_prior_phase_freeze'),
    ('research/reading/merging-lab-formal-run-plan.json', 'full_read'),
    ('research/reading/merging-lab-formal-run-execution.json', 'full_read'),
    ('labs/57-model-merging/README.md', 'full_read'),
    ('labs/57-model-merging/results/reference-v1/holdout/started.json', 'full_read_and_replay_binding'),
    ('labs/57-model-merging/results/reference-v1/validation/selection.json', 'complete_program_parse_and_replay_selected_human_read'),
    ('labs/57-model-merging/results/reference-v1/holdout/selection.json', 'same_bytes_as_validation_selection'),
    ('labs/57-model-merging/results/reference-v1/holdout/holdout.json', 'complete_program_replay_selected_base_rows_human_read'),
]


def identity(name, scope):
    data = (ROOT / name).read_bytes()
    return {'path': name, 'sha256': sha256(data).hexdigest(), 'bytes': len(data), 'scope': scope}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    if args.verify:
        record = json.loads(OUTPUT.read_text(encoding='utf-8'))
        for key in ('products', 'sources'):
            for item in record[key]:
                assert item == identity(item['path'], item['scope'])
        prior = json.loads((ROOT / SOURCES[0][0]).read_text(encoding='utf-8'))
        for key in ('products', 'sources'):
            for item in prior[key]:
                assert item == identity(item['path'], item['scope'])
        print(json.dumps({'status': 'verified', 'products': len(record['products']), 'sources': len(record['sources']), 'prior_phase_identities': sum(len(prior[k]) for k in ('products', 'sources'))}))
        return
    assert not OUTPUT.exists(), 'Preserve existing freeze'
    assert identity(SOURCES[0][0], '')['sha256'] == 'b85a65a76d8a2de8dd053a35d0956d19d43b4072e6803fd3bf2118d835e8f096'
    result = json.loads((ROOT / PRODUCTS[2]).read_text(encoding='utf-8'))
    assert result['status'] == 'passed' and result['tamper_count'] == 11
    assert result['formal_files_unchanged']
    for name, expected in result['formal_file_identities'].items():
        assert identity(name, '')['sha256'] == expected
    for name, expected in result['source_identities'].items():
        assert identity('labs/57-model-merging/' + name, '')['sha256'] == expected
    record = {
        'schema': 'merging-lab-independent-audit-freeze-v1', 'date': '2026-09-20',
        'status': '52 private core checks; disclosed replay passed; 11 coherent-hash corruptions rejected',
        'products': [identity(p, 'authored_post_disclosure_audit_product') for p in PRODUCTS],
        'sources': [identity(p, scope) for p, scope in SOURCES],
        'limits': ['No recipe retuning or new training.', 'No modification of formal results, Lab, design, docs, or prior freezes.', 'No independent whole-chapter or browser acceptance claim.'],
    }
    with OUTPUT.open('x', encoding='utf-8', newline='\n') as f:
        json.dump(record, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write('\n')
    print(json.dumps({'status': 'created', 'products': len(record['products']), 'sources': len(record['sources']), 'sha256': sha256(OUTPUT.read_bytes()).hexdigest()}))


if __name__ == '__main__':
    main()
