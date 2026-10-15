"""Check saved evidence and source identities without rerunning successful model probes."""
import ast
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def identity(relative):
    data = (ROOT / relative).read_bytes()
    return dict(path=relative, bytes=len(data), sha256=hashlib.sha256(data).hexdigest())


def read(relative):
    return json.loads((ROOT / relative).read_text(encoding='utf-8'))


def main():
    checked = {}
    checks = []

    def check(name, condition, detail):
        assert condition, name
        checks.append(dict(name=name, passed=True, detail=detail))

    def walk(value):
        if isinstance(value, dict):
            if {'path', 'bytes', 'sha256'} <= value.keys():
                actual = identity(value['path'])
                assert all(actual[k] == value[k] for k in actual), value['path']
                checked[value['path']] = actual
            for child in value.values():
                walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)

    manifests = [
        'research/manifests/multimodal-resolution-qwen2-vl-code-v1.json',
        'research/reading/multimodal-resolution-qwen2-vl-code-v1-ledger.json',
        'research/manifests/multimodal-resolution-runtime-v1.json',
        'research/resolution-qwen2-processor-probe-v1/report.json',
    ]
    source, ledger, runtime, report = [read(p) for p in manifests]
    for value in (source, ledger, runtime, report):
        walk(value)
    check('source_and_saved_evidence_hashes', bool(checked), f'{len(checked)} unique file identities')
    check('historical_acquisition_state_preserved', source['status'] == 'acquired_not_read',
          'New reading ledger does not overwrite acquisition-time status.')
    check('reading_scope_has_exactly_20_source_entries', len(ledger['records']) == 20,
          '11 model artifacts and9 library files; metadata not counted as read code.')
    full_count = 0
    partial_count = 0
    for record in ledger['records'] + ledger['reused_partial_helpers']:
        lines = len((ROOT / record['identity']['path']).read_text(encoding='utf-8').splitlines())
        assert record['total_lines'] == lines
        assert record['observation'] and record['reading_status']
        for start, end in record['read_line_ranges']:
            assert 1 <= start <= end <= lines
        if record['reading_status'].startswith('full_'):
            full_count += 1
            assert record['read_line_ranges'] == [[1, lines]] and record['tool_evidence']
        if record['reading_status'] == 'partial_text_read':
            partial_count += 1
    check('reading_range_consistency', True, dict(full_files=full_count, partial_files_including_reused_helper=partial_count,
          caveat='Structural consistency only; does not itself establish that a file was actually read.'))
    installed = [r for r in source['code_files'] if 'installed_identity' in r]
    check('installed_7_python_sources_equal_snapshot', len(installed) == 7 and all(
        r['installed_identity']['sha256'] == r['identity']['sha256'] and r['installed_exact_match'] for r in installed),
        'Includes unread fast processor; matching bytes do not imply reading.')
    ignored = sorted(p for p in checked if p.startswith(('.references/', '.venv-')))
    raw = subprocess.run(['git','check-ignore','-z','--stdin'], cwd=ROOT,
        input=b'\0'.join(p.encode('utf-8') for p in ignored)+b'\0', capture_output=True, check=True).stdout
    actual_ignored = {s.decode('utf-8') for s in raw.split(b'\0') if s}
    check('upstream_and_environment_ignored', actual_ignored == set(ignored),
          dict(count=len(ignored), method='binary NUL-delimited stdin/output; no Windows CRLF path conversion'))
    check('saved_42_checks_passed', report['status'] == 'passed' and len(report['checks']) == 42
          and all(c['passed'] for c in report['checks']),
          'Saved outcomes include observed upstream permissiveness; not42 protective input validations.')
    script = 'research/probe-resolution-qwen2-processor-v1.py'
    check('probe_script_exact_saved_copy', (ROOT/script).read_bytes() == (ROOT/report['script']['path']).read_bytes(),
          report['script'])
    npz = ROOT/'research/resolution-qwen2-processor-probe-v1/coordinate-probe.npz'
    with np.load(npz, allow_pickle=False) as data:
        array_inventory = {k:dict(shape=list(data[k].shape), dtype=str(data[k].dtype)) for k in data.files}
        actual = data['actual_patches']
        expected = data['expected_patches']
        check('saved_56448_coordinates_match', actual.size == 56448 and np.array_equal(actual, expected), array_inventory)
    with np.load(ROOT/'research/resolution-qwen2-processor-probe-v1/index-and-visual-probe.npz', allow_pickle=False) as data:
        check('saved_index_visual_arrays_readable', all(np.isfinite(data[k]).all() for k in data.files),
              {k:dict(shape=list(data[k].shape), dtype=str(data[k].dtype)) for k in data.files})
        position_record = report['observations']['position_calculation']
        assert np.array_equal(data['single_positions'], position_record['single'])
        assert np.array_equal(data['two_positions'], position_record['two'])
        change = np.abs(data['random_features'] - data['perturbed_features'])
        visual_record = report['observations']['random_visual_module']
        check('saved_positions_and_perturbation_match_report',
              float(change[:6].max()) == visual_record['first_image_max_difference']
              and float(change[6:].max()) == visual_record['second_image_max_difference'],
              'Report positions equal saved arrays; preserved per-image random feature changes.')
    model_dir = ROOT/'.references/multimodal-resolution/qwen2-vl-code-v1/model'
    template = json.loads((model_dir/'chat_template.json').read_text(encoding='utf-8'))['chat_template']
    tokenizer = json.loads((model_dir/'tokenizer_config.json').read_text(encoding='utf-8'))
    check('two_saved_chat_templates_equal', template == tokenizer['chat_template'],
          'Equality only; assistant mask not executed.')
    check('scope_flags', not any(report[k] for k in ('pretrained_weights_downloaded','pretrained_model_executed',
          'remote_code_loaded','gpu_used','video_decoded')),
          'Random tiny visual module ran; no pretrained model/generation/video.')
    check('runtime_parent_separation', runtime['parent_torchvision_absent']
          and not (ROOT/'.venv-dense/Lib/site-packages/torchvision').exists()
          and not list((ROOT/'.venv-dense/Lib/site-packages').glob('torchvision-*.dist-info')),
          'torchvision added only in resolution environment; Torch source remains dense.')
    scripts = [script, 'research/acquire-resolution-qwen2-code-v1.py',
               'research/record-resolution-qwen2-code-v1.py',
               'research/check-resolution-qwen2-code-acceptance-v1.py']
    for relative in scripts:
        ast.parse((ROOT/relative).read_text(encoding='utf-8'), filename=relative)
    check('authored_python_syntax', True, scripts)
    authors = manifests + scripts + ['research/reading/multimodal-resolution-qwen2-vl-code-v1.md',
                                    'research/reading/multimodal-resolution-intake-design-v3.md']
    output = ROOT/'research/resolution-qwen2-code-acceptance-v1.json'
    assert not output.exists()
    output.write_text(json.dumps(dict(created_utc=datetime.now(timezone.utc).isoformat(), status='passed',
        checks=checks, checked_identity_count=len(checked), ignored_count=len(ignored),
        authored_files=[identity(p) for p in authors],
        preserved_initial_environment_failure='AutoVideoProcessor ImportError before separate torchvision installation; see runtime manifest.',
        limits='No rerun of passed model probes, no pretrained capability evaluation, no Lab101 or chapter/site acceptance.'),
        ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(dict(report=identity(output.relative_to(ROOT).as_posix()), checks=len(checks)), ensure_ascii=False))


if __name__ == '__main__':
    main()
