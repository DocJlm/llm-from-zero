from pathlib import Path
import copy,hashlib,json,shutil,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/158-two-counter';sys.path.insert(0,str(L))
from counter_io import read_jsonl,policy,write_json
from independent_score import score
files=['labs/158-two-counter/independent_score.py','labs/158-two-counter/counter_cli.py','labs/158-two-counter/score_cli.py','labs/158-two-counter/fixtures.py','labs/158-two-counter/test_counter.py',
       'research/two-counter-data-v1/audit-data.py','research/two-counter-data-v1/portable-check.py','research/two-counter-data-v1/review-controls.py']
snapshots=[]
for rel in files:
    source=R/rel;target=D/'before-policy-fix'/rel;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
    snapshots.append({'path':rel,'snapshot':target.relative_to(R).as_posix(),'sha256':hashlib.sha256(source.read_bytes()).hexdigest()})
tasks=read_jsonl(D/'diagnostic-eval-inputs.jsonl');responses=read_jsonl(L/'controls-v1/S-16.responses.jsonl')
forged=copy.deepcopy(responses)
for row in forged:row['policy']=policy('U')
result=score(tasks,forged)
assert result['successes']==16 and all(r['audit']['thinking_budget_exceeded'] is None for r in result['details'])
write_json(D/'policy-binding-gap-v1.json',{'intended_policy':policy('S',16),'forged_claim':policy('U'),'old_successes':16,'old_budget_exceeded_values':[r['audit']['thinking_budget_exceeded'] for r in result['details']],
 'finding':'The old public scorer lacked a caller-supplied expected policy. Correct answers still passed, but budget claims could be relabelled. No neural outputs involved.',
 'fix':'Default expected U policy or explicit caller mode/thinking_budget/max_new_tokens; reject response mismatches; repeat controls and portable checks.', 'source_snapshots':snapshots})
print('Confirmed and snapshotted unbound-policy audit gap; no neural run')
