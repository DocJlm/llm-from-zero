"""Check saved 1605 integration evidence; does not rerun a model or browser."""
import ast
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / 'labs/101-image-resolution'
OUT = ROOT / 'research/resolution-course-integration-v1.json'
BROWSER = ROOT / 'output/playwright/resolution-v1'


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def identity(path):
    data = path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(), bytes=len(data),
                sha256=hashlib.sha256(data).hexdigest())


def main():
    assert not OUT.exists(), 'Keep existing acceptance evidence; use a new version.'
    checks, files = [], {}

    def note(path):
        item = identity(path)
        files[item['path']] = item
        return item

    def same(item, base=ROOT):
        actual = note(base / item['path'])
        assert actual['bytes'] == item['bytes'] and actual['sha256'] == item['sha256'], item['path']

    def record(name, detail):
        checks.append(dict(name=name, passed=True, detail=detail))

    frozen = 0
    for path in [LAB / 'input-freeze.json', LAB / 'model-inputs-v1/freeze.json', LAB / 'document-inputs-v1/freeze.json']:
        note(path)
        for item in read(path)['files']:
            same(item)
            frozen += 1
    assert frozen == 30
    record('three_frozen_input_sets_unchanged', frozen)

    document_dir = LAB / 'results/document-mapping-v1'
    for item in read(document_dir / 'manifest.json')['files']:
        same(item, document_dir)
    note(document_dir / 'manifest.json')
    report = read(document_dir / 'report.json')
    assert report['status'] == 'passed' and len(report['checks']) == 12
    assert all(item['passed'] for item in report['checks'])
    assert (document_dir / 'source-copy.py').read_bytes() == (LAB / 'check_document_mapping.py').read_bytes()
    for item in report['sources']:
        same(item)
    reference = read(ROOT / 'research/resolution-document-reference-v1.json')
    assert reference['status'] == 'passed' and reference['implementation_absent']
    assert len(reference['checks']) == 7 and all(item['passed'] for item in reference['checks'])
    note(ROOT / 'research/resolution-document-reference-v1.json')
    record('document_extension_saved_execution_and_prior_reference', dict(execution=12, prior_reference=7))

    export = read(ROOT / 'research/resolution-example-export-v1.json')
    note(ROOT / 'research/resolution-example-export-v1.json')
    assert export['status'] == 'passed'
    same(export['data'])
    for item in export['sources']:
        same(item)
    for item in export['images']:
        same(item['source'])
        same(item['published'])
        assert item['source']['sha256'] == item['published']['sha256']
        with Image.open(ROOT / item['published']['path']) as image:
            assert list(image.size) == [item['width'], item['height']]
    assert len(export['images']) == 23
    record('export_provenance_and_native_images', dict(sources=len(export['sources']), images=23))

    data = read(ROOT / export['data']['path'])
    assert len(data['cases']) == export['case_count'] == 46
    assert {k: len(v) for k, v in data['modes'].items()} == export['modes']
    document_cases = {item['id']: item['actual'] for item in report['checks']}
    for key, case in data['cases'].items():
        if 'source' in case:
            same(case['source'])
            assert read(ROOT / case['source']['path']) == case['result'], key
        else:
            assert document_cases[key] == case['result'], key
        if case['kind'] == 'labels':
            npz = (ROOT / case['source']['path']).with_suffix('.npz')
            with np.load(npz, allow_pickle=False) as arrays:
                for policy, values in case['labels'].items():
                    assert arrays['labels_' + policy][0].tolist() == values, (key, policy)
            note(npz)
    assert data['document'] == read(LAB / 'document-inputs-v1/spec.json')
    record('all_exported_case_results_and_label_arrays_equal_saved_sources', dict(cases=46, label_policies=6))

    static_path = ROOT / 'research/resolution-course-static-v3.json'
    static = read(static_path)
    note(static_path)
    assert static['allPassed'] and not static['candidate'] and len(static['rows']) == 1
    row = static['rows'][0]
    chapter = ROOT / row['file']
    current = note(chapter)
    assert (current['bytes'], current['sha256']) == (row['bytes'], row['sha256'])
    assert [row[k] for k in ['order', 'sections', 'answers', 'formulas', 'displayFormulas']] == [1605, 9, 6, 59, 15]
    numeric_path = ROOT / 'research/resolution-course-numeric-v1.json'
    numeric = read(numeric_path)
    note(numeric_path)
    assert numeric['status'] == 'passed' and len(numeric['checks']) == 15 and all(x['passed'] for x in numeric['checks'])
    record('final_chapter_identity_math_and_saved_arithmetic', row)

    catalog_path = ROOT / 'docs/.vitepress/theme/data/catalog.json'
    catalog = read(catalog_path)
    note(catalog_path)
    new = next(item for item in catalog if item['id'] == row['id'])
    assert new['order'] == 1605 and new['code'] == 'labs/101-image-resolution/README.md'
    assert sum(item['kind'] != 'navigation' for item in catalog) == 230
    assert sum(item['kind'] == 'navigation' for item in catalog) == 7
    old = ROOT / 'docs/zh-cn/course/16-multimodal/visual-language-connectors.md'
    assert row['id'] in old.read_text(encoding='utf-8')
    assert './image-resolution-and-documents' in old.read_text(encoding='utf-8')
    note(old)
    for rel in ['docs/.vitepress/theme/index.js', 'docs/.vitepress/theme/components/ImageResolutionExplorer.vue', 'labs/101-image-resolution/README.md']:
        note(ROOT / rel)
    record('catalog_and_previous_chapter_links', dict(content=230, navigation=7, new_order=1605))

    def browser(name):
        path = BROWSER / name
        note(path)
        return json.loads(read(path)['result'])

    passed_batches = {}
    for name, expected in [('interactions-1.json', 87), ('interactions-2.json', 92), ('interactions-3.json', 49),
                           ('reading-recovery.json', 17), ('responsive.json', 50), ('final-recovery.json', 7)]:
        result = browser(name)
        assert result['status'] == 'passed' and len(result['checks']) == expected, name
        assert all(item['passed'] for item in result['checks']), name
        passed_batches[name] = expected
    record('fully_passed_saved_browser_batches', passed_batches)
    known_failures = {
        'reading.json': ('clipboard-verified-by-real-paste', 17),
        'final.json': ('long_exercise_formula_has_scroll_region', 19),
    }
    partial = {}
    for name, (failure, passed) in known_failures.items():
        result = browser(name)
        assert result['status'] == 'error' and result['error']
        assert [item['name'] for item in result['checks'] if not item['passed']] == [failure]
        assert sum(item['passed'] for item in result['checks']) == passed
        partial[name] = dict(passed=passed, failed_assertion=failure, error=result['error'])
    for name in ['reading-probe.json', 'formula-probe.json', 'mobile-probe.json']:
        note(BROWSER / name)
    record('initial_harness_failures_retained_with_recoveries', partial)
    console = read(BROWSER / 'console-errors.json')['result']
    assert console.strip() == 'Total messages: 0 (Errors: 0, Warnings: 0)'
    note(BROWSER / 'console-errors.json')
    record('browser_console', console)

    build_logs = []
    for i in range(1, 4):
        path = ROOT / f'research/resolution-build-v{i}.log'
        assert 'build complete in ' in path.read_text(encoding='utf-8-sig')
        build_logs.append(note(path))
    tests_path = ROOT / 'research/resolution-site-tests-v1.log'
    tests = tests_path.read_text(encoding='utf-8-sig')
    assert '# tests 28' in tests and '# pass 28' in tests and '# fail 0' in tests
    note(tests_path)
    record('saved_builds_and_existing_site_tests', dict(builds=build_logs, tests=28))

    python_scripts = [LAB / 'check_document_mapping.py', ROOT / 'research/build-resolution-document-inputs-v1.py',
                      ROOT / 'research/export-resolution-examples-v1.py', Path(__file__).resolve()]
    for path in python_scripts:
        ast.parse(path.read_text(encoding='utf-8'), filename=str(path))
        note(path)
    js_scripts = sorted(ROOT.glob('research/browser-resolution-*.js'))
    checked_js, templates = [], []
    for path in js_scripts:
        note(path)
        if path.name.endswith('.template.js'):
            assert '/* EXPECTED */' in path.read_text(encoding='utf-8')
            templates.append(path.relative_to(ROOT).as_posix())
            continue
        run = subprocess.run(['node', '--check', str(path)], capture_output=True, text=True, encoding='utf-8')
        assert run.returncode == 0, (path, run.stderr)
        checked_js.append(path.relative_to(ROOT).as_posix())
    record('new_script_syntax_not_runtime_reexecution', dict(python=len(python_scripts), javascript=checked_js,
                                                            generator_templates_not_executable=templates))

    for path in sorted(BROWSER.iterdir()):
        if path.is_file():
            note(path)
    note(ROOT / 'research/reading/multimodal-resolution-course-browser-review-v1.md')
    payload = dict(created_utc=datetime.now(timezone.utc).isoformat(), status='passed', checks=checks,
                   files=list(files.values()),
                   scope='1605 author integration and saved evidence acceptance only; no independent review, new pretrained inference, GPU run, Datawhale full reading or whole-book acceptance.',
                   browser_versions='228 interaction assertions ran v1; reading recovery v1, responsive v2; final v3 retained 19 passing checks plus 7 recovery checks. V3 changed one displayed formula, position-table CSS, and original-image link. Earlier assertions are not relabelled as v3 runs.',
                   next='1606 instruction data: follow the approved multimodal curriculum; start new adopted-source work before implementation.')
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(status=payload['status'], checks=len(checks), files=len(files), report=identity(OUT)), ensure_ascii=False))


if __name__ == '__main__':
    main()
