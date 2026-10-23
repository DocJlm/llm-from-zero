"""CISPO-style token objective. Exact reward is offline training-only."""
import torch
import codec
from model import sample,collate
from runtime import require
def advantages(scores,threshold=.02):
 require(scores.ndim==2 and scores.shape[1]==4,'Each problem must retain all four samples');require(torch.isfinite(scores).all() and (scores>=0).all() and (scores<=1).all(),'Invalid normalized rewards')
 std=scores.std(-1,correction=0);keep=std>=threshold;return (scores-scores.mean(-1,keepdim=True))/(std[:,None]+1e-6),keep,std
def clipped_objective(new_logp,old_logp,advantage):
 ratio=torch.exp(new_logp-old_logp);weights=ratio.clamp(.8,1.2).detach();return -(weights*advantage*new_logp).sum()
def token_logprobs(model,prefix,tokens):
 # Exact replay of the generation context for each predicted token, including masks.
 history=list(prefix);contexts=[]
 for token in tokens:contexts.append(history[-256:]);history.append(token)
 logits=[];device=next(model.parameters()).device
 for i in range(0,len(contexts),16):
  rows=contexts[i:i+16];n=max(map(len,rows));x=torch.zeros(len(rows),n,dtype=torch.long,device=device)
  for j,row in enumerate(rows):x[j,:len(row)]=torch.tensor(row,device=device)
  y=model(x);selected=y[torch.arange(len(rows),device=device),torch.tensor([len(r)-1 for r in rows],device=device)].float();selected[:,[codec.PAD,codec.BOS,codec.ANSWER]]=-float('inf');logits.append(selected.log_softmax(-1))
 allp=torch.cat(logits);return allp.gather(1,torch.tensor(tokens,device=device)[:,None]).squeeze(1)
def rollout(model,problems,seed,max_tokens):
 from kernel import verify
 device=next(model.parameters()).device;generator=torch.Generator(device=device).manual_seed(seed);groups=[]
 for p in problems:
  prefix=codec.prompt('G',p);entries=[]
  for _ in range(4):
   raw=sample(model,prefix,max_tokens,generator=generator)
   try:cert=codec.decode_response(raw['tokens'],'G');parse_error=None
   except (ValueError,UnicodeError) as e:cert={'unparsed_token_ids':raw['tokens']};parse_error=str(e)
   truth=verify(p,cert);entries.append({'raw':raw,'truth':truth,'reward':float(truth['accepted']),'parse_error':parse_error})
  groups.append({'problem_id':p['id'],'prefix':prefix,'samples':entries})
 rewards=torch.tensor([[x['reward'] for x in g['samples']] for g in groups],device=device);adv,keep,std=advantages(rewards)
 for i,g in enumerate(groups):g.update(advantages=adv[i].tolist(),keep=bool(keep[i]),population_std=float(std[i]))
 return groups
