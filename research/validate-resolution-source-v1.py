"""Verify saved identities and recorded scopes, not whether an author actually read them."""
from pathlib import Path
from datetime import datetime, timezone
import ast
import hashlib
import json
import subprocess

ROOT = Path(__file__).resolve().parents[1]
MANIFESTS = [f'research/manifests/multimodal-resolution-{key}-v1.json' for key in
             ('internvl15-primary', 'qwen2-vl-primary', 'internvl15-code')]
LEDGER = 'research/reading/multimodal-resolution-internvl15-v1-ledger.json'
ARITHMETIC = 'research/resolution-internvl15-arithmetic-v1.json'
OUTPUT = 'research/resolution-internvl15-source-acceptance-v1.json'


def identity(path):
    data = (ROOT / path).read_bytes()
    return dict(path=path, bytes=len(data), sha256=hashlib.sha256(data).hexdigest())


def main():
    assert not (ROOT / OUTPUT).exists(), 'Preserve acceptance records; choose a new revision for changed inputs.'
    objects = [json.loads((ROOT / p).read_text(encoding='utf-8')) for p in MANIFESTS + [LEDGER, ARITHMETIC]]
    identities = {}
    checks = []

    def walk(obj):
        if isinstance(obj, dict):
            if {'path', 'bytes', 'sha256'} <= obj.keys():
                actual = identity(obj['path'])
                assert actual == {key: obj[key] for key in actual}, obj['path']
                identities[obj['path']] = actual
            for value in obj.values():
                walk(value)
        elif isinstance(obj, list):
            for value in obj:
                walk(value)

    for obj in objects:
        walk(obj)
    checks.append(dict(check='all_recorded_source_and_authored_identities', passed=True, unique_files=len(identities)))
    for manifest, expected in zip(objects[:2], [18, 52]):
        assert manifest['page_count'] == expected
        for kind in ('texts', 'images'):
            assert [x['page'] for x in manifest[kind]] == list(range(1, expected + 1))
        assert manifest['status'] == 'acquired_extracted_rendered_not_read'
        checks.append(dict(check=manifest['key'] + '_acquisition_page_integrity_only', passed=True, pages=expected))
    ledger = objects[3]
    assert [x['page'] for x in ledger['paper']['pages']] == list(range(1, 19))
    assert all(x['observation'].strip() and x['status'] == 'text_read_and_full_page_render_viewed'
               for x in ledger['paper']['pages'])
    assert ledger['qwen2_vl']['pdf_pages_read'] == []
    assert ledger['datawhale_new_unique_full_reads'] == 0
    checks.append(dict(check='recorded_reading_ranges_and_unread_boundaries', passed=True,
                       note='Structural consistency only; actual reading evidence remains the author tool record.'))
    assert len(ledger['model_source']['records']) == 8
    for record in ledger['model_source']['records']:
        count = len((ROOT / record['identity']['path']).read_text(encoding='utf-8').splitlines())
        assert count == record['line_count']
        assert record['ranges_read'] == ([] if record['status'] == 'acquired_not_read' else [[1, count]])
    checks.append(dict(check='eight_source_file_line_ranges_match_fixed_files', passed=True))
    scripts = ['research/acquire-resolution-primary-v1.py', 'research/acquire-internvl15-code-v1.py',
               'research/validate-resolution-source-v1.py']
    for path in scripts:
        ast.parse((ROOT / path).read_text(encoding='utf-8'), filename=path)
    checks.append(dict(check='three_authored_scripts_parse', passed=True))
    refs = sorted(p for p in identities if p.startswith('.references/'))
    result = subprocess.run(['git', 'check-ignore', '-z', '--stdin'], cwd=ROOT,
                            input=('\0'.join(refs) + '\0').encode('utf-8'), capture_output=True)
    ignored = {p.decode('utf-8') for p in result.stdout.split(b'\0') if p}
    assert result.returncode == 0 and ignored == set(refs), (result.returncode, result.stderr)
    checks.append(dict(check='all_fixed_upstream_files_ignored_by_git_null_delimited', passed=True, files=len(refs)))
    assert objects[4]['status'] == 'eight_source_arithmetic_checks_passed'
    checks.append(dict(check='eight_arithmetic_results_present_separate_from_model_measurement', passed=True))
    artifacts = MANIFESTS + [LEDGER, ARITHMETIC] + scripts + [
        'research/reading/multimodal-resolution-internvl15-v1.md',
        'research/reading/multimodal-resolution-intake-design-v1.md']
    report = dict(created_utc=datetime.now(timezone.utc).isoformat(),
                  base_commit='61ea4f8af5ef0928f915740d9e6d2d021d8b80dd',
                  status='source_batch_identity_and_scope_checks_passed', checks=checks,
                  artifacts=[identity(p) for p in artifacts],
                  prior_failed_attempt=dict(tool='4e5fd3', diagnosis_tool='017b8e',
                    reason='Windows text-mode subprocess stdin converted LF to CRLF; git check-ignore included CR in queried path names. Equality assertion failed; no acceptance was written.',
                    correction='Use binary NUL-delimited input/output; compare exact UTF-8 paths.'),
                  boundaries=dict(internvl15_pdf_pages_read=18, qwen2_vl_pdf_pages_read=0,
                    blog_embedded_images_viewed=0, datawhale_new_unique_full_reads=0,
                    upstream_code_executed=False, weights_downloaded=False, model_quality_measured=False,
                    lab101_implemented=False, chapter1605_complete=False, website_modified=False,
                    independent_review=False, goal_status='active'),
                  script_parse_does_not_prove_reacquisition=True)
    with (ROOT / OUTPUT).open('x', encoding='utf-8', newline='\n') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print(json.dumps(dict(acceptance=identity(OUTPUT), checks=checks), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
