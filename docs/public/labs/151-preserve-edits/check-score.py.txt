from pathlib import Path
import argparse,json,collections
import numpy as np
from PIL import Image
from spec import canonical
from score import score_pixels
import oracle
def read(path):return [json.loads(s) for s in path.read_bytes().splitlines()]
def main(data,out):
    out.mkdir(parents=True,exist_ok=False);requests=read(data/'public/requests.jsonl');gold={x['id']:x for x in read(data/'private/truth.jsonl')}
    totals={k:collections.Counter() for k in ['oracle','copy_source','white']};byop={};checks=[];examples=[]
    def check(name,value):assert value,name;checks.append(name)
    for r in requests:
        g=gold[r['id']]
        with Image.open(data/r['source']) as im:source=np.array(im)
        for name,pred in [('oracle',oracle.pixels(g['target_scene'])),('copy_source',source),('white',np.full_like(source,255))]:
            score=score_pixels(pred,source,g['target_scene'],r['command']);totals[name]['requests']+=1
            for key in ['valid','edited_correct','objects_correct','label_correct','keep_pass','strict_success']:totals[name][key]+=score[key]
            byop.setdefault(name+':'+r['command']['op'],[0,0]);byop[name+':'+r['command']['op']][0]+=score['strict_success'];byop[name+':'+r['command']['op']][1]+=1
            if name=='oracle':assert score['strict_success'],(r['id'],score)
            else:assert not score['strict_success'],(name,r['id'],score)
    check('all_3584_oracle_edits_pass',totals['oracle']['strict_success']==3584)
    check('all_copy_source_edits_fail',totals['copy_source']['strict_success']==0)
    check('copy_preservation_alone_not_success',totals['copy_source']['keep_pass']==3584)
    check('all_white_edits_fail',totals['white']['strict_success']==0)
    r=next(r for r in requests if r['command']['op']=='color');g=gold[r['id']];source=oracle.pixels(g['source_scene']);scene=g['target_scene']
    other=next(i for i,x in enumerate(scene['objects']) if x is not None and i!=r['command']['cell'])
    bad=oracle.pixels(oracle.apply(scene,{'op':'delete','cell':other}));s=score_pixels(bad,source,scene,r['command']);examples.append({'kind':'correct_edit_but_deleted_other','score':s})
    check('correct_edit_cannot_hide_deleted_other',s['edited_correct'] and not s['objects_correct'] and not s['strict_success'])
    char=next(c for c in 'ABCD' if c!=scene['label'][0]);bad=oracle.pixels(oracle.apply(scene,{'op':'label','slot':0,'value':char}));s=score_pixels(bad,source,scene,r['command']);examples.append({'kind':'wrong_label','score':s})
    check('correct_object_cannot_hide_wrong_label',s['edited_correct'] and not s['label_correct'] and not s['strict_success'])
    bad=oracle.pixels(scene);bad[:2,:]=0;s=score_pixels(bad,source,scene,r['command']);examples.append({'kind':'extra_ink','score':s});check('extra_ink_rejected',s['extra_ink_fraction']>0.005 and not s['strict_success'])
    for name,pred,finite in [('missing',None,True),('wrong_size',np.zeros((32,32,3),np.uint8),True),('wrong_dtype',np.zeros((64,64,3),np.float32),True),('raw_nonfinite',oracle.pixels(scene),False)]:
        s=score_pixels(pred,source,scene,r['command'],raw_finite=finite);check(name+'_fails_in_denominator',not s['valid'] and not s['strict_success'])
    result={'passed':True,'checks':checks,'check_count':len(checks),'fixture_totals':{k:dict(v) for k,v in totals.items()},'per_operation_success_denominator':byop,'examples':examples,'quality_scope':'Deterministic oracle/copy/white controls only; no trained model predictions, no learning accuracy claim. Duplicate IDs/file parsing belong to later evaluation CLI.','neural_calls':0,'optimizer_steps':0}
    (out/'result.json').write_bytes(canonical(result)+b'\n');print(json.dumps({'passed':True,'checks':len(checks),'fixture_totals':result['fixture_totals']},ensure_ascii=False))
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--data',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();main(a.data,a.out)
