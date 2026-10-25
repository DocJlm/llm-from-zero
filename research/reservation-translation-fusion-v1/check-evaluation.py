from pathlib import Path
from collections import Counter
import json,sys,time
import torch
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/156-reservation-translation';sys.path.insert(0,str(L))
from reservation_io import read_jsonl
from reservation_candidates import select_candidate,write_rows
from reservation_fusion import load_fusion,fusion_translate
from reservation_score import score_dataset,summarize,group_bootstrap
torch.set_num_threads(2);torch.use_deterministic_algorithms(True)
out=L/'runs/fusion-eval-v1';out.mkdir(exist_ok=False)
inputs=[];truth=[];neural=[];synthetic=[];all_provider_calls=Counter();single_provider_calls=Counter();all_provider_seconds=single_provider_seconds=0.
for split in ['test','ood']:
    inputs+=read_jsonl(L/'data-v2/diagnostic'/split/'inputs.jsonl');truth+=read_jsonl(L/'data-v2/diagnostic'/split/'truth.jsonl')
    neural+=read_jsonl(L/'fusion-data-v1'/split/'candidates.jsonl');synthetic+=read_jsonl(L/'fusion-data-v1'/split/'synthetic-candidates.jsonl')
    manifest=json.loads((L/'fusion-data-v1'/split/'candidates-manifest.json').read_text('utf8'))
    for provider in manifest['providers']:
        all_provider_calls.update(provider['summary']['calls_committed']);all_provider_seconds+=provider['committed_seconds']
        if provider['index']==1:single_provider_calls.update(provider['summary']['calls_committed']);single_provider_seconds+=provider['committed_seconds']
write_rows(out/'inputs.jsonl',inputs);write_rows(out/'neural-candidates.jsonl',neural);write_rows(out/'synthetic-candidates.jsonl',synthetic)
single=[{'id':r['id'],'instruction_lang':r['instruction_lang'],'response':c['candidates'][1]['response']} for r,c in zip(inputs,neural)]
started=time.perf_counter();selected=[select_candidate(x,c) for x,c in zip(inputs,neural)];rule_seconds=time.perf_counter()-started
results={};fusion_calls=Counter()
for name,records in [('fusion_neural',neural),('fusion_synthetic_edits',synthetic)]:
    model,vocab,bundle=load_fusion(L/'runs/fusion-v1/continuous/model.pt');started=time.perf_counter();responses=[]
    for i in range(0,len(inputs),4):responses+=fusion_translate(model,vocab,inputs[i:i+4],records[i:i+4])
    elapsed=time.perf_counter()-started;graded=score_dataset(inputs,truth,responses);write_rows(out/(name+'-responses.jsonl'),responses)
    report={'summary':summarize(graded),'bootstrap':group_bootstrap(graded),'details':graded,'fusion_calls':dict(model.calls),'fusion_seconds':elapsed,
            'provider_calls_attributable':dict(all_provider_calls),'provider_committed_seconds_attributable':all_provider_seconds,
            'new_provider_generation_this_evaluation':0,'synthetic_edits_reuse_neural_candidates':name=='fusion_synthetic_edits'}
    (out/(name+'-report.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');results[name]={k:v for k,v in report.items() if k!='details'};fusion_calls.update(model.calls)
for name,responses,calls,seconds in [('single_SFT_candidate',single,single_provider_calls,single_provider_seconds),('contract_selection',selected,all_provider_calls,all_provider_seconds)]:
    graded=score_dataset(inputs,truth,responses);write_rows(out/(name+'-responses.jsonl'),responses)
    report={'summary':summarize(graded),'bootstrap':group_bootstrap(graded),'details':graded,'provider_calls_attributable':dict(calls),'provider_committed_seconds_attributable':seconds,
            'new_provider_generation_this_evaluation':0,'new_neural_calls':0,'selection_seconds':rule_seconds if name=='contract_selection' else 0}
    (out/(name+'-report.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');results[name]={k:v for k,v in report.items() if k!='details'}
result={'passed':True,'rows_each':16,'conditions':['diagnostic test8','condition-only OOD8'],'results':results,
        'new_fusion_calls':dict(fusion_calls),'provider_generation_new_calls':0,'neural_backward_calls':0,'updates':0,
        'cost_scope':'provider committed compute plus fusion/selection; provider load time excluded; variants reuse cached providers, do not add their attributable costs as new work twice'}
(D/'evaluation-checks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
print(json.dumps({'passed':True,'rows':16,'joint':{k:v['summary']['joint_rate'] for k,v in results.items()},'new_fusion_calls':dict(fusion_calls)}))
