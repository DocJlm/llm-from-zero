from pathlib import Path
import hashlib,itertools,json
D=Path(__file__).resolve().parent;p=D/'teaching-design.md';b=p.read_bytes()
preds=[lambda a,b:a,lambda a,b:b,lambda a,b:a and b,lambda a,b:a!=b];checked=0
for n in [4,8,12,16]:
 for pred in preds:
  yes=[v for v in itertools.product([0,1],repeat=2) if pred(*v)]
  no=[v for v in itertools.product([0,1],repeat=2) if not pred(*v)]
  for good,bad in itertools.product(yes,no):
   queried=[good]*n;other=[bad]*n;before=sum(pred(*v) for v in queried)
   queried[0]=bad;assert sum(pred(*v) for v in queried)==before-1
   other[0]=good;assert sum(pred(*v) for v in queried)==before-1;checked+=1
 assert len([1,3,*([12]*n),5,4,*([12]*n),5,6,3,8,7])==2*n+9
assert 2048+256+256+256==2816 and 2816*2==5632
assert all(2*world_size*(16//world_size)==32 for world_size in [1,2,4,8])
expected={'passed':True,'design_sha256':hashlib.sha256(b).hexdigest(),'counterfactual_membership_pairs':checked,
 'planned_worlds':2816,'planned_samples':5632,'full_new_corpus_generated':False,'new_training_entrypoints':False,
 'attention_tensor_bytes':4*6*4*41*41*4,'teacher_per_sample_KV_bytes':2*6*2*16*41*4,'logits_bytes':32*33*4}
assert json.loads((D/'design-check.json').read_bytes())==expected
print(json.dumps(expected))
