"""Sensitivity checks of predetermined resource caps, not model evaluation."""
from pathlib import Path
import json, sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
L=R/'labs/63-answer-verifiers/proof-search-v1';sys.path.insert(0,str(L))
from budget import DEFAULT_LIMITS
from contracts import canonical_bytes, sha
from dataset import tasks
from run import assess, summarize
from search import STRATEGIES,run_search
from storage import read_json,write_new
baseline=L/'outputs/cpu-v1';data=read_json(baseline/'inputs.json');gold=read_json(baseline/'reference.json')
configs={
 'one-candidate':dict(DEFAULT_LIMITS,candidates=1,proposal_calls=1),
 'eight-rule-checks':dict(DEFAULT_LIMITS,rule_checks=8),
 '256-character-budget':dict(DEFAULT_LIMITS,toy_char_tokens=256),
 'zero-budget':dict.fromkeys(DEFAULT_LIMITS,0)}
(L/'configs').mkdir(exist_ok=False)
write_new(D/'budget-sweep-config.json',{'dataset_sha256':sha(data),'variants':configs,'selection':'resource-contract sensitivity; no tuning or neural score claims'})
out={}
for name,limits in configs.items():
    write_new(L/'configs'/f'{name}.json',limits)
    rows=[]
    with (D/f'budget-{name}.jsonl').open('xb') as f:
        for task in tasks(data,'test'):
            for strategy in STRATEGIES:
                row=run_search(task,strategy,limits);assess(row,task,gold[task['id']])
                rows.append(row);f.write(canonical_bytes(row))
    report=summarize(data,'test',rows);write_new(D/f'budget-{name}.json',report)
    out[name]={'result_count':len(rows),'sha256':sha(rows),'strategies':report['strategies']}
write_new(D/'budget-sweep-v1.json',{'status':'passed','variants':out,'results':sum(x['result_count'] for x in out.values()),'model_calls':0})
print(json.dumps({name:{s:{k:v for k,v in stats.items() if k in ('proof','countermodel','unknown')} for s,stats in obj['strategies'].items()} for name,obj in out.items()},indent=2))
