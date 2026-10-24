"""Freeze an explicit core-only package and its per-member hashes."""
from pathlib import Path
import hashlib,json,zipfile,ast
root=Path(__file__).resolve().parents[2];lab=root/'labs/153-beat-preservation';out=Path(__file__).parent
files=sorted(p for p in lab.rglob('*') if p.is_file());members=[]
with zipfile.ZipFile(out/'beat-preservation-core-v1.zip','x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for p in files:
        rel=p.relative_to(lab).as_posix();raw=p.read_bytes()
        assert p.suffix not in ('.pt','.pyc') and '__pycache__' not in p.parts
        if p.suffix=='.py':ast.parse(raw,filename=rel)
        info=zipfile.ZipInfo('153-beat-preservation/'+rel,date_time=(2026,10,25,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o644<<16
        z.writestr(info,raw);members.append({'path':rel,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
zip_path=out/'beat-preservation-core-v1.zip';raw=zip_path.read_bytes()
manifest={'scope':'core only; no training/sampling workflow or learned checkpoint','file_count':len(files),'payload_bytes':sum(m['bytes'] for m in members),'zip_bytes':len(raw),'zip_sha256':hashlib.sha256(raw).hexdigest(),'members':members}
(out/'package-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({k:v for k,v in manifest.items() if k!='members'}))
