from pathlib import Path
import zipfile,hashlib,json,subprocess,time,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/149-index-reuse';root=Path('D:/llm-lab149-core-portable-v1').resolve();assert not root.is_relative_to(R);root.mkdir(exist_ok=False)
pack=json.loads((D/'package-core-v1.json').read_bytes());archive=R/pack['archive']['path'];assert hashlib.sha256(archive.read_bytes()).hexdigest()==pack['archive']['sha256']
with zipfile.ZipFile(archive) as z:
 for info in z.infolist():
  target=(root/info.filename).resolve();assert target.is_relative_to(root) and not info.is_dir();target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(z.read(info))
work=root/'149-index-reuse';python=R/'.venv-resolution/Scripts/python.exe';rows=[]
def run(label,args,expected=0,stdlib=False):
 cmd=[str(python)]+(['-S'] if stdlib else [])+['-B','-X','utf8']+args;start=time.monotonic()
 with (D/(label+'.log')).open('x',encoding='utf8') as log:p=subprocess.run(cmd,cwd=work,stdout=log,stderr=subprocess.STDOUT,text=True,encoding='utf8')
 row={'label':label,'command':cmd,'cwd':str(work),'exit_code':p.returncode,'expected_exit_code':expected,'seconds':time.monotonic()-start};rows.append(row)
 with (D/(label+'.status.json')).open('x',encoding='utf8') as f:json.dump(row,f,ensure_ascii=False,indent=2);f.write('\n')
 assert p.returncode==expected,row;print({'label':label,'exit_code':p.returncode},flush=True)
run('portable-imports-v1',['-c',"import json,model,codec,cache,oracle,common,dataset,reference,torch,sys;from pathlib import Path;p=Path.cwd().resolve();mods=[model,codec,cache,oracle,common,dataset,reference];assert all(Path(m.__file__).resolve().is_relative_to(p) for m in mods);print(json.dumps({'sources':[str(Path(m.__file__).resolve()) for m in mods],'torch':torch.__version__,'python':sys.version}))"])
run('portable-data-v1',['build-data.py','--out','data-rebuilt'],stdlib=True)
run('portable-data-check-v1',['check-data.py','--data','data-rebuilt','--out','checks-data'],stdlib=True)
run('portable-protocol-v1',['check-protocol.py','--data','data-rebuilt','--out','checks-protocol'],stdlib=True)
run('portable-model-v1',['check-model.py','--out','checks-model'])
run('portable-targets-v1',['check-targets.py','--data','data-rebuilt','--out','checks-targets'])
run('portable-estimates-v1',['estimate.py','--out','checks-estimates'])
run('portable-overwrite-refusal-v1',['build-data.py','--out','data-rebuilt'],expected=1,stdlib=True)
comparisons=[]
pairs=[('data-v1/'+n,'data-rebuilt/'+n) for n in ['worlds.jsonl','train.jsonl','validation.jsonl','public.jsonl','answers.jsonl','manifest.json']]+[('data-check-v3/results.json','checks-data/results.json'),('protocol-v1/results.json','checks-protocol/results.json'),('model-v2/results.json','checks-model/results.json'),('model-v2/execution.json','checks-model/execution.json'),('targets-v1/results.json','checks-targets/results.json'),('targets-v1/execution.json','checks-targets/execution.json'),('estimates-v1/estimates.json','checks-estimates/estimates.json')]
for original,new in pairs:
 a=(L/original).read_bytes();b=(work/new).read_bytes();assert a==b,(original,new);comparisons.append({'workspace':original,'portable':new,'sha256':hashlib.sha256(a).hexdigest(),'identical_bytes':True})
for m in pack['members']:assert hashlib.sha256((root/m['member']).read_bytes()).hexdigest()==m['sha256']
result={'passed':True,'outside_root':str(root),'extracted_members_unchanged':pack['member_count'],'commands':rows,'commands_success':7,'expected_output_collision_rejections':1,'byte_identical_outputs':comparisons,'workspace_source_imports':False,'existing_interpreter_and_dependencies_reused':True,'full_Lab_complete':False,'core_only':True,'no_GPU_or_optimizer_updates':True}
with (D/'portable-verification-v1.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({'passed':True,'commands':len(rows),'same_byte_outputs':len(comparisons),'members':pack['member_count']})
