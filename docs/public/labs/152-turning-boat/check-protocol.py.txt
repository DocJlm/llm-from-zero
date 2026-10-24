from pathlib import Path
import argparse,copy
from protocol import SPEC,encode,prompt,jsonl,validate_public,safe_path,write_json,PUBLIC_KEYS
def run(data,out):
    data=Path(data);out=Path(out);out.mkdir(parents=True,exist_ok=False);checks=[];rows=[]
    def check(name,ok):assert bool(ok),name;checks.append(name)
    for split in ['train','val','test']:
        rr=jsonl(data/'public'/f'{split}.jsonl')
        for r in rr:validate_public(r);assert len(encode(r['text']))==9
        check(split+'_count',len(rr)==SPEC['expected_splits'][split]);rows+=rr
    check('all_2048_public_inputs_valid',len(rows)==2048)
    check('only_four_texts_encode',len({tuple(encode(r['text'])) for r in rows})==4)
    check('no_target_geometry_in_public_schema',not ({'centers','turn_frame','color','shape','world_id','target_frames'}&PUBLIC_KEYS))
    for h,v in [(-1,-1),(-1,1),(1,-1),(1,1)]:
        tokens=encode(prompt(h,v));check(f'direction_tokens_{h}_{v}',tokens[0]==1 and tokens[-1]==2 and tokens[3]==(5 if h<0 else 6) and tokens[6]==(9 if v<0 else 10))
    for text in ['',prompt(1,1)+'额外要求',prompt(1,1).replace('顶部短线','终点'),' '+prompt(1,1),None]:
        try:encode(text)
        except (ValueError,TypeError):check('invalid_text_'+str(len(checks)),True)
        else:raise AssertionError(text)
    base=rows[0];mutations=[]
    r=copy.deepcopy(base);r['target_frames']=[];mutations.append(('private_field',r))
    r=copy.deepcopy(base);r['source']='../outside.png';mutations.append(('path_escape',r))
    r=copy.deepcopy(base);r['source_sha256']='0'*64;mutations.append(('hash_path_mismatch',r))
    r=copy.deepcopy(base);r['id']='b152-unknown';mutations.append(('bad_id',r))
    for name,r in mutations:
        try:validate_public(r)
        except (ValueError,TypeError):check(name+'_rejected',True)
        else:raise AssertionError(name)
    for relative in ['../outside','/absolute','C:/absolute','frames\\x.png']:
        try:safe_path(data,relative)
        except ValueError:check('unsafe_path_'+str(len(checks)),True)
        else:raise AssertionError(relative)
    report={'passed':True,'checks':len(checks),'check_names':checks,'public_records':len(rows),'model_inputs_only':['encoded instruction','selected condition image','current noisy video','noise time','arm'],'opaque_IDs_not_encoded':True}
    write_json(out/'report.json',report);print({k:report[k] for k in ['passed','checks','public_records']})
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--out',required=True);a=p.parse_args();run(a.data,a.out)
