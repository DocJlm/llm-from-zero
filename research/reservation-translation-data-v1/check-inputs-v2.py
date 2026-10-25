from pathlib import Path
import copy,hashlib,json,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/156-reservation-translation';sys.path.insert(0,str(L))
from reservation_io import Vocabulary,prompt,read_jsonl,length_report
from reservation_score import parse_notice
from protocol_contract import ContractError
checks=[]
def check(name,value):assert value,name;checks.append(name)
def rejects(name,fn):
    try:fn()
    except ContractError:checks.append(name)
    else:raise AssertionError(name)
reports={}
for profile in ['full','diagnostic']:
    base=L/'data-v2'/profile;inputs=read_jsonl(base/'train/inputs.jsonl');targets=read_jsonl(base/'train/targets.jsonl');v=Vocabulary.from_training(inputs,targets)
    out=L/'prepared-v2'/profile;out.mkdir(parents=True,exist_ok=False)
    hashes={p:hashlib.sha256((base/p).read_bytes()).hexdigest() for p in ['train/inputs.jsonl','train/targets.jsonl']};v.save(out/'vocabulary.json',hashes)
    report={}
    for split in ['train','validation','test','ood']:
        x=read_jsonl(base/split/'inputs.jsonl');y=read_jsonl(base/split/'truth.jsonl');report[split]=length_report(v,x,y)
        for row in x:
            ids=v.encode(prompt(row),192)
            if 3 not in ids:assert v.decode(ids)==prompt(row)
        for row in y:
            ids=v.encode(row['reference'],128,bos=True)
            if 3 not in ids:assert v.decode(ids)==row['reference']
    check(profile+'_training_unknown_zero',report['train']['unknown_input_tokens']==report['train']['unknown_target_tokens']==0)
    first=inputs[0];renamed={**first,'id':'not-an-answer'};check(profile+'_ID_not_model_feature',prompt(first)==prompt(renamed))
    bad={**first,'semantic_truth':{'allowed':True}};rejects(profile+'_truth_in_input_rejected',lambda:prompt(bad))
    rejects(profile+'_overlength_rejected',lambda:v.encode(prompt(first),2))
    p=out/'lengths.json';p.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');reports[profile]={'vocabulary_size':len(v.tokens),'lengths':report}
check('singular_hour',parse_notice('Guests may cancel the entry pass R01 within 1 hour.','en')['unit']=='hours')
check('singular_day',parse_notice('Within 1 day, guests are allowed to cancel the entry pass R01.','en')['unit']=='days')
check('wrong_plural_one_rejected',parse_notice('Guests may cancel the entry pass R01 within 1 hours.','en') is None)
check('wrong_singular_many_rejected',parse_notice('Guests may cancel the entry pass R01 within 2 hour.','en') is None)
result={'passed':True,'checks':len(checks),'cases':checks,'profiles':reports,'input_limit':192,'target_limit':128,'revision_from_initial_design':'input limit raised from128 to192 after measuring serialized multilingual contracts; no silent truncation','all_known_token_sequences_roundtrip_exact':True,'model_forward':0,'autograd':0,'updates':0}
with (D/'input-checks-v2.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(result,ensure_ascii=False))
