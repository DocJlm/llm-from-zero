"""Resume once in a fresh process, then select before one held-out evaluation.

--verify-only checks existing artifacts and logical states without training/testing.
"""
if not __debug__:
    raise RuntimeError("Lab65 requires normal Python; do not use -O/-OO/PYTHONOPTIMIZE.")

import argparse
import copy
import json
import math
from pathlib import Path
import subprocess
import sys
import traceback
import torch
import task as p
import train as t

def read(path):return json.loads(Path(path).read_text(encoding="utf-8"))

def check(name,condition,details,records):
    p.require(condition,name);records.append({"name":name,"passed":True,"details":details})

def data_and_masks(cfg,rows,records):
    groups={};counts={};target_counts={}
    for row in rows:
        groups.setdefault(row["knowledge_group"],set()).add(row["split"])
        counts[row["split"]]=counts.get(row["split"],0)+1
        target_counts[row["split"]]=target_counts.get(row["split"],0)+2
        if row["task"]=="equation":
            a,b,claim=(int(row["prompt"][i]) for i in (0,2,4))
            p.require(row["answer"]==("Y" if a+b==claim else "N"),"Original equation answer")
            p.require(row["knowledge_group"]==f"add:{min(a,b)}:{max(a,b)}","Unordered knowledge group")
        else:p.require(row["prompt"]=="C:"+row["answer"] and row["knowledge_group"]=="copy:"+row["answer"],"Copy group")
    check("01-data-and-groups",all(len(s)==1 for s in groups.values()) and len(groups)==30 and counts=={"train":54,"validation":18,"test":18},
          {"examples":counts,"knowledge_groups":len(groups),"assistant_targets_per_pass":target_counts},records)
    eq=next(r for r in rows if r["split"]=="train" and r["task"]=="equation")
    cp=next(r for r in rows if r["split"]=="train" and r["task"]=="copy")
    x,y=p.sft_batch([eq,cp]);p.require(tuple(x.shape)==(2,10) and int((y!=p.IGNORE).sum())==4,"Shift shape")
    for i,row in enumerate([eq,cp]):
        start=len(row["prompt_ids"])-1
        p.require(y[i,start:start+2].tolist()==row["gold_ids"] and bool((y[i,:start]==p.IGNORE).all()) and bool((y[i,start+2:]==p.IGNORE).all()),"One shift / two targets")
    packed=p.pack_responses([eq,eq,eq],[[p.PAD,p.EOS],[p.EOS],[18,18,18]])
    p.require(packed["mask"].tolist()==[[True,True,False],[True,False,False],[True,True,True]],"Length mask includes sampled PAD")
    statuses=[p.grade(eq,tokens,stop,cfg["vocabulary"])["status"] for tokens,stop in [([p.PAD,p.EOS],"eos"),([p.EOS],"eos"),([18,18,18],"length_limit")]]
    check("02-shift-eos-and-real-pad",statuses==["terminated_format_invalid","terminated_format_invalid","truncated"],
          {"mixed_batch_input_shape":list(x.shape),"two_targets_each":True,"manual_statuses":statuses,"real_pad_mask":packed["mask"].tolist()},records)

def negative_states(mid,main,records):
    variants=[]
    def reject(name,mutator):
        value=copy.deepcopy(mid);mutator(value)
        try:t.validate_state(value)
        except (ValueError,RuntimeError,KeyError,TypeError,IndexError) as exc:variants.append({"name":name,"rejected":True,"reason":str(exc)})
        else:raise ValueError("Malformed checkpoint accepted: "+name)
    reject("configuration",lambda x:x["config"]["rl"].__setitem__("learning_rate",.1))
    reject("data_identity",lambda x:x["identity"]["sources"][3].__setitem__("sha256","0"*64))
    reject("reference_identity",lambda x:x.__setitem__("reference_hash","0"*64))
    reject("missing_pending_old",lambda x:x["pending"].pop("old_logprobs"))
    reject("outer_inner_position",lambda x:x.__setitem__("completed_outer",5))
    reject("rng_structure",lambda x:x.__setitem__("sample_rng",torch.tensor([1,2],dtype=torch.uint8)))
    try:t.Sink(main,"must-refuse-existing-output")
    except FileExistsError:variants.append({"name":"existing_output","rejected":True,"reason":"FileExistsError before training"})
    else:raise ValueError("Existing output was overwritten")
    check("12-six-bad-states-and-existing-output",len(variants)==7,{"cases":variants,"additional_backward":0},records)

