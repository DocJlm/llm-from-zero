"""Rebuild full short CPU workflow in a fresh directory; every command is awaited."""
from pathlib import Path
import argparse,subprocess,sys,time,json
from common import new_dir,write_json
p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--out',required=True);a=p.parse_args();out=new_dir(a.out).resolve();data=Path(a.data).resolve();source=Path(__file__).resolve().parent;commands=[]
def run(label,script,args,code=0):
    cmd=[sys.executable,'-B','-X','utf8',str(source/script),*map(str,args)];start=time.time()
    with (out/(label+'.log')).open('xb') as f:r=subprocess.run(cmd,cwd=source,stdout=f,stderr=subprocess.STDOUT)
    record={'label':label,'command':cmd,'exit_code':r.returncode,'expected_exit':code,'seconds':time.time()-start};write_json(out/(label+'.status.json'),record);commands.append(record);assert r.returncode==code,label;print(label,flush=True)
settings=['--updates',6,'--documents',1,'--warmup',1,'--validate-every',2,'--validation-documents',1,'--validation-budget',12,'--anchor-count',2]
for stage in ['target','draft']:
    extra=[] if stage=='target' else ['--stage','draft','--teacher',out/'target-full-v1/checkpoint.pt']
    for kind in ['full','pause']:
        name=stage+'-'+kind+'-v1';run(name,'train.py',['--data',data,'--out',out/name,*settings,*extra,*(['--stop-after',2] if kind=='pause' else [])])
    run(stage+'-resume-v1','train.py',['--data',data,'--out',out/(stage+'-resume-v1'),'--resume',out/(stage+'-pause-v1/checkpoint.pt')])
    run(stage+'-check-v1','check-training.py',['--full',out/(stage+'-full-v1/checkpoint.pt'),'--paused',out/(stage+'-pause-v1/checkpoint.pt'),'--resumed',out/(stage+'-resume-v1/checkpoint.pt'),'--out',out/(stage+'-check-v1')])
base=['--checkpoint',out/'draft-full-v1/checkpoint.pt']
for algorithm in ['ar','draft']:
    name='greedy-'+algorithm+'-v1';run(name,'generate.py',['--data',data,'--out',out/name,*base,'--algorithm',algorithm,'--limit',24,'--max-tokens',128])
random_base=[*base,'--algorithm','draft','--sampling','sample','--limit',2,'--max-tokens',12,'--seed',150]
run('random-full-v1','generate.py',['--data',data,'--out',out/'random-full-v1',*random_base])
run('random-ar-v1','generate.py',['--data',data,'--out',out/'random-ar-v1',*[v if v!='draft' else 'ar' for v in random_base]])
run('random-reverse-v1','generate.py',['--data',data,'--out',out/'random-reverse-v1',*random_base,'--reverse'])
for stop in [0,1,7,13]:
    pause='random-pause'+str(stop)+'-v1';run(pause,'generate.py',['--data',data,'--out',out/pause,*random_base,'--stop-after-tokens',stop]);name='random-resume'+str(stop)+'-v1';run(name,'generate.py',['--data',data,'--out',out/name,'--resume',out/pause/'checkpoint.pt'])
run('random-prefix9-v1','generate.py',['--data',data,'--out',out/'random-prefix9-v1',*random_base,'--stop-after-tokens',9])
run('random-resume7-to9-v1','generate.py',['--data',data,'--out',out/'random-resume7-to9-v1','--resume',out/'random-pause7-v1/checkpoint.pt','--stop-after-tokens',9])
run('generation-check-v1','check-generation.py',['--lab',out,'--data',data,'--out',out/'generation-check-v1'])
run('generation-rules-v1','check-generation-rules.py',['--out',out/'generation-rules-v1'])
run('scoring-check-v1','check-scoring.py',['--data',data,'--out',out/'scoring-check-v1'])
run('score-greedy-v1','evaluate.py',['--data',data,'--predictions',out/'greedy-ar-v1/predictions.jsonl','--out',out/'score-greedy-v1'])
run('isolation-v1','check-isolation.py',['--lab',out,'--data',data,'--out',out/'isolation-v1'])
run('overwrite-refusal','train.py',['--data',data,'--out',out/'target-full-v1'],code=1)
assert len(commands)==29
write_json(out/'workflow-result.json',{'passed':True,'commands':commands,'command_count':len(commands),'successes':28,'expected_overwrite_refusal':1,'scope':'Six-step target and draft diagnostics, not the full1000/500-step learning plan or GPU execution'});print({'passed':True,'commands':29})
