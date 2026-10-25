from pathlib import Path
import json,subprocess,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/156-reservation-translation'
for kind,model in [('base','runs/core-v2/sft-continuous/model.pt'),('fusion','runs/fusion-v1/continuous/model.pt')]:
    command=[sys.executable,'-B','-X','utf8',str(L/'ptq_cli.py'),'calibrate','--kind',kind,'--model',str(L/model),'--data',str(L/'data-v2/diagnostic'),
             '--rows','8','--group-size','64','--out',str(L/'ptq-v1'/kind)]
    if kind=='fusion':command+=['--candidates',str(L/'fusion-data-v1/train/candidates.jsonl')]
    print('START '+kind,flush=True)
    result=subprocess.run([sys.executable,'-B','-X','utf8',str(D/'run-command.py'),'calibration-'+kind+'-v1',*command],cwd=R,capture_output=True)
    if result.returncode:print(result.stdout.decode('utf8','replace'));raise SystemExit(result.returncode)
    print('DONE '+kind,flush=True)
