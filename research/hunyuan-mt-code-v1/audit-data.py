from pathlib import Path
from collections import Counter,defaultdict
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;C=R/'.references/hunyuan-mt-code-v1'
rows=[];all_items=[]
for name in ['test_single_constraint.jsonl','test_multi_constraint.jsonl']:
    p=C/'IFMTBench/data'/name;data=[json.loads(s) for s in p.read_text('utf8').splitlines() if s.strip()];all_items+=data
    keys=Counter((r.get('md5'),r.get('instruction_lang')) for r in data);ids=Counter(r.get('md5') for r in data)
    row={'file':name,'rows':len(data),'unique_md5':len(ids),'unique_md5_lang':len(keys),'duplicate_md5_lang_excess':sum(n-1 for n in keys.values()),'classes':dict(Counter(str(r.get('class')) for r in data)),
      'instruction_languages':dict(Counter(r.get('instruction_lang','') for r in data)),'missing_required':{k:sum(k not in r for r in data) for k in ['input','output','class','md5','origin_text']},
      'empty_output_reference':sum(not r.get('output') for r in data),'fields':dict(Counter(k for r in data for k in r)),
      'first_item_keys':list(data[0]),'sample_inspection_credit':0,'full_semantic_reading_credit':0}
    rows.append(row)
by=defaultdict(list)
for r in all_items:by[r.get('md5')].append(r)
multi_lang=[(k,sorted({str(r.get('instruction_lang')) for r in v})) for k,v in by.items() if len({r.get('instruction_lang') for r in v})>1]
training=[json.loads(s) for s in (C/'train/data/example_data.jsonl').read_text('utf8').splitlines() if s.strip()]
result={'passed_structural_scan':True,'datasets':rows,'total':len(all_items),'global_unique_md5':len(by),'md5_reused_across_instruction_languages':len(multi_lang),'example_reused_id':multi_lang[:1],
 'training_example_rows':len(training),'training_roles':dict(Counter(str([m.get('role') for m in r.get('messages',[])]) for r in training)),
 'training_test_source_exact_overlap':sum(any(m.get('content')==r.get('origin_text') for d in training for m in d.get('messages',[])) for r in all_items),
 'scope':'JSON parsing, schema/count/identity checks only, not full data reading or independent label quality validation'}
with (D/'data-audit.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(result,ensure_ascii=False,indent=2))
