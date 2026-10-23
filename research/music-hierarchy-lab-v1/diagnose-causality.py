from pathlib import Path
import sys,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;sys.path.insert(0,str(R/'labs/142-music-hierarchy'))
import torch
import tiny_model as tm
from bundle import read_bundle,crop
_,examples,_,_=read_bundle(R/'labs/142-music-hierarchy/data-v1',R/'labs/142-music-hierarchy/codebooks-v1');train=[e for e in examples if e['split']=='train'];batch=tm.collate([crop(train[0],frames=6),crop(train[1],frames=9)])
torch.set_num_threads(1);torch.manual_seed(142);m=tm.HierarchicalAR().double().eval();pred,h=m(batch)
with torch.no_grad():
    changed={k:v.clone() for k,v in batch.items()};changed['codes'][:,2,7]=(changed['codes'][:,2,7]+1)%8;other,z=m(changed)
    values={'max_logits_difference':max((a[:,2]-b[:,2]).abs().max().item() for a,b in zip(pred,other)),'max_hidden_difference':(h[:,2]-z[:,2]).abs().max().item(),'hidden_bitwise_equal':torch.equal(h[:,2],z[:,2]),'calls':dict(tm.CALLS)}
(D/'causality-diagnostic.json').write_text(json.dumps(values,indent=2)+'\n');print(json.dumps(values))
assert values['max_hidden_difference']<1e-10 and values['max_logits_difference']<1e-10
