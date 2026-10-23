from pathlib import Path
import subprocess,sys,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/142-music-hierarchy';T=R/'.references/lab142-cli-smoke'
assert not T.exists()
base=['--data',str(L/'data-v1'),'--codebooks',str(L/'codebooks-v1')]
commands=[
 ('train-AR-1','train.py',base+['--stage','AR','--steps','2','--batch','2','--seed','142','--frame-cap','8','--dev-limit','1','--stop-after','1','--output',str(T/'AR1')]),
 ('train-AR-2','train.py',base+['--stage','AR','--steps','2','--batch','2','--seed','142','--frame-cap','8','--dev-limit','1','--resume',str(T/'AR1/checkpoint.pt'),'--output',str(T/'AR2')]),
 ('train-Flow-1','train.py',base+['--stage','Flow','--ar-checkpoint',str(T/'AR2/checkpoint.pt'),'--steps','2','--batch','2','--seed','142','--frame-cap','8','--dev-limit','1','--stop-after','1','--output',str(T/'Flow1')]),
 ('train-Flow-2','train.py',base+['--stage','Flow','--ar-checkpoint',str(T/'AR2/checkpoint.pt'),'--steps','2','--batch','2','--seed','142','--frame-cap','8','--dev-limit','1','--resume',str(T/'Flow1/checkpoint.pt'),'--output',str(T/'Flow2')]),
 ('sample-smoke','sample.py',base+['--ar-checkpoint',str(T/'AR2/checkpoint.pt'),'--flow-checkpoint',str(T/'Flow2/checkpoint.pt'),'--world','0','--frames','8','--steps','4','--output',str(T/'sample')]),
 ('score-smoke','score-samples.py',['--data',str(L/'data-v1'),'--samples',str(T/'sample/sample.json'),'--output',str(L/'smoke-score-v1')])]
for label,script,args in commands:
    result=subprocess.run([sys.executable,'-B','-X','utf8',str(D/'run-command.py'),label,sys.executable,'-B','-X','utf8',str(L/script),*args],cwd=R)
    if result.returncode:raise SystemExit(result.returncode)
out=L/'smoke-evidence';out.mkdir()
for name in ['AR1','AR2','Flow1','Flow2']:(out/(name+'.json')).write_bytes((T/name/'training.json').read_bytes())
(out/'sample.json').write_bytes((T/'sample/sample.json').read_bytes())
print('Only JSON evidence copied;neural checkpoints remain in ignored runtime directory')
