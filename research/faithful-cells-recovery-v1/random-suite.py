from pathlib import Path
import subprocess,json,sys,time
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/150-faithful-cells'
def run(label,args):
    cmd=[sys.executable,'-B','-X','utf8',str(L/'generate.py'),'--data',str(L/'data-v1'),'--out',str(L/label),*args];started=time.time()
    with (D/(label+'.log')).open('xb') as f:r=subprocess.run(cmd,cwd=R,stdout=f,stderr=subprocess.STDOUT)
    state={'command':cmd,'exit_code':r.returncode,'seconds':time.time()-started}
    with (D/(label+'.status.json')).open('x',encoding='utf8') as f:json.dump(state,f,indent=2);f.write('\n')
    assert r.returncode==0,label;print(label,flush=True)
base=['--checkpoint',str(L/'draft-full-v1/checkpoint.pt'),'--algorithm','draft','--sampling','sample','--limit','2','--max-tokens','12','--seed','150']
run('random-full-v1',base)
run('random-ar-v1',[v if v!='draft' else 'ar' for v in base])
run('random-reverse-v1',base+['--reverse'])
for stop in [0,1,7,13]:
    pause='random-pause'+str(stop)+'-v1';run(pause,base+['--stop-after-tokens',str(stop)]);run('random-resume'+str(stop)+'-v1',['--resume',str(L/pause/'checkpoint.pt')])
run('random-prefix9-v1',base+['--stop-after-tokens','9'])
run('random-resume7-to9-v1',['--resume',str(L/'random-pause7-v1/checkpoint.pt'),'--stop-after-tokens','9'])
print({'passed':True,'commands':13},flush=True)
