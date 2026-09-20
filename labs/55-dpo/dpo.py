"""One deterministic DPO step on an original 840-parameter CPU causal model.

Default prints a report without writing files. --output requires a new directory.
No downloads, generation, external trainer, GPU, or quality evaluation is used.
"""
from __future__ import annotations
import argparse
import copy
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import platform
import sys

import torch
from torch.nn import functional as F
import oracle

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
FORMAT="lab55-dpo-one-step-v1"


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def read_fixture():
    f=json.loads((HERE/"fixture.json").read_text(encoding="utf-8"))
    validate_fixture(f)
    return f


def validate_fixture(f):
    vocab=f["vocabulary"];context=f["model"]["context"]
    if len(vocab)!=10 or len(set(vocab))!=10:raise ValueError("Need the ten unique declared token pieces.")
    if vocab[:3]!=["<pad>","<bos>","<eos>"]:raise ValueError("PAD/BOS/EOS identity changed.")
    rows=[];labels=[];counts=[]
    if len(f["pairs"])!=4 or len({p["id"] for p in f["pairs"]})!=4:raise ValueError("Need four distinct pair identities.")
    for role in ("chosen","rejected"):
        for pair in f["pairs"]:
            prompt=f["prompts"][pair["prompt"]];response=f["responses"][pair[role]]
            if not prompt or prompt[0]!=1 or any(t in [0,2] for t in prompt):raise ValueError("Prompt must begin BOS and contain no PAD/EOS.")
            if not response or response[-1]!=2 or response.count(2)!=1 or any(t in [0,1] for t in response):raise ValueError("Response needs exactly one final EOS and no PAD/BOS.")
            if any(type(t) is not int or not 0<=t<len(vocab) for t in prompt+response):raise ValueError("Token IDs must be integers in the declared vocabulary.")
            if len(prompt)+len(response)>context:raise ValueError("No truncation: prompt plus response exceeds context.")
            padding=context-len(prompt)-len(response)
            rows.append(prompt+response+[0]*padding)
            labels.append([-100]*len(prompt)+response+[-100]*padding)
            counts.append(len(response))
    if any(type(t) is not int for matrix in (f["input_ids"],f["labels_unshifted"]) for row in matrix for t in row):raise ValueError("Hand-listed IDs and labels must be integers, not floats or booleans.")
    if rows!=f["input_ids"] or labels!=f["labels_unshifted"]:raise ValueError("Hand-listed IDs/labels disagree with the same-prompt pair construction; only right PAD is allowed.")
    if counts!=f["effective_response_tokens"] or sum(counts)!=30:raise ValueError("The frozen protocol has 30 response targets and four pairs.")
    if f["main_update"]["updates"]!=1 or f["loss"]["response_reduction"]!="sum":raise ValueError("This lab is a single-step sequence-sum DPO protocol.")


def load_decoder():
    source=ROOT/"labs/28-transformer-block/decoder.py"
    expected=json.loads((HERE/"sources.json").read_text(encoding="utf-8"))["source_files"][0]
    if sha(source)!=expected["sha256"]:raise ValueError("The declared Lab28 source hash changed.")
    name="_lab55_frozen_decoder"
    if name not in sys.modules:
        spec=importlib.util.spec_from_file_location(name,source)
        module=importlib.util.module_from_spec(spec);sys.modules[name]=module
        spec.loader.exec_module(module)
    return sys.modules[name]


def build_initial(f):
    module=load_decoder()
    keys=("vocab_size","context","width","heads","hidden","layers","eps","tie_weights")
    config=module.Config(**{k:f["model"][k] for k in keys})
    torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
    prior_dtype=torch.get_default_dtype()
    try:
        torch.set_default_dtype(torch.float32)
        with torch.random.fork_rng(devices=[]):
            torch.manual_seed(f["model"]["seed"])
            policy=module.TinyDecoder(config)
    finally:torch.set_default_dtype(prior_dtype)
    reference=copy.deepcopy(policy).requires_grad_(False).eval()
    return policy.eval(),reference


def lists(model):return {name:p.detach().cpu().tolist() for name,p in model.named_parameters()}


