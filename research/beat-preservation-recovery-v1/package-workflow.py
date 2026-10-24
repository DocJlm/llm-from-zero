"""Package source/evidence, excluding regenerable views and all local tensors."""
from pathlib import Path
import ast,fnmatch,hashlib,json,zipfile
root=Path(__file__).resolve().parents[2];d=Path(__file__).parent;lab=root/'labs/153-beat-preservation';members=[];excluded=[]
def sha(b):return hashlib.sha256(b).hexdigest()
files=[]
for p in sorted(lab.rglob('*')):
    if not p.is_file():continue
    rel=p.relative_to(lab).as_posix()
    if rel.startswith('runtime-views-v1/') or '__pycache__' in p.parts or fnmatch.fnmatch(p.name,'*.pt*') or p.suffix=='.pyc':excluded.append(rel);continue
    assert p.resolve().is_relative_to(lab.resolve()) and not p.is_symlink()
    files.append(p)
with zipfile.ZipFile(d/'beat-preservation-workflow-v1.zip','x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for p in files:
        rel=p.relative_to(lab).as_posix();raw=p.read_bytes()
        if p.suffix=='.py':ast.parse(raw,filename=rel)
        info=zipfile.ZipInfo('153-beat-preservation/'+rel,date_time=(2026,10,25,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o644<<16;z.writestr(info,raw)
        members.append({'path':rel,'bytes':len(raw),'sha256':sha(raw)})
raw=(d/'beat-preservation-workflow-v1.zip').read_bytes()
report={'scope':'source, original data, real outputs, read logs and state trees; no .pt or regenerated runtime-view copies','members':members,'file_count':len(members),'payload_bytes':sum(m['bytes'] for m in members),'zip_bytes':len(raw),'zip_sha256':sha(raw),'excluded_checkpoint_files':sum(fnmatch.fnmatch(Path(n).name,'*.pt*') for n in excluded),'excluded_runtime_view_files':sum(n.startswith('runtime-views-v1/') for n in excluded)}
(d/'package-manifest.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({k:v for k,v in report.items() if k!='members'}))
