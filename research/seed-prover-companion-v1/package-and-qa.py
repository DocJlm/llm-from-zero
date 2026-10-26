from pathlib import Path
import hashlib,json,os,subprocess,sys,tempfile,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
L=R/'labs/63-answer-verifiers/proof-search-v1';sys.path.insert(0,str(L))
from contracts import canonical_bytes
from storage import SOURCE_NAMES
def digest(raw):return hashlib.sha256(raw).hexdigest()
members={name:(L/name).read_bytes() for name in SOURCE_NAMES}
members.update({p.relative_to(L).as_posix():p.read_bytes() for p in sorted((L/'configs').glob('*.json'))})
members.update({'reference-run/'+p.relative_to(L/'outputs/cpu-v1').as_posix():p.read_bytes()
                for p in sorted((L/'outputs/cpu-v1').rglob('*')) if p.is_file()})
manifest={name:{'bytes':len(raw),'sha256':digest(raw)} for name,raw in sorted(members.items())}
members['package-manifest.json']=canonical_bytes({'schema':'original-proof-package-v1','files':manifest,'upstream_sources_included':False})
archive=D/'proof-search-v1.zip'
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for name,raw in sorted(members.items()):
        info=zipfile.ZipInfo(name,date_time=(2026,10,26,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
        info.external_attr=0o100644<<16;z.writestr(info,raw)
root=Path(tempfile.mkdtemp(prefix='llm-proof-search-')).resolve();package=root/'中文 空格 包';package.mkdir()
with zipfile.ZipFile(archive) as z:
    assert set(z.namelist())==set(members)
    for name in z.namelist():
        dest=(package/name).resolve();assert dest.is_relative_to(package.resolve())
        raw=z.read(name);assert raw==members[name]
        dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open('xb') as f:f.write(raw)
commands=[]
def run(label,args,expected=0):
    result=subprocess.run([sys.executable,'-B','-X','utf8',*map(str,args)],cwd=root,capture_output=True)
    (D/(label+'.log')).write_bytes(result.stdout+result.stderr)
    record={'label':label,'args':list(map(str,args)),'exit_code':result.returncode,'expected_exit':expected}
    commands.append(record);assert result.returncode==expected,(label,result.stderr.decode('utf-8','replace'))
    return result
run('portable-reference-replay',[package/'verify_saved.py',package/'reference-run'])
fresh=root/'完整 重跑'
run('portable-full-run',[package/'run.py','--out',fresh])
run('portable-full-replay',[package/'verify_saved.py',fresh])
stable=['context.json','inputs.json','reference.json','events.jsonl','report.json','progress.json']
for name in stable:assert (fresh/name).read_bytes()==(L/'outputs/cpu-v1'/name).read_bytes(),name
interrupted=root/'中断 继续'
run('portable-intentional-stop',[package/'run.py','--worlds',16,'--out',interrupted,'--stop-after',3],1)
run('portable-incomplete-rejection',[package/'verify_saved.py',interrupted],1)
run('portable-resume',[package/'run.py','--out',interrupted,'--resume'])
run('portable-resume-replay',[package/'verify_saved.py',interrupted])
small=root/'连续 小跑'
run('portable-small-continuous',[package/'run.py','--worlds',16,'--out',small])
for name in stable:assert (small/name).read_bytes()==(interrupted/name).read_bytes(),name
run('portable-overwrite-rejection',[package/'run.py','--out',small],1)
run('portable-complete-resume-rejection',[package/'run.py','--out',small,'--resume'],1)
for name,raw in members.items():assert (package/name).read_bytes()==raw,name
out={'status':'passed','package':archive.relative_to(R).as_posix(),'package_bytes':archive.stat().st_size,
     'sha256':digest(archive.read_bytes()),'members':len(members),'inventory':manifest,
     'foreign_root':str(root),'stable_full_run_files':stable,'stable_resume_files':stable,
     'full_run_search_results':2048,'resume_prefix_results':3,'commands':commands,
     'reference_and_code_members_unchanged':True,'model_calls':0,'Lean_compilations':0,
     'retained_foreign_outputs':True}
with (D/'package-qa-v1.json').open('x',encoding='utf-8') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({k:v for k,v in out.items() if k!='inventory' and k!='commands'},ensure_ascii=False,indent=2))
