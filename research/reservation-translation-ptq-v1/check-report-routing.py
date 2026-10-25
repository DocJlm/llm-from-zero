from pathlib import Path
import ast,hashlib,json,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/156-reservation-translation';sys.path.insert(0,str(L))
from reservation_report import aggregate_seeds
from reservation_backend_report import backend_report,aggregate_backend_seeds
old=D/'before/labs/156-reservation-translation/reservation_report.py';current=L/'reservation_report.py'
def function(path,name):return next(n for n in ast.parse(path.read_text('utf8')).body if isinstance(n,ast.FunctionDef) and n.name==name)
assert ast.dump(function(old,'build_report'))==ast.dump(function(current,'build_report'))
checks=[];out=L/'runs/ptq-evaluation-v2';out.mkdir(exist_ok=False)
for item in json.loads((D/'probe-plan.json').read_text('utf8')):
    name=item['name'];queue=L/'runs/ptq-probes-v1'/name/'queue'
    report=backend_report(L/'runs/fusion-eval-v1/inputs.jsonl',L/'runs/ptq-evaluation-v1/truth.jsonl',queue/'responses.jsonl',queue)
    previous=json.loads((L/'runs/ptq-evaluation-v1'/(name+'-report.json')).read_text('utf8'))
    assert all(report[k]==previous[k] for k in ['summary','bootstrap','execution_counts','by_direction','by_mode','by_ood_slice','details'])
    for suffix,value in [('report',report),('seeds',aggregate_backend_seeds([report]))]:(out/(name+'-'+suffix+'.json')).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
    checks.append(name+'_rescored_without_inference_same_metrics')
    if name=='base-int4':sample=report
try:aggregate_seeds([sample])
except ValueError as error:assert 'backend report' in str(error);checks.append('legacy_aggregate_rejects_new_backend_reports')
else:raise AssertionError('legacy aggregator could omit bit-width conditions')
legacy=json.loads((L/'runs/queue-v2/report.json').read_text('utf8'));value=aggregate_seeds([legacy]);assert value['missing']==[29,43] and value['mean_joint_rate'] is None;checks.append('legacy_reports_still_work')
result={'passed':True,'checks':len(checks),'cases':checks,'build_report_AST_unchanged':True,'old_report_source_sha256':hashlib.sha256(old.read_bytes()).hexdigest(),
        'new_report_source_sha256':hashlib.sha256(current.read_bytes()).hexdigest(),'latest_reports':'labs/156-reservation-translation/runs/ptq-evaluation-v2',
        'model_forward':0,'neural_backward_calls':0,'updates':0,'reason':'old aggregate contract did not include bit width; reject backend reports at that entry and use dedicated aggregator'}
(D/'report-routing-checks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');print(json.dumps({'passed':True,'checks':len(checks),'model_forward':0}))
