"""Archive the bounded authored core; no upstream cache, dependencies or tensors."""
from pathlib import Path,PurePosixPath
import hashlib,json,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/152-turning-boat';T=R/'tmp/turning-boat-core-v1'
def sha(b):return hashlib.sha256(b).hexdigest()
def write(p,obj):
    with p.open('x',encoding='utf8') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
rows=[];zip_path=T/'turning-boat-core-v1.zip';out=T/'final-extracted';out.mkdir(exist_ok=False)
with zipfile.ZipFile(zip_path,'x',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for p in sorted(L.rglob('*')):
        if not p.is_file():continue
        assert p.suffix in ['.py','.json','.jsonl','.md','.png','.gif'],p
        rel=p.relative_to(L).as_posix();b=p.read_bytes();rows.append({'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':sha(b)})
        info=zipfile.ZipInfo('152-turning-boat/'+rel,date_time=(2026,10,24,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16;z.writestr(info,b)
with zipfile.ZipFile(zip_path) as z:
    assert len(z.namelist())==len(set(z.namelist()))==len(rows)
    for row in rows:
        rel=Path(row['path']).relative_to('labs').as_posix();name=PurePosixPath(rel)
        assert not name.is_absolute() and '..' not in name.parts
        b=z.read(rel);assert len(b)==row['bytes'] and sha(b)==row['sha256']
        dest=out/rel;assert dest.resolve().is_relative_to(out.resolve());dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b)
        assert sha(dest.read_bytes())==row['sha256']
write(D/'lab-file-index.json',rows)
report={'passed':True,'members':len(rows),'payload_bytes':sum(r['bytes'] for r in rows),'archive':zip_path.relative_to(R).as_posix(),'archive_bytes':zip_path.stat().st_size,'archive_sha256':sha(zip_path.read_bytes()),'extracted':out.relative_to(R).as_posix(),'all_members_hashed_after_extraction':True,'original_lab_only':True,'upstream_snapshots':0,'dependencies':0,'tensor_checkpoints':0,'scope':'Design/data/model/scorer core; runtime training and generation pending'}
write(D/'package-v1.json',report);print(report)