def verify_only(main,resume,out):
    result=read(out/"final-report.json")
    p.require(result["schema"]=="lab65-completed-v1" and result["status"]=="completed" and result["identity"]==t.identity(),"Completed identity")
    p.require(result["verifier"]==p.file_identity(Path(__file__)),"Verification tool identity")
    for entry in result["artifacts"]:p.require(p.file_identity(p.ROOT/entry["path"])==entry,"Artifact identity: "+entry["path"])
    for name in ["step-10.pt","last.pt"]:
        a,b=t.load_pt(main/name),t.load_pt(resume/name);t.validate_state(a);t.validate_state(b)
        p.require(t.same(a,b),"Saved numerical equivalence: "+name)
    p.require(len(result["checks"])==12 and all(r["passed"] for r in result["checks"]),"Twelve recorded check groups")
    p.require(result["total_counts"]["backward_completed"]==129 and result["total_counts"]["optimizer_completed"]==129,"Fixed completed budget")
    print(json.dumps({"status":"saved-identities-and-logical-states-verified","new_backward":0,"new_rollout":0,"new_test":0},ensure_ascii=False))

def finalize(main,resume,out):
    cfg,rows=p.load_inputs();records=[];sink=t.Sink(out,"resume-check-and-heldout")
    with (out/"sources/check_saved.py").open("xb") as f:f.write(Path(__file__).read_bytes())
    try:
        p.require(not resume.exists(),"Fresh resume output required; use --verify-only for completed runs")
        p.require(not (main/"failure.json").exists() and not (main/"test-issued.json").exists(),"Successful untested main run")
        report=read(main/"report.json");p.require(report["identity"]==t.identity(),"Main generation identity")
        mid=t.load_pt(main/"step-9.pt");end=t.load_pt(main/"last.pt");t.validate_state(mid);t.validate_state(end)
        t.decoder.configure_cpu(cfg["seeds"]["initialization"])
        data_and_masks(cfg,rows,records)
        errors=[r["old_logprob_max_error"] for r in end["history"] if r["inner"]==1]
        check("03-collected-old-vs-current",len(errors)==12 and max(errors)<=1e-12,{"max_abs_error":max(errors),"batches":12},records)
        first=end["first_update_checks"];h=end["history"][0];s=first["scalar_aggregation"]
        check("04-independent-scalar-aggregation",s["denominator"]==48 and math.isclose(s["policy"],h["policy_loss"],rel_tol=1e-12,abs_tol=1e-12) and math.isclose(s["weighted_kl"],h["weighted_reference_kl"],rel_tol=1e-12,abs_tol=1e-12),s,records)
        check("05-fixed-targets-and-reference",not first["old_requires_grad"] and not first["advantage_requires_grad"] and not first["reference_requires_grad"] and first["finite_gradients"] and end["reference_hash"]==t.model_hash(end["warmup_model"]),
              {"reference_hash":end["reference_hash"],"first_parameter_gradient_norms":first["parameter_gradient_norms"]},records)
        mixed=sum(int(((r["means"]>0)&(r["means"]<1)).sum()) for r in end["rollouts"])
        changed=sum(r["parameter_changed"] for r in end["history"])
        check("06-recorded-signal-and-actual-updates",end["completed_rl_updates"]==24 and all(r["fixed_denominator"]==48 for r in end["history"]),
              {"mixed_reward_groups_of_48":mixed,"changed_updates_of_24":changed,"nonzero_advantage_responses":sum(int(torch.count_nonzero(r["advantages"])) for r in end["rollouts"]),
               "reward_signal_observed":mixed>0 and any(r["mixed_reward_groups"]>0 and r["parameter_changed"] for r in end["history"]),"accuracy_improvement_required":False},records)
        check("07-direct-logit-mask-gradient",first["direct_nonresponse_logit_gradient_max"]==0,{"max_abs_outside_response":0.,"extra_backward":0},records)
        p.require(mid["completed_outer"]==4 and mid["inner_completed"]==1 and mid["completed_rl_updates"]==9 and mid["rl_stream"]["cursor"]==20 and mid["rl_stream"]["epoch"]==0,"Fifth pending rollout position")
        p.require(mid["pending"]["indices"]==mid["rl_stream"]["order"][16:20],"Pending IDs bind consumed prompt stream")
        negative_states(mid,main,records)
        t.save_json(out/"pre-resume-checks.json",records)
        command=[sys.executable,"-B","-X","utf8",str(p.HERE/"train.py"),"--resume",str(main/"step-9.pt"),"--output",str(resume)]
        t.save_json(out/"resume-invocation.json",{"command":command,"approved_additional_updates":15,"approved_additional_responses":112})
        sink.current="fresh-process-resume"
        process=subprocess.run(command,cwd=p.ROOT,text=True,encoding="utf-8",capture_output=True)
        t.save_json(out/"resume-process.json",{"returncode":process.returncode,"stdout":process.stdout,"stderr":process.stderr})
        p.require(process.returncode==0,"Fresh process failed; inspect preserved resume-process.json and resume directory")
        resumed=t.load_pt(resume/"last.pt");t.validate_state(resumed)
        next_main=t.load_pt(main/"step-10.pt");next_resume=t.load_pt(resume/"step-10.pt")
        check("08-pending-and-next-update",t.same(next_main,next_resume),{"update":10,"pending_outer":5,"prompt_cursor":20,"pending_reused":True,"comparison":"all logical state, torch.equal"},records)
        check("09-next-new-sampled-batch",t.same(end["rollouts"][5],resumed["rollouts"][5]),{"outer":6,"comparison":"tokens, stops, old logprobs, rewards, A, RNG and identities"},records)
        check("10-final-state",t.same(end,resumed),{"rl_update":24,"comparison":"complete logical checkpoint, not serialized file SHA"},records)
        baseline=t.load_pt(main/"warmup.pt");best=t.load_pt(main/"best-for-generation.pt")
        p.require(baseline["identity"]==best["identity"]==t.identity() and t.same(baseline["model"],end["warmup_model"]) and t.same(best["model"],end["best"]["model"]),"Generation weights bind training state")
        selection={"schema":"lab65-selection-v1","criterion":cfg["selection"]["rank"],"selected_outer":end["best"]["outer"],"rank":end["best"]["rank"],
                   "baseline_hash":baseline["tensor_hash"],"selected_hash":best["tensor_hash"],"heldout_not_yet_evaluated":True,
                   "main_last":p.file_identity(main/"last.pt"),"resumed_last":p.file_identity(resume/"last.pt")}
        t.save_json(out/"selection-before-test.json",selection)
        t.save_json(main/"test-issued.json",{"selection":p.file_identity(out/"selection-before-test.json"),"test_attempt_limit_per_unique_model":1})
        test_rows=[r for r in rows if r["split"]=="test"];test_results=[];seen=set()
        sink.current="unique-heldout-evaluation"
        for label,saved in [("baseline",baseline),("selected",best)]:
            if saved["tensor_hash"] in seen:continue
            seen.add(saved["tensor_hash"])
            model=t.decoder.TinyDecoder(t.decoder.Config(**saved["model_config"]));model.load_state_dict(saved["model"]);model.eval().requires_grad_(False)
            responses=t.greedy(model,test_rows,cfg["vocabulary"],sink)
            result={"label":label,"tensor_hash":saved["tensor_hash"],"equation":p.summarize([r for r in responses if r["task"]=="equation"]),
                    "copy":p.summarize([r for r in responses if r["task"]=="copy"]),"nll":p.nll(model,test_rows)}
            test_results.append(result);sink.event("heldout-model-complete",result)
        check("11-selection-before-unique-test",len(test_results)==len({baseline["tensor_hash"],best["tensor_hash"]}) and all(r["equation"]["N"]==16 and r["copy"]["N"]==2 for r in test_results),
              {"selection_file":p.file_identity(out/"selection-before-test.json"),"unique_models":len(test_results),"examples_each":18,"knowledge_groups_each":6,"test_used_for_selection":False},records)
        records.sort(key=lambda r:r["name"])
        main_execution=read(main/"execution.json");resume_execution=read(resume/"execution.json")
        counts={k:main_execution["counts"][k]+resume_execution["counts"][k]+sink.counts[k] for k in sink.counts}
        p.require(counts["backward_completed"]==counts["optimizer_completed"]==129 and counts["rollout_responses"]==304,"Actual fixed training/replay budget")
        p.require(main_execution["counts"]["sft_updates"]==90 and main_execution["counts"]["rl_updates"]==24 and resume_execution["counts"]["sft_updates"]==0 and resume_execution["counts"]["rl_updates"]==15,"Separated main/replay costs")
        artifacts=[p.file_identity(folder/name) for folder,names in [(main,["identity.json","report.json","execution.json","step-9.pt","step-10.pt","last.pt","warmup.pt","best-for-generation.pt","test-issued.json"]),(resume,["identity.json","report.json","execution.json","step-10.pt","last.pt"]),(out,["selection-before-test.json","pre-resume-checks.json","resume-invocation.json","resume-process.json"])] for name in names]
        sink.current="completed"
        t.save_json(out/"final-report.json",{"schema":"lab65-completed-v1","status":"completed","identity":t.identity(),"verifier":p.file_identity(Path(__file__)),"checks":records,
                  "selection":selection,"test":test_results,"total_counts":counts,"main_execution":main_execution,"resume_execution":resume_execution,"checker_execution":sink.execution(),"artifacts":artifacts})
        print(json.dumps({"status":"completed","checks":len(records),"selected_outer":selection["selected_outer"],"total_counts":counts,"unique_test_models":len(test_results)},ensure_ascii=False))
    except Exception:
        t.save_json(out/"failure.json",{"status":"failed","exception":traceback.format_exc(),"checks_completed":records,"execution":sink.execution()})
        raise

def main():
    parser=argparse.ArgumentParser();parser.add_argument("--run-dir",type=Path,required=True);parser.add_argument("--resume-dir",type=Path,required=True);parser.add_argument("--output",type=Path,required=True);parser.add_argument("--verify-only",action="store_true")
    args=parser.parse_args();paths=[v.resolve() for v in (args.run_dir,args.resume_dir,args.output)]
    if args.verify_only:verify_only(*paths)
    else:finalize(*paths)

if __name__=="__main__":main()
