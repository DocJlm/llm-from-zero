"""Freeze chapter1010 and truthful bounded-source/author checks; no training."""
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research/reading/retention-review-freeze.json'
PRODUCTS = [
    'research/reading/retention-drafts/checking-retained-abilities.md',
    'research/reading/retention-review-fixture.json', 'research/reading/retention-review-design.md',
    'research/reading/retention-review-chapter-v1.md',
    'research/reading/retention-review-check.json', 'research/reading/retention-review-check-v2.json',
    'research/reading/retention-review-static.json', 'research/reading/retention-review-static-v2.json',
    'research/reading/retention-review-evidence.json',
    'research/reading/retention-review-statistical-check.md',
    'research/reading/retention-review-author-check.md', 'research/reading/retention-review-handoff.md',
    'research/retention-review-check.py', 'research/retention-review-static.mjs',
    'research/retention-review-evidence.py',
    'research/retention-review-statistical-check.py', 'research/retention-review-statistical-check.json',
    'research/retention-review-statistical-check-v2.py', 'research/retention-review-statistical-check-v2.json',
    'research/retention-review-freeze.py',
]


def entry(path):
    raw = (ROOT/path).read_bytes()
    return {'path': path, 'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def read(path):
    return json.loads((ROOT/path).read_text(encoding='utf-8'))


def main():
    assert sys.argv[1:] in ([], ['--verify'])
    evidence = read('research/reading/retention-review-evidence.json')
    for source in evidence['entries']:
        current = entry(source['path'])
        assert all(current[k] == source[k] for k in ('bytes','sha256')), source['path']
    chapter = entry(PRODUCTS[0])
    assert chapter['sha256'] == '78338a5d7864fbee610e6c98faf7bd6fbc4e9fc1f594c216a2b8226f64f0e8ef'
    assert entry(PRODUCTS[1])['sha256'] == '52492d0577137352d9ec9ca4ecfd515abb77aa4a670904d60a7c124b57455a11'
    old = entry('research/reading/retention-review-chapter-v1.md')
    assert old['sha256'] == '2e3688b1bdfb98c77ce0f73feba2aa6981f3ea2892be32ecebbe67858b383916'
    check = read('research/reading/retention-review-check-v2.json')
    static = read('research/reading/retention-review-static-v2.json')
    assert check['status'] == static['status'] == 'passed'
    assert check['check_count'] == 33 and static['math_expressions'] == 21
    assert static['chapter_sha256'] == chapter['sha256']
    assert static['script_sha256'] == entry('research/retention-review-static.mjs')['sha256']
    for source in check['inputs']:
        assert entry(source['path']) == source, source['path']
    oldcheck = read('research/reading/retention-review-check.json')
    assert next(v for v in oldcheck['inputs'] if v['path'] == PRODUCTS[0])['sha256'] == old['sha256']
    assert read('research/reading/retention-review-static.json')['chapter_sha256'] == old['sha256']
    original_stats = entry('research/retention-review-statistical-check.json')
    new_stats = entry('research/retention-review-statistical-check-v2.json')
    assert original_stats['sha256'] == new_stats['sha256'] == 'd3332db03969e97896c6f66c001da24850ffeda63da6330965ac67796d2408c6'
    assert entry('research/retention-review-statistical-check.py')['sha256'] == 'b451eb652c2f80c1d88bbf38b148eadefa57e3ee640d491ba0f1d255cd663aa8'
    assert entry('research/retention-review-statistical-check-v2.py')['sha256'] == 'a37a0b603a15f869d59a128d48cc3021862a090d7972968530fef106843d8d3b'
    payload = {
        'schema': 'retention-review-author-freeze-v1', 'date': '2026-09-20',
        'status': 'complete_author_candidate_and_bounded_checks_pending_root_integration',
        'products': [entry(path) for path in PRODUCTS],
        'source_identities': evidence['entries'],
        'checks': {'standard_library_assertions': 33, 'executed_chapter_snippets': 2,
                   'exercise_answers': 6, 'KaTeX_math': 21, 'display_math': 9,
                   'prerequisites_exist': True, 'independent_statistics': 'paired/answerability/fixed_n_IID_zero_error_arithmetic_passed'},
        'actual_reading': evidence['primary_reading_this_round'],
        'limits': ['No new Lab, training, inference, model/API/GPU or external paid operation',
                   'Source report fields/counts were checked without replaying Lab54 models',
                   'Synthetic fixed arithmetic is not measured ability or significance evidence',
                   'No website/mobile/source-independent full chapter acceptance or Git by this author'],
    }
    encoded = json.dumps(payload, ensure_ascii=False, indent=2) + '\n'
    if OUT.exists():
        assert OUT.read_text(encoding='utf-8') == encoded, 'Preserve frozen author identity'
        status = 'verified_existing'
    else:
        assert sys.argv[1:] != ['--verify']
        OUT.write_text(encoded, encoding='utf-8')
        status = 'created'
    print(json.dumps({'status': status, 'products': len(PRODUCTS), 'sources': len(evidence['entries']),
                      'freeze_sha256': sha256(OUT.read_bytes()).hexdigest(), 'chapter_sha256': chapter['sha256']}))


if __name__ == '__main__':
    main()
