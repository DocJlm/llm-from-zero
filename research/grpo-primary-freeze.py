"""Freeze the completed DeepSeekMath reading/arithmetic package; exclude raw sources."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / 'research/reading/grpo-primary-freeze.json'
PRODUCTS = [
    'research/grpo-primary-acquire.py',
    'research/grpo-primary-arithmetic.py',
    'research/grpo-primary-freeze.py',
    'research/manifests/grpo-primary-deepseekmath-acquisition.json',
    'research/reading/grpo-primary-deepseekmath-notes.md',
    'research/reading/grpo-primary-deepseekmath-pages.md',
    'research/reading/grpo-primary-arithmetic-plan.md',
    'research/reading/grpo-primary-arithmetic.json',
    'research/reading/grpo-primary-arithmetic-review.md',
]


def identity(path):
    raw = (ROOT/path).read_bytes()
    return {'path': path, 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    if args.verify:
        package = json.loads(TARGET.read_bytes())
        for key in ('products', 'cached_sources'):
            for row in package[key]:
                assert identity(row['path']) == row, row['path']
    else:
        acquisition = json.loads((ROOT/PRODUCTS[3]).read_bytes())
        sources = [acquisition['pdf'], *acquisition['derived_files']]
        for source in sources:
            assert identity(source['path']) == source
        package = {
            'date': '2026-09-20', 'status': 'paper_read_and_arithmetic_checked_no_upstream_code_or_training',
            'actual_reading': {'text_pages': list(range(1, 31)),
                               'image_pages': [1, 5, 6, 7, 8, 9, 12, 13, 14, 16, 17, 19, 20, 21, 28, 29, 30],
                               'figures': 7, 'tables': 10, 'algorithm': 1,
                               'references_are_bibliography_only': True},
            'products': [identity(p) for p in PRODUCTS], 'cached_sources': sources,
        }
        with TARGET.open('x', encoding='utf-8', newline='\n') as handle:
            json.dump(package, handle, ensure_ascii=False, indent=2)
            handle.write('\n')
    print(json.dumps({'status': 'verified' if args.verify else 'frozen',
                      'products': len(package['products']), 'cached_sources': len(package['cached_sources']),
                      'sha256': hashlib.sha256(TARGET.read_bytes()).hexdigest()}))


if __name__ == '__main__':
    main()
