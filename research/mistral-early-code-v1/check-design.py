from pathlib import Path
from fractions import Fraction
import hashlib,json,random
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def tokens(events,target):
    out=[1]
    for key,value in events:out.extend([6+key,14+value,3])
    return out+[4,6+target,5]
def independent_answer(prompt):
    assert prompt[0]==1 and prompt[-3]==4 and prompt[-1]==5
    state={};body=prompt[1:-3];assert len(body)%3==0
    for i in range(0,len(body),3):
        k,v,sep=body[i:i+3];assert 6<=k<14 and 14<=v<22 and sep==3
        state[k]=v
    return state[prompt[-2]]
strata=[(8,2),(16,8),(32,16),(48,2),(48,8),(64,32)]
cases=[]
for e,a in strata:
    for target in range(8):
        for seed in range(8):
            rng=random.Random((e*100+a)*100+target*10+seed);r=e-a
            order=list(range(8));rng.shuffle(order)
            if r<8:
                at=order.index(target);order[at],order[r]=order[r],order[at]
            events=[]
            for i in range(e):
                if i<8:key=order[i]
                elif i==r:key=target
                elif i>r:key=rng.choice([x for x in range(8) if x!=target])
                else:key=rng.randrange(8)
                events.append((key,rng.randrange(8)))
            assert events[r][0]==target and all(k!=target for k,v in events[r+1:])
            other=list(events);other[r]=(target,(events[r][1]+rng.randrange(1,8))%8)
            x=tokens(events,target);y=tokens(other,target)
            assert len(x)==3*e+4 and independent_answer(x)!=independent_answer(y)
            changed=[i for i,(xx,yy) in enumerate(zip(x,y)) if xx!=yy]
            assert changed==[3*r+2] and len(x)-1-changed[0]==3*a+1
            for w in [8,16,32]:
                span=1+2*(w-1)
                assert (x[-span:]==y[-span:]) == (3*a+1>=span)
            cases.append((e,a,target,seed))
assert len(cases)==384
counts={'train_worlds':1536,'validation_worlds':192,'test_worlds':192,'OOD_worlds':192}
assert sum(counts.values())==2112 and 2*sum(counts.values())==4224
assert all(v%3==0 for v in counts.values())

def inventory(ffn,experts=1,selected=1):
    d=64;L=2;V=22;shared=2*V*d+(2*L+1)*d
    attention=L*(d*d+d*16+d*16+d*d)
    router=L*d*experts if experts>1 else 0
    ffn_one=L*3*d*ffn
    return shared+attention+router+experts*ffn_one,shared+attention+router+selected*ffn_one
params={name:inventory(width,e,k) for name,width,e,k in [('dense128',128,1,1),('dense256',256,1,1),('dense1024',1024,1,1),('moe8top2',128,8,2)]}
assert params=={'dense128':(72768,72768),'dense256':(121920,121920),'dense1024':(416832,416832),'moe8top2':(417856,122944)}
assert 2*4*4*256**2*4==8*1024**2
assert 2*2*256*1*16*4==64*1024 and 2*2*16*1*16*4==4*1024
# Unequal token partitions: shared global denominator, DDP AVG versus EP SUM.
examples=[Fraction(i-7,13) for i in range(32)]
token_grads=[Fraction(i%9-4,11) for i in range(217)]
parallel=[]
for p in [1,2,4,8]:
    accum=32//(2*p);assert 2*p*accum==32
    local_nll=[sum(examples[r::p],Fraction()) for r in range(p)]
    local_aux=[sum(token_grads[r::p],Fraction()) for r in range(p)]
    serial_nll=sum(examples,Fraction())/32;serial_aux=sum(token_grads,Fraction())/217
    ddp_nll=sum((p*x/32 for x in local_nll),Fraction())/p
    ddp_aux=sum((p*x/217 for x in local_aux),Fraction())/p
    ep_nll=sum((x/32 for x in local_nll),Fraction())
    ep_aux=sum((x/217 for x in local_aux),Fraction())
    assert serial_nll==ddp_nll==ep_nll and serial_aux==ddp_aux==ep_aux
    parallel.append({'ranks':p,'micro':2,'accumulation':accum,'nll_gradient':str(serial_nll),'aux_gradient':str(serial_aux)})
readmes=[]
for rel in ['labs/23-language-generation/README.md','labs/46-llama-routing/README.md','labs/49-moe-mtp/README.md','labs/147-state-budget/README.md']:
    b=(R/rel).read_bytes();readmes.append({'path':rel,'sha256':hashlib.sha256(b).hexdigest(),'inspected_lines':[1,min(42,len(b.decode('utf8').splitlines()))]})
out={'passed':True,'design_sha256':hashlib.sha256((D/'teaching-design.md').read_bytes()).hexdigest(),
 'synthetic_contract_pairs_checked':len(cases),'full_dataset_created':False,'planned_worlds':2112,'planned_examples':4224,
 'parameter_counts':params,'DDP_EP_scalar_denominator_checks':parallel,'existing_Lab_README_scopes':readmes,
 'author_review':['Fixed single-value retrieval and counterfactual grouping, no label/worldID leakage.',
  'Strict window definition and deterministic receptive-field bound, not a training success claim.',
  'Active-FFN and resident-FFN baselines keep router overhead explicit.',
  'Auxiliary loss is an original choice, with two-pass global counts and separate AVG/SUM scaling.',
  'Failure denominator, split separation, checkpoint selection, recovery, resource exclusions and unimplemented states specified.'],
 'keyword_presence_is_not_semantic_proof':True,'training_or_distributed_execution':False}
with (D/'design-check.json').open('x',encoding='utf8',newline='\n') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'passed':True,'contract_pairs':len(cases),'training_executed':False}))
