"""Save genuine deterministic CPU observations; output must not exist."""
from pathlib import Path
import argparse
import hashlib
import json
import platform
import torch
from mechanisms import (VOCAB,dialogue_batch,TinyCausalNet,masked_nll,
                        reward_pair_loss,preference_loss,shared_scalar_update,ghost_attention_example)
from oracles import causal_logits,token_loss,preference


def observations():
    torch.set_num_threads(1)
    ids,targets,masks=dialogue_batch()
    net=TinyCausalNet()
    logits=net(ids)
    logits.retain_grad()
    loss,values=masked_nll(logits,targets,masks['assistant'])
    direct=causal_logits(ids.tolist(),net.embedding.weight.detach().tolist(),net.output.weight.detach().tolist())
    oracle=token_loss(direct,targets.tolist(),masks['assistant'].tolist())
    per_sample=[values[b][masks['assistant'][b]].mean().item() for b in range(2)]
    loss.backward()
    selected=masks['assistant']
    masked_direct=logits.grad[~selected].abs().max().item()
    prompt_gradient=net.embedding.weight.grad[3].tolist()  # 说短句 appears once, only as input.
    before=loss.item()
    with torch.no_grad():
        for param in net.parameters():param.add_(param.grad,alpha=-.3)
    after=masked_nll(net(ids),targets,masks['assistant'])[0].item()
    reward=[]
    for margin in [0.,.5,1.]:
        d=torch.tensor(.8,dtype=torch.float64,requires_grad=True)
        rloss=reward_pair_loss(d,torch.tensor(0.),margin)
        rloss.backward()
        reward.append({'margin':margin,'score_gap':.8,'loss':rloss.item(),'gap_gradient':d.grad.item()})
    reference=torch.tensor([[.2,-.1,.4],[.3,.1,-.2],[-.4,.2,.1]],dtype=torch.float64)
    policy=reference.clone().requires_grad_()
    combined,_,_=preference_loss(policy,reference)
    combined.backward()
    policy_after=policy.detach()-.5*policy.grad
    perturbed=reference.clone();perturbed[1,0]+=3
    data={
        'scope':'Original dialogue and CPU arithmetic, not Llama outputs or a reproduced full training run.',
        'environment':{'python':platform.python_version(),'torch':torch.__version__,'dtype':'float64','seed':'formula initialization; no random samples'},
        'vocabulary':VOCAB,'inputs':ids.tolist(),'targets':targets.tolist(),
        'masks':{k:v.tolist() for k,v in masks.items()},
        'supervision':{'valid_assistant_tokens':int(selected.sum()),'valid_last_assistant_tokens':int(masks['last_assistant'].sum()),
                       'valid_all_targets':int(masks['all_nonpad'].sum()),'token_weighted_nll':before,
                       'scalar_oracle_nll':oracle,'logits_oracle_max_error':(logits.detach()-torch.tensor(direct,dtype=torch.float64)).abs().max().item(),
                       'mean_of_sample_means':sum(per_sample)/2,'padding_diluted_nll':(values.detach()*selected).mean().item(),
                       'masked_direct_logit_gradient_max':masked_direct,'prompt_embedding_gradient':prompt_gradient,
                       'step_size':.3,'after_one_shared_network_update_nll':after},
        'reward_margin':reward,
        'ghost_attention_format':ghost_attention_example(),
        'preference':{'reference_logits':reference.tolist(),'initial_policy_logits':policy.detach().tolist(),
                      'beta':.1,'alpha':.2,'step_size':.5,'initial_loss':combined.item(),
                      'scalar_oracle_loss':preference(policy.detach().tolist(),reference.tolist()),
                      'after_logits':policy_after.tolist(),'after_loss':preference_loss(policy_after,reference)[0].item(),
                      'format_target_gradient_max':policy.grad[1:].abs().max().item(),
                      'original_masked_loss':preference_loss(reference,reference,alpha=0)[0].item(),
                      'perturbed_masked_loss':preference_loss(perturbed,reference,alpha=0)[0].item(),
                      'perturbed_unmasked_loss':preference_loss(perturbed,reference,alpha=0,include_format=True)[0].item()},
        'shared_scalar_counterexample':[shared_scalar_update(0),shared_scalar_update(.2)],
        'rejection_sampling':{'question':'8 + 7 = ?','candidate_answers':[14,15,16],
                              'constructed_reward_scores':[.9,.7,.6],'selected_answer':14,
                              'independent_arithmetic_answer':8+7,'selected_is_correct':False},
    }
    return data


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists():raise FileExistsError(f'Output already exists: {args.output}')
    result=observations()
    folder=Path(__file__).resolve().parent
    result['code_sha256']={p.name:hashlib.sha256(p.read_bytes()).hexdigest()
                           for p in [folder/'run_lab.py',folder/'mechanisms.py',folder/'oracles.py']}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with args.output.open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2)
    print(json.dumps(result['supervision'],ensure_ascii=False,indent=2))


if __name__=='__main__':main()
