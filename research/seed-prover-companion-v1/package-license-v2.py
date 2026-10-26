"""Add the omitted original-content license without changing runnable members."""
from pathlib import Path
import hashlib,json,subprocess,sys,tempfile,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;V=D/'package-v2';V.mkdir()
L=R/'labs/63-answer-verifiers/proof-search-v1';sys.path.insert(0,str(L))
from contracts import canonical_bytes
def digest(raw):return hashlib.sha256(raw).hexdigest()
old=json.loads((D/'package-qa-v1.json').read_bytes())
with zipfile.ZipFile(D/'proof-search-v1.zip') as z:members={name:z.read(name) for name in z.namelist() if name!='package-manifest.json'}
original=dict(members);members['LICENSE.md']=(L/'LICENSE.md').read_bytes()
manifest={name:{'bytes':len(raw),'sha256':digest(raw)} for name,raw in sorted(members.items())}
members['package-manifest.json']=canonical_bytes({'schema':'original-proof-package-v1','files':manifest,'upstream_sources_included':False})
archive=V/'proof-search-v1.zip'
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for name,raw in sorted(members.items()):
        info=zipfile.ZipInfo(name,date_time=(2026,10,26,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
        info.external_attr=0o100644<<16;z.writestr(info,raw)
root=Path(tempfile.mkdtemp(prefix='llm-proof-package-v2-')).resolve();dest=root/'许可 完整 包';dest.mkdir()
with zipfile.ZipFile(archive) as z:
    assert set(z.namelist())==set(members)
    for name,raw in members.items():
        assert z.read(name)==raw
        p=(dest/name).resolve();assert p.is_relative_to(dest.resolve())
        p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:f.write(raw)
for name,raw in original.items():assert (dest/name).read_bytes()==raw
result=subprocess.run([sys.executable,'-B','-X','utf8',str(dest/'verify_saved.py'),str(dest/'reference-run')],cwd=root,capture_output=True)
(V/'reference-replay.log').write_bytes(result.stdout+result.stderr);assert result.returncode==0,result.stderr
out={'status':'passed','canonical_package':archive.relative_to(R).as_posix(),'package_bytes':archive.stat().st_size,
     'sha256':digest(archive.read_bytes()),'members':len(members),'files':manifest,
     'unchanged_v1_payload_members':len(original),'changed_or_added':['LICENSE.md','package-manifest.json'],
     'v1_full_run_and_resume_QA_inherited_by_exact_member_identity':True,
     'v2_reference_replay':json.loads(result.stdout),'foreign_root':str(root),
     'old_package_status':'superseded_missing_standalone_original_content_license',
     'model_calls':0,'Lean_compilations':0}
with (V/'package-qa.json').open('x',encoding='utf-8') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({k:v for k,v in out.items() if k!='files'},ensure_ascii=False,indent=2))
