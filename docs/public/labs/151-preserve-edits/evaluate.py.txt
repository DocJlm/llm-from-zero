"""File-level evaluation with a caller-frozen denominator and independent pixel scorer."""
from pathlib import Path
import argparse,json,math,io,collections,pickle
import numpy as np
from PIL import Image
import torch
from spec import canonical,digest,image_digest
from runtime_data import Data,require
from score import score_pixels
import checkpoint as ck
def expected(data,selection,limit):
    pub={r['id']:r for r in data.public('score')};bindings=[]
    if selection in ['rollout_chain','oracle_chain']:
        chains=[json.loads(x) for x in data._bytes(data.views,data.view_files,'public/chains-test.jsonl','score').splitlines()];require(0<=limit<=len(chains),'chain limit')
        for c in chains[:limit or len(chains)]:
            if selection=='rollout_chain':bindings.extend([{'id':c['first'],'source_kind':'dataset','previous_id':None,'chain_id':c['id']},{'id':c['second'],'source_kind':'generated_previous','previous_id':c['first'],'chain_id':c['id']}])
            else:bindings.append({'id':c['second'],'source_kind':'dataset','previous_id':None,'chain_id':None})
    else:
        require(selection=='single','selection');rows=[r for r in pub.values() if r['role']=='single'];require(0<=limit<=len(rows),'request limit')
        bindings=[{'id':r['id'],'source_kind':'dataset','previous_id':None,'chain_id':None} for r in rows[:limit or len(rows)]]
    require(bindings and len({r['id'] for r in bindings})==len(bindings),'unique expected requests');return bindings,pub
def tensor_identity(raw):
    value={'dtype':str(raw.dtype),'shape':list(raw.shape),'sha256':digest(raw.detach().cpu().contiguous().reshape(-1).view(torch.uint8).numpy().tobytes())};return digest(canonical(value))
def load_prediction(root,row,binding):
    required={'id','raw_sha256','raw_finite','source_kind','source_pixel_sha256','previous_id','noise_seed','clip_fraction','image','png_sha256','pixel_sha256','raw_file','raw_file_sha256'}
    require(type(row) is dict and set(row)==required and row['id']==binding['id'],'prediction fields')
    rid=row['id'];require(row['image']=='images/'+rid+'.png' and row['raw_file']=='raw/'+rid+'.pt','fixed prediction paths')
    require(row['source_kind']==binding['source_kind'] and row['previous_id']==binding['previous_id'],'prediction source binding')
    require(type(row['noise_seed']) is int and 0<=row['noise_seed']<2**63-1,'noise seed metadata')
    paths=[]
    for name in [row['image'],row['raw_file']]:p=(root/name).resolve();require(root in p.parents,'contained output file');paths.append(p)
    ip,rp=paths;require(digest(ip.read_bytes())==row['png_sha256'] and digest(rp.read_bytes())==row['raw_file_sha256'],'prediction file checksum')
    try:raw=torch.load(rp,map_location='cpu',weights_only=True)
    except (pickle.UnpicklingError,EOFError,IndexError,RuntimeError) as e:raise ValueError('invalid raw tensor container: '+type(e).__name__) from e
    require(type(raw) is dict and set(raw)=={'id','pixels','raw_sha256'} and raw['id']==rid,'raw record fields');z=raw['pixels']
    require(isinstance(z,torch.Tensor) and z.dtype==torch.float32 and z.shape==(1,3,64,64) and bool(torch.isfinite(z).all()) and row['raw_finite'] is True,'finite raw RGB output')
    require(tensor_identity(z)==row['raw_sha256']==raw['raw_sha256'],'raw tensor checksum')
    arr=z.numpy()[0].transpose(1,2,0);oracle_png=np.rint((np.clip(arr,np.float32(-1),np.float32(1))+np.float32(1))*np.float32(127.5)).astype(np.uint8)
    with Image.open(ip) as im:require(im.mode=='RGB' and im.size==(64,64),'PNG shape/mode');pixels=np.array(im)
    require(np.array_equal(pixels,oracle_png) and image_digest(pixels.tobytes())==row['pixel_sha256'],'raw to PNG conversion')
    fraction=float(np.count_nonzero(np.abs(arr)>1)/arr.size);require(type(row['clip_fraction']) in [float,int] and math.isfinite(row['clip_fraction']) and abs(row['clip_fraction']-fraction)<1e-7,'clip fraction')
    return pixels,fraction
