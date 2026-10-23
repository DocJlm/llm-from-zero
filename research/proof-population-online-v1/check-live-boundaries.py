from pathlib import Path
import json,sys,subprocess,shutil,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=R/'labs/144-proof-population/neural';T=R/'tmp/proof144-online-boundaries-v2';T.mkdir(exist_ok=False);sys.path.insert(0,str(N))
from runtime import read,write,source_identity
from online_common import online_identity
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
full=N/'online-full-v2';resumed=N/'online-resumed-v2';replay=N/'online-replay-v2'
for name in ['checkpoint.json','results.json']:assert (full/name).read_bytes()==(resumed/name).read_bytes()
assert (full/'checkpoint.json').read_bytes()==(replay/'checkpoint.json').read_bytes()
public=T/'public';public.mkdir()
for name in ['MANIFEST.json','problems.jsonl','metadata.jsonl']:shutil.copyfile(N.parent/'data-v2'/name,public/name)
paths={'g':R/'tmp/proof144-neural-v2/g3/checkpoint.pt','v':R/'tmp/proof144-neural-v2/v3/checkpoint.pt','f':R/'tmp/proof144-neural-v2/f3/checkpoint.pt','patch':R/'tmp/proof144-online-v2/patch3/checkpoint.pt','rank':R/'tmp/proof144-online-v2/rank3/checkpoint.pt'};weight_before={k:sha(v) for k,v in paths.items()}
guard="""import builtins,runpy,sys
original=builtins.__import__
def sealed(name,*args,**kwargs):
 if name.split('.')[0] in {'kernel','dataset','corpus','proposal'}:raise RuntimeError('Offline truth access blocked')
 return original(name,*args,**kwargs)
builtins.__import__=sealed
sys.argv=['search-online.py',*sys.argv[1:]]
runpy.run_path('search-online.py',run_name='__main__')
"""
base=['--data',str(public),'--config',str(N/'configs/online-small.json'),'--split','test','--limit','2'];modelargs=[x for k,v in paths.items() for x in ['--'+k,str(v)]]
command=[sys.executable,'-B','-X','utf8','-c',guard,*base,*modelargs,'--out',str(T/'sealed-search')]
p=subprocess.run(command,cwd=N,capture_output=True,text=True,encoding='utf8',timeout=120);(D/'sealed-search.log').write_text(p.stdout+p.stderr,encoding='utf8');assert p.returncode==0,p.stderr
for name in ['checkpoint.json','results.json']:assert (T/'sealed-search'/name).read_bytes()==(full/name).read_bytes()
replay_guard=guard.replace("{'kernel','dataset','corpus','proposal'}","{'torch','numpy','kernel','dataset','corpus','proposal'}")
p2=subprocess.run([sys.executable,'-B','-X','utf8','-c',replay_guard,*base,'--replay',str(full/'checkpoint.json'),'--out',str(T/'sealed-replay')],cwd=N,capture_output=True,text=True,encoding='utf8',timeout=120);(D/'sealed-replay.log').write_text(p2.stdout+p2.stderr,encoding='utf8');assert p2.returncode==0,p2.stderr
assert (T/'sealed-replay/checkpoint.json').read_bytes()==(full/'checkpoint.json').read_bytes()
budget=read(N/'configs/online-small.json');budget['token_budget']=1;write(T/'budget.json',budget)
p3=subprocess.run([sys.executable,'-B','-X','utf8',str(N/'search-online.py'),'--data',str(public),'--config',str(T/'budget.json'),'--split','test','--limit','1',*modelargs,'--out',str(T/'budget-run')],cwd=R,capture_output=True,text=True,encoding='utf8',timeout=120);(D/'budget.log').write_text(p3.stdout+p3.stderr,encoding='utf8');assert p3.returncode==0,p3.stderr;bs=read(T/'budget-run/results.json');assert bs['requests']==1 and bs['candidates']==0 and bs['spent_tokens']>1
before=sha(full/'checkpoint.json');p4=subprocess.run([sys.executable,'-B','-X','utf8',str(N/'search-online.py'),*base,*modelargs,'--out',str(full)],cwd=R,capture_output=True,text=True,encoding='utf8',timeout=120);(D/'overwrite.log').write_text(p4.stdout+p4.stderr,encoding='utf8');assert p4.returncode!=0 and sha(full/'checkpoint.json')==before
assert weight_before=={k:sha(v) for k,v in paths.items()}
for folder in ['budget-run']:
 target=N/('online-'+folder+'-v2');target.mkdir(exist_ok=False)
 for f in (T/folder).glob('*.json'):shutil.copyfile(f,target/f.name)
state=read(full/'checkpoint.json')['payload'];rank=[r for r in state['requests'] if r['request']['role']=='rank'];other=[r for r in state['requests'] if r['request']['role']!='rank']
result={'passed':True,'online_source_sha256':online_identity(),'training_source_sha256':source_identity(),'full_vs_resumed_checkpoint_and_results_byte_equal':True,'replay_checkpoint_byte_equal':True,'sealed_real_neural_exit':p.returncode,'sealed_neural_output_byte_equal':True,'sealed_modules':['kernel','dataset','corpus','proposal'],'private_reference_files_absent':True,'no_torch_replay_exit':p2.returncode,'budget_exit':p3.returncode,'budget_summary':bs,'overwrite_exit':p4.returncode,'original_weights_unchanged':weight_before,'requests':len(state['requests']),'sampling_requests':len(other),'ranking_requests':len(rank),'sampled_output_tokens':sum(r['usage']['output_tokens'] for r in other),'scored_output_tokens':sum(r['usage']['output_tokens'] for r in rank),'retained_scratch':str(T)}
write(D/'live-boundaries.json',result);print(result)
