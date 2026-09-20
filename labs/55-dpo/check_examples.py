"""Behavior and invalid-input checks; the full 840-coordinate check is in the formal run/validator."""
import argparse
import copy
import json
import math
from pathlib import Path

import torch
import dpo
import oracle


def reject(call):
    try:call()
    except (ValueError,KeyError):return
    raise AssertionError("Expected a rejected input.")


def run():
    checks=[]
    f=dpo.read_fixture();ids,labels=dpo.batch(f)
    assert ids.shape==labels.shape==(8,8) and sum(f["effective_response_tokens"])==30
    checks.append("four pairs / eight complete sequences / 30 shifted response targets")
    prior_rng=torch.get_rng_state().clone();prior_dtype=torch.get_default_dtype()
    policy,reference=dpo.build_initial(f)
    assert torch.equal(prior_rng,torch.get_rng_state()) and torch.get_default_dtype()==prior_dtype
    assert sum(p.numel() for p in policy.parameters())==840 and len(list(policy.parameters()))==17
    assert dpo.state_hash(policy)==dpo.state_hash(reference)
    assert all(p.data_ptr()!=q.data_ptr() for p,q in zip(policy.parameters(),reference.parameters()))
    checks.append("840 parameters / 17 tensors / independent identical models / construction RNG restored")
    before=dpo.observation(policy,reference,ids,labels,.5)
    assert before["margins"]==[0.]*4 and abs(before["loss"]-math.log(2))<1e-15
    initial=dpo.lists(policy);dpo.perturb(policy)
    changed=[name for name,value in dpo.lists(policy).items() if value!=initial[name]]
    assert changed==["head.weight"]
    assert max(abs(m) for m in dpo.observation(policy,reference,ids,labels,.5)["margins"])>1e-8
    checks.append("zero-margin baseline and fixed nonzero head-only diagnostic perturbation")
    for key in ("input_ids","labels_unshifted"):
        bad=copy.deepcopy(f);bad[key][0][2]=float(bad[key][0][2]);reject(lambda:dpo.validate_fixture(bad))
    bad=copy.deepcopy(f);bad["pairs"][0]["prompt"]="practice";reject(lambda:dpo.validate_fixture(bad))
    bad=copy.deepcopy(f);bad["input_ids"][0][3]=0;reject(lambda:dpo.validate_fixture(bad))
    bad=copy.deepcopy(f);bad["responses"]["okay"]=[9,8];reject(lambda:dpo.validate_fixture(bad))
    bad=copy.deepcopy(f);bad["responses"]["okay"]=[9,2,2];reject(lambda:dpo.validate_fixture(bad))
    bad=copy.deepcopy(f);bad["responses"]["okay"]=[9]*7+[2];reject(lambda:dpo.validate_fixture(bad))
    checks.append("float IDs/labels, cross-prompt mismatch, internal PAD, missing/duplicate EOS and over-context rejected")
    logits=policy(ids).detach()
    for invalid in (labels.double(),labels[:,:-1],torch.full_like(labels,-100)):
        reject(lambda:dpo.sequence_logps(logits,invalid))
    invalid=labels.clone();invalid[0,2]=10;reject(lambda:dpo.sequence_logps(logits,invalid))
    invalid=logits.clone();invalid[0,0,0]=float("nan");reject(lambda:dpo.sequence_logps(invalid,labels))
    checks.append("loss label dtype/shape/range, empty target sets and nonfinite logits rejected")
    for beta in (0.,-1.,float("nan"),float("inf")):
        reject(lambda:dpo.preference_loss(torch.zeros(8),torch.zeros(8),beta))
    reject(lambda:dpo.preference_loss(torch.zeros(7),torch.zeros(7),.5))
    reject(lambda:dpo.preference_loss(torch.zeros(8),torch.zeros(4),.5))
    checks.append("beta, matching halves and even nonempty pair batch validated")
    for chosen,rejected,expected in ((-1.,-2001.,0.),(-2001.,-1.,1000.)):
        scores=torch.tensor([chosen,rejected],dtype=torch.float64,requires_grad=True)
        loss,_=dpo.preference_loss(scores,torch.tensor([-2.,-2.],dtype=torch.float64),.5)
        loss.backward();assert torch.isfinite(loss) and bool(torch.isfinite(scores.grad).all())
        assert abs(loss.item()-expected)<1e-12
    checks.append("stable ±1000 margins and finite gradients, without clipped probabilities")
    dependency=dpo.inspect_dependencies(policy,reference,f)
    assert dependency["right_pad_change_effective_logits_error"]==0
    assert dependency["cropped_sequence_raw_logits_error"]<2e-10
    assert all(dependency[k]==0 for k in ("future_change_prefix_error","future_change_other_sequences_error","future_hidden_gradient_max","other_sample_hidden_gradient_max"))
    checks.append("right PAD and crop equivalence / future intervention and hidden gradient forbidden paths")
    loss,*_=dpo.evaluate(policy,reference,ids,labels,.5);loss.backward()
    assert policy.token_embedding.weight.grad[0].count_nonzero()==0
    assert policy.token_embedding.weight.grad[3].norm()>0
    assert policy.head.weight.grad[0].norm()>0
    assert all(p.grad is None and not p.requires_grad for p in reference.parameters())
    checks.append("prompt receives context gradient; input PAD zero differs from output PAD class; reference frozen")
    opt=dpo.optimizer(policy,f);snapshot=dpo.checkpoint(policy,reference,opt,f,0)
    altered=copy.deepcopy(f);altered["labels_unshifted"][0][2]=9
    assert dpo.identity(f)!=dpo.identity(altered)
    reject(lambda:dpo.restore(snapshot,altered))
    altered=copy.deepcopy(f);altered["pairs"]=list(reversed(altered["pairs"]));reject(lambda:dpo.restore(snapshot,altered))
    altered=copy.deepcopy(f);altered["loss"]["beta"]=.4;reject(lambda:dpo.restore(snapshot,altered))
    altered=copy.deepcopy(f);altered["vocabulary"][3],altered["vocabulary"][4]=altered["vocabulary"][4],altered["vocabulary"][3];reject(lambda:dpo.restore(snapshot,altered))
    checks.append("checkpoint identity rejects changed in-memory labels, pair order, beta and same-size vocabulary")
    copied=copy.deepcopy(f);identity=dpo.identity(copied);copied["loss"]["beta"]=99
    assert identity["loss"]["beta"]==.5
    bad=copy.deepcopy(snapshot);bad["reference"]["head.weight"][0,0]+=1;reject(lambda:dpo.restore(bad,f))
    bad=copy.deepcopy(snapshot);bad["optimizer"]["param_groups"][0]["momentum"]=.5;reject(lambda:dpo.restore(bad,f))
    for value in (True,2,-1,0.0):
        bad=copy.deepcopy(snapshot);bad["step"]=value;reject(lambda:dpo.restore(bad,f))
    checks.append("immutable identity snapshot / reference fingerprint / full SGD groups / integer step checks")
    recovered,ref2,opt2,current=dpo.restore(snapshot,f)
    training_rng=torch.get_rng_state().clone();dpo.advance(recovered,ref2,opt2,f,current)
    assert torch.equal(training_rng,torch.get_rng_state())
    step1=dpo.checkpoint(recovered,ref2,opt2,f,1)
    again,ref3,opt3,current=dpo.restore(step1,f);old=dpo.state_hash(again)
    dpo.advance(again,ref3,opt3,f,current);assert old==dpo.state_hash(again)
    checks.append("actual one step consumes no training RNG / restored step1 is not updated twice")
    scalar=oracle.finite_examples(f)
    assert scalar["gibbs"]["optimal_policy"]==[.25,.25,.5]
    assert abs(scalar["gibbs"]["bt_last_over_first"]-2/3)<1e-15
    assert scalar["length_mean"]["sum_margin"]>0>scalar["length_mean"]["mean_margin"]
    decline=scalar["chosen_decline"]
    assert decline["probabilities_after"][0]<decline["probabilities_before"][0] and decline["loss_after"]<decline["loss_before"]
    checks.append("finite Gibbs/BT identity, legal length-mean counterexample, actual scalar chosen-decline update")
    return {"checks":checks,"count":len(checks),"scope":"CPU behavior/invalid inputs. Full 840 scalar parameter differences and disk replay are independently covered by verify_saved.py."}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--output",type=Path);args=parser.parse_args()
    result=run();payload=json.dumps(result,ensure_ascii=False,indent=2)+"\n"
    if args.output:
        with args.output.open("x",encoding="utf-8",newline="\n") as handle:handle.write(payload)
    print(payload,end="")
