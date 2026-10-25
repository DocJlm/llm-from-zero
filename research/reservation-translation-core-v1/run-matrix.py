from pathlib import Path
import json,subprocess,sys,time

R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/156-reservation-translation'
base=[sys.executable,'-B','-X','utf8',str(L/'train_cli.py'),'--data',str(L/'data-v2/diagnostic'),'--vocabulary',str(L/'prepared-v2/diagnostic/vocabulary.json'),'--steps','12']
plan=[]
for mode in ['teacher','sft','doff','don']:
    for stage,until,resume in [('continuous',12,False),('split5',5,False),('resume7',12,True)]:
        out=L/'runs/core-v2'/(mode+('-continuous' if stage=='continuous' else '-split'))
        command=base+['--mode',mode,'--until',str(until),'--out',str(out)]
        if resume:command+=['--resume']
        if mode in {'doff','don'}:command+=['--teacher',str(L/'runs/core-v2/teacher-continuous/model.pt'),'--diagnostic-teacher']
        plan.append({'label':mode+'-'+stage+'-v2','command':command,'expected_updates':until if not resume else 7})
with (D/'run-plan.json').open('x',encoding='utf8',newline='\n') as f:json.dump(plan,f,ensure_ascii=False,indent=2);f.write('\n')
for item in plan:
    print('START '+item['label'],flush=True)
    result=subprocess.run([sys.executable,'-B','-X','utf8',str(D/'run-command.py'),item['label'],*item['command']],cwd=R,capture_output=True)
    if result.returncode:
        print(result.stdout.decode('utf8','replace'),flush=True);print(result.stderr.decode('utf8','replace'),flush=True);raise SystemExit(result.returncode)
    status=json.loads((D/(item['label']+'.status.json')).read_text('utf8'))
    print(json.dumps({'finished':item['label'],'exit_code':status['exit_code'],'seconds':status['seconds']}),flush=True)
print('MATRIX COMPLETED',flush=True)
