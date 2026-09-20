"""Twenty-five numerical contracts; final three storage contracts live in protocol."""
from fractions import Fraction as F
from itertools import product
import math
import oracle

LABELS=[
"01-fixture-and-probabilities","02-eos-length-mask-inventory","03-ordered-vs-counted-probabilities",
"04-display-group-statistics","05-invalid-and-homogeneous-statistics","06-std-conventions-and-epsilon",
"07-affine-rewards","08-self-mean-expectation","09-loo-expectation","10-sequence-length-direction",
"11-fixed-length-scale","12-fixed-group-common-scale","13-random-denominator-expectation",
"14-seven-isolated-diagnostics","15-three-structures-two-points","16-clip-higher-branches",
"17-four-fixed-difference-coordinates","18-old-measure-and-deterministic-continuations",
"19-padding-prompts-and-group-order","20-dynamic-conditional-distribution","21-batched-response-token-ledger",
"22-budget-and-input-exhaustion","23-group-token-microbatch-reduction","24-length-and-filtering-metric",
"25-mask-statistics-not-loss","26-saved-positive-reconstruction","27-six-tampered-reports-rejected",
"28-paths-and-refuse-overwrite"]


def close(a,b,path="root",tol=1e-12):
    if isinstance(b,bool) or b is None or isinstance(b,str):
        if type(a)!=type(b) or a!=b:raise AssertionError((path,a,b))
    elif isinstance(b,dict):
        if type(a)!=dict or set(a)!=set(b):raise AssertionError((path,"schema",a))
        for k in b:close(a[k],b[k],path+"."+k,tol)
    elif isinstance(b,list):
        if type(a)!=list or len(a)!=len(b):raise AssertionError((path,"list length"))
        for i,(x,y) in enumerate(zip(a,b)):close(x,y,path+"["+str(i)+"]",tol)
    else:
        if type(a) not in (int,float) or not math.isfinite(a) or abs(a-b)>tol:raise AssertionError((path,a,b))


