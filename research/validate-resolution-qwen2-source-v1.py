"""Check source identities and reading-record consistency; this cannot certify actual reading."""
from datetime import datetime, timezone
from pathlib import Path
import ast
import hashlib
import json
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PRIMARY = 'research/manifests/multimodal-resolution-qwen2-vl-primary-v1.json'
DETAIL = 'research/manifests/multimodal-resolution-qwen2-vl-detail-v1.json'
LEDGER = 'research/reading/multimodal-resolution-qwen2-vl-v1-ledger.json'
ARITHMETIC = 'research/resolution-qwen2-paper-arithmetic-v1.json'
OUTPUT = 'research/resolution-qwen2-source-acceptance-v1.json'


def identity(path):
    data = (ROOT / path).read_bytes()
    return dict(path=path, bytes=len(data), sha256=hashlib.sha256(data).hexdigest())


def main():
    assert not (ROOT / OUTPUT).exists(), 'Preserve evidence; use another revision if inputs change.'
    primary, detail, ledger, arithmetic = [json.loads((ROOT / p).read_text(encoding='utf-8'))
                                          for p in (PRIMARY, DETAIL, LEDGER, ARITHMETIC)]
    identities = {}
    checks = []

    def walk(value):
        if isinstance(value, dict):
            if {'path', 'bytes', 'sha256'} <= value.keys():
                actual = identity(value['path'])
                assert actual == {k: value[k] for k in actual}, value['path']
                identities[actual['path']] = actual
            for item in value.values():
                walk(item)
        elif isinstance(value, list):
            for item in value:
                walk(item)

    for obj in (primary, detail, ledger, arithmetic):
        walk(obj)
    checks.append(dict(check='fixed_source_and_authored_file_identities', passed=True, files=len(identities)))
    assert primary['page_count'] == 52
    assert primary['status'] == 'acquired_extracted_rendered_not_read'
    assert [p['page'] for p in ledger['pages']] == list(range(1, 53))
    for page, text, render in zip(ledger['pages'], primary['texts'], primary['images']):
        assert page['text'] == text['identity'] and page['render'] == render['identity']
        assert page['observation'].strip() and page['evidence']['text_tool_chunk'].strip()
        assert page['status'] == 'report_page_text_read_and_render_viewed'
    assert ledger['figures_read'] == list(range(1, 32))
    assert ledger['tables_read'] == list(range(1, 9))
    checks.append(dict(check='fifty_two_manual_page_records_and_figure_table_ranges', passed=True,
                       note='Record consistency; actual reading is evidenced by the separate tool-visible author work.'))
    assert [d['page'] for d in ledger['details']] == [27, 28, 29]
    assert ledger['details'][1]['display_resize_notice'] == [1051, 2048]
    for recorded, extracted in zip(ledger['details'], detail['records']):
        assert recorded['identity'] == extracted['identity']
    assert not ledger['evidence_boundaries']['all_text_in_page40_long_website_read']
    assert not ledger['evidence_boundaries']['original_videos_played']
    checks.append(dict(check='three_extracted_excerpt_identities_and_scope_limits', passed=True))
    assert arithmetic['status'] == 'source_arithmetic_checks_passed'
    assert len(arithmetic['cases']) == arithmetic['recorded_exact_checks'] == 21
    assert all(c['passed'] and c['actual'] == c['expected'] for c in arithmetic['cases'])
    assert arithmetic['additional_decimal_tolerance_check'] is True
    assert len(arithmetic['moe']['vector_formula_result']) == 5
    checks.append(dict(check='saved_twenty_one_exact_arithmetic_checks_and_decimal_check', passed=True,
                       evidence='347571 actual script run; no author benchmark or pretrained model run.'))
    scripts = ['research/check-resolution-qwen2-paper-arithmetic-v1.py',
               'research/validate-resolution-qwen2-source-v1.py']
    for path in scripts:
        ast.parse((ROOT / path).read_text(encoding='utf-8'), filename=path)
    checks.append(dict(check='two_authored_scripts_parse', passed=True))
    refs = sorted(p for p in identities if p.startswith('.references/'))
    result = subprocess.run(['git', 'check-ignore', '-z', '--stdin'], cwd=ROOT,
                            input=('\0'.join(refs) + '\0').encode('utf-8'), capture_output=True)
    ignored = {p.decode('utf-8') for p in result.stdout.split(b'\0') if p}
    assert result.returncode == 0 and ignored == set(refs)
    checks.append(dict(check='upstream_snapshots_and_extracted_images_ignored', passed=True, files=len(refs)))
    artifacts = [PRIMARY, DETAIL, LEDGER, ARITHMETIC,
                 'research/reading/multimodal-resolution-qwen2-vl-v1.md',
                 'research/reading/multimodal-resolution-intake-design-v2.md'] + scripts
    report = dict(created_utc=datetime.now(timezone.utc).isoformat(),
                  base_commit='acc456b3230db22f3e7b60613ebd45944d6883ca',
                  status='qwen2_report_reading_batch_identity_and_scope_checks_passed',
                  checks=checks, artifacts=[identity(p) for p in artifacts],
                  limits=dict(report_pages_read=52, datawhale_new_unique_full_reads=0,
                             new_blog_full_reads=0, new_model_source_reads=0,
                             upstream_code_executed=False, original_video_played=False,
                             model_or_gpu_experiment=False, lab101_implemented=False,
                             chapter1605_complete=False, website_modified=False,
                             independent_review=False, goal_status='active'))
    with (ROOT / OUTPUT).open('x', encoding='utf-8', newline='\n') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print(json.dumps(dict(report=identity(OUTPUT), checks=checks), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
