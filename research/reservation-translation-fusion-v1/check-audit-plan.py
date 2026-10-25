from pathlib import Path
import copy,json,subprocess,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/156-reservation-translation'
checks=[];reports={}
for split in ['train','validation','test','ood']:
    for origin,file in [('neural','candidates.jsonl'),('synthetic_edits','synthetic-candidates.jsonl')]:
        out=L/'fusion-data-v1'/split/(origin+'-input-audit.json')
        command=[sys.executable,'-B','-X','utf8',str(L/'fusion_audit_cli.py'),'--inputs',str(L/'data-v2/diagnostic'/split/'inputs.jsonl'),
                 '--candidates',str(L/'fusion-data-v1'/split/file),'--vocabulary',str(L/'prepared-v2/diagnostic/vocabulary.json'),'--out',str(out)]
        proc=subprocess.run(command,cwd=R,capture_output=True);assert proc.returncode==0,proc.stderr.decode('utf8','replace')
        value=json.loads(out.read_text('utf8'));assert value['passed'] and value['input_limit']==2048 and not value['vocabulary_extended']
        reports[split+'/'+origin]=value;checks.append(split+'/'+origin)
path=L/'plans/fusion-full-v2/plan.json';plan=json.loads(path.read_text('utf8'))
assert len(plan['commands'])==33 and plan['planned_fusion_updates']==3000 and plan['executed'] is False
assert len(plan['files'])==7 and all('--execute' not in row['argv'] for row in plan['commands']);checks.append('full_plan_sources_data_and_execution_boundary')
command=[sys.executable,'-B','-X','utf8',str(L/'fusion_plan_cli.py'),'run','--plan',str(path),'--name','train-seed17']
proc=subprocess.run(command,cwd=R,capture_output=True);(D/'plan-dry-run.log').write_bytes(proc.stdout+proc.stderr);assert proc.returncode==0
value=json.loads(proc.stdout);assert not value['executed'] and not (L/'runs/fusion-full-seed17').exists();checks.append('plan_dry_run_no_training')
bad=copy.deepcopy(plan);bad['files']['data-v2/full/train/inputs.jsonl']='0'*64
(D/'bad-plan-control.json').write_text(json.dumps(bad,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
command[command.index('--plan')+1]=str(D/'bad-plan-control.json');proc=subprocess.run(command,cwd=R,capture_output=True)
(D/'plan-changed-data-rejection.log').write_bytes(proc.stdout+proc.stderr);assert proc.returncode!=0 and b'plan data changed' in proc.stderr;checks.append('changed_plan_data_rejected')
result={'passed':True,'checks':len(checks),'cases':checks,'input_audits':reports,'full_plan_executed':False,'model_forward':0,'updates':0}
(D/'audit-plan-checks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');print(json.dumps({'passed':True,'checks':len(checks),'max_input':max(r['max_input_with_EOS'] for r in reports.values())}))
