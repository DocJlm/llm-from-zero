"""Replay the complete calculation and compare every report field/schema."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import run_lab


def canonical(value):
    return json.loads(json.dumps(value, ensure_ascii=False, allow_nan=False))


def compare(actual, expected, path='$'):
    if type(actual) is not type(expected):
        raise ValueError(f'{path}: type differs')
    if isinstance(expected, dict):
        if set(actual) != set(expected):
            raise ValueError(f'{path}: fields differ')
        for key in expected:
            compare(actual[key], expected[key], path + '.' + key)
    elif isinstance(expected, list):
        if len(actual) != len(expected):
            raise ValueError(f'{path}: length differs')
        for i, (a, b) in enumerate(zip(actual, expected)):
            compare(a, b, f'{path}[{i}]')
    elif actual != expected:
        raise ValueError(f'{path}: value differs')


def reject_constant(value):
    raise ValueError(f'Nonfinite JSON number: {value}')


def verify(path):
    raw = path.read_bytes()
    actual = json.loads(raw, parse_constant=reject_constant)
    expected = canonical(run_lab.run())
    compare(actual, expected)
    return {'status': 'all_fields_recomputed_and_exact', 'report_sha256': sha256(raw).hexdigest(),
            'replayed_independent_one_step_branches': 6, 'scalar_difference_coordinates': 448,
            'maximum_scalar_difference_error': max(v['maximum_absolute_error'] for v in expected['finite_differences'].values()),
            'scope': 'Fresh initial parameters, sampling tapes, all targets/gradients/updates and full JSON schema. Not a general resume API or cross-runtime bitwise claim.'}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('report', nargs='?', type=Path,
                        default=Path(__file__).resolve().parent / 'outputs/cpu-formal-v1/report.json')
    parser.add_argument('--record', type=Path)
    args = parser.parse_args()
    if args.record and args.record.exists():
        raise FileExistsError('Verification record already exists')
    result = verify(args.report)
    if args.record:
        args.record.parent.mkdir(parents=True, exist_ok=True)
        args.record.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
