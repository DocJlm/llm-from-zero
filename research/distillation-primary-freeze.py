"""Freeze this bounded research package; acquisition is separate from reading."""
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research/reading/distillation-primary-freeze.json'
PRODUCTS = [
    'research/distillation-primary-acquire.py',
    'research/distillation-primary-sequence-extract.py',
    'research/distillation-primary-source-acquire.py',
    'research/distillation-primary-collator-acquire.py',
    'research/distillation-primary-arithmetic.py',
    'research/distillation-primary-source-probe.py',
    'research/distillation-primary-jsd-detach.py',
    'research/distillation-primary-freeze.py',
    'research/manifests/distillation-primary-acquisition.json',
    'research/manifests/distillation-primary-sequence-extraction.json',
    'research/manifests/distillation-primary-source-acquisition.json',
    'research/manifests/distillation-primary-collator-acquisition.json',
    'research/reading/distillation-primary-hinton.md',
    'research/reading/distillation-primary-sequence-level.md',
    'research/reading/distillation-primary-gkd.md',
    'research/reading/distillation-primary-implementation.md',
    'research/reading/distillation-primary-engineering-entries.md',
    'research/reading/distillation-primary-mechanism-design.json',
    'research/reading/distillation-primary-arithmetic.json',
    'research/reading/distillation-primary-source-probe.json',
    'research/reading/distillation-primary-jsd-detach.json',
    'research/reading/distillation-primary-handoff.md',
]
PAPERS = [
    ('hinton-v1', '1503.02531v1', 9, [3, 5, 6, 7, 8], 0, 5,
     '74e6689115c539db499f9d6153edecb364059926fd45402454f8210442444c5a'),
    ('sequence-level-acl2016', 'D16-1139-formal-2016', 11, [1, 3, 4, 5, 6, 7, 8], 2, 3,
     '026fe1dfd254388a4fcf8113a5c0c15ff58bdaa0b0507c55184877fdd33226a8'),
    ('gkd-v3', '2306.13649v3', 18, [1, 3, 4, 5, 6, 7, 8, 9, 14, 15, 16, 17, 18], 16, 4,
     'a81c71fa0cd15506642092790d854347f030c29ee1d6aa643b55aa51348e6869'),
]
COMMIT = '9000c02b494388d9028bfcc94f1aa7962803a104'


def entry(path):
    data = (ROOT / path).read_bytes()
    return {'path': path, 'bytes': len(data), 'sha256': sha256(data).hexdigest()}


