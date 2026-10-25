from pathlib import Path
import hashlib,json,subprocess,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/158-two-counter';sys.path.insert(0,str(L))
from counter_io import write_json
rows=[]
for label in ['continuous','split']:
    out=L/'neural-runs/core-v1'/label;paths=[out/'checkpoint.pt',out/'inference.pt'];before=[hashlib.sha256(p.read_bytes()).hexdigest() for p in paths]
    args=[sys.executable,'-B','-X','utf8',str(L/'neural_train_cli.py'),'--config',str(L/'configs/diagnostic-sft.json'),'--data',str(L/'data-v1'),'--out',str(out),'--until','12','--resume']
    run=subprocess.run(args,cwd=R,capture_output=True);(D/(label+'-noop.log')).write_bytes(run.stdout+run.stderr);assert run.returncode==0
    result=json.loads(run.stdout);assert result['no_op'] and result['new_model_calls']==result['new_backwards']==result['new_updates']==0
    assert before==[hashlib.sha256(p.read_bytes()).hexdigest() for p in paths]
    rows.append({'run':label,**result,'checkpoint_and_export_bytes_unchanged':True})
write_json(D/'noop-check.json',{'passed':True,'runs':rows});print({'passed':True,'completed_reopens':2,'new_model_calls':0})
