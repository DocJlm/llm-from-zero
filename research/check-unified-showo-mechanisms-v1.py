"""Original checks plus isolated Apache-2.0 Show-o helpers; no full model import."""
from pathlib import Path
from datetime import datetime, timezone
from fractions import Fraction as Q
from types import SimpleNamespace as NS
import ast
import hashlib
import json
import math
import platform
import torch
import torch.nn.functional as F

R=Path(__file__).resolve().parents[1]
SRC=R/'.references/multimodal-unified/showo-original-code'
INPUT=R/'research/unified-showo-mechanism-inputs-v1.json'
SPEC=R/'research/unified-showo-mechanism-spec-v1.md'
OUT=R/'research/unified-showo-mechanism-check-v1.json'
assert not OUT.exists(), 'Do not overwrite evidence'
data=json.loads(INPUT.read_text(encoding='utf8'))
torch.set_num_threads(1)
def ident(p):
 b=p.read_bytes();return dict(path=p.relative_to(R).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
env={'torch':torch,'F':F,'math':math}
extractions=[]
def extract(name, functions, cls=None):
 p=SRC/name;tree=ast.parse(p.read_text(encoding='utf8'))
 candidates=tree.body if cls is None else next(x for x in tree.body if isinstance(x,ast.ClassDef) and x.name==cls).body
 chosen=[x for x in candidates if isinstance(x,ast.FunctionDef) and x.name in functions]
 assert {x.name for x in chosen}==set(functions)
 assert all(not x.decorator_list for x in chosen)
 exec(compile(ast.Module(body=chosen,type_ignores=[]),str(p),'exec'),env)
 extractions.append(dict(**ident(p),functions=[dict(name=x.name,lines=[x.lineno,x.end_lineno]) for x in chosen],
                         license='Apache-2.0 repository; original files retained only in ignored references'))
extract('models/sampling.py',['log','gumbel_noise','mask_by_random_topk','cosine_schedule'])
extract('training/prompting_utils.py',['create_attention_mask_predict_next','create_attention_mask_for_mmu','create_attention_mask_lvg'])
extract('models/modeling_showo.py',['forward','t2i_generate'],cls='Showo')
checks=[]
def check(name, passed, evidence):
 checks.append(dict(name=name,passed=bool(passed),evidence=evidence))
def matmul(a,b):
 return [[sum(a[i][k]*b[k][j] for k in range(len(b))) for j in range(len(b[0]))] for i in range(len(a))]
report=dict(scope=data['scope'],started_at=datetime.now(timezone.utc).isoformat(),python=platform.python_version(),
            torch=torch.__version__,device='cpu',threads=1,pretrained_model_runs=0,optimizer_calls=0,
            input=ident(INPUT),spec=ident(SPEC),script=ident(Path(__file__).resolve()),
            isolated_sources=extractions,checks=checks)
try:
 a1,a2=map(Q,data['pure_mask_probabilities'])
 def pure(a):return [[1-a,Q(0),a],[Q(0),1-a,a],[Q(0),Q(0),Q(1)]]
 q1,q2=pure(a1),pure(a2);product=matmul(q1,q2)
 cond=[q1[0][i]*q2[i][2]/product[0][2] for i in range(3)]
 masses=[sum(Q(1,2)*q1[x][i]*q2[i][2] for x in [0,1]) for i in range(3)]
 unconditional=[v/sum(masses) for v in masses]
 check('absorbing_process_and_reverse_condition',product[0][0]==Q(2,5)
       and cond==[Q(2,3),0,Q(1,3)] and unconditional==[Q(1,3)]*3,
       dict(two_step_row=list(map(str,product[0])),conditioned_on_A=list(map(str,cond)),
            marginalized_x0=list(map(str,unconditional))))

 mixed=data['mixed_matrix'];K=mixed['K'];alpha,beta=Q(mixed['alpha']),Q(mixed['beta'])
 nu=beta/(K+1);omega=1-alpha-beta
 printed=[[omega+nu,nu,alpha],[nu,omega+nu,alpha],[Q(0),Q(0),Q(1)]]
 uniform=[[1-beta+nu,nu,Q(0)],[nu,1-beta+nu,Q(0)],[Q(0),Q(0),Q(1)]]
 composed=matmul(pure(alpha),uniform)
 check('printed_transition_discrepancy',sum(printed[0])==Q(14,15) and sum(composed[0])==Q(47,50)
       and sum(pure(alpha)[0])==1,dict(eq8_row_sum=str(sum(printed[0])),eq7_product_row_sum=str(sum(composed[0])),
                                    status='Printed mixed replacement formulas not silently repaired; adopted pure mask is valid'))

 logits=(torch.arange(3*7*6,dtype=torch.float64).reshape(3,7,6)/37).requires_grad_()
 labels=torch.tensor([[-100,-100,-100,1,4,-100,2],[-100,2,3,4,-100,-100,5],[-100,-100,-100,-100,1,4,2]])
 wrapper=NS(showo=lambda **kw:{'logits':logits},output_size=6)
 out,l_t,l_l,l_m=env['forward'](wrapper,torch.zeros((3,7),dtype=torch.long),labels=labels,
                              batch_size_t2i=1,batch_size_lm=1,batch_size_mmu=1,max_seq_length=2)
 def reference_loss(row, pairs):
  lp=logits.detach()[row].log_softmax(-1)
  return -sum(lp[pos,target].item() for pos,target in pairs)/len(pairs)
 g=torch.autograd.grad(l_t,logits)[0]
 check('same_position_image_and_shifted_text',abs(l_t.item()-reference_loss(0,[(3,1),(4,4),(6,2)]))<1e-12
       and abs(l_l.item()-reference_loss(1,[(0,2),(1,3),(2,4),(5,5)]))<1e-12
       and abs(l_m.item()-reference_loss(2,[(3,1),(4,4),(5,2)]))<1e-12
       and g[0,3].abs().sum()>0 and g[0,6].abs().sum()>0 and g[0,5].abs().sum()==0,
       dict(loss_t2i=l_t.item(),loss_lm=l_l.item(),loss_mmu=l_m.item(),
            t2i_supervised_positions=[3,4,6],includes_two_boundary_targets=True,
            unmasked_image_gradient_zero=True))

 ids=data['ids']
 def oracle(seq):
  blocks={};start=None
  for i,x in enumerate(seq):
   if x==ids['soi']:assert start is None;start=i
   if x==ids['eoi']:
    assert start is not None
    for j in range(start,i+1):blocks[j]=(start,i)
    start=None
  assert start is None
  return torch.tensor([[j<=i or (i in blocks and blocks[i][0]<=j<=blocks[i][1]) for j in range(len(seq))] for i in range(len(seq))])
 masks={}
 for kind,seq in data['sequences'].items():
  s=torch.tensor([seq]);expected=oracle(seq)
  fn='create_attention_mask_for_mmu' if kind=='mmu' else 'create_attention_mask_predict_next'
  kwargs={'eoi_id':ids['eoi'],'return_inverse_mask':False}
  if kind!='mmu':kwargs.update(pad_id=ids['pad'],soi_id=ids['soi'])
  actual=env[fn](s,**kwargs)[0,0].bool()
  masks[kind]=dict(matches_oracle=torch.equal(actual,expected),differences=(actual!=expected).nonzero().tolist())
 inter=data['sequences']['interleaved']
 lvg=env['create_attention_mask_lvg'](torch.tensor([inter]),pad_id=ids['pad'],soi_id=ids['soi'],eoi_id=ids['eoi'],return_inverse_mask=False)[0,0].bool()
 check('attention_policy_and_entrypoint_scope',masks['t2i']['matches_oracle'] and masks['mmu']['matches_oracle']
       and not masks['interleaved']['matches_oracle'] and torch.equal(lvg,oracle(inter)),
       dict(generic_function_cases=masks,interleaved_lvg_matches=True,
            note='Generic single-image helper overexposes future content if misapplied to interleaved sequence'))

 offset=50295+10;mask_id=58498-1
 check('vocabulary_and_grid_budget',offset+8192==mask_id and [x+offset-offset for x in [0,8191]]==[0,8191],
       dict(offset=offset,image_id_range=[offset,offset+8191],mask_id=mask_id,
            positions_256=(256//16)**2,positions_512=(512//16)**2,tokenizer_assets='not loaded'))
 lc=torch.tensor(data['conditional_probabilities'],dtype=torch.float64).log()
 lu=torch.tensor(data['unconditional_probabilities'],dtype=torch.float64).log()
 probs=[((1+w)*lc-w*lu).softmax(-1).tolist() for w in [0,1]]
 check('guidance_scale_coordinates',abs(probs[0][0]-.8)<1e-12 and abs(probs[1][0]-16/17)<1e-12,
       dict(showo_w0=probs[0],showo_w1=probs[1],equivalence='Janus s = 1 + Show-o w'))

 topk=env['mask_by_random_topk'];nmask=torch.tensor([[1]])
 tie=topk(nmask,torch.tensor([data['tie_probabilities']]),0.,generator=torch.Generator().manual_seed(1))
 unique=topk(nmask,torch.tensor([data['unique_probabilities']]),0.,generator=torch.Generator().manual_seed(1))
 check('remask_ties',tie.sum()==0 and unique.sum()==1,dict(requested_mask_count=1,tie_count=tie.sum().item(),unique_count=unique.sum().item()))

 captured=[]
 def trace_mask(mask_len,prob,temperature,**kwargs):
  result=topk(mask_len,prob,temperature,**kwargs)
  captured.append(dict(temperature=float(temperature),requested=mask_len.tolist(),actual=result.sum(-1).tolist()))
  return result
 env['mask_by_random_topk']=trace_mask
 class SyntheticScorer:
  config=NS(mask_token_id=5)
  calls=0
  def __call__(self,ids,attention_mask=None):
   self.calls+=1
   values=torch.zeros((*ids.shape,6),dtype=torch.float64)
   values[:,:,3]=torch.arange(ids.shape[1],dtype=torch.float64)/5
   values[:,:,4]=-torch.arange(ids.shape[1],dtype=torch.float64)/5
   return values
 cfg=NS(model=NS(showo=NS(num_vq_tokens=4,num_new_special_tokens=1,llm_vocab_size=2)),
        dataset=NS(preprocessing=NS(max_seq_length=2)))
 sequences=[]
 for steps in [4,1]:
  work=torch.tensor([[0,1,2,0,3,5,5,5,2]])
  fake=SyntheticScorer();start=len(captured)
  result=env['t2i_generate'](fake,input_ids=work,timesteps=steps,temperature=1.,
           generator=torch.Generator().manual_seed(data['small_sampler_seed']),config=cfg)
  sequences.append(dict(steps=steps,result=result.tolist(),mutated_work_image=work[:,4:8].tolist(),
                        calls=fake.calls,trace=captured[start:]))
 check('sampler_return_and_temperature',all(s['result'][0][0]==0 and all(0<=x<2 for x in s['result'][0]) for s in sequences)
       and [v['temperature'] for v in sequences[0]['trace']]==[.75,.375,.09375,0.]
       and all(s['calls']==s['steps'] for s in sequences),
       dict(runs=sequences,scorer='fixed synthetic logits, no learned parameters or weights'))

 stats=data['paper_geneval'];delta=Q(stats['showo'])-Q(stats['ldm']);mean=sum(map(Q,stats['categories']))/6
 check('paper_numbers',delta==Q(31,100) and delta!=Q(stats['printed_improvement'])
       and Q(1024,50)==Q(512,25),dict(delta=str(delta),printed_delta=stats['printed_improvement'],
       rounded_category_mean=float(mean),sampling_round_ratio=1024/50,wall_time_speedup='not measured'))
 report.update(passed=all(c['passed'] for c in checks),finished_at=datetime.now(timezone.utc).isoformat())
except Exception as error:
 report.update(passed=False,error=repr(error));raise
finally:
 OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 print(json.dumps(dict(passed=report.get('passed',False),groups=len(checks),failed=[c['name'] for c in checks if not c['passed']])))
assert report['passed']
