"""Freeze the completed author package; verify dependencies without rerunning training."""
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research/reading/distillation-lab-freeze.json'
PRODUCTS = [
    'labs/56-distillation/README.md', 'labs/56-distillation/requirements.txt',
    'labs/56-distillation/fixture.json', 'labs/56-distillation/distill.py',
    'labs/56-distillation/oracle.py', 'labs/56-distillation/run_lab.py',
    'labs/56-distillation/checks.py', 'labs/56-distillation/verify_saved.py',
    'labs/56-distillation/outputs/cpu-formal-v1/report.json',
    'research/reading/distillation-drafts/learning-from-a-teacher.md',
    'research/distillation-lab-chapter-check.py', 'research/distillation-lab-chapter-static.mjs',
    'research/distillation-lab-archive-v1.py', 'research/reading/distillation-lab-chapter-v1.md',
    'research/reading/distillation-lab-chapter-check.json',
    'research/reading/distillation-lab-chapter-static.json',
    'research/reading/distillation-lab-chapter-check-v2.json',
    'research/reading/distillation-lab-chapter-static-v2.json',
    'research/reading/distillation-lab-behavior-checks.json',
    'research/reading/distillation-lab-saved-verification.json',
    'research/reading/distillation-lab-execution.md',
    'research/reading/distillation-lab-author-review.md',
    'research/reading/distillation-lab-handoff.md',
    'research/distillation-lab-freeze.py',
]
DEPENDENCIES = {
    'research/reading/distillation-primary-freeze.json': '7a9518c501dbe05386157da43a2f5dc6a7424673402a23e41ada87993c8e02e5',
    'research/reading/distillation-lab-design-freeze.json': 'd3ebe47528b8ec148647194e7928d3ecf486a121c2df5da501aa6af6bdc0a4ba',
    'research/reading/onpolicy-engineering-freeze.json': '6afff9e0a29338165088b13f3e335211b34dbef9420b351af129fb453aa1bf58',
    'research/reading/distillation-independent-review-freeze.json': '098f1e959b01a386c47001cb9b8a9248f70ec76b764ad6bb820a324006da0fc9',
}


def entry(path):
    raw = (ROOT / path).read_bytes()
    return {'path': path, 'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def read(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8'))


def verify_nested_entries(value, checked):
    if isinstance(value, dict):
        if isinstance(value.get('path'), str) and isinstance(value.get('sha256'), str):
            actual = entry(value['path'])
            assert actual['sha256'] == value['sha256'], value['path']
            if 'bytes' in value:
                assert actual['bytes'] == value['bytes'], value['path']
            checked.add(value['path'])
        for v in value.values():
            verify_nested_entries(v, checked)
    elif isinstance(value, list):
        for v in value:
            verify_nested_entries(v, checked)


