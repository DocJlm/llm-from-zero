"""Unpack the reader download in a new directory and run all three published commands."""
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
CACHE = ROOT/'.references/stock-pages-v1'
CACHE.mkdir(exist_ok=True)
work = Path(tempfile.mkdtemp(prefix='reader-',dir=CACHE))
bundle = ROOT/'docs/public/labs/stock-infilling/stock-infilling.zip'
with ZipFile(bundle) as archive:
    assert archive.testzip() is None
    manifest = json.loads(archive.read('stock-infilling/PACKAGE.json'))
    assert set(archive.namelist()) == {'stock-infilling/'+n for n in [*manifest,'PACKAGE.json']}
    for name, digest in manifest.items():
        assert sha256(archive.read('stock-infilling/'+name)).hexdigest() == digest
    archive.extractall(work)
lab = work/'stock-infilling'
runs = []
for args in [['verify.py','reference-run'],['run.py','--out','my-run'],['verify.py','my-run']]:
    output = subprocess.check_output([sys.executable,'-B','-X','utf8',*args],cwd=lab,text=True,encoding='utf8')
    runs.append(json.loads(output) if args[0]=='verify.py' else output.strip())
assert runs[0] == runs[2] and runs[0]['predictions'] == 1152 and runs[0]['exact_replay']
hashes = {}
for p in sorted((lab/'reference-run').iterdir()):
    actual = (lab/'my-run'/p.name).read_bytes()
    assert p.read_bytes() == actual == (ROOT/'labs/164-stock-infilling/reference-run'/p.name).read_bytes()
    hashes[p.name] = sha256(actual).hexdigest()
source = (ROOT/'docs/zh-cn/models/codestral.md').read_text('utf8')
code, = re.findall(r'^~~~python\n(.*?)^~~~$',source,re.M|re.S)
snippet = work/'snippet.py'
snippet.write_text(code,encoding='utf8')
values = subprocess.check_output([sys.executable,'-B',str(snippet)],cwd=work,text=True).splitlines()
assert values == ['229376','7']
record = {'package_bytes':bundle.stat().st_size,'package_sha256':sha256(bundle.read_bytes()).hexdigest(),
          'members':len(manifest)+1,'commands':runs,'reproduced':hashes,'memory_example_output':values}
(HERE/'reader.json').write_bytes((json.dumps(record,ensure_ascii=False,indent=2)+'\n').encode())
print('Verified package, four reproduced files, 1152 predictions and the reader memory example.')
