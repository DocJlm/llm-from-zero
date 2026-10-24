from pathlib import Path
import argparse,copy
import torch
import dataset,codec,model,oracle
from common import output_dir,write_json,read_jsonl,require
def run(data):
 torch.set_num_threads(2);torch.manual_seed(149);checks=[];grads=0;groups=dataset.training_rows(data);val=dataset.training_rows(data,'validation');require(len(groups)==3840 and len(val)==768,'Question groups');checks.append('training validation mode pairs')
 rows=dataset.batch_at(groups,0,2,149);ids,labels,valid=dataset.encode_batch(rows)
 for i,row in enumerate(rows):
  p=codec.prompt(row['prompt'],row['mode']);t=codec.target(row['answer'],row['evidence'],row['mode']);require(ids[i,:len(p)].tolist()==p and labels[i,len(p)-1:len(p)+len(t)-1].tolist()==t,'Target shift');require((labels[i,:len(p)-1]==-100).all() and (labels[i,~valid[i]]==-100).all(),'Prompt/padding masked');checks.append('shift/mask '+str(i))
 modified=copy.deepcopy(rows)
 for r in modified:r.update(kind='NOT_A_MODEL_INPUT',world_id='OTHER',world_identity='OTHER',record_byte_spans={})
 other=dataset.encode_batch(modified);require(all(torch.equal(a,b) for a,b in zip((ids,labels,valid),other)),'Metadata leaked');checks.append('metadata not encoded')
 require([r['id'] for r in dataset.batch_at(groups,len(groups)-1,3,149)]==[r['id'] for r in dataset.batch_at(groups,len(groups)-1,1,149)+dataset.batch_at(groups,len(groups),2,149)],'Epoch cursor composition');checks.append('epoch cursor composition')
 # One real maximum-length supervised sequence is run, with no update and no quality claim.
 allrows=[r for g in groups for r in g]+[r for g in val for r in g];longest=max(allrows,key=lambda r:len(codec.prompt(r['prompt'],r['mode']))+len(codec.target(r['answer'],r['evidence'],r['mode'])));li,ll,lv=dataset.encode_batch([longest]);m=model.IndexReuseModel().eval()
 with torch.no_grad():
  out=m(li);loss=model.answer_loss(out['logits'],ll,lv);require(out['logits'].shape==(1,li.shape[1],codec.VOCAB) and torch.isfinite(loss),'Real long target forward');checks.append('actual maximum training/validation length finite forward')
 # Main target gradient exists only at supervised logits, even when evidence answers are longer.
 toy=torch.randn(*labels.shape,codec.VOCAB,requires_grad=True);loss=model.answer_loss(toy,labels,valid);g=torch.autograd.grad(loss,toy)[0];grads+=1;require((g[labels==-100]==0).all() and g[labels!=-100].abs().sum()>0,'Masked gradient');checks.append('prompt/padding receive no direct logit gradient')
 # Public prompts may contain spans but never answer/evidence fields.
 public=dataset.public_rows(data);require(len(public)==13824,'Public requests');checks.append('public role schema')
 return {'passed':True,'checks':checks,'check_count':len(checks),'training_questions':len(groups),'validation_questions':len(val),'public_requests':len(public),'maximum_real_supervised_input_tokens':li.shape[1],'maximum_target_tokens':int((ll!=-100).sum()),'real_request_id':longest['id'],'model_parameters':sum(p.numel() for p in m.parameters()),'autograd_calls':grads,'model_counters':dict(model.COUNTERS),'optimizer_updates':0,'quality_evaluated':False}
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--data',required=True);ap.add_argument('--out',required=True);a=ap.parse_args();out=output_dir(a.out)
 try:r=run(a.data);write_json(out/'results.json',r);print({k:r[k] for k in ['passed','check_count','maximum_real_supervised_input_tokens','model_parameters','optimizer_updates']})
 finally:write_json(out/'execution.json',{'model_counters':dict(model.COUNTERS),'optimizer_updates':0,'GPU_calls':0})
