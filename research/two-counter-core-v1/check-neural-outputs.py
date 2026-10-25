from pathlib import Path
import collections,json,sys
import torch
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/158-two-counter';sys.path.insert(0,str(L))
from counter_io import read_jsonl,write_json,write_jsonl
from scripted_controls import policies
from neural_infer import load_export,infer
from independent_score import score

torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
out=L/'neural-outputs/core-v1';out.mkdir(parents=True,exist_ok=False)
tasks=[]
for split in ['test','length_ood','combination_ood']:tasks+=read_jsonl(L/'data-v1/diagnostic'/split/'inputs.jsonl')
write_jsonl(out/'inputs.jsonl',tasks)
model,metadata=load_export(L/'neural-runs/core-v1/continuous/inference.pt');summary=[]
for label,p in policies().items():
    responses,work=infer(model,tasks,p);graded=score(tasks,responses,p)
    assert graded['submission_valid'] and graded['denominator']==16 and graded['unmeasured_rows']==0
    assert all(r['source_kind']=='neural' for r in responses)
    for response in responses:
        for e in response['events']:
            if e['kind']=='generated':assert 'logprob' in e
            else:assert 'logprob' not in e
    write_jsonl(out/(label+'.responses.jsonl'),responses);write_json(out/(label+'.score.json'),graded);write_json(out/(label+'.work.json'),work)
    summary.append({'condition':label,'policy':p,'successes':graded['successes'],'denominator':16,'format_successes':graded['format_successes'],
      'forward_calls':sum(x['forward_calls'] for x in work),'input_token_positions':sum(x['input_token_positions'] for x in work),'generated_tokens':sum(x['generated_tokens'] for x in work),
      'forced_tokens':sum(x['forced_tokens'] for x in work),'prefill_tokens':sum(x['prefill_tokens'] for x in work),
      'stop_reasons':dict(collections.Counter(r['stop_reason'] for r in responses))})
record={'passed':True,'source_kind':'neural','weights_hash':metadata['weights_hash'],'trained_step':metadata['trained_step'],'conditions':summary,
 'actual_forward_calls':model.work['forward_calls'],'actual_input_token_positions':model.work['input_token_positions'],'generated_tokens':sum(r['generated_tokens'] for r in summary),
 'backwards':0,'optimizer_updates':0,'interpretation':'12-update diagnostic model only; no full-training or ability-gain claim.'}
write_json(out/'summary.json',record);write_json(D/'neural-output-check.json',record);print(json.dumps(record,ensure_ascii=False))
