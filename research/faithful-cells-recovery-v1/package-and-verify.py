from pathlib import Path
import zipfile,json,hashlib,tempfile,subprocess,sys,time
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/150-faithful-cells'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def put(p,x):
    with p.open('x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
members=[p for p in sorted(L.rglob('*')) if p.is_file() and '.pt' not in p.name and '__pycache__' not in p.parts]
archive=D/'faithful-cells-complete-cpu-v1.zip'
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for p in members:
        info=zipfile.ZipInfo(p.relative_to(L).as_posix(),date_time=(1980,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16;z.writestr(info,p.read_bytes(),compresslevel=9)
dest=Path(tempfile.mkdtemp(prefix='llm150-full-')).resolve();assert not dest.is_relative_to(R)
with zipfile.ZipFile(archive) as z:
    assert set(z.namelist())=={p.relative_to(L).as_posix() for p in members}
    for name in z.namelist():assert (dest/name).resolve().is_relative_to(dest)
    z.extractall(dest)
for p in members:assert sha(p)==sha(dest/p.relative_to(L)),str(p)
put(D/'package-v1.json',{'archive':archive.relative_to(R).as_posix(),'bytes':archive.stat().st_size,'sha256':sha(archive),'members':len(members),'unpacked_outside_repo':str(dest),'all_unpacked_files_identical':True,'tensors_excluded':True,'member_records':[{'path':p.relative_to(L).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in members]})
command=[sys.executable,'-B','-X','utf8',str(dest/'verify-workflow.py'),'--data',str(dest/'data-v1'),'--out',str(dest/'workflow-new')];started=time.time()
with (D/'portable-workflow.log').open('xb') as f:run=subprocess.run(command,cwd=dest,stdout=f,stderr=subprocess.STDOUT)
put(D/'portable-workflow.status.json',{'command':command,'exit_code':run.returncode,'seconds':time.time()-started});assert run.returncode==0
flow=dest/'workflow-new';result=json.loads((flow/'workflow-result.json').read_bytes());assert result['passed'] and result['command_count']==29
identical=[]
for name in ['target-full-v1','target-pause-v1','target-resume-v1','draft-full-v1','draft-pause-v1','draft-resume-v1']:
    for item in ['result.json','training.jsonl','validation.json','read-audit.json']:
        assert sha(L/name/item)==sha(flow/name/item),(name,item);identical.append(name+'/'+item)
for name in ['greedy-ar-v1','greedy-draft-v1','random-full-v1','random-ar-v1','random-reverse-v1']+[f'random-resume{n}-v1' for n in [0,1,7,13]]:
    for item in ['predictions.jsonl','requests.json','read-audit.json']:
        assert sha(L/name/item)==sha(flow/name/item),(name,item);identical.append(name+'/'+item)
for name in ['target-check-v1','draft-check-v1','generation-check-v1','generation-rules-v1','scoring-check-v1','score-greedy-v1','isolation-v1']:
    assert sha(L/name/'result.json')==sha(flow/name/'result.json'),name;identical.append(name+'/result.json')
probe="from pathlib import Path; import json,common,codec,model,runtime_data,checkpoint,training,generation,scoring,audit; root=Path.cwd().resolve(); mods=[common,codec,model,runtime_data,checkpoint,training,generation,scoring,audit]; paths={m.__name__:str(Path(m.__file__).resolve()) for m in mods}; assert all(Path(p).is_relative_to(root) for p in paths.values()); print(json.dumps(paths))"
p=subprocess.run([sys.executable,'-B','-X','utf8','-c',probe],cwd=dest,capture_output=True,text=True,encoding='utf8');assert p.returncode==0,p.stderr
put(D/'portable-verification-v1.json',{'passed':True,'archive_sha256':sha(archive),'members':len(members),'directory':str(dest),'workflow':result,'byte_identical_artifacts':identical,'identical_count':len(identical),'model_payload_identity_proven_by_result_hashes_and_training_checks':True,'module_origins':json.loads(p.stdout),'data_regenerated':False,'data_reason':'Unchanged core data retained; every bundled file checked against SHA before running full new CPU workflow','GPU_or_full_learning':False})
put(D/'portable-local-tensors-v1.json',{'directory':str(dest),'files':[{'path':str(p),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(flow.rglob('*.pt'))]})
print({'passed':True,'members':len(members),'commands':29,'identical':len(identical),'bytes':archive.stat().st_size},flush=True)