def evaluate(data,predictions,selection,limit):
    root=predictions.resolve();bindings,pub=expected(data,selection,limit);gold=data.truths('score');ids={b['id'] for b in bindings};groups=collections.defaultdict(list);malformed=[];unknown=[]
    path=root/'predictions.jsonl'
    lines=path.read_bytes().splitlines() if path.exists() else []
    for i,line in enumerate(lines,1):
        try:
            row=json.loads(line);require(type(row) is dict and type(row.get('id')) is str,'record id')
            if row['id'] in ids:groups[row['id']].append(row)
            else:unknown.append(row['id'])
        except (ValueError,TypeError,json.JSONDecodeError) as e:malformed.append({'line':i,'error':str(e)})
    # The caller chooses scope independently; the producer cannot silently shrink it.
    producer=None
    if (root/'run-manifest.json').exists():
        producer=json.loads((root/'run-manifest.json').read_bytes());require(producer.get('schema')=='preserve-edits-predictions-v1' and producer.get('dataset_sha256')==data.identity,'producer data identity')
        require(producer.get('expected')==bindings and producer['settings']['selection']==selection and producer['settings']['limit']==limit,'producer scope differs from caller-frozen denominator')
    accepted={};rows=[];byworld={};byop={};chainrows={}
    for b in bindings:
        rid=b['id'];g=gold[rid];request=pub[rid];error=None;metric={'valid':False,'edited_correct':False,'objects_correct':False,'label_correct':False,'keep_pass':False,'strict_success':False,'total_MAE':None,'edit_MAE':None,'keep_MAE':None,'extra_ink_fraction':None};clip=None
        try:
            require(len(groups[rid])==1,'missing prediction' if not groups[rid] else 'duplicate predictions');row=groups[rid][0];p,clip=load_prediction(root,row,b)
            if b['source_kind']=='dataset':source=data.source_array(request,'score')
            else:require(b['previous_id'] in accepted,'previous output missing or invalid');source=accepted[b['previous_id']]
            require(row['source_pixel_sha256']==image_digest(source.tobytes()),'supplied source hash mismatch')
            accepted[rid]=p;metric=score_pixels(p,source,g['target_scene'],request['command'])
        except (ValueError,RuntimeError,KeyError,TypeError,OSError,EOFError,pickle.UnpicklingError) as e:error=type(e).__name__+': '+str(e)
        item={'id':rid,'world_id':g['world_id'],'operation':request['command']['op'],'binding':b,'metrics':metric,'clip_fraction':clip,'error':error};rows.append(item)
        for target,key in [(byworld,g['world_id']),(byop,request['command']['op'])]:
            target.setdefault(key,{'success':0,'denominator':0});target[key]['success']+=metric['strict_success'];target[key]['denominator']+=1
        if b['chain_id'] is not None:chainrows.setdefault(b['chain_id'],[]).append(metric['strict_success'])
    fields=['valid','edited_correct','objects_correct','label_correct','keep_pass','strict_success'];counts={k:sum(r['metrics'][k] for r in rows) for k in fields};den=len(rows)
    rng=np.random.default_rng(151);worlds=list(byworld);boot=[]
    for _ in range(1000):
        chosen=rng.integers(0,len(worlds),size=len(worlds));ok=sum(byworld[worlds[i]]['success'] for i in chosen);n=sum(byworld[worlds[i]]['denominator'] for i in chosen);boot.append(ok/n)
    means={}
    for name in ['total_MAE','edit_MAE','keep_MAE','extra_ink_fraction']:
        values=[r['metrics'][name] for r in rows if r['metrics'][name] is not None]
        means[name]={'value':float(np.mean(values)) if values else None,'denominator':len(values)}
    result={'schema':'preserve-edits-score-v1','selection':selection,'limit':limit,'expected_requests':den,'counts':counts,'rates':{k:v/den for k,v in counts.items()},'continuous_metrics_valid_only':means,'per_operation':byop,'worlds':len(worlds),'strict_cluster_bootstrap':{'unit':'world','replicates':1000,'seed':151,'method':'percentile_95_percent','interval':np.quantile(boot,[.025,.975]).tolist()},'protocol':{'missing':sum(not groups[b['id']] for b in bindings),'duplicate_request_ids':sum(len(groups[b['id']])>1 for b in bindings),'invalid_expected':sum(not r['metrics']['valid'] for r in rows),'malformed_lines':malformed,'unknown_ids':unknown,'producer_manifest_present':producer is not None},'rollout_chains':None if not chainrows else {'count':len(chainrows),'first_success':sum(v[0] for v in chainrows.values()),'final_success':sum(v[-1] for v in chainrows.values()),'both_success':sum(all(v) for v in chainrows.values())},'data_identity':data.identity,'neural_calls':0,'rows':rows}
    return result
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--data',type=Path,required=True);ap.add_argument('--views',type=Path,required=True);ap.add_argument('--predictions',type=Path,required=True);ap.add_argument('--selection',choices=['single','oracle_chain','rollout_chain'],default='single');ap.add_argument('--limit',type=int,default=0);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=False);data=Data(a.data,a.views)
    result=evaluate(data,a.predictions,a.selection,a.limit);result['source_sha256']=ck.source_identity('evaluation151-v1');(a.out/'result.json').write_bytes(canonical(result)+b'\n');(a.out/'read-audit.json').write_bytes(canonical(data.audit.events)+b'\n')
    print(json.dumps({k:result[k] for k in ['selection','expected_requests','counts','protocol','rollout_chains']},ensure_ascii=False))
if __name__=='__main__':main()
