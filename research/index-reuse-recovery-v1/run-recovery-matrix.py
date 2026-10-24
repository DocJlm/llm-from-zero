"""Execute ordinary generation checkpoints at explicit committed-token boundaries."""
from pathlib import Path
import subprocess,sys,json,time
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/149-index-reuse';python=R/'.venv-resolution/Scripts/python.exe';runs=[]
base=[str(python),'-B','-X','utf8',str(L/'generate.py'),'--data',str(L/'data-v1'),'--checkpoint',str(L/'train-full-v1/checkpoint.pt'),'--max-tokens','8','--temperature','.9']
def run(label,extra):
 cmd=base+['--out',str(L/label)]+extra;start=time.monotonic()
 with (D/(label+'.log')).open('x',encoding='utf8') as f:p=subprocess.run(cmd,cwd=R,stdout=f,stderr=subprocess.STDOUT,text=True,encoding='utf8')
 status={'command':cmd,'exit_code':p.returncode,'seconds':time.monotonic()-start};(D/(label+'.status.json')).write_text(json.dumps(status,ensure_ascii=False,indent=2)+'\n',encoding='utf8');runs.append({'label':label,**status});assert p.returncode==0,label;print({'completed':label},flush=True)
run('generate-random-full-v1',[])
for count in [0,1,7,9]:
 pause=f'generate-random-pause{count}-v1';resume=f'generate-random-resume{count}-v1';run(pause,['--stop-after-tokens',str(count)]);run(resume,['--resume',str(L/pause/'checkpoint.pt')])
run('generate-random-reverse-v1',['--reverse'])
with (D/'recovery-matrix-runs.json').open('x',encoding='utf8') as f:json.dump({'passed':True,'runs':runs,'scope':'Random recovery and per-request order invariance; cap8 is below some target lengths and is not task quality evidence'},f,ensure_ascii=False,indent=2);f.write('\n')
