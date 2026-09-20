"""Independently recalculate all saved model parameters and gradients.

The scalar decoder is independent of PyTorch. This verifier does not call
dpo.build_report or oracle.parameter_differences. It repeats all 840 scalar
differences at a different h and tests the actual saved one-step state.
"""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import time

import torch
import oracle
import dpo

HERE=Path(__file__).resolve().parent
DEFAULT=HERE/"outputs/cpu-formal-identity-v2/report.json"


def near(a,b,tol=2e-10):
    assert oracle.max_difference(a,b)<=tol,(oracle.max_difference(a,b),tol)


def verify(path):
    saved=json.loads(path.read_text(encoding="utf-8"));f=dpo.read_fixture()
    assert saved["fixture"]==f
    assert saved["identity"]==dpo.identity(f)
    for name,expected in saved["identity"]["sources"].items():assert dpo.sha(dpo.ROOT/name)==expected,name
    state=copy.deepcopy(saved["parameters"]["before"])
    reference=saved["parameters"]["reference"]
    ref_logits=oracle.network(reference,f["input_ids"],f["model"])
    ref_scores=oracle.sequence_logps(ref_logits,f["labels_unshifted"])[0]
    logits=oracle.network(state,f["input_ids"],f["model"])
    detail=oracle.loss_and_logit_gradient(logits,f["labels_unshifted"],ref_scores,.5)
    near(logits,saved["before"]["logits"]);near(detail["loss"],saved["before"]["loss"])
    near(detail["logit_gradient"],saved["oracle"]["logit_gradients"],2e-11)
    assert detail["counts"]==[6,3,3,6,3,3,3,3]
    zero_rows=0
    for b in range(8):
        for t in range(8):
            if t==7 or f["labels_unshifted"][b][t+1]==-100:
                assert detail["logit_gradient"][b][t]==[0.]*10;zero_rows+=1
    assert zero_rows==34
    def objective(parameters):
        values=oracle.network(parameters,f["input_ids"],f["model"])
        scores=oracle.sequence_logps(values,f["labels_unshifted"])[0]
        # Separate bounded calculation: these recorded margins are small.
        margins=[.5*((scores[i]-scores[i+4])-(ref_scores[i]-ref_scores[i+4])) for i in range(4)]
        return math.fsum(math.log1p(math.exp(-m)) for m in margins)/4
    h=2e-5;count=0;largest=0.;groups={}
    for name in reversed(list(state)):
        start=time.perf_counter();maximum=0.;num=0
        for index in reversed(list(oracle.coordinates(state[name]))):
            original=oracle.item(state[name],index)
            try:
                oracle.assign(state[name],index,original+h);positive=objective(state)
                oracle.assign(state[name],index,original-h);negative=objective(state)
            finally:oracle.assign(state[name],index,original)
            numerical=(positive-negative)/(2*h)
            expected=oracle.item(saved["parameters"]["gradients"][name],index)
            error=abs(numerical-expected);assert error<2e-7,(name,index,numerical,expected)
            maximum=max(maximum,error);num+=1
            # Independent scalar verification of every actual optimizer update.
            after=original-.05*expected
            near(after,oracle.item(saved["parameters"]["after"][name],index),2e-12)
        count+=num;largest=max(largest,maximum)
        groups[name]={"coordinates":num,"maximum_absolute_error":maximum,"seconds":time.perf_counter()-start}
    assert count==840 and len(groups)==17
    saved_fd=saved["oracle"]["parameter_differences"]
    assert saved_fd["coordinates"]==840 and sum(row["coordinates"] for row in saved_fd["per_tensor"].values())==840
    assert set(saved_fd["per_tensor"])==set(state)
    for name,row in saved_fd["per_tensor"].items():
        near(row["finite_differences"],saved["parameters"]["gradients"][name],2e-7)
    after_logits=oracle.network(saved["parameters"]["after"],f["input_ids"],f["model"])
    after_scores=oracle.sequence_logps(after_logits,f["labels_unshifted"])[0]
    after_loss,_=oracle.pair_loss(after_scores,ref_scores,.5)
    near(after_logits,saved["after"]["logits"]);near(after_loss,saved["after"]["loss"])
    for name in state:
        near(saved["microbatches"]["pair_weighted"]["gradients"][name],saved["parameters"]["gradients"][name])
    assert saved["microbatches"]["incorrect_equal_microbatch"]["max_gradient_difference_to_full"]>.1
    near(saved["finite_examples"]["gibbs"]["optimal_policy"],[.25,.25,.5])
    for row in saved["finite_examples"]["gibbs"]["gaps"]:near(row["gap_to_optimum"],row["beta_kl_to_optimum"])
    assert saved["finite_examples"]["length_mean"]["sum_margin"]>0>saved["finite_examples"]["length_mean"]["mean_margin"]
    # Real saved state, restricted loading: no original upstream checkpoint.
    for name,expected in saved["restoration"]["disk"]["files"].items():assert dpo.sha(path.parent/name)==expected
    checkpoint0=torch.load(path.parent/"step0.pt",map_location="cpu",weights_only=True)
    checkpoint1=torch.load(path.parent/"step1.pt",map_location="cpu",weights_only=True)
    policy,ref,opt,step=dpo.restore(checkpoint0,f);dpo.advance(policy,ref,opt,f,step)
    assert all(torch.equal(policy.state_dict()[k],v) for k,v in checkpoint1["policy"].items())
    assert all(torch.equal(ref.state_dict()[k],v) for k,v in checkpoint1["reference"].items())
    assert opt.state_dict()==checkpoint1["optimizer"]
    policy,ref,opt,step=dpo.restore(checkpoint1,f);hash_before=dpo.state_hash(policy)
    dpo.advance(policy,ref,opt,f,step);assert hash_before==dpo.state_hash(policy)
    # Alternate cwd runs our quick control; full 840 differences are already
    # recalculated above. Do not compare nondeterministic wall-clock timings.
    completed=subprocess.run([sys.executable,"-X","utf8",str(HERE/"dpo.py"),"--quick"],cwd=dpo.ROOT/"research",capture_output=True,text=True,encoding="utf-8",check=True)
    alternate=json.loads(completed.stdout)
    for key in ("before","after","parameters","microbatches","dependencies","beta_probe","finite_examples"):
        assert alternate[key]==saved[key],key
    assert alternate["oracle"]["parameter_differences"]["status"]=="not_run_in_quick_check"
    old_hash=dpo.sha(path)
    refused=subprocess.run([sys.executable,"-X","utf8",str(HERE/"dpo.py"),"--output",str(path.parent)],cwd=dpo.ROOT/"research",capture_output=True,text=True,encoding="utf-8")
    assert refused.returncode!=0 and "FileExistsError" in refused.stderr and dpo.sha(path)==old_hash
    # A source/identity-only correction kept all actual computations unchanged.
    first=HERE/"outputs/cpu-formal/report.json"
    previous_equal=None
    if first.exists():
        previous=json.loads(first.read_text(encoding="utf-8"))
        for key in ("before","after","parameters","microbatches","dependencies","beta_probe","finite_examples"):
            assert previous[key]==saved[key],key
        previous_equal=True
    return {"report_sha256":old_hash,"scalar_fd_coordinates":count,"scalar_fd_tensor_count":len(groups),"scalar_fd_step":h,
            "scalar_fd_maximum_absolute_error":largest,"per_tensor":groups,"logit_gradient_coordinates":640,"ignored_logit_rows":zero_rows,
            "all_840_update_coordinates_recomputed":True,"saved_step0_to_step1_all_state_exact":True,"saved_step1_not_updated_twice":True,
            "alternate_cwd_core_values_equal":True,"alternate_cwd_scope":"quick route; independent full differences already checked above",
            "overwrite_refused":True,"identity_fix_kept_previous_run_numeric_results":previous_equal,
            "scope":"CPU scalar and tensor mechanism checks; no quality estimate, external trainer, GPU or long training."}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("report",type=Path,nargs="?",default=DEFAULT);parser.add_argument("--output",type=Path);args=parser.parse_args()
    result=verify(args.report.resolve());payload=json.dumps(result,ensure_ascii=False,indent=2)+"\n"
    if args.output:
        with args.output.open("x",encoding="utf-8",newline="\n") as handle:handle.write(payload)
    print(payload,end="")
