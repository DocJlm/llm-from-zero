from pathlib import Path
import argparse
from common import read_lines,fresh,save,lines,digest,file_sha
from worlds import validate_dataset,dataset_id
from rvq import fit,encode
p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--output',required=True);a=p.parse_args();d=Path(a.data)
ws=read_lines(d/'worlds.jsonl');rs=read_lines(d/'requests.jsonl');validate_dataset(ws,rs);result=fit(ws);result['data_id']=dataset_id(ws,rs);result['algorithm_sha256']=file_sha(Path(__file__).with_name('rvq.py'));result['codebook_id']=digest(result['books']);coded=[];metrics=[]
for w in ws:
    codes,reconstruction,residual,errors=encode(w['features'],result['books']);coded.append({'world_id':w['id'],'split':w['split'],'world_sha256':w['content_sha256'],'codebook_id':result['codebook_id'],'codes':codes.tolist()});metrics.append({'world_id':w['id'],'split':w['split'],'frames':len(codes),'layer_MSE':errors})
out=fresh(a.output);save(out/'codebooks.json',result);lines(out/'codes.jsonl',coded);save(out/'quantization.json',{'scope':'Actual training-only fitted numeric RVQ;not neural training or audio quality','worlds':metrics,'train_vectors':result['training_vectors'],'codebook_id':result['codebook_id']});print({'codebook_id':result['codebook_id'],'training_vectors':result['training_vectors'],'worlds_encoded':len(coded)})