def verify_metadata(data,cfg):
    da=cfg["dynamic_acceptance"];accept=data["acceptance"]
    if len(accept)!=3:raise AssertionError("Three prompt classes")
    masses=[]
    for actual,pstr in zip(accept,da["answer_success_probabilities"]):
        p=F(pstr);expected=[];total=F(0)
        for bits in product([0,1],repeat=4):
            k=sum(bits);mass=p**k*(1-p)**(4-k);keep=0<k<4
            expected.append({"pattern":list(bits),"probability":str(mass),"keep":keep})
            if keep:total+=mass
        close(actual,{"p":pstr,"patterns":expected,"acceptance":str(total)})
        masses.append(total)
    close([str(x) for x in masses],da["hand_acceptance"])
    overall=sum(masses,F(0))/3
    close(data["overall_acceptance"],str(overall))
    close(data["retained_class_probabilities"],[str(x/sum(masses)) for x in masses])
    close(data["ideal_unbounded_attempts"],str(F(2)/overall))
    tape=cfg["dynamic_batch_tape"]["batches"];lookup={r["branch"]:r for r in cfg["model"]["responses"]}
    def flow_expected(batches,reason):
        records=[]
        for bi,batch in enumerate(batches,1):
            for group in batch:
                branches=group["branches"];k=sum(b=="A" for b in branches)
                records.append({"id":group["id"],"batch":bi,"branches":branches,"correct_count":k,
                     "response_count":4,"response_tokens":sum(lookup[b]["length"] for b in branches),
                     "destination":"qualified-pending" if 0<k<4 else "rejected_homogeneous"})
        qualified=[r for r in records if r["destination"]=="qualified-pending"]
        ids=[]
        if reason is None:
            for i,row in enumerate(qualified):
                row["destination"]="used" if i<2 else "dropped_qualified_surplus"
            ids=[r["id"] for r in qualified[:2]]
        def ledger(rows):return {"groups":len(rows),"responses":4*len(rows),"response_tokens":sum(r["response_tokens"] for r in rows)}
        budgets={"generated":ledger(records)}
        for name in ["used","rejected_homogeneous","dropped_qualified_surplus","qualified-pending"]:
            budgets[name]=ledger([r for r in records if r["destination"]==name])
        return {"status":"complete" if reason is None else "insufficient","reason":reason,
                "groups":records,"budget":budgets,"used_ids":ids,"optimizer_steps":0}
    close(data["flow"],flow_expected(tape,None))
    close(data["cap_failure"],flow_expected(tape[:1],"max-batches"))
    close(data["data_failure"],flow_expected(tape[:1],"insufficient-data"))
    for key in ["generated","rejected_homogeneous","dropped_qualified_surplus","used"]:
        close(data["flow"]["budget"][key],cfg["dynamic_batch_tape"]["hand_budget_not_execution"][key])
    close(data["multi_prompt"],{"group_mean":"3/2","token_mean":"37/25","weighted_microbatch_mean":"37/25"})
    lm=cfg["length_shaping_metadata"];eps=float(F(cfg["statistics"]["epsilon"]))
    penalties=[F(0),F(-1,2),F(-3,4),F(-1)]
    rewards=[F(1),F(1,2),F(1,4),F(0)]
    expected={"penalties":list(map(str,penalties)),"rewards":list(map(str,rewards)),
        "acc_keep":False,"reward_keep":True,"statistics_before_mask":oracle.group_statistics(rewards,eps),
        "statistics_after_deletion":oracle.group_statistics(rewards[:3],eps),"mask":[1,1,1,0],
        "truncation_flags":[False,False,False,True],"mask_loss_evaluated":False}
    close(data["length"],expected)
    assert expected["statistics_before_mask"]["mean"]=="7/16"
    assert expected["statistics_after_deletion"]["mean"]=="7/12"
    assert expected["statistics_before_mask"]["centered_exact"][1]=="1/16"
    assert expected["statistics_after_deletion"]["centered_exact"][1]=="-1/12"
    base=[F(1),F(0),F(0),F(0)]
    affine={"base":oracle.group_statistics(base,eps),
        "shift":oracle.group_statistics([x+7 for x in base],eps),
        "scaled":oracle.group_statistics([2*x for x in base],eps),
        "base_zero_epsilon":oracle.group_statistics(base,0),
        "scaled_zero_epsilon":oracle.group_statistics([2*x for x in base],0)}
    close(data["affine"],affine)
    close(affine["base"]["advantages"],affine["shift"]["advantages"])
    close(affine["base_zero_epsilon"]["advantages"]["sample_std_advantage"],
          affine["scaled_zero_epsilon"]["advantages"]["sample_std_advantage"])
    assert affine["base"]["advantages"]["sample_std_advantage"]!=affine["scaled"]["advantages"]["sample_std_advantage"]
    close(data["invalid_statistics"],[
       {"name":"G-one","rejected":True,"message":"G must be at least two"},
       {"name":"nonfinite","rejected":True,"message":"Nonfinite reward"}])
    if set(data)!={"acceptance","overall_acceptance","retained_class_probabilities","ideal_unbounded_attempts",
        "flow","cap_failure","data_failure","multi_prompt","length","affine","invalid_statistics"}:raise AssertionError("Metadata schema")