def read_json(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8'))


def acquisition_entries(value):
    if isinstance(value, dict):
        if all(k in value for k in ('path', 'bytes', 'sha256')):
            yield value
        for child in value.values():
            yield from acquisition_entries(child)
    elif isinstance(value, list):
        for child in value:
            yield from acquisition_entries(child)


def main():
    assert sys.argv[1:] in ([], ['--verify'])
    verified_acquisition_entries = 0
    for path in PRODUCTS[8:12]:
        for recorded in acquisition_entries(read_json(path)):
            actual = entry(recorded['path'])
            assert all(actual[k] == recorded[k] for k in ('path', 'bytes', 'sha256'))
            verified_acquisition_entries += 1
    paper_scope = []
    for name, version, pages, png_pages, figures, tables, expected_sha in PAPERS:
        base = f'.references/distillation-primary/{name}/'
        assert entry(base + 'source.pdf')['sha256'] == expected_sha
        suffix = '-plain' if name == 'sequence-level-acl2016' else ''
        text_files = [base + f'page-{p:03}{suffix}.txt' for p in range(1, pages + 1)]
        assert all((ROOT / p).is_file() for p in text_files)
        paper_scope.append({'version': version, 'paper': base + 'source.pdf',
                            'text_pages_full': list(range(1, pages + 1)),
                            'text_files_read': text_files, 'png_pages_full': png_pages,
                            'numbered_figures_read': figures, 'tables_read': tables,
                            'appendix_and_references_included': True})
    numeric = read_json(PRODUCTS[18])
    probe = read_json(PRODUCTS[19])
    supplement = read_json(PRODUCTS[20])
    assert numeric['passed'] and numeric['check_count'] == 21
    assert probe['passed'] and probe['check_count'] == 13
    assert supplement['passed'] and supplement['check_count'] == 4
    assert entry(PRODUCTS[17])['sha256'] == numeric['design_sha256'] == 'd21e73d98a6886c765a9e576dc7c75eed06c3d40ce40282386180b59e2e57741'
    assert entry(PRODUCTS[4])['sha256'] == numeric['script_sha256']
    assert entry(PRODUCTS[5])['sha256'] == probe['script_sha256']
    assert entry(PRODUCTS[6])['sha256'] == supplement['script_sha256']
    assert probe['source_commit'] == COMMIT
    assert len(numeric['temperature']) == 4 and len(numeric['divergences']) == 5
    source_manifest = read_json(PRODUCTS[10])
    assert source_manifest['commit'] == COMMIT
    full_code = []
    for rec in source_manifest['files']:
        assert len((ROOT / rec['path']).read_text(encoding='utf-8').splitlines()) == rec['lines']
        full_code.append({'path': rec['path'], 'full_lines_read': rec['lines']})
    assert sum(item['full_lines_read'] for item in full_code) == 805
    all_source_paths = sorted(p.relative_to(ROOT).as_posix()
                              for p in (ROOT / '.references/distillation-primary').rglob('*')
                              if p.is_file())
    payload = {
        'schema': 'distillation-primary-freeze-v1',
        'status': 'research-author-frozen-root-handoff',
        'products': [entry(p) for p in PRODUCTS],
        'sources_acquired_not_all_fully_read': [entry(p) for p in all_source_paths],
        'verified_acquisition_entries': verified_acquisition_entries,
        'actual_reading': {
            'papers': paper_scope,
            'paper_text_pages_total': 38, 'full_png_pages_total': 25,
            'numbered_figures_total': 18, 'tables_total': 12,
            'full_selected_code_files': full_code,
            'partial_file': {
                'path': f'.references/distillation-primary/trl/{COMMIT}/trl/trainer/utils.py',
                'line_range_inclusive': [78, 174], 'lines_read': 97,
                'scope': 'dataclass decorator plus complete DataCollatorForChatML only',
            },
            'selected_code_lines_total': 902,
            'engineering': 'Metadata, navigation and selected search excerpts only; no full-text claim',
        },
        'checks': {
            'predeclared_mechanism_checks': 21, 'temperature_fd_coordinates': 12,
            'temperature_max_error': max(r['max_fd_error'] for r in numeric['temperature']),
            'divergence_fd_coordinates': 15,
            'divergence_max_error': max(r['max_fd_error'] for r in numeric['divergences']),
            'on_policy_scalar_derivatives': 2, 'source_identity_ast_list_checks': 13,
            'jsd_detach_supplement_checks': 4, 'hessian_difference_coordinates': 9,
            'hessian_difference_max_error': supplement['checks'][2]['max_error'],
        },
        'limits': [
            'No chapter, Lab, model weights, dataset download, training, API call or hardware measurement',
            'No upstream code execution; TRL selected historical community implementation is not original GKD training system',
            'No full audit of parent Trainer, generation library, padding helper, DeepSpeed or Liger kernels',
            'Acquisition manifests retain acquisition-time state; actual reading separately recorded',
            '2025/2026 engineering entries still require full-text and code review before use',
            'No docs/labs/other author package changes; no commit, push or deployment',
        ],
    }
    encoded = json.dumps(payload, ensure_ascii=False, indent=2) + '\n'
    if OUT.exists():
        assert OUT.read_text(encoding='utf-8') == encoded, 'Frozen package differs; refuse overwrite'
        status = 'verified_existing'
    else:
        assert sys.argv[1:] != ['--verify'], 'Freeze does not yet exist'
        OUT.write_text(encoded, encoding='utf-8')
        status = 'created'
    print(json.dumps({'status': status, 'products': len(PRODUCTS),
                      'sources': len(all_source_paths),
                      'verified_acquisition_entries': verified_acquisition_entries,
                      'freeze_sha256': entry(OUT.relative_to(ROOT).as_posix())['sha256']}))


if __name__ == '__main__':
    main()
