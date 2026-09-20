"""Freeze this bounded pre-formal independent review; never execute Lab protocol."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / 'research/reading/merging-lab-independent-core-freeze.json'
PRODUCTS = [
    'research/merging-lab-independent-core-check.py',
    'research/merging-lab-independent-core-freeze.py',
    'research/reading/merging-lab-independent-core-results.json',
    'research/reading/merging-lab-independent-core-review.md',
]
FULL = [
    'research/reading/merging-lab-design.md',
    'research/reading/merging-lab-chapter-outline.md',
    'research/reading/merging-lab-design-fixture.json',
    'research/reading/merging-lab-design-approval.md',
    'research/reading/merging-lab-source-use.json',
    'labs/57-model-merging/mechanisms.py',
    'labs/57-model-merging/protocol.py',
    'labs/57-model-merging/run_lab.py',
    'labs/57-model-merging/verify_saved.py',
]
PAGES = [
    '.references/dare-primary/paper/page-003',
    '.references/dare-primary/paper/page-004',
    '.references/ties-primary/neurips-2023/page-004',
    '.references/ties-primary/neurips-2023/page-005',
    '.references/merging-primary/model-soups-v3/page-003',
]
EXPECTED = {
    'labs/57-model-merging/mechanisms.py': '2fb3df4f6343fb3e198d42f48eeba655d86750dae38b76cc2694a446995c2432',
    'labs/57-model-merging/protocol.py': '4f944884ea7fc766bf6a83976495cc28a0b9ebbf6ef08c5efd8844f37fd6ecdb',
    'labs/57-model-merging/run_lab.py': '734d19f823df2aa2cb3784e1e227ab15d6e6302afe5a08012879813728c6d29e',
    'labs/57-model-merging/verify_saved.py': '783295368ffa2fba60011bd20e4fa714485f23e595fe ca0f0c6774e32c7e7636'.replace(' ', ''),
    'research/reading/merging-lab-design-fixture.json': '69c1a10f927ed068d09b71b19804308a66cefdf32ed4ee8e98fcdaafa530fe54',
}


def identity(path, scope):
    data = (ROOT / path).read_bytes()
    sha = hashlib.sha256(data).hexdigest()
    if path in EXPECTED:
        assert sha == EXPECTED[path], ('Source changed after review', path)
    return {'path': path, 'sha256': sha, 'bytes': len(data), 'scope': scope}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    if args.verify:
        doc = json.loads(DEST.read_text(encoding='utf-8'))
        for group in ('products', 'sources'):
            for item in doc[group]:
                assert identity(item['path'], item['scope']) == item
        print(json.dumps({'status': 'verified', 'products': len(doc['products']), 'sources': len(doc['sources'])}))
        return
    assert not DEST.exists(), 'Preserve existing freeze'
    results = json.loads((ROOT / PRODUCTS[2]).read_text(encoding='utf-8'))
    assert results['check_count'] == 52 and results['status'] == 'passed'
    doc = {
        'schema': 'merging-lab-independent-core-review-v1',
        'date': '2026-09-20',
        'status': '52 private checks passed; main protocol static review only',
        'products': [identity(p, 'authored_review_product') for p in PRODUCTS],
        'sources': [identity(p, 'full_file_read') for p in FULL]
        + [identity(p + ext, 'full_selected_physical_page') for p in PAGES for ext in ('.txt', '.png')]
        + [identity('research/reading/merging-lab-design-freeze.json', 'first_28_lines_only')],
        'bounds': [
            'No main-fixture candidate construction, forward, scoring, ranking, selection or holdout evaluation.',
            'Only private examples executed. Protocol/CLI/saved validation only read.',
            'Five original physical pages personally read as full TXT plus PNG; no whole-paper claim.',
            'Later formal-result audits must use new files and preserve this record.',
        ],
    }
    with DEST.open('x', encoding='utf-8', newline='\n') as f:
        json.dump(doc, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write('\n')
    print(json.dumps({'status': 'created', 'products': len(doc['products']), 'sources': len(doc['sources']), 'sha256': hashlib.sha256(DEST.read_bytes()).hexdigest()}))


if __name__ == '__main__':
    main()
