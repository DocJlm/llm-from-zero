"""Accept the fixed data-processing package and run the published examples."""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / 'research/reading/data-pipeline-delivery-sha256.json'
manifest = json.loads(MANIFEST.read_text(encoding='utf-8'))
rows = manifest['files']
for row in rows:
    path = ROOT / row['path']
    assert hashlib.sha256(path.read_bytes()).hexdigest() == row['sha256'], row['path']
    assert path.stat().st_size == row['bytes'], row['path']

checks = []
for filename in ['check_examples.py', 'verify_saved.py']:
    process = subprocess.run([sys.executable, '-X', 'utf8', str(ROOT / 'labs/34-data-pipeline' / filename)],
                             cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
    assert process.returncode == 0, process.stderr
    checks.append({'file': filename, 'stdout': process.stdout, 'stderr': process.stderr})
assert 'Ran 19 tests' in checks[0]['stderr']
independent = json.loads(checks[1]['stdout'])
assert independent['duplicate_tp_fp_fn'] == [2, 1, 3]

outputs = []
pages = ROOT / 'docs/zh-cn/course/08-data-pretraining'
if not pages.exists():
    pages = ROOT / 'research/reading/data-pipeline-drafts'
with tempfile.TemporaryDirectory(prefix='llm-data-root-') as temp:
    for page in sorted(pages.glob('*.md')):
        for number, source in enumerate(re.findall(r'```python\s*\n(.*?)\n```', page.read_text(encoding='utf-8'), re.S), 1):
            script = Path(temp) / f'{page.stem}-{number}.py'
            script.write_text(source, encoding='utf-8')
            process = subprocess.run([sys.executable, '-X', 'utf8', str(script)], cwd=temp,
                                     capture_output=True, text=True, encoding='utf-8')
            assert process.returncode == 0, process.stderr
            outputs.append({'page': page.relative_to(ROOT).as_posix(), 'block': number,
                            'stdout': process.stdout, 'stderr': process.stderr})
assert len(outputs) == 5
record = {'date': '2026-09-20', 'frozen_files_checked': len(rows),
          'manifest_sha256': hashlib.sha256(MANIFEST.read_bytes()).hexdigest(),
          'checks': checks, 'python_blocks': outputs,
          'scope': 'Fixed original bytes, independent author verifier inspected in full and rerun, 19 behavior checks and five actual prose examples. No model training.'}
(ROOT / 'research/data-pipeline-root-validation.json').write_text(json.dumps(record, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
print(json.dumps({'frozen_files_checked': len(rows), 'tests': 19, 'python_blocks': len(outputs),
                  'independent_result': independent}, ensure_ascii=False, indent=2))
