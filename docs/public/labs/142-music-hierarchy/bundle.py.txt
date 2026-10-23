from pathlib import Path
import numpy as np
from common import load,read_lines,digest,require,integer
from worlds import validate_dataset,dataset_id
from rvq import validate_books,encode
def read_bundle(data,codebooks):
    d=Path(data);c=Path(codebooks);ws=read_lines(d/'worlds.jsonl');rs=read_lines(d/'requests.jsonl');validate_dataset(ws,rs);obj=load(c/'codebooks.json');coded=read_lines(c/'codes.jsonl');data_id=dataset_id(ws,rs)
    validate_books(obj['books']);require(obj['data_id']==data_id and obj['codebook_id']==digest(obj['books']) and len(coded)==192,'Dataset/codebook identity mismatch')
    examples=[]
    for w,r in zip(ws,coded):
        codes,_,_,_=encode(w['features'],obj['books']);require(r=={'world_id':w['id'],'split':w['split'],'world_sha256':w['content_sha256'],'codebook_id':obj['codebook_id'],'codes':codes.tolist()},'Encoded content/identity mismatch')
        examples.append({'id':w['id'],'split':w['split'],'tokens':w['condition_tokens'],'codes':r['codes'],'features':w['features']})
    return ws,examples,obj,data_id
def crop(e,start=0,frames=None):
    require(integer(start,0,len(e['codes'])-1),'Invalid crop start');end=len(e['codes']) if frames is None else min(len(e['codes']),start+frames);require(end>start,'Empty crop')
    return {**e,'codes':e['codes'][start:end],'features':e['features'][start:end]}
