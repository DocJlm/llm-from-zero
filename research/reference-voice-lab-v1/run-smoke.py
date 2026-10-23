from pathlib import Path
import subprocess,sys,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/143-reference-voice';O=R/'.references/reference-voice-lab-v1/runs';O.mkdir(parents=True);records=[]
base=[sys.executable,'-B','-X','utf8',str(L/'train.py'),'--data',str(L/'data-v1'),'--batch','2','--frame-cap','6','--dev-limit','2','--seed','143']
def run(name,stage,extra):
    output=O/name;cmd=base+['--stage',stage,*extra,'--output',str(output)];p=subprocess.run([sys.executable,'-B','-X','utf8',str(D/'run-command.py'),'smoke-'+name,*cmd],cwd=R);records.append({'name':name,'stage':stage,'exit_code':p.returncode,'output':output.relative_to(R).as_posix()});(D/'smoke-runs.json').write_text(json.dumps(records,indent=2)+'\n',encoding='utf8')
    if p.returncode:raise SystemExit(p.returncode)
def ck(name):return str(O/name/'checkpoint.pt')
run('Encoder','Encoder',['--steps','2'])
run('AR1','AR',['--steps','3','--stop-after','1'])
run('AR3','AR',['--steps','3'])
run('ARresume','AR',['--steps','3','--resume',ck('AR1')])
run('ARfrozen','AR',['--steps','2','--mode','frozen','--encoder-checkpoint',ck('Encoder')])
run('ARprompt','AR',['--steps','2','--mode','prompt'])
run('LatentPlain','Latent',['--steps','2','--mode','plain'])
run('LatentFlow','Latent',['--steps','2','--mode','flow'])
parents=['--ar-checkpoint',ck('AR3'),'--latent-checkpoint',ck('LatentFlow')]
run('Flow1','Flow',['--steps','3','--stop-after','1',*parents])
run('Flow3','Flow',['--steps','3',*parents])
run('FlowResume','Flow',['--steps','3','--resume',ck('Flow1'),*parents])
run('PVC','PVC',['--steps','2','--ar-checkpoint',ck('AR3'),'--voice','14','--adapt-worlds','4'])
