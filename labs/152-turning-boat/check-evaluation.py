"""Corrupt owned copies of actual output files; keep the eight-request denominator."""
from pathlib import Path
import argparse, io, json, sys
import numpy as np
from PIL import Image
import torch
from protocol import canonical, digest, write_json, safe_path
from runtime_data import Data
from evaluate import evaluate
import checkpoint as ck

def run(data_root, predictions, out):
    predictions, out = Path(predictions).resolve(), Path(out).resolve()
    out.mkdir(parents=True, exist_ok=False)
    torch.set_num_threads(2)
    data = Data(data_root, 'score')
    baseline, _ = evaluate(data, predictions, 'text', 'correct', 'diagnostic', 152)
    assert baseline['expected_requests'] == baseline['counts']['protocol_valid'] == 8
    records = [json.loads(line) for line in (predictions/'predictions.jsonl').read_bytes().splitlines()]
    manifest = json.loads((predictions/'run-manifest.json').read_bytes())
    fixture = out/'fixture'
    fixture.mkdir()
    names = ['predictions.jsonl', 'run-manifest.json']
    for r in records:
        names += r['prediction']['frames']+[r['raw_file']]
    original = {}
    for name in names:
        raw = safe_path(predictions, name).read_bytes()
        path = safe_path(fixture, name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        original[name] = raw
    dirty = set()
    cases = []
    def replace(name, raw):
        safe_path(fixture, name).write_bytes(raw)
        dirty.add(name)
    def remove(name):
        path = safe_path(fixture, name)
        assert path.resolve().is_relative_to(fixture.resolve())
        path.unlink()
        dirty.add(name)
    def record_bytes(rows):
        return b''.join(canonical(r)+b'\n' for r in rows)
    def save_records(rows):
        replace('predictions.jsonl', record_bytes(rows))
    def modify_record(key, value, nested=False):
        rows = json.loads(json.dumps(records))
        (rows[0]['prediction'] if nested else rows[0])[key] = value
        save_records(rows)
    def change_manifest(key, value, settings=False):
        value_copy = json.loads(json.dumps(manifest))
        (value_copy['settings'] if settings else value_copy)[key] = value
        replace('run-manifest.json', canonical(value_copy)+b'\n')
    frame = records[0]['prediction']['frames'][1]
    raw_name = records[0]['raw_file']
    def changed_png(kind):
        with Image.open(io.BytesIO(original[frame])) as im:
            altered = im.convert('RGBA') if kind == 'mode' else im.resize((31, 32))
        buffer = io.BytesIO()
        altered.save(buffer, format='PNG')
        raw = buffer.getvalue()
        replace(frame, raw)
        rows = json.loads(json.dumps(records))
        rows[0]['prediction']['frame_sha256'][1] = digest(raw)
        save_records(rows)
    def changed_raw(kind):
        rows = json.loads(json.dumps(records))
        if kind == 'broken':
            raw = b'broken-owned-raw-container'
        else:
            payload = torch.load(io.BytesIO(original[raw_name]), map_location='cpu', weights_only=True)
            if kind == 'nonfinite':
                payload['pixels'][0, 0, 1, 0, 0] = float('nan')
            else:
                with Image.open(io.BytesIO(original[frame])) as im:
                    old = int(np.array(im)[0, 0, 0])
                payload['pixels'][0, 0, 1, 0, 0] = 1. if old != 255 else 0.
            payload['raw_sha256'] = ck.identity(payload['pixels'])
            payload['payload_sha256'] = ck.identity({k: v for k, v in payload.items() if k != 'payload_sha256'})
            buffer = io.BytesIO()
            torch.save(payload, buffer)
            raw = buffer.getvalue()
            rows[0]['raw_sha256'] = payload['raw_sha256']
        replace(raw_name, raw)
        rows[0]['raw_file_sha256'] = digest(raw)
        save_records(rows)

    def case(name, operation, expected_valid, error_contains=None, protocol_check=None):
        try:
            operation()
            result, reads = evaluate(data, fixture, 'text', 'correct', 'diagnostic', 152)
            assert result['expected_requests'] == 8 and result['counts']['protocol_valid'] == expected_valid, (name, result['counts'])
            if error_contains is not None:
                assert any(error_contains in (r['error'] or '') for r in result['rows']), (name, error_contains)
            if protocol_check:
                assert protocol_check(result['protocol']), name
            assert all(r['allowed'] and not r['write'] for r in reads)
            modifications = [{'path': n, 'before_sha256': digest(original[n]),
                              'after_sha256': digest((fixture/n).read_bytes()) if (fixture/n).exists() else None} for n in sorted(dirty)]
            cases.append({'case': name, 'expected_requests': 8, 'protocol_valid': expected_valid,
                          'protocol': result['protocol'], 'errors': [{'id': r['id'], 'error': r['error']} for r in result['rows'] if r['error']],
                          'changed_files': modifications, 'actual_output_reads': len(reads)})
        finally:
            for name in dirty:
                safe_path(fixture, name).write_bytes(original[name])
            dirty.clear()
    case('missing_record', lambda: save_records(records[:-1]), 7, protocol_check=lambda p: p['missing'] == 1)
    case('duplicate_ID', lambda: save_records(records+[records[0]]), 7, protocol_check=lambda p: p['duplicate_ids'] == 1)
    case('malformed_extra_line', lambda: replace('predictions.jsonl', original['predictions.jsonl']+b'{bad-json\n'), 8,
         protocol_check=lambda p: len(p['malformed_lines']) == 1)
    unknown = json.loads(json.dumps(records[0]))
    unknown['id'] = 'unknown-output-id'
    case('unknown_ID_cannot_inflate_denominator', lambda: save_records(records+[unknown]), 8,
         protocol_check=lambda p: p['unknown_ids'] == ['unknown-output-id'])
    case('missing_all_records', lambda: remove('predictions.jsonl'), 0, protocol_check=lambda p: p['missing'] == 8)
    case('duplicate_frame_paths', lambda: modify_record('frames', [records[0]['prediction']['frames'][0]]*13, True), 7, 'frame names/order')
    case('reordered_paths', lambda: modify_record('frames', records[0]['prediction']['frames'][::-1], True), 7, 'frame names/order')
    case('missing_PNG', lambda: remove(frame), 7, 'FileNotFoundError')
    case('wrong_PNG_mode', lambda: changed_png('mode'), 7, '32x32 RGB PNG')
    case('wrong_PNG_size', lambda: changed_png('size'), 7, '32x32 RGB PNG')
    case('wrong_source_identity', lambda: modify_record('source_sha256', '0'*64, True), 7, 'original source identity')
    case('wrong_condition_identity', lambda: modify_record('condition_sha256', '0'*64, True), 7, 'actual model condition')
    case('wrong_arm', lambda: modify_record('arm', 'replace', True), 7, 'identity/arm mismatch')
    case('broken_raw_container_with_updated_digest', lambda: changed_raw('broken'), 7, 'invalid raw tensor container')
    case('nonfinite_raw_with_updated_digests', lambda: changed_raw('nonfinite'), 7, 'finite full-shape raw')
    case('raw_PNG_disagreement_with_valid_digests', lambda: changed_raw('different'), 7, 'independent raw-to-PNG')
    case('wrong_clip_fraction', lambda: modify_record('clip_fraction_future', -1.), 7, 'future clipping fraction')
    case('raw_path_escape', lambda: modify_record('raw_file', '../outside.pt'), 7, 'fixed raw path')
    case('wrong_PNG_digest', lambda: modify_record('frame_sha256', ['0'*64]*13, True), 7, 'PNG digest mismatch')
    case('wrong_raw_digest', lambda: modify_record('raw_file_sha256', '0'*64), 7, 'raw container digest')
    case('missing_producer_manifest', lambda: remove('run-manifest.json'), 0, 'invalid producer manifest')
    case('producer_is_list', lambda: replace('run-manifest.json', b'[]\n'), 0, 'invalid producer manifest')
    case('wrong_producer_dataset', lambda: change_manifest('dataset_sha256', '0'*64), 0, 'invalid producer manifest')
    case('producer_cannot_shrink_scope', lambda: change_manifest('expected', manifest['expected'][:-1]), 0, 'invalid producer manifest')
    case('wrong_producer_condition', lambda: change_manifest('condition', 'mirror', True), 0, 'invalid producer manifest')
    case('wrong_producer_step_count', lambda: change_manifest('steps', 16, True), 0, 'invalid producer manifest')
    assert all((fixture/n).read_bytes() == raw for n, raw in original.items())
    restored, reads = evaluate(data, fixture, 'text', 'correct', 'diagnostic', 152)
    assert restored == baseline
    assert 'model' not in sys.modules and 'scene' not in sys.modules
    report = {'passed': True, 'file_cases': len(cases), 'cases': cases, 'fixed_denominator': 8,
              'fixture_fully_restored': True, 'restored_result_equals_original': True,
              'original_outputs_modified': False, 'neural_forwards': 0, 'model_module_imported': False,
              'renderer_module_imported': False, 'not_additional_quality_samples': True}
    write_json(out/'report.json', report)
    write_json(out/'read-audit.json', {'data': data.audit.events, 'restored_outputs': reads})
    print({k: report[k] for k in ['passed', 'file_cases', 'fixed_denominator', 'fixture_fully_restored', 'neural_forwards']})

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--data', required=True)
    parser.add_argument('--predictions', required=True)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    run(args.data, args.predictions, args.out)
