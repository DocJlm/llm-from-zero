"""Transparent program selector controls, not learned attention/model accuracy."""
import argparse,collections
from pathlib import Path
from common import fresh,save,lines,read_lines,load,file_sha
from worlds import validate_request
from reference import pick,support

def predict(r,bs,k,method):
    p=r['prompt_ids'];q=len(p)-1;current=q//bs
    if method=='full':blocks=list(range(current+1))
    elif method=='local':blocks=list(range(max(0,current-k+1),current+1))
    else:
        scores=[0.]*len(p)
        for i,(key,val) in enumerate(r['record_token_positions']):
            if p[key]==8+r['target_key']:
                scores[key]=scores[val]=1+(i+1)/(len(r['record_token_positions'])+1)
        blocks=pick(scores,q,bs,k)
    visible=set(support(blocks,q,bs));candidates=[]
    for i,(key,val) in enumerate(r['record_token_positions']):
        if key in visible and val in visible and p[key]==8+r['target_key']:candidates.append((i,p[val]-32))
    answer=None if not candidates else {'evidence_index':candidates[-1][0],'value':candidates[-1][1]}
    return answer,blocks,len(visible)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--data',type=Path,required=True);ap.add_argument('--output',required=True);a=ap.parse_args();m=load(a.data/'manifest.json')
    requests=[]
    for split in ['train','dev','test']:
        p=a.data/(split+'-requests.jsonl')
        if file_sha(p)!=m['files'][p.name]:raise ValueError('request digest')
        requests.extend(read_lines(p))
    for r in requests:validate_request(r)
    rows=[];groups=collections.defaultdict(lambda:{'total':0,'answered':0,'correct':0,'selected_tokens':0})
    for r in requests:
        for bs in [4,8,16]:
            for k in [1,2,4]:
                for method in ['full','local','dynamic_program']:
                    pred,blocks,tokens=predict(r,bs,k,method)
                    truth={'value':r['target_ids'][0]-32,'evidence_index':r['target_ids'][2]-32}
                    correct=pred==truth;key=(r['split'],r['view'],bs,k,method);s=groups[key]
                    s['total']+=1;s['answered']+=pred is not None;s['correct']+=correct;s['selected_tokens']+=tokens
                    rows.append({'world_id':r['world_id'],'split':r['split'],'view':r['view'],'block_size':bs,'topk':k,'method':method,'predicted':pred,'correct_answer_and_evidence':correct,'selected_blocks':blocks,'selected_tokens':tokens})
    summaries=[dict(zip(['split','view','block_size','topk','method'],k),**v) for k,v in sorted(groups.items())]
    assert all(x['correct']==x['total'] for x in summaries if x['method']=='full')
    out=fresh(a.output);lines(out/'controls.jsonl',rows);save(out/'summary.json',{'scope':'Deterministic program with explicit key-match andrecency score;not learned model orhuman benchmark. All9predeclaredgeometries reported;no heldout tuning.','cases':len(rows),'groups':summaries,'data_manifest_sha256':file_sha(a.data/'manifest.json'),'controls_sha256':file_sha(out/'controls.jsonl')})
    print({'program_cases':len(rows),'groups':len(groups),'full_control_all_correct':True})
if __name__=='__main__':main()
