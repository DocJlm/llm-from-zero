from pathlib import Path
import hashlib,json,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/158-two-counter';sys.path.insert(0,str(L))
from counter_io import read_jsonl,write_json,canonical
from independent_score import score
from scripted_controls import policies
tasks=read_jsonl(D/'diagnostic-eval-inputs.jsonl');summary=json.loads((L/'controls-v1/summary.json').read_text(encoding='utf8'));rows=[]
for label,r in summary['conditions'].items():
    responses=read_jsonl(L/'controls-v2'/(label+'.responses.jsonl'))
    assert r['policy']==policies()[label]
    result=score(tasks,responses,policies()[label]);saved=json.loads((L/'controls-v2'/(label+'.score.json')).read_text(encoding='utf8'));assert result==saved
    assert result['submission_valid'] and result['unmeasured_rows']==0 and result['denominator']==16
    assert all(x['source_kind']=='scripted_fixture' for x in responses)
    assert r['generated_tokens']==result['known_generated_tokens']
    assert all(x['audit']['event_protocol_ok'] for x in result['details'])
    if label.startswith('F-'):
        assert r['successes']==16 and not any(x['audit']['thinking_budget_exceeded'] for x in result['details'])
        assert all('logprob' not in e for x in responses for e in x['events'] if e['kind']=='forced')
    if label.startswith('S-'):assert r['successes']==16
    if label=='H-0':assert r['successes']==r['generated_tokens']==0
    if label=='H-16':assert r['successes']==0 and r['generated_tokens']==256
    rows.append({'condition':label,'script_successes':r['successes'],'denominator':16,'generated':r['generated_tokens'],'thinking':r['thinking_tokens'],
                 'forced':r['forced_tokens'],'prefill':r['prefill_tokens'],'input_tokens':r['prompt_tokens'],
                 'over_budget_cases':r['over_thinking_budget'] if r['policy']['thinking_budget'] is not None else None,
                 'trace_fragments':r['trace_fragments']})
fixtures=json.loads((L/'fixtures-v2/cases.json').read_text(encoding='utf8'));assert len(fixtures['fixtures'])==12
lookup={x['name']:x for x in fixtures['fixtures']}
assert lookup['false_report']['independent_result']['audit']['self_report_max_abs_error']==3
assert lookup['soft_over_budget']['independent_result']['success'] and lookup['soft_over_budget']['independent_result']['audit']['thinking_budget_exceeded']
for rel in ['README.md','AMENDMENTS_01.md']:
    text=(L/rel).read_text(encoding='utf8')
    import re
    for link in re.findall(r'\]\(([^)]+)\)',text):
        if not link.startswith(('https:','http:','#')):assert (L/link).resolve().exists(),link
record={'passed':True,'scripted_conditions':13,'scripted_responses':208,'actual_neural_calls':0,'actual_backwards':0,'actual_optimizer_updates':0,
        'scripted_emitted_tokens_in_13_conditions':sum(x['generated'] for x in rows),'forced_control_tokens':sum(x['forced'] for x in rows),
        'prefill_tokens':sum(x['prefill'] for x in rows),'fixtures':12,'results':rows,
        'interpretation':'All producers are scripted arithmetic oracles, so success is a control-path check; no learned budget capability, accuracy gain, latency or Seed-OSS result.',
        'unbudgeted_condition_aggregate':'over_budget_cases=null for U/H; both summaries and individual audits retain null in current v2.'}
write_json(D/'controls-review-v2.json',record);print(json.dumps(record,ensure_ascii=False))
