"""Run the reader's two Python snippets and reproduce Lab64 from the published ZIP."""
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
CACHE = ROOT / '.references/math-selection-pages-v1'
CACHE.mkdir(exist_ok=True)
bundle = ROOT / 'docs/public/labs/candidate-selection/lab64-selection.zip'
work = Path(tempfile.mkdtemp(prefix='reader-', dir=CACHE))
report = {}
for slug, expected in [('models/mathstral', ['7248023552']), ('papers/numina-aimo', ['1', '144'])]:
    page = (ROOT / 'docs/zh-cn' / (slug + '.md')).read_text('utf8')
    code, = re.findall(r'^~~~python\n(.*?)^~~~$', page, re.M | re.S)
    sample = work / 'snippet.py'
    sample.write_text(code, encoding='utf8')
    output = subprocess.check_output([sys.executable, '-B', str(sample)], cwd=work, text=True).splitlines()
    assert output == expected, (slug, output)
    report[slug] = output

with ZipFile(io.BytesIO(bundle.read_bytes())) as archive:
    assert archive.testzip() is None
    archive.extractall(work)
    members = archive.namelist()
lab = work / 'lab64-selection'
manifest = json.loads((lab / 'MANIFEST.json').read_bytes())
assert set(members) == {'lab64-selection/' + name for name in [*manifest['files'], 'MANIFEST.json']}
for name, digest in manifest['files'].items():
    assert hashlib.sha256((lab / name).read_bytes()).hexdigest() == digest
for script, args in [('run.py', ['--out', 'my-run']), ('verify_saved.py', ['--run-dir', 'my-run', '--record', 'my-check.json'])]:
    with (work / (script + '.log')).open('wb') as stream:
        subprocess.run([sys.executable, '-B', script, *args], cwd=lab, check=True, stdout=stream, stderr=subprocess.STDOUT)
reference = ROOT / 'labs/64-test-time-selection/outputs/formal-v1'
files = {}
for name in ['report.json', 'checks.json', 'events.jsonl', 'fixture.json']:
    actual = (lab / 'my-run' / name).read_bytes()
    assert actual == (reference / name).read_bytes(), name
    files[name] = hashlib.sha256(actual).hexdigest()
assert manifest['reference_report_sha256'] == files['report.json']
old_identity = json.loads((reference / 'identity.json').read_bytes())
current_identity = json.loads((lab / 'my-run/identity.json').read_bytes())
old_python, new_python = old_identity['software']['python'], current_identity['software']['python']
old_identity['software']['python'] = new_python
assert old_identity == current_identity
verification = json.loads((lab / 'my-check.json').read_bytes())
assert verification['status'] == 'pass' and verification['comparisons'] == 2780
report.update(zip_bytes=bundle.stat().st_size, zip_sha256=hashlib.sha256(bundle.read_bytes()).hexdigest(),
              members=len(members), reproduced_files=files, checks=len(json.loads((lab/'my-run/checks.json').read_bytes())),
              replay_status=verification['status'], comparisons=verification['comparisons'],
              historic_python=old_python, reader_python=new_python,
              note='Fresh isolated CPU run and replay. Constructed finite inputs. No model generation or GPU.')
(HERE / 'reader-checks.json').write_bytes((json.dumps(report, ensure_ascii=False, indent=2) + '\n').encode())
print(json.dumps(report, ensure_ascii=True))
