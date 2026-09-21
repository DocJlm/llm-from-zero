"""Run the authored fixture once and save a new report; no external code input."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform

from scoring import run_fixture


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, type=Path, help='New JSON report path; existing files are rejected.')
    args = parser.parse_args()
    if args.out.exists():
        parser.error('The output already exists; choose a new report path.')
    here = Path(__file__).resolve().parent
    files = ['fixtures.json', 'scoring.py', 'run_lab.py']
    snapshots = {name: (here / name).read_bytes() for name in files}
    fixture = json.loads(snapshots['fixtures.json'])
    results = run_fixture(fixture)
    identities = {name: {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
                  for name, data in snapshots.items()}
    if any((here / name).read_bytes() != data for name, data in snapshots.items()):
        raise RuntimeError('A source changed during the run; no report saved.')
    report = {'kind': 'actual_execution_of_authored_examples_not_model_evaluation',
              'created_utc': datetime.now(timezone.utc).isoformat(),
              'python': platform.python_version(), 'source_identities': identities,
              'fixture_version': fixture['version'], 'token_unit': fixture['token_unit'],
              'aggregation': fixture['aggregation'], 'code_contract': fixture['code_task']['contract'],
              'scope': ['Eight authored text records, explicit normalized pieces; no tokenizer/model.',
                        'Four fixed original functions, one list task and two public test suites.',
                        'Overlap and single-sequence LCS with beta=1; not full ROUGE/SQuAD compatibility.',
                        'No API, training, candidate generation, unknown code, sandbox or speed measurement.'],
              **results}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    print(f'Saved {args.out}; 8 authored text records and 4 functions in 2 test suites.')


if __name__ == '__main__':
    main()
