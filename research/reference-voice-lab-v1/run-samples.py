from pathlib import Path
import subprocess,sys,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/143-reference-voice';O=R/'.references/reference-voice-lab-v1/runs'
def ck(name):return str(O/name/'checkpoint.pt')
records=[]
for name,args in [('ARsample',['--world','0']),('Flowsample',['--world','0','--latent-checkpoint',ck('LatentFlow'),'--flow-checkpoint',ck('Flow3'),'--flow-steps','4']),('PVCsample',['--world','904','--pvc-checkpoint',ck('PVC')])]:
    cmd=[sys.executable,'-B','-X','utf8',str(L/'sample.py'),'--data',str(L/'data-v1'),'--ar-checkpoint',ck('AR3'),'--frames','8',*args,'--output',str(O/name)];p=subprocess.run([sys.executable,'-B','-X','utf8',str(D/'run-command.py'),'sample-'+name,*cmd],cwd=R);records.append({'name':name,'exit_code':p.returncode});(D/'sample-runs.json').write_text(json.dumps(records,indent=2)+'\n',encoding='utf8')
    if p.returncode:raise SystemExit(p.returncode)
    cmd=[sys.executable,'-B','-X','utf8',str(L/'score-samples.py'),'--data',str(L/'data-v1'),'--sample',str(O/name/'sample.json'),'--output',str(O/(name+'-score'))];p=subprocess.run([sys.executable,'-B','-X','utf8',str(D/'run-command.py'),'score-'+name,*cmd],cwd=R)
    if p.returncode:raise SystemExit(p.returncode)
