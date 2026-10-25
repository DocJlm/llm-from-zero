from pathlib import Path
import json,subprocess,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/156-reservation-translation'
base=[sys.executable,'-B','-X','utf8',str(L/'fusion_train_cli.py'),'--data',str(L/'data-v2/diagnostic'),'--vocabulary',str(L/'prepared-v2/diagnostic/vocabulary.json'),
      '--train-candidates',str(L/'fusion-data-v1/train/candidates.jsonl'),'--validation-candidates',str(L/'fusion-data-v1/validation/candidates.jsonl'),'--steps','12']
plan=[]
for stage,until,resume in [('continuous',12,False),('split5',5,False),('resume7',12,True)]:
    command=base+['--until',str(until),'--out',str(L/'runs/fusion-v1'/('continuous' if stage=='continuous' else 'split'))]
    if resume:command+=['--resume']
    plan.append({'label':'fusion-'+stage+'-v1','command':command})
(D/'run-plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
for item in plan:
    print('START '+item['label'],flush=True)
    proc=subprocess.run([sys.executable,'-B','-X','utf8',str(D/'run-command.py'),item['label'],*item['command']],cwd=R,capture_output=True)
    if proc.returncode:print(proc.stdout.decode('utf8','replace'));raise SystemExit(proc.returncode)
    print('DONE '+item['label'],flush=True)
