"""Correct only the NaN-equality metadata probe; retain v1 artifacts and source."""
from pathlib import Path
import copy,hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def write(p,obj):p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
def record(p):
    b=p.read_bytes();return {'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
v1=read(D/'control-score-v1/results.json');v2=read(D/'control-score-v2/results.json')
before=next(x for x in v1['sampling'] if x['case']=='sanitize_nonfinite')
after=next(x for x in v2['sampling'] if x['case']=='sanitize_nonfinite')
assert before['input_modified'] is True and after['input_modified'] is False
comparison=copy.deepcopy(v1)
next(x for x in comparison['sampling'] if x['case']=='sanitize_nonfinite')['input_modified']=False
assert comparison==v2,'Unexpected difference outside NaN metadata correction'
amendment={'status':'verified','reason':'torch.equal treats unchanged NaNs as unequal; original mutation flag was false positive.',
    'repair':'torch.allclose(equal_nan=True) for input-mutation observation only',
    'v1_source':'probe-control-score-source-v1.py','v1_results':'control-score-v1/results.json',
    'current_source':'probe-control-score.py','current_results':'control-score-v2/results.json',
    'only_result_difference':{'case':'sanitize_nonfinite','field':'input_modified','before':True,'after':False},
    'all_generation_template_scoring_outputs_unchanged':True,'new_neural_calls':0}
assert not (D/'harness-correction.json').exists();write(D/'harness-correction.json',amendment)
lock=read(D/'probe-lock-before-harness-fix.json')
for row in lock['files']:
    if row['path']=='research/cola-code-v1/probe-control-score.py':
        row['path']='research/cola-code-v1/probe-control-score-source-v1.py'
    p=R/row['path'];assert record(p)==row
lock['files'] += [record(D/'probe-control-score.py')]+[record(p) for p in sorted((D/'control-score-v2').rglob('*')) if p.is_file()]
lock['files'].append(record(D/'harness-correction.json'))
assert len({x['path'] for x in lock['files']})==len(lock['files'])
lock['current_control_results']='research/cola-code-v1/control-score-v2/results.json';write(D/'probe-lock.json',lock)
summary=read(D/'reading-summary.json');summary['control_probe_evidence']='control-score-v2/results.json';summary['harness_correction']='harness-correction.json'
write(D/'reading-summary.json',summary)
p=R/'research/manifests/cola-code-v1.json';m=read(p);m['reading']=summary;write(p,m)
p=R/'research/cola-code-acceptance-v1.json';a=read(p);a['reading']=summary
a['mechanisms']=[x.replace('control-score-v1/','control-score-v2/') for x in a['mechanisms']]
a['harness_correction']='cola-code-v1/harness-correction.json';write(p,a)
for p in [R/'research/reading/cola-code-v1.md',D/'adoption-next.md']:
    text=p.read_text('utf-8');p.write_text(text.replace('control-score-v1/','control-score-v2/'),encoding='utf-8',newline='\n')
print(json.dumps(amendment,ensure_ascii=False,indent=2))
