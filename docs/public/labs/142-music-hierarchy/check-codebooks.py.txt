from pathlib import Path
import argparse,copy
import numpy as np
from common import load,read_lines,fresh,save,digest,require
from worlds import validate_dataset,dataset_id
from rvq import fit,encode,decode,validate_books
p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--codebooks',required=True);p.add_argument('--output',required=True);a=p.parse_args();d=Path(a.data);c=Path(a.codebooks)
ws=read_lines(d/'worlds.jsonl');rs=read_lines(d/'requests.jsonl');validate_dataset(ws,rs);obj=load(c/'codebooks.json');codes=read_lines(c/'codes.jsonl');require(obj['data_id']==dataset_id(ws,rs) and obj['codebook_id']==digest(obj['books']),'Data/codebook identity mismatch');validate_books(obj['books']);require(len(codes)==192,'Codes missing')
max_error=0.
for w,record in zip(ws,codes):
    actual,recon,residual,errors=encode(w['features'],obj['books']);require(record=={'world_id':w['id'],'split':w['split'],'world_sha256':w['content_sha256'],'codebook_id':obj['codebook_id'],'codes':actual.tolist()},'Code identity/content mismatch');restored=decode(record['codes'],obj['books']);err=float(np.max(np.abs(restored+residual-np.asarray(w['features']))));max_error=max(max_error,err);assert np.array_equal(restored,recon) and err<1e-12
# Direct fitting-function probe deliberately changes only heldout arrays; validation would reject these as a dataset.
poisoned=copy.deepcopy(ws)
for w in poisoned:
    if w['split']!='train':w['features']=[[1000.]*8]
again=fit(poisoned);assert digest(again['books'])==obj['codebook_id'] and again['train_input_sha256']==obj['train_input_sha256']
negative=[]
for name,bad in [('bool-code',[[False]*8]),('negative-code',[[-1]*8]),('large-residual',[[0]+[8]*7]),('missing-layer',[[0]*7]),('float-code',[[0.0]*8])]:
    try:decode(bad,obj['books'])
    except ValueError as e:negative.append({'case':name,'rejected':True,'error':str(e)})
    else:raise AssertionError(name)
out=fresh(a.output);save(out/'results.json',{'passed':True,'worlds_roundtripped':192,'max_sum_residual_error':max_error,'heldout_poison_does_not_change_fitted_books':True,'actual_fit_passes_in_this_command':1,'train_worlds':128,'train_vectors':obj['training_vectors'],'codebook_id':obj['codebook_id'],'negative_cases':negative,'scope':'Numeric RVQ only;not music listening or neural learning'});print('192 worlds andheldout-fit independence passed')
