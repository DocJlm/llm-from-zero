from pathlib import Path
import json,subprocess,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/156-reservation-translation'
base=[sys.executable,'-B','-X','utf8',str(L/'train_cli.py'),'--data',str(L/'data-v2/diagnostic'),'--vocabulary',str(L/'prepared-v2/diagnostic/vocabulary.json'),
      '--steps','6','--eval-every','3','--eval-batch-size','3','--warmup','2']
plan=[]
for mode in ['sft','don']:
    for phase,until,resume in [('continuous',6,False),('split2',2,False),('resume4',6,True)]:
        command=base+['--mode',mode,'--until',str(until),'--out',str(L/'runs/run-v1'/(mode+('-continuous' if phase=='continuous' else '-split')))]
        if resume:command+=['--resume']
        if mode=='don':command+=['--teacher',str(L/'runs/core-v2/teacher-continuous/model.pt'),'--diagnostic-teacher']
        plan.append({'label':mode+'-'+phase+'-v1','command':command})
(D/'recovery-plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
for item in plan:
    print('START '+item['label'],flush=True)
    result=subprocess.run([sys.executable,'-B','-X','utf8',str(D/'run-command.py'),item['label'],*item['command']],cwd=R,capture_output=True)
    if result.returncode:print(result.stdout.decode('utf8','replace'));raise SystemExit(result.returncode)
    print('DONE '+item['label'],flush=True)
