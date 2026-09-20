"""Freeze bounded independent DPO chapter review, not the author's package."""
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research/reading/dpo-chapter-review-freeze.json'
PRODUCTS = [
    'research/dpo-chapter-review-check.py',
    'research/reading/dpo-chapter-review-checks.json',
    'research/reading/dpo-chapter-review-editor.md',
    'research/dpo-chapter-review-freeze.py',
]
INPUTS = [
    'research/reading/dpo-drafts/direct-preference-optimization.md',
    'labs/55-dpo/outputs/cpu-formal-identity-v2/report.json',
    'research/reading/preference-primary-paper.md',
    'research/reading/preference-primary-code.md',
    'research/reading/dpo-primary-root-review.md',
    'labs/55-dpo/README.md',
    'research/reading/dpo-lab-content-validation.json',
    'research/reading/dpo-lab-math-validation.json',
    'research/reading/dpo-lab-behavior-checks.json',
    'research/reading/dpo-lab-saved-verification.json',
    '.references/preference-primary/dpo-v3/source.pdf',
    '.references/preference-primary/dpo-v3/page-004.txt',
    '.references/preference-primary/dpo-v3/page-005.txt',
    '.references/preference-primary/dpo-v3/page-010.txt',
    '.references/preference-primary/dpo-v3/page-017.txt',
    '.references/preference-primary/dpo-v3/page-026.txt',
    '.references/preference-primary/dpo-v3/page-017.png',
    '.references/preference-primary/direct-preference-optimization/trainers.py',
]


def entry(path):
    data = (ROOT / path).read_bytes()
    return {'path': path, 'bytes': len(data), 'sha256': sha256(data).hexdigest()}


def main():
    assert sys.argv[1:] in ([], ['--verify'])
    checks = json.loads((ROOT / PRODUCTS[1]).read_text(encoding='utf-8'))
    assert checks['passed'] and checks['check_count'] == 17 and len(checks['blocks']) == 3
    assert entry(INPUTS[0]) == checks['chapter']
    assert entry(INPUTS[1]) == checks['author_report']
    assert entry(PRODUCTS[0]) == checks['checker']
    assert checks['chapter']['sha256'] == '28bd14857c6360a610ac346965c5e0c0a6abd276233ab296c7aa37b3cf1f5082'
    assert entry(INPUTS[10])['sha256'] == '92cb3a2b71362acda98a789b03d88688fd33cf5fcf13f81d2b1de30ee7d3b67a'
    payload = {
        'schema': 'dpo-chapter-review-freeze-v1',
        'status': 'independent-review-complete-local-editorial-fixes-recommended',
        'products': [entry(p) for p in PRODUCTS],
        'input_identities_not_full_read_claim': [entry(p) for p in INPUTS],
        'actual_scope': {
            'chapter': 'Full text, six answers, three Python snippets and all math expressions',
            'paper_full_text_pages': [4, 5, 10, 17, 26], 'paper_full_png_pages': [17],
            'official_trainer_lines': [[45, 116], [211, 271]],
            'author_primary_notes': 'Both paper and code notes full; collaborator original reading not counted as own',
            'saved_verification': 'First 80 lines only',
            'formal_report': 'Identity, fixture and selected scalar/score/count/result summaries, not every parameter array',
        },
        'checks': {'small_checks': 17, 'python_blocks_executed': 3, 'answers_reviewed': 6,
                   'math_expressions_reviewed': 111, 'new_840_parameter_checks': 0,
                   'new_checkpoint_replays': 0},
        'limits': ['No Lab55 import/training or old suite rerun', 'No source/draft/docs edits',
                   'No browser/build or cross-platform acceptance', 'No commit/push',
                   'Six localized formula/editorial suggestions; no blocking mathematical defect found'],
    }
    encoded = json.dumps(payload, ensure_ascii=False, indent=2) + '\n'
    if OUT.exists():
        assert OUT.read_text(encoding='utf-8') == encoded, 'Frozen review differs; refuse overwrite'
        status = 'verified_existing'
    else:
        assert sys.argv[1:] != ['--verify']
        OUT.write_text(encoded, encoding='utf-8')
        status = 'created'
    print(json.dumps({'status': status, 'products': len(PRODUCTS), 'inputs': len(INPUTS),
                      'freeze_sha256': entry(OUT.relative_to(ROOT).as_posix())['sha256']}))


if __name__ == '__main__':
    main()