def state_hash(model):
    data={"dtype":"float64", "parameters":lists(model)}
    return hashlib.sha256(json.dumps(data,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()


def perturb(policy):
    delta=torch.tensor([[((i+3*j)%7-3)/64 for j in range(8)] for i in range(10)],dtype=torch.float64)
    with torch.no_grad():policy.head.weight.add_(delta)


def batch(f):return torch.tensor(f["input_ids"],dtype=torch.long),torch.tensor(f["labels_unshifted"],dtype=torch.long)


def sequence_logps(logits,labels,reduction="sum"):
    if logits.ndim!=3 or labels.shape!=logits.shape[:-1] or labels.dtype!=torch.long:raise ValueError("Need logits [B,T,V] and long labels [B,T].")
    if logits.shape[0]==0 or logits.shape[1]<2 or logits.shape[2]==0:raise ValueError("Nonempty B/V and T>=2 required.")
    if reduction not in {"sum","mean"}:raise ValueError("Unknown response reduction.")
    if not bool(torch.isfinite(logits).all()):raise ValueError("All logits must be finite.")
    targets=labels[:,1:];mask=targets!=-100
    if bool(((targets[mask]<0)|(targets[mask]>=logits.shape[-1])).any()):raise ValueError("Target outside vocabulary.")
    counts=mask.sum(-1)
    if bool((counts==0).any()):raise ValueError("Every response needs a nonempty shifted target set.")
    gather_targets=targets.masked_fill(~mask,0)
    terms=logits[:,:-1].log_softmax(-1).gather(-1,gather_targets.unsqueeze(-1)).squeeze(-1)
    sums=terms.masked_fill(~mask,0).sum(-1)
    return (sums/counts if reduction=="mean" else sums),counts


def preference_loss(policy_scores,reference_scores,beta,reference_free=False):
    if not math.isfinite(beta) or beta<=0:raise ValueError("beta must be finite and positive.")
    if policy_scores.ndim!=1 or reference_scores.shape!=policy_scores.shape or policy_scores.numel()==0 or policy_scores.numel()%2:raise ValueError("Scores must contain matching chosen/rejected halves.")
    if not bool(torch.isfinite(policy_scores).all() and torch.isfinite(reference_scores).all()):raise ValueError("Sequence scores must be finite.")
    n=policy_scores.numel()//2
    policy_odds=policy_scores[:n]-policy_scores[n:]
    reference_odds=reference_scores[:n]-reference_scores[n:]
    margins=beta*(policy_odds-(0 if reference_free else reference_odds))
    losses=-F.logsigmoid(margins)
    return losses.mean(),{"margins":margins,"pair_losses":losses,"policy_log_odds":policy_odds,"reference_log_odds":reference_odds}


def evaluate(policy,reference,ids,labels,beta,reduction="sum",reference_free=False):
    logits=policy(ids)
    scores,counts=sequence_logps(logits,labels,reduction)
    with torch.no_grad():ref_scores,_=sequence_logps(reference(ids),labels,reduction)
    loss,parts=preference_loss(scores,ref_scores,beta,reference_free)
    return loss,logits,scores,ref_scores,counts,parts


def observation(policy,reference,ids,labels,beta,reduction="sum",reference_free=False):
    with torch.no_grad():
        loss,logits,scores,ref,counts,parts=evaluate(policy,reference,ids,labels,beta,reduction,reference_free)
    return {"loss":loss.item(),"logits":logits.tolist(),"policy_logps":scores.tolist(),"reference_logps":ref.tolist(),
            "counts":counts.tolist(),**{k:v.tolist() for k,v in parts.items()}}


def gradients(model):
    return {name:(p.grad.detach().clone() if p.grad is not None else torch.zeros_like(p)) for name,p in model.named_parameters()}


def grad_norm(values):return math.sqrt(math.fsum(v.square().sum().item() for v in values.values()))


def max_state_difference(left,right):return max((left[k]-right[k]).abs().max().item() for k in left)


def optimizer(policy,f):return torch.optim.SGD(policy.parameters(),lr=f["main_update"]["learning_rate"],momentum=0,weight_decay=0)


def identity(f):
    names=[HERE/"fixture.json",HERE/"sources.json",HERE/"dpo.py",HERE/"oracle.py",ROOT/"labs/28-transformer-block/decoder.py"]
    result={"format":FORMAT,"fixture_sha256":sha(HERE/"fixture.json"),"vocabulary":f["vocabulary"],
            "configuration_sha256":hashlib.sha256(json.dumps(f,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest(),
            "loss":f["loss"],"model":f["model"],"main_update":f["main_update"],
            "runtime":{"python":platform.python_version(),"torch":str(torch.__version__),"dtype":"float64","device":"cpu"},
            "sources":{p.relative_to(ROOT).as_posix():sha(p) for p in names}}
    return copy.deepcopy(result)


def checkpoint(policy,reference,opt,f,step):
    if type(step) is not int or step not in (0,1):raise ValueError("Checkpoint step must be 0 or 1.")
    return {"identity":identity(f),"step":step,"policy":copy.deepcopy(policy.state_dict()),
            "reference":copy.deepcopy(reference.state_dict()),"optimizer":copy.deepcopy(opt.state_dict()),
            "reference_hash":state_hash(reference),"sampling":False,"training_rng_consumed":False}


def restore(record,f):
    if record.get("identity")!=identity(f):raise ValueError("Checkpoint identity differs: source, vocabulary, pairs, precision, loss or update config.")
    if type(record.get("step")) is not int or record["step"] not in (0,1):raise ValueError("This protocol has only steps 0 and 1.")
    policy,reference=build_initial(f)
    policy.load_state_dict(record["policy"]);reference.load_state_dict(record["reference"])
    if state_hash(reference)!=record["reference_hash"]:raise ValueError("Reference fingerprint does not match its saved state.")
    opt=optimizer(policy,f)
    if record["optimizer"]!=opt.state_dict():raise ValueError("Unexpected SGD state or parameter groups for this no-momentum one-step protocol.")
    opt.load_state_dict(record["optimizer"])
    return policy,reference,opt,record["step"]


def advance(policy,reference,opt,f,step,target_step=1):
    if type(step) is not int or step not in (0,1) or type(target_step) is not int or target_step!=1:raise ValueError("Only restore-to-step-1 is supported.")
    if step==1:return 1
    ids,labels=batch(f)
    policy.train();reference.eval();opt.zero_grad(set_to_none=True)
    loss,*_=evaluate(policy,reference,ids,labels,f["loss"]["beta"])
    if not bool(torch.isfinite(loss)):raise ValueError("Nonfinite loss rejected before step.")
    loss.backward()
    if any(p.grad is not None and not bool(torch.isfinite(p.grad).all()) for p in policy.parameters()):raise ValueError("Nonfinite gradient rejected before step.")
    opt.step();policy.eval()
    return 1


def inspect_dependencies(policy,reference,f):
    ids,labels=batch(f);beta=f["loss"]["beta"]
    baseline=observation(policy,reference,ids,labels,beta)
    changed=ids.clone();changed[ids==0]=9
    with torch.no_grad():changed_logits=policy(changed)
    original=torch.tensor(baseline["logits"],dtype=torch.float64)
    valid=labels[:,1:]!=-100
    pad_error=(changed_logits[:,:-1][valid]-original[:,:-1][valid]).abs().max().item()
    crop_error=0.
    for b,row in enumerate(ids):
        length=int((row!=0).sum())
        with torch.no_grad():single=policy(row[:length].unsqueeze(0))
        crop_error=max(crop_error,(single[0]-original[b,:length]).abs().max().item())
    changed=ids.clone();changed[0,3]=9
    with torch.no_grad():future=policy(changed)
    prefix_error=(future[0,:3]-original[0,:3]).abs().max().item()
    others_error=(future[1:]-original[1:]).abs().max().item()
    hidden=policy.embed(ids).detach().requires_grad_()
    hidden_grad,=torch.autograd.grad(policy.forward_hidden(hidden)[0,2,4],hidden)
    return {"right_pad_change_effective_logits_error":pad_error,"cropped_sequence_raw_logits_error":crop_error,
            "future_change_prefix_error":prefix_error,"future_change_other_sequences_error":others_error,
            "future_hidden_gradient_max":hidden_grad[0,3:].abs().max().item(),"other_sample_hidden_gradient_max":hidden_grad[1:].abs().max().item(),
            "scope":"Right padding only. Lab28 has a causal mask but no padding attention mask."}


def microbatch_comparison(policy,reference,f,full_grads,full_after):
    ids,labels=batch(f);beta=f["loss"]["beta"]
    result={}
    for name,correct in (("pair_weighted",True),("incorrect_equal_microbatch",False)):
        model=copy.deepcopy(policy);opt=optimizer(model,f);opt.zero_grad(set_to_none=True)
        accumulated_loss=0.
        for indices in f["microbatch_pair_indices"]:
            selected=indices+[i+4 for i in indices]
            loss,*_=evaluate(model,reference,ids[selected],labels[selected],beta)
            weight=len(indices)/4 if correct else .5
            (loss*weight).backward();accumulated_loss+=loss.item()*weight
        g=gradients(model);opt.step()
        result[name]={"loss":accumulated_loss,"gradient_norm":grad_norm(g),
                      "max_gradient_difference_to_full":max_state_difference(g,full_grads),
                      "max_parameter_difference_to_full_step":max_state_difference(model.state_dict(),full_after),
                      "gradients":{k:v.tolist() for k,v in g.items()}}
    return result


def build_report(f,progress=None,full_differences=True):
    policy,reference=build_initial(f);ids,labels=batch(f);beta=f["loss"]["beta"]
    initial=observation(policy,reference,ids,labels,beta)
    initial_hash=state_hash(policy)
    assert initial_hash==state_hash(reference)
    assert all(p.data_ptr()!=r.data_ptr() for p,r in zip(policy.parameters(),reference.parameters()))
    perturb(policy);diagnostic=copy.deepcopy(policy)
    before=observation(policy,reference,ids,labels,beta)
    assert max(abs(v) for v in before["margins"])>f["checks"]["diagnostic_min_max_abs_margin"]
    before_parameters=lists(policy);ref_parameters=lists(reference);reference_hash=state_hash(reference)
    opt=optimizer(policy,f);step0=checkpoint(policy,reference,opt,f,0)
    opt.zero_grad(set_to_none=True)
    loss,logits,*_=evaluate(policy,reference,ids,labels,beta)
    logits.retain_grad();loss.backward()
    full_grads=gradients(policy)
    logit_gradient=logits.grad.detach().tolist()
    scalar_logits=oracle.network(before_parameters,f["input_ids"],f["model"])
    scalar_reference=oracle.network(ref_parameters,f["input_ids"],f["model"])
    scalar_ref_scores=oracle.sequence_logps(scalar_reference,f["labels_unshifted"])[0]
    independent=oracle.loss_and_logit_gradient(scalar_logits,f["labels_unshifted"],scalar_ref_scores,beta)
    forward_error=oracle.max_difference(scalar_logits,before["logits"])
    ref_error=oracle.max_difference(scalar_reference,reference(ids).detach().tolist())
    logit_error=oracle.max_difference(independent["logit_gradient"],logit_gradient)
    parameter_check=oracle.parameter_differences(before_parameters,f,scalar_ref_scores,{k:v.tolist() for k,v in full_grads.items()},progress) if full_differences else {"status":"not_run_in_quick_check"}
    opt.step();policy.eval()
    after=observation(policy,reference,ids,labels,beta)
    step1=checkpoint(policy,reference,opt,f,1)
    assert state_hash(reference)==reference_hash and all(p.grad is None for p in reference.parameters())
    beta_rows=[]
    for value in f["beta_probe"]:
        probe=copy.deepcopy(diagnostic);probe.zero_grad(set_to_none=True)
        probe_loss,*_=evaluate(probe,reference,ids,labels,value)
        probe_loss.backward()
        beta_rows.append({"beta":value,"loss":probe_loss.item(),"gradient_norm":grad_norm(gradients(probe))})
    micro=microbatch_comparison(diagnostic,reference,f,full_grads,policy.state_dict())
    recovered,ref2,opt2,current=restore(step0,f)
    advance(recovered,ref2,opt2,f,current)
    restore_equal=all(torch.equal(policy.state_dict()[k],v) for k,v in recovered.state_dict().items())
    already,ref3,opt3,current=restore(step1,f)
    hash_before=state_hash(already);advance(already,ref3,opt3,f,current)
    no_double=hash_before==state_hash(already)
    dependencies=inspect_dependencies(diagnostic,reference,f)
    report={"kind":"one real SGD step on a fixed untrained 840-parameter CPU causal model; no language-quality claim",
            "identity":identity(f),"fixture":f,"initial":{"model_hash":initial_hash,**initial},"before":before,"after":after,
            "parameters":{"count":sum(p.numel() for p in policy.parameters()),"tensor_count":len(full_grads),
                "before":before_parameters,"reference":ref_parameters,"gradients":{k:v.tolist() for k,v in full_grads.items()},"after":lists(policy),
                "gradient_norm":grad_norm(full_grads),"reference_hash_before":reference_hash,"reference_hash_after":state_hash(reference),
                "reference_all_grad_none":all(p.grad is None for p in reference.parameters()),
                "input_pad_embedding_grad_norm":full_grads["token_embedding.weight"][0].norm().item(),
                "output_pad_class_grad_norm":full_grads["head.weight"][0].norm().item(),
                "prompt_explain_embedding_grad_norm":full_grads["token_embedding.weight"][3].norm().item()},
            "oracle":{"policy_logits_max_error":forward_error,"reference_logits_max_error":ref_error,"loss_error":abs(independent["loss"]-before["loss"]),
                "logit_coordinates":640,"logit_gradient_max_error":logit_error,"logit_gradients":logit_gradient,
                "scalar_loss_and_gradient":independent,"parameter_differences":parameter_check},
            "dependencies":dependencies,"microbatches":micro,"beta_probe":beta_rows,
            "length_mean_alternative":observation(diagnostic,reference,ids,labels,beta,"mean"),
            "reference_free_alternative":observation(diagnostic,reference,ids,labels,beta,reference_free=True),
            "finite_examples":oracle.finite_examples(f),
            "restoration":{"memory_step0_then_update_exact":restore_equal,"memory_step1_no_duplicate_update":no_double,
                "disk": "not_requested", "scope":"Only this deterministic one-step/no-sampling protocol; no async/data-loader/multigpu continuation claim."}}
    tolerance=f["checks"]
    assert forward_error<tolerance["oracle_forward_absolute_tolerance"] and ref_error<tolerance["oracle_forward_absolute_tolerance"]
    assert logit_error<tolerance["autograd_vs_loss_oracle_tolerance"]
    if full_differences:
        assert parameter_check["coordinates"]==840 and len(parameter_check["per_tensor"])==17
        assert parameter_check["max_absolute_error"]<tolerance["fd_absolute_tolerance"]
    assert micro["pair_weighted"]["max_gradient_difference_to_full"]<tolerance["microbatch_absolute_tolerance"]
    assert restore_equal and no_double
    return report,{"step0.pt":step0,"step1.pt":step1}


def save_bundle(directory,report,states):
    directory=Path(directory)
    directory.mkdir(parents=True,exist_ok=False)
    for name,record in states.items():
        with (directory/name).open("xb") as handle:torch.save(record,handle)
    f=report["fixture"]
    record=torch.load(directory/"step0.pt",map_location="cpu",weights_only=True)
    policy,reference,opt,step=restore(record,f);advance(policy,reference,opt,f,step)
    final=torch.load(directory/"step1.pt",map_location="cpu",weights_only=True)
    assert all(torch.equal(policy.state_dict()[k],v) for k,v in final["policy"].items())
    assert all(torch.equal(reference.state_dict()[k],v) for k,v in final["reference"].items())
    assert opt.state_dict()==final["optimizer"]
    policy,reference,opt,step=restore(final,f)
    before=state_hash(policy);advance(policy,reference,opt,f,step)
    assert state_hash(policy)==before
    report["restoration"]["disk"]={"step0_to_step1_all_state_exact":True,"step1_no_duplicate_update":True,
                                  "files":{name:sha(directory/name) for name in states}}
    with (directory/"report.json").open("x",encoding="utf-8",newline="\n") as handle:
        json.dump(report,handle,ensure_ascii=False,indent=2,allow_nan=False);handle.write("\n")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path)
    parser.add_argument("--quick",action="store_true",help="Explicitly omit the 840 scalar differences; not a complete formal run.")
    args=parser.parse_args()
    if args.output is not None and args.output.exists():raise FileExistsError(f"Output already exists: {args.output}")
    def progress(name,count,error,seconds):print(f"{name}: {count} scalar differences, max {error:.3g}, {seconds:.2f}s",file=sys.stderr,flush=True)
    report,states=build_report(read_fixture(),progress,not args.quick)
    if args.output:
        save_bundle(args.output,report,states)
        print(json.dumps({"output":str(args.output.resolve()),"report_sha256":sha(args.output/"report.json"),"parameters":840,
                          "loss_before":report["before"]["loss"],"loss_after":report["after"]["loss"],
                          "parameter_differences":report["oracle"]["parameter_differences"].get("coordinates",0)}))
    else:print(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False))


if __name__=="__main__":main()
