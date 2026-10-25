from pathlib import Path
import hashlib,json,zipfile
R=Path(__file__).resolve().parents[2];L=R/'labs/154-star-surface';D=Path(__file__).parent
files=[L/'run_cli.py']+[p for folder in ['star3d','star3d_assets','star3d_run'] for p in (L/folder).glob('*.py')]
files += list((L/'configs').glob('run-v2-*.json'))+[L/'check_run_protocol.py',L/'check_run_recovery.py']
target=D/'runtime-initial.zip';assert not target.exists()
manifest={p.relative_to(L).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(files)}
with zipfile.ZipFile(target,'x',zipfile.ZIP_DEFLATED) as z:
    for p in files:z.write(p,p.relative_to(L).as_posix())
(D/'runtime-initial-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n','utf8')
print(json.dumps({'files':len(files),'sha256':hashlib.sha256(target.read_bytes()).hexdigest()}))
