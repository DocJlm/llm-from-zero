from pathlib import Path
import json,hashlib,subprocess,time,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/149-index-reuse';root=Path('D:/llm-lab149-full-portable-v1').resolve();assert not root.is_relative_to(R);root.mkdir(exist_ok=False);pack=json.loads((D/'package-complete-v1.json').read_bytes());archive=R/pack['archive']['path'];assert hashlib.sha256(archive.read_bytes()).hexdigest()==pack['archive']['sha256']
with zipfile.ZipFile(archive) as z:
 for info in z.infolist():
  target=(root/info.filename).resolve();assert target.is_relative_to(root) and '.pt' not in target.name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(z.read(info))
work=root/'149-index-reuse';python=R/'.venv-resolution/Scripts/python.exe';runs=[]
def run(label,args,stdlib=False):
 cmd=[str(python)]+(['-S'] if stdlib else [])+['-B','-X','utf8']+args;start=time.monotonic()
 with (D/(label+'.log')).open('x',encoding='utf8') as f:p=subprocess.run(cmd,cwd=work,stdout=f,stderr=subprocess.STDOUT,text=True,encoding='utf8')
 row={'command':cmd,'cwd':str(work),'exit_code':p.returncode,'seconds':time.monotonic()-start};runs.append({'label':label,**row})
 with (D/(label+'.status.json')).open('x',encoding='utf8') as f:json.dump(row,f,ensure_ascii=False,indent=2);f.write('\n')
 assert p.returncode==0,label;print({'completed':label},flush=True)
run('full-portable-data-v1',['build-data.py','--out','data-rebuilt'],True)
data=[]
for name in ['worlds.jsonl','train.jsonl','validation.jsonl','public.jsonl','answers.jsonl','manifest.json']:
 a=(L/'data-v1'/name).read_bytes();b=(work/'data-rebuilt'/name).read_bytes();assert a==b;data.append({'name':name,'sha256':hashlib.sha256(a).hexdigest(),'same_bytes':True})
run('full-portable-workflow-v1',['verify-workflow.py','--data','data-rebuilt','--out','workflow-verified'])
flow=json.loads((work/'workflow-verified/workflow-results.json').read_bytes());assert flow['passed'] and flow['train_payload_exact'] and flow['generation_payload_exact'] and flow['output_bytes_exact'] and flow['actual_read_isolation'];assert all(Path(p).resolve().is_relative_to(work) for p in flow['sources'])
for m in pack['members']:assert hashlib.sha256((root/m['member']).read_bytes()).hexdigest()==m['sha256']
tensors=[{'path':str(p),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(root.rglob('*.pt'))]
result={'passed':True,'outside_root':str(root),'archive_sha256':pack['archive']['sha256'],'members_unchanged':pack['member_count'],'data_regenerated_same_bytes':data,'workflow':flow,'top_level_commands':runs,'workflow_commands':len(flow['commands']),'new_optimizer_updates':flow['new_optimizer_updates'],'tensor_files_local_only':tensors,'workspace_code_imports':False,'existing_interpreter_dependencies_reused':True,'no_GPU_API_or_new_dependencies':True,'scope':'Portable2vs1+1 and random1-token generation recovery, scoring and actual isolation. Cap8 verification is not quality evidence.'}
with (D/'portable-complete-v1.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({'passed':True,'members':pack['member_count'],'data_files':len(data),'workflow_commands':len(flow['commands']),'new_updates':flow['new_optimizer_updates'],'outside_tensors':len(tensors)})
