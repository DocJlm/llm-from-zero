"""Independent weighted draft objective and FP32 check using actual training pixels."""
from pathlib import Path
import argparse,math
import torch
from PIL import Image
from common import new_dir,read_rows,write_json
from codec import pack,EOS,VOCAB
from model import Model,supervised_loss,draft_loss
p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--out',required=True);a=p.parse_args();root=Path(a.data);out=new_dir(a.out)
torch.set_num_threads(1);torch.manual_seed(151);checks=[]
def check(name,ok,**meta):assert bool(ok),(name,meta);checks.append({'name':name,**meta})
logits=torch.randn(2,2,4,VOCAB,dtype=torch.float64,requires_grad=True);ids=torch.tensor([[1,8,9,10,11,EOS],[1,18,19,20,EOS,0]]);supervised=torch.tensor([[0,0,1,1,1,1],[0,0,1,1,1,0]],dtype=torch.bool);anchors=torch.tensor([[1,4],[2,3]])
loss,info=draft_loss(logits,ids,supervised,anchors);terms=[];weights=[];reference=torch.zeros_like(logits)
for b in range(2):
    for j in range(2):
        for offset in [1,2,3]:
            position=int(anchors[b,j])+offset
            if position<6 and supervised[b,position]:
                weight=math.exp(-(offset-1)/2);truth=int(ids[b,position]);z=logits[b,j,offset]
                terms.append(weight*(torch.logsumexp(z,0)-z[truth]));weights.append(weight)
                reference[b,j,offset]=weight*z.softmax(-1);reference[b,j,offset,truth]-=weight
check('weighted_CE_matches_independent_scalar_terms',torch.allclose(loss,sum(terms)/sum(weights),atol=1e-12,rtol=1e-12))
check('weight_denominator_counts_only_valid_nonanchor',info['valid_slots']==len(terms) and abs(info['weight_sum']-sum(weights))<1e-12,valid_slots=len(terms),weight_sum=sum(weights))
gradient=torch.autograd.grad(loss,logits)[0]
check('weighted_gradient_and_excluded_slots',torch.allclose(gradient,reference/sum(weights),atol=1e-12,rtol=1e-12))
check('anchor_gradients_zero',torch.equal(gradient[:,:,0],torch.zeros_like(gradient[:,:,0])))
check('empty_weight_returns_explicit_skip',draft_loss(logits,ids,torch.zeros_like(supervised),anchors)[0] is None)
public=read_rows(root/'public/train.jsonl')[:2];answers={r['request_id']:r for r in read_rows(root/'private/train.jsonl')};packed=[pack(answers[r['request_id']]['cells'],r['mode']) for r in public];n=max(len(x['ids']) for x in packed)
batch_ids=torch.zeros(2,n,dtype=torch.long);valid=torch.zeros_like(batch_ids,dtype=torch.bool);labels=torch.full_like(batch_ids,-100);images=[]
for i,(row,pack_row) in enumerate(zip(public,packed)):
    m=len(pack_row['ids']);batch_ids[i,:m]=torch.tensor(pack_row['ids']);valid[i,:m]=True;labels[i,:m]=torch.tensor(pack_row['labels'])
    with Image.open(root/row['image']) as im:images.append(torch.tensor(list(im.tobytes()),dtype=torch.float32).reshape(1,48,160)/255)
model=Model();result=model(batch_ids,valid=valid,pixels=torch.stack(images));ce,count=supervised_loss(result['logits'],labels)
gs=torch.autograd.grad(ce,[model.vision.conv.weight,model.vision.line,model.embedding.weight])
check('actual_training_image_FP32_loss_finite',ce.isfinite() and count==158,loss=float(ce.detach()),supervised_tokens=count,not_accuracy=True)
check('actual_image_FP32_gradients',all(torch.isfinite(g).all() and g.abs().sum()>0 for g in gs))
with torch.no_grad():
    first=model(batch_ids[:,:131],valid=valid[:,:131],image_features=result['image_features'].detach())
    second=model(batch_ids[:,131:],valid=valid[:,131:],image_features=result['image_features'].detach(),cache=first['cache'])
    joined=torch.cat([first['logits'],second['logits']],1);error=float((joined-result['logits']).abs().max())
check('FP32_chunked_prefill_tolerance',torch.allclose(joined,result['logits'],atol=3e-6,rtol=3e-6),max_abs_error=error)
write_json(out/'result.json',{'passed':True,'checks':checks,'checks_count':len(checks),'accounting':{'model_calls':3,'nested_vision_calls':1,'draft_neural_calls':0,'autograd_calls':2,'optimizer_updates':0},'actual_training_request_ids':[r['request_id'] for r in public],'test_answers_read':False,'classification_accuracy_measured':False});print({'passed':True,'checks':len(checks),'autograd':2,'model_calls':3})