def main():
    assert sys.argv[1:] in ([], ['--verify'])
    dependencies_checked = set()
    for path, expected in DEPENDENCIES.items():
        assert entry(path)['sha256'] == expected, path
        verify_nested_entries(read(path), dependencies_checked)
    report = read('labs/56-distillation/outputs/cpu-formal-v1/report.json')
    report_identity = entry('labs/56-distillation/outputs/cpu-formal-v1/report.json')
    assert report_identity['sha256'] == 'c924b1f3bc8d6a4bcf52d84a14319c78744f5d40b6f10300f621559f8dfc6cf9'
    for name, expected in report['identity']['source_sha256'].items():
        assert entry('labs/56-distillation/' + name)['sha256'] == expected
    assert len(report['checks']) == 45 and all(v['passed'] for v in report['checks'])
    assert report['counts']['FD_coordinates'] == 448 and report['counts']['independent_updates'] == 6
    assert entry('labs/56-distillation/fixture.json')['sha256'] == '19f926edf08d1e3e83c58ad4511c351764819db0c293ed08d04cb276a3d15dc8'
    chapter_identity = entry('research/reading/distillation-drafts/learning-from-a-teacher.md')
    assert chapter_identity['sha256'] == '29df874b2b09a4c2df96ceeabcb4bd7d14d948043db70e02d578c2fbe7b37bc1'
    code = read('research/reading/distillation-lab-chapter-check-v2.json')
    static = read('research/reading/distillation-lab-chapter-static-v2.json')
    assert code['status'] == static['status'] == 'passed'
    assert code['chapter_sha256'] == static['chapter_sha256'] == chapter_identity['sha256']
    assert code['script_sha256'] == entry('research/distillation-lab-chapter-check.py')['sha256']
    assert static['script_sha256'] == entry('research/distillation-lab-chapter-static.mjs')['sha256']
    assert code['check_count'] == 29 and static['math_expressions'] == 69
    assert code['formal_report_sha256'] == report_identity['sha256']
    original_chapter = entry('research/reading/distillation-lab-chapter-v1.md')
    assert original_chapter['sha256'] == 'aeb2a79959632c5c9ed7cfd077418dceb3a83b6b9454c2f95c3992eaa361c9ae'
    for old in ('distillation-lab-chapter-check.json', 'distillation-lab-chapter-static.json'):
        assert read('research/reading/' + old)['chapter_sha256'] == original_chapter['sha256']
    behavior = read('research/reading/distillation-lab-behavior-checks.json')
    verification = read('research/reading/distillation-lab-saved-verification.json')
    assert behavior['status'] == 'passed' and behavior['check_count'] == 23
    assert verification['status'] == 'all_fields_recomputed_and_exact'
    assert verification['report_sha256'] == report_identity['sha256']
    payload = {
        'schema': 'distillation-lab-author-freeze-v1', 'date': '2026-09-20',
        'status': 'complete_author_candidate_and_lab_verified_pending_independent_and_site_review',
        'products': [entry(path) for path in PRODUCTS],
        'dependencies': [entry(path) for path in DEPENDENCIES],
        'dependency_file_identities_verified': len(dependencies_checked),
        'actual_checks': {'main': 45, 'FD_coordinates': 448, 'scalar_FD_evaluations': 896,
                          'maximum_FD_absolute_error': max(v['maximum_absolute_error'] for v in report['finite_differences'].values()),
                          'independent_one_step_branches': 6, 'behavior_and_schema': 23,
                          'saved_report': 'fresh all-fields exact reconstruction',
                          'chapter_arithmetic_and_CLI': 29, 'executed_chapter_python_blocks': 2,
                          'KaTeX_expressions': 69, 'exercise_answers': 6},
        'reading_scope': 'Read back complete own candidate; full colleague engineering and independent-review notes/handoffs. No new claim of full primary-paper or upstream-code rereading.',
        'limits': ['Original authored probability table, 34-parameter network, exactly two action tokens',
                   'No true language-model quality, GPU, API, paid compute, upstream execution or throughput benchmark',
                   'No EOS/PAD/variable-length/tokenizer/shift; no general checkpoint/resume contract',
                   'No independent review or browser/mobile/site acceptance by this package',
                   'No edits to previous frozen research, shared docs or Git'],
    }
    encoded = json.dumps(payload, ensure_ascii=False, indent=2) + '\n'
    if OUT.exists():
        assert OUT.read_text(encoding='utf-8') == encoded, 'Author package changed; preserve old freeze'
        status = 'verified_existing'
    else:
        assert sys.argv[1:] != ['--verify']
        OUT.write_text(encoded, encoding='utf-8')
        status = 'created'
    print(json.dumps({'status': status, 'products': len(PRODUCTS), 'dependencies': len(DEPENDENCIES),
                      'dependency_file_identities_verified': len(dependencies_checked),
                      'freeze_sha256': sha256(OUT.read_bytes()).hexdigest()}))


if __name__ == '__main__':
    main()
