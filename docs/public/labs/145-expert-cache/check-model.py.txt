import argparse,torch,copy
from common import new_dir,write_json
from model import Model,DEFAULT,Experts,loss_parts,collate
from training import optimizer_for
from generation import sampling_logits
from estimate import parameters,CONFIG
import codec
def run():
 torch.set_num_threads(1);torch.manual_seed(145);base=Model();assert sum(p.numel() for p in base.parameters())==parameters(CONFIG)==550880
 c={**DEFAULT,'width':32,'ffn':64,'mode':'recycle','window':4,'capacity':1};m=Model(c);rows=[{'prompt':'abc','answer':'7'}];x,y,mask=collate(rows,'cpu');gradients=[];losses=[]
 for coefficient in [0.,.03]:
  m.zero_grad(set_to_none=True);out=m(x,mask,['aux-check']);loss,ce,n=loss_parts(out,y,coefficient);loss.backward();gradients.append(m.layers[0].experts.router.weight.grad.detach().clone());losses.append({'coefficient':coefficient,'total':float(loss.detach()),'CE':float(ce.detach()),'aux':float(out['aux'].detach()),'targets':n})
 assert not torch.equal(gradients[0],gradients[1]) and losses[0]['CE']==losses[1]['CE'];assert abs(losses[1]['total']-(losses[1]['CE']+.03*losses[1]['aux']))<1e-6
 # Future embeddings have exactly zero derivative into an earlier output.
 captured=[]
 def retain(_m,_a,out):out.retain_grad();captured.append(out)
 hook=m.embed.register_forward_hook(retain);m.zero_grad(set_to_none=True);ids=torch.tensor([[1,2,10,11,12,13,14,15]]);out=m(ids,route_keys=['causal-gradient']);out['logits'][0,3,7].backward();hook.remove();assert captured[0].grad[:,4:].eq(0).all()
 # Give each expert one explicitly selected token; both shared and each expert receive gradients.
 e=Experts({**c,'mode':'dropless'},0)
 with torch.no_grad():e.router.weight.zero_();e.router.weight[:4,:4]=torch.eye(4)*5
 inp=torch.zeros(1,4,32);inp[0,:,:4]=torch.eye(4);result,aux,states,metrics=e(inp,torch.ones(1,4,dtype=torch.bool),['coverage'],None);result.square().sum().backward();active=[float(q.down.weight.grad.abs().sum()) for q in e.specialized];assert all(v>0 for v in active) and float(e.shared.down.weight.grad.abs().sum())>0
 opt=optimizer_for(base,3e-4,.31);groups=[{'name':g['group_name'],'parameters':sum(p.numel() for p in g['params']),'lr':g['lr']} for g in opt.param_groups];assert sum(g['parameters'] for g in groups)==550880 and groups[1]['lr']==3e-4*.31
 values=torch.arange(codec.VOCAB,dtype=torch.float32);values[codec.EOS]=1000;before=values.clone();masked=sampling_logits(values);assert torch.equal(values,before) and int(masked.argmax())==codec.EOS and torch.isneginf(masked[:4]).all()
 negatives=0
 for labels in [torch.full_like(y,-100)]:
  try:loss_parts(out,labels,.03);raise AssertionError('Zero targets accepted')
  except ValueError:negatives+=1
 return {'passed':True,'default_parameters':550880,'parameter_formula_matches':True,'auxiliary_loss_checks':losses,'aux_changes_router_gradient':True,'future_embedding_gradient_exact_zero':True,'all_specialist_gradient_L1':active,'parameter_groups':groups,'EOS_allowed_source_logits_unchanged':True,'negative_cases':negatives,'root_model_forward_calls':3,'backward_calls':4,'direct_expert_calls':1,'optimizer_updates':0}
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args();out=new_dir(a.out);r=run();write_json(out/'results.json',r);print(r)
if __name__=='__main__':main()
