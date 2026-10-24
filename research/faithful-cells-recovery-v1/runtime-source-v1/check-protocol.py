from pathlib import Path
import argparse,json
from common import new_dir,read_rows,write_json
from codec import encode,decode,parse,parse_output,pack,prompt,ALLOWED,EOS,PAD
p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--out',required=True);a=p.parse_args();root=Path(a.data);out=new_dir(a.out)
rows=0;maxima={};counts={};negative=[]
for split in ['train','validation','test']:
    public={x['request_id']:x for x in read_rows(root/'public'/f'{split}.jsonl')}
    for row in read_rows(root/'private'/f'{split}.jsonl'):
        mode=public[row['request_id']]['mode'];text=row['answer'];ids=encode(text)+[EOS]
        assert parse_output(ids,mode)==(text,row['cells']) and decode(encode(text))==text
        for merge in [1,2]:
            packed=pack(row['cells'],mode,merge);pl=len(prompt(mode,merge));assert packed['prompt_length']==pl
            assert packed['labels'][:pl-1]==[-100]*(pl-1) and packed['labels'][pl-1:]==ids
            assert packed['ids']==prompt(mode,merge)+ids[:-1]
        maxima[mode]=max(maxima.get(mode,0),len(ids));counts[mode]=counts.get(mode,0)+1;rows+=1
def reject(name,fn):
    try:fn()
    except ValueError:negative.append(name)
    else:raise AssertionError(name)
normal='BETA 07|ALFA 01|GAMA 12|NOVA 34|RIVA 55|SORA 99';tok=encode(normal)+[EOS]
for name,token in [('no_eos',tok[:-1]),('extra_after_eos',tok+[8+65]),('two_eos',tok+[EOS]),('empty',[]),('pad',tok[:-1]+[PAD,EOS]),('over_budget',[8+65]*256+[EOS]),('bool_id',[True,EOS])]:reject(name,lambda token=token:parse_output(token,'READ'))
for name,text in [('leading_zero_lost',normal.replace('07','7')),('missing_cell','|'.join(normal.split('|')[:-1])),('lowercase',normal.lower()),('extra_explanation',normal+' done'),('blank_vs_occluded','||'.join(['?']*6))]:reject(name,lambda text=text:parse(text,'READ'))
base=[[i//3,i%3,'BETA','07'] for i in range(6)]
for kind in ['bool_coord','duplicate_coord','numeric_quantity','extra_row','extra_key','wrong_order']:
    obj=json.loads(json.dumps(base))
    if kind=='bool_coord':obj[0][0]=False
    if kind=='duplicate_coord':obj[1][:2]=obj[0][:2]
    if kind=='numeric_quantity':obj[0][3]=7
    if kind=='extra_row':obj.append([2,0,'BETA','07'])
    if kind=='extra_key':obj[0].append('x')
    if kind=='wrong_order':obj[0],obj[1]=obj[1],obj[0]
    text=json.dumps(obj,separators=(',',':'));reject(kind,lambda text=text:parse(text,'CELLS'))
reject('noncompact_JSON',lambda:parse(json.dumps(base),'CELLS'))
reject('unknown_mode',lambda:prompt('WRONG'))
assert rows==7712 and maxima=={'READ':48,'CELLS':110}
write_json(out/'result.json',{'passed':True,'roundtrips':rows,'both_merge_budgets_checked':rows*2,'mode_counts':counts,'max_target_tokens':maxima,'rejections':negative,'rejection_count':len(negative),'allowed_token_count':len(ALLOWED),'neural_runs':0});print({'passed':True,'roundtrips':rows,'rejections':len(negative)})
