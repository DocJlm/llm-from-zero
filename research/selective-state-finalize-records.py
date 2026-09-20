"""Record completed human/agent readings after their page notes exist.

This does not read papers on behalf of a reader and does not execute upstream code.
The explicit ranges below attest the actual reading session, not download status.
"""
import hashlib
import json
import re
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / '.references' / 'selective-state'
MANIFEST = ROOT / 'research/manifests/selective-state-sources.json'
REPO = BASE / 'repos/mamba/8ffd905c91d207f5c0cc84fc2a2fb748655094f0'

READ = {
    'README.md': [(1, 241)],
    'mamba_ssm/modules/mamba_simple.py': [(1, 294)],
    'mamba_ssm/modules/mamba2_simple.py': [(1, 199)],
    'mamba_ssm/modules/mamba2.py': [(1, 381)],
    'mamba_ssm/modules/ssd_minimal.py': [(1, 103)],
    'mamba_ssm/models/config_mamba.py': [(1, 18)],
    'mamba_ssm/ops/selective_scan_interface.py': [(1, 210), (311, 357)],
    'mamba_ssm/ops/triton/layernorm_gated.py': [(1, 72), (373, 437)],
    'tests/ops/test_selective_scan.py': [(1, 247)],
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    m = json.loads(MANIFEST.read_text(encoding='utf-8'))
    m['reading_completion_date'] = '2026-09-20'
    m['reading_basis'] = 'Explicit completed-session page and code notes; not inferred from downloads.'
    for paper in m['papers']:
        folder = BASE / 'papers' / paper['name']
        assert sha(folder / 'source.pdf') == paper['pdf_sha256']
        if paper['name'] == 'mamba-v2':
            note = ROOT / 'research/reading/selective-state-mamba-primary.md'
            viewed = set(range(3, 18)) | set(range(24, 37))
        else:
            assert paper['name'] == 'mamba2-v1'
            note = ROOT / 'research/reading/selective-state-mamba2-primary.md'
            viewed = set(range(1, 36)) | set(range(42, 53))
        page_rows = [int(n) for n in re.findall(r'^\|(\d+)\|', note.read_text(encoding='utf-8'), re.M)]
        assert page_rows == list(range(1, paper['physical_pages'] + 1))
        paper['reading_record'] = note.relative_to(ROOT).as_posix()
        paper['reading_scope'] = 'All pages: body, appendices, references, figures and tables; cited papers not included.'
        for page in paper['pages']:
            n = page['physical_page']
            txt = folder / f'page-{n:03d}.txt'
            png = folder / f'page-{n:02d}.png'
            assert sha(txt) == page['text_sha256']
            page['reading_status'] = 'full_page_text_read'
            page['png_sha256'] = sha(png)
            page['png_visually_reviewed'] = n in viewed
    all_files = m['repository']['files']
    for row in all_files:
        path = REPO / row['path']
        assert sha(path) == row['sha256']
        ranges = READ.get(row['path'], [])
        if ranges:
            lines = len(path.read_text(encoding='utf-8').splitlines())
            assert all(1 <= a <= b <= lines for a, b in ranges)
            row['actual_read_lines'] = ranges
            row['total_lines'] = lines
            row['reading_status'] = 'full_file_read' if ranges == [(1, lines)] else 'partial_file_read'
        else:
            row['reading_status'] = 'not_read'
    m['repository']['reading_record'] = 'research/reading/selective-state-code-review.md'
    m['execution_scope'] = {
        'upstream_code_executed': False,
        'upstream_dependencies_installed': False,
        'gpu_or_training_experiments': False,
        'model_weights_or_datasets_downloaded': False,
        'local_work': 'Download, PDF text extraction/rendering, source identity verification, original exact arithmetic only.',
    }
    # Original tiny arithmetic checks for proposed teaching examples, not model experiments.
    h = [F(0), F(0)]
    outputs = []
    for x in [2, -1, 3]:
        h = [h[0] / 2 + x, h[1] / 4 + 2 * x]
        outputs.append(3 * h[0] - h[1])
    assert outputs == [2, 1, F(13, 4)]
    added = [3 * F(1, 2)**t + 2 * F(1, 4)**t for t in (1, 2, 3)]
    assert [a+b for a, b in zip(outputs, added)] == [4, F(15, 8), F(117, 32)]
    assert 4 * (2**18) * 8 == 2**23
    assert 2**28 // (4 * 2**18 * 8) == 32
    assert 2 * 4 * 3 * 5 * 4 == 480
    MANIFEST.write_text(json.dumps(m, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    records = sorted((ROOT / 'research/reading').glob('selective-state-*.md'))
    result = {
        'date': '2026-09-20',
        'paper_pages_read': sum(p['physical_pages'] for p in m['papers']),
        'paper_page_notes_complete': True,
        'source_hashes_verified': True,
        'code_full_files': sum(r['reading_status'] == 'full_file_read' for r in all_files),
        'code_partial_files': sum(r['reading_status'] == 'partial_file_read' for r in all_files),
        'original_arithmetic_checks_passed': True,
        'upstream_tests_run': False,
        'records': [{'path': p.relative_to(ROOT).as_posix(), 'sha256': sha(p)} for p in records],
        'source_manifest_sha256': sha(MANIFEST),
        'limitations': 'No independent audit of unread CUDA/Triton/parallel kernels; no model, training, speed, or quality run.',
    }
    out = ROOT / 'research/manifests/selective-state-reading-validation.json'
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
