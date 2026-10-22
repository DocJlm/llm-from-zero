"""Bounded calls to three read upstream scoring functions; no model/API/CLI execution."""
from pathlib import Path
import ast,hashlib,json
import numpy as np
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
p=R/'.references/minimax01-primary-v1/github/evaluation/MR-NIAH/score.py'
s=p.read_bytes();tree=ast.parse(s.decode());names={'modify_gt','score_response','process_log'}
nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names];assert len(nodes)==3
module=ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[]));ns={'np':np}
exec(compile(module,str(p),'exec'),ns)
match=next(n for n in nodes if n.name=='modify_gt').body[0]
labels=[n.pattern.value.value for n in match.cases if isinstance(n.pattern,ast.MatchValue)]
rows=[]
for label in labels:
 parts=ns['modify_gt'](label);language='chinese' if any('\u4e00'<=c<='\u9fff' for c in label) else 'english'
 score=float(ns['score_response'](label,label,language));assert score==1
 rows.append({'label_sha256':hashlib.sha256(label.encode()).hexdigest(),'language':language,'components':len(parts),'exact_response_score':score})
label='1. Apple\n2. Banana\n3. Orange'
diagnostics={
 'lowercase_equivalent':float(ns['score_response']('apple banana orange',label,'english')),
 'negated_components':float(ns['score_response']('Not Apple, not Banana, not Orange.',label,'english')),
 'apology_with_exact_answer':float(ns['score_response']('Sorry. '+label,label,'english')),
 'one_component':float(ns['score_response']('Apple',label,'english')),
}
assert diagnostics=={'lowercase_equivalent':0.0,'negated_components':1.0,'apology_with_exact_answer':0.0,'one_component':1/3}
gt,response=ns['process_log']({'label':label,'response':label})
stub_score=float(ns['score_response'](response,gt,'english'))
assert response=='' and stub_score==0
try:ns['modify_gt']('unknown synthetic key')
except ValueError:unknown_rejected=True
else:raise AssertionError('unknown label was not rejected')
report={'source':p.relative_to(R).as_posix(),'source_sha256':hashlib.sha256(s).hexdigest(),
 'scope':'AST-extracted modify_gt, score_response, process_log only; upstream file not changed; CLI and dataset/models not executed.',
 'numpy':np.__version__,'known_labels':len(labels),'component_counts':sorted({x['components'] for x in rows}),
 'exact_synthetic_response_tests':rows,'diagnostics':diagnostics,'process_log_drops_present_response':True,
 'empty_stub_response_score':stub_score,'unknown_label_rejected':unknown_rejected,
 'score_response_calls':len(labels)+len(diagnostics)+1,'process_log_calls':1,
 'model_generated_responses':0,'interpretation':'Literal substring scoring has case/negation/apology limitations; CLI requires a real response-field adapter. This does not reproduce or invalidate the paper reported benchmark scores.'}
out=D/'scorer-check.json';assert not out.exists();out.write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps({k:report[k] for k in ['known_labels','component_counts','score_response_calls','process_log_calls','process_log_drops_present_response','model_generated_responses']}))
