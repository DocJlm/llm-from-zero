"""Extract just Lab92 and its frozen input list into an empty local exercise.
Use the same output name to check the artifact paths as well as the scores.
"""
from pathlib import Path
import hashlib, json, subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from io import BytesIO
import sys

if not __debug__:
    raise ValueError("enable assertions")

pin='a86841ee7f820f976c51dfed8dc48578202b291c'
freeze='research/application-rag-eval-lab-freeze.json'
files={freeze,'research/results/application-rag-eval-hand-v1.json','labs/92-rag-evaluation/evaluate.py','labs/92-rag-evaluation/test_evaluate.py'}
for path in [freeze,'labs/92-rag-evaluation/source-bindings.json']:
    d=json.loads(subprocess.check_output(['git','show',pin+':'+path]))
    print(len(d['files']),sum(x['bytes'] for x in d['files']))
    files.update(x['path'] for x in d['files'])
members=subprocess.check_output(['git','archive','--format=zip',pin,'--',*sorted(files)])
with TemporaryDirectory(prefix='lab92-copy-') as work:
    root=Path(work).resolve()
    with ZipFile(BytesIO(members)) as z:
        assert {n for n in z.namelist() if not n.endswith('/')}==files
        for f in sorted(files):
            path=root/f
            assert path.resolve().is_relative_to(root)
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(z.read(f))
    lab=root/'labs/92-rag-evaluation'
    print(len(files),hashlib.sha256(members).hexdigest())
    subprocess.run([sys.executable,'-B','-X','utf8','-m','unittest','test_evaluate'],cwd=lab,check=True)
    subprocess.run([sys.executable,'-B','-X','utf8','evaluate.py','--output','results/reference-v1'],cwd=lab,check=True)
    result=lab/'results/reference-v1/report.json'
    expected=subprocess.check_output(['git','show',pin+':labs/92-rag-evaluation/results/reference-v1/report.json'])
    if result.read_bytes()!=expected:
        raise ValueError('Report mismatch')
    rows=json.loads(expected)['artifacts']
    for row in rows:
        path=(root/row['path']).resolve(strict=True)
        assert path.is_relative_to(result.parent) and path.stat().st_size==row['bytes']
        assert hashlib.sha256(path.read_bytes()).hexdigest()==row['sha256']
    print('report',len(expected),hashlib.sha256(expected).hexdigest(),'artifacts',len(rows))
assert not Path(work).exists()
