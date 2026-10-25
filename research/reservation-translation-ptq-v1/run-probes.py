from pathlib import Path
import json,subprocess,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/156-reservation-translation'
cases=[('base-fp32','base','runs/core-v2/sft-continuous/model.pt'),('base-int4','ptq-base','ptq-v1/base/int4/selected.qpack'),
       ('base-int8','ptq-base','ptq-v1/base/int8/selected.qpack'),('fusion-fp32','fusion','runs/fusion-v1/continuous/model.pt'),
       ('fusion-int4','ptq-fusion','ptq-v1/fusion/int4/selected.qpack'),('fusion-int8','ptq-fusion','ptq-v1/fusion/int8/selected.qpack')]
plan=[]
for name,backend,model in cases:
    command=[sys.executable,'-B','-X','utf8',str(L/'backend_probe_cli.py'),'--backend',backend,'--model',str(L/model),
             '--inputs',str(L/'runs/fusion-eval-v1/inputs.jsonl'),'--out',str(L/'runs/ptq-probes-v1'/name)]
    if backend.endswith('fusion'):command+=['--candidates',str(L/'runs/fusion-eval-v1/neural-candidates.jsonl')]
    plan.append({'name':name,'backend':backend,'model':model,'command':command})
(D/'probe-plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
for item in plan:
    print('START '+item['name'],flush=True)
    process=subprocess.run([sys.executable,'-B','-X','utf8',str(D/'run-command.py'),'probe-'+item['name']+'-v1',*item['command']],cwd=R,capture_output=True)
    if process.returncode:print(process.stdout.decode('utf8','replace'));raise SystemExit(process.returncode)
    print('DONE '+item['name'],flush=True)
