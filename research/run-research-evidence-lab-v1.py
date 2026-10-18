"""Preserve a first finite Lab116 run; this does not adjudicate paper claims."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / 'labs/116-evidence-reading'
OUT = LAB / 'results/reference-v1'
OUT.mkdir(parents=True, exist_ok=False)

commands = [
    ('tests', [sys.executable, '-X', 'utf8', '-m', 'unittest', 'discover', '-s', str(LAB), '-p', 'test_arithmetic_v1.py', '-v']),
    ('arithmetic', [sys.executable, '-X', 'utf8', str(LAB / 'check_arithmetic_v1.py'), '--input', str(LAB / 'numeric-inputs-v1.json'), '--output', str(OUT / 'arithmetic')]),
]
records = []
for name, argv in commands:
    start = time.perf_counter()
    result = subprocess.run(argv, cwd=ROOT, capture_output=True)
    (OUT / (name + '.stdout')).write_bytes(result.stdout)
    (OUT / (name + '.stderr')).write_bytes(result.stderr)
    records.append({'name': name, 'argv': argv, 'exit_code': result.returncode, 'elapsed_seconds': time.perf_counter() - start})
    assert result.returncode == 0, result.stderr.decode('utf-8', errors='replace')

report = json.loads((OUT / 'arithmetic/report.json').read_text(encoding='utf-8'))
assert report['rates']['throughput_relative_increase'] == '106/325'
assert report['rates']['fixed_work_time_relative_reduction'] == '106/431'
assert report['table5_second_minus_first_percentage_points'] == {'WikiSQL': '0', 'MultiNLI': '2/5'}
assert not report['upstream_model_execution'] and report['actual_model_results'] is None

def directory_hashes():
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (OUT / 'arithmetic').iterdir()}

before = directory_hashes()
refused = subprocess.run(commands[1][1], cwd=ROOT, capture_output=True)
(OUT / 'existing-output.stdout').write_bytes(refused.stdout)
(OUT / 'existing-output.stderr').write_bytes(refused.stderr)
assert refused.returncode != 0 and before == directory_hashes()
records.append({'name': 'existing_output_refused', 'argv': commands[1][1], 'exit_code': refused.returncode, 'expected_failure': True, 'prior_bytes_unchanged': True})

identities = []
for name in ['reading-task-v1.json', 'reference-judgments-v1.json', 'numeric-inputs-v1.json', 'check_arithmetic_v1.py', 'test_arithmetic_v1.py']:
    source = LAB / name
    raw = source.read_bytes()
    (OUT / name).write_bytes(raw)
    identities.append({'path': source.relative_to(ROOT).as_posix(), 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()})
validation = {'passed': True, 'scope': 'six finite arithmetic tests, one CLI report, existing-output refusal; no automated reading judgment or model run', 'python': sys.version, 'commands': records, 'sources': identities, 'report': report, 'actual_model_execution': False}
(OUT / 'validation.json').write_text(json.dumps(validation, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps({'passed': True, 'tests': 6, 'commands': len(records), 'model_execution': False}))