def numeric(results,cfg):
    if set(results)!={"ordered_groups","counted_groups","evaluations","finite_differences","metadata","exact_means"}:raise AssertionError("Result schema")
    groups=results["ordered_groups"]
    if len(groups)!=81:raise AssertionError("81 groups")
    expected_groups=[oracle.group_structure(cfg,list(bs)) for bs in product(["A","B","C"],repeat=4)]
    close(groups,expected_groups)
    assert sum(F(r["old_probability"]) for r in groups)==1
    assert sum(sum(r["lengths"]) for r in groups)==1080
    assert 81*20-1080==540
    counted=oracle.count_rows(cfg);close(results["counted_groups"],counted)
    for row in counted:
        matching=[g for g in groups if g["counts"]==row["counts"]]
        assert len(matching)==row["ordered_multiplicity"]
        assert sum(F(r["old_probability"]) for r in matching)==F(row["probability"])
    exact=oracle.exact_centered_means(cfg);close(results["exact_means"],exact)
    hand=cfg["hand_derived_expectations_not_program_results"]
    close(exact["true_gradient"],hand["true_return_gradient"])
    for name,key in [("sequence_sum_mean","centered_score_mean"),("loo","loo_score_mean"),
                     ("fixed_length_mean","centered_fixed_length_mean"),("sequence_token_mean","centered_sequence_token_mean")]:
        close(exact["means"][name],hand[key])
    assert exact["determinants_vs_true"]["sequence_token_mean"]=="1/1280"
    definitions=oracle.settings(cfg);evaluations=results["evaluations"]
    if len(evaluations)!=13:raise AssertionError("Six structure and seven isolated evaluations")
    for actual,definition in zip(evaluations,definitions):
        theta=oracle.point(cfg,definition["point"]);recipe=definition["recipe"]
        reference=oracle.aggregate(cfg,theta,recipe)
        wanted={"id":definition["id"],"point":definition["point"],"recipe":recipe,
                "theta":theta,"current_probabilities":oracle.softmax(theta),
                "groups":[oracle.token_detail(cfg,g,theta,recipe) for g in expected_groups],
                "objective":reference["objective"],"gradient":reference["gradient"]}
        close(actual,wanted)
    byid={r["id"]:r for r in evaluations}
    for name,key in [("centered_score","sequence_sum_mean"),("loo_score","loo"),
        ("centered_sequence_token_mean","sequence_token_mean"),("centered_group_token_mean","group_token_mean"),
        ("centered_fixed_length_mean","fixed_length_mean")]:
        close(byid[name+"@old"]["gradient"],[float(F(x)) for x in exact["means"][key]])
    # A fixed group's token-mean is G/N times its complete-sequence mean.
    sums=byid["centered_score@old"]["groups"];token=byid["centered_group_token_mean@old"]["groups"]
    for group,a,b in zip(groups,sums,token):
        scale=4/sum(group["lengths"])
        close(b["objective"],a["objective"]*scale);close(b["gradient"],[x*scale for x in a["gradient"]])
    # Permuting only a group's response order preserves its value and gradient.
    for evaluation in evaluations:
        buckets={}
        for group,row in zip(groups,evaluation["groups"]):
            key=tuple(group["counts"])
            pair={"objective":row["objective"],"gradient":row["gradient"]}
            if key in buckets:close(pair,buckets[key])
            else:buckets[key]=pair
            for i,l in enumerate(group["lengths"]):
                assert all(row["terms"][i][t]==0 and row["weights"][i][t]==0 for t in range(l,5))
                assert all(v==[0.0,0.0] for v in row["weighted_token_gradients"][i][1:])
    eps=float(F(cfg["statistics"]["epsilon"]))
    for row in groups:
        st=row["statistics"];a=st["advantages"]
        close(a["loo"],[x*4/3 for x in a["centered"]])
        if st["population_std"]==0:assert all(x==0 for values in a.values() for x in values)
        else:
            close(st["sample_std"],st["population_std"]*math.sqrt(4/3))
            # epsilon is after sqrt; normalized vectors are independently reconstructed above.
    # Isolate the clip bound on the same group and same normalization.
    for group in groups:
        recipe=cfg["comparison_recipes"][0]
        altered=dict(recipe,epsilon_high="7/25")
        low=oracle.branch_values(cfg,group["counts"],oracle.point(cfg,"probe"),recipe)
        high=oracle.branch_values(cfg,group["counts"],oracle.point(cfg,"probe"),altered)
        for i,(a,b) in enumerate(zip(low,high)):
            if i==0 and a["advantage"]>0:
                close(a["first_term"],1.2*a["advantage"])
                close(b["first_term"],1.25*a["advantage"])
            else:close(a,b)
    fd=oracle.finite_reference(cfg);close(results["finite_differences"],fd)
    if len(fd)!=4:raise AssertionError("Exactly four FD coordinates")
    for row in fd:
        j=["z_A","z_B"].index(row["coordinate"])
        close(row["analytic"],byid[row["objective"]+"@"+row["point"]]["gradient"][j])
        if row["absolute_error"]>float(F(cfg["finite_differences"]["absolute_tolerance"])):raise AssertionError("FD tolerance")
    verify_metadata(results["metadata"],cfg)
    return {"status":"passed","numeric_check_count":25,"checks":LABELS[:25],
            "finite_difference_coordinates":4,"max_finite_difference_error":max(r["absolute_error"] for r in fd)}

