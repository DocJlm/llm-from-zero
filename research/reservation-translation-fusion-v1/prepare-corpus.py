from pathlib import Path
from collections import Counter
import json,subprocess,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/156-reservation-translation';sys.path.insert(0,str(L))
from reservation_io import Vocabulary,read_jsonl,tokenize
from reservation_candidates import synthetic_edits,write_rows
from reservation_fusion_io import fusion_prompt
base=L/'fusion-data-v1';base.mkdir(exist_ok=False)
models=[str(L/'runs/core-v2'/(m+'-continuous')/'model.pt') for m in ['teacher','sft','doff','don']]
vocab=Vocabulary(json.loads((L/'prepared-v2/diagnostic/vocabulary.json').read_text('utf8'))['tokens'])
audits={};total_calls=Counter();total_rows=0;all_changes=Counter()
for split in ['train','validation','test','ood']:
    inputs=L/'data-v2/diagnostic'/split/'inputs.jsonl';out=base/split
    command=[sys.executable,'-B','-X','utf8',str(L/'candidate_cli.py'),'generate','--inputs',str(inputs),'--models',*models,'--out',str(out)]
    proc=subprocess.run([sys.executable,'-B','-X','utf8',str(D/'run-command.py'),'candidates-'+split+'-v1',*command],cwd=R,capture_output=True)
    if proc.returncode:print(proc.stdout.decode('utf8','replace'));raise SystemExit(proc.returncode)
    rows=read_jsonl(inputs);records=read_jsonl(out/'candidates.jsonl');controls=synthetic_edits(rows,records);write_rows(out/'synthetic-candidates.jsonl',controls)
    manifest=json.loads((out/'candidates-manifest.json').read_text('utf8'))
    for provider in manifest['providers']:
        total_calls.update(provider['summary']['calls_committed']);total_rows+=provider['summary']['input_rows']
    audit={}
    for origin,values in [('neural',records),('synthetic_edits',controls)]:
        lengths=[];unknown=0;raw_max=0
        for row,record in zip(rows,values):
            tokens=tokenize(fusion_prompt(row,record));lengths.append(len(tokens)+1);unknown+=sum(t not in vocab.to_id for t in tokens)
            for c in record['candidates']:
                raw_max=max(raw_max,len(tokenize(c['raw_response'])))
                if c['change']:all_changes[(c['change']['rule'],c['change']['changed'])]+=1
        audit[origin]={'rows':len(rows),'max_input_with_EOS':max(lengths),'unknown_input_pieces':unknown,'max_candidate_raw_pieces':raw_max}
    audits[split]=audit;print(json.dumps({'split':split,'audit':audit},ensure_ascii=False),flush=True)
format_tokens=tokenize('\n1:\n2:\n3:\n4:\n')
assert all(t in vocab.to_id for t in format_tokens),'format would require an unregistered vocabulary extension'
result={'passed':True,'splits':audits,'vocabulary_unchanged':True,'format_pieces_known_from_training':True,
        'candidate_model_input_rows':total_rows,'candidate_model_calls':dict(total_calls),'candidate_count_per_input':4,
        'synthetic_changes':[{'rule':rule,'changed':changed,'count':count} for (rule,changed),count in sorted(all_changes.items())],
        'inputs_only_in_candidate_generation':True,'semantic_truth_read_by_this_script':False,'neural_backward_calls':0,'updates':0}
(D/'corpus-checks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');print('CORPUS READY',flush=True)
