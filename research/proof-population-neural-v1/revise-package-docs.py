"""Revise two stale CPU-edition descriptions, retaining all executable bytes."""
from pathlib import Path
import hashlib,json,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/144-proof-population'
def sha(data):return hashlib.sha256(data).hexdigest()
def write(path,obj):
 with path.open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
with zipfile.ZipFile(D/'lab144-training-v1.zip') as z:contents={name:z.read(name) for name in z.namelist()}
manifest=json.loads(contents['PACKAGE-MANIFEST.json']);changed=[]
for name in ['README.md','SOURCES.md']:
 data=(L/name).read_bytes();old=contents[name];assert data!=old;changed.append({'path':name,'previous_sha256':sha(old),'current_sha256':sha(data)});contents[name]=data
 row=next(r for r in manifest['files'] if r['path']==name);row.update(sha256=sha(data),bytes=len(data))
contents['PACKAGE-MANIFEST.json']=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode();archive=D/'lab144-training-v2.zip'
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for name,data in contents.items():
  i=zipfile.ZipInfo(name,(2026,10,23,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;i.external_attr=0o100644<<16;z.writestr(i,data,compresslevel=9)
with zipfile.ZipFile(D/'lab144-training-v1.zip') as old,zipfile.ZipFile(archive) as new:
 assert old.namelist()==new.namelist()
 same=[name for name in new.namelist() if name not in ['README.md','SOURCES.md','PACKAGE-MANIFEST.json']]
 assert all(old.read(name)==new.read(name) for name in same)
 for row in manifest['files']:assert sha(new.read(row['path']))==row['sha256']==sha((L/row['path']).read_bytes())
write(D/'package-manifest-v2.json',manifest);write(D/'package-check-v2.json',{'passed':True,'file':archive.relative_to(R).as_posix(),'members':len(contents),'bytes':archive.stat().st_size,'sha256':sha(archive.read_bytes()),'source_sha256':manifest['source_sha256'],'docs_changed':changed,'other_members_byte_identical':len(same),'execution_evidence':'outside-check.json executed v1; all executable/data/result bytes identical in v2','full_execution_repeated':False,'contains_weights':False,'scope':'Training stage only; not complete Lab144'})
print({'members':len(contents),'unchanged_members':len(same),'changed_docs':2,'bytes':archive.stat().st_size})
