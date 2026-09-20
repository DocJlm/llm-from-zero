"""Predeclared linear reward example; standard library only, no LLM training."""
import copy
from hashlib import sha256
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "research/reading/reward-intro-fixture.json"
OUT = ROOT / "research/reading/reward-intro-results.json"
FIXTURE_SHA = "322b3ae1fb9a4ebee61991d020317079142306cf9de2ae469815d2ef13a268b4"


def sigmoid(z):
    if z >= 0:
        return 1 / (1 + math.exp(-z))
    e = math.exp(z)
    return e / (1 + e)


def softplus(z):
    return max(z, 0) + math.log1p(math.exp(-abs(z)))


def pair_loss(z, label):
    return label * softplus(-z) + (1 - label) * softplus(z)


def validate(f):
    seen = set()
    assert len(f["initial_weights"]) == 2
    for group in f["groups"]:
        local = set()
        assert group["pairs"], "No valid comparisons in group"
        for answer in group["answers"]:
            assert answer["id"] not in seen
            local.add(answer["id"]); seen.add(answer["id"])
            assert len(answer["features"]) == 2 and all(math.isfinite(x) for x in answer["features"])
            assert answer["features"][1] == answer["text"].count("。")
        for left, right, q in group["pairs"]:
            assert left in local and right in local and left != right
            assert isinstance(q, (int, float)) and 0 <= q <= 1
    return seen


def make_state(f):
    return {"w": list(f["initial_weights"]), "b": f["initial_bias"],
            "features": {a["id"]: list(a["features"]) for g in f["groups"] for a in g["answers"]}}


def score(state, features):
    return math.fsum(w*x for w,x in zip(state["w"], features, strict=True)) + state["b"]


def coefficients(groups, grouped):
    total = sum(len(g["pairs"]) for g in groups)
    for group in groups:
        weight = 1 / (len(groups)*len(group["pairs"])) if grouped else 1 / total
        for left, right, q in group["pairs"]:
            yield group["id"], left, right, q, weight


def evaluate(state, groups, grouped=True):
    rewards = {key: score(state, value) for key, value in state["features"].items()}
    gradients = {"w": [0., 0.], "b": 0., "features": {key: [0., 0.] for key in state["features"]}}
    rows, losses = [], []
    for group, left, right, q, weight in coefficients(groups, grouped):
        z = rewards[left] - rewards[right]
        p, loss = sigmoid(z), pair_loss(z, q)
        e = weight * (p-q)
        delta = [x-y for x,y in zip(state["features"][left],state["features"][right],strict=True)]
        for j in range(2):
            gradients["w"][j] += e*delta[j]
            gradients["features"][left][j] += e*state["w"][j]
            gradients["features"][right][j] -= e*state["w"][j]
        gradients["b"] += e-e
        losses.append(weight*loss)
        rows.append({"group":group,"left":left,"right":right,"label":q,"weight":weight,
                     "difference":z,"probability_left":p,"loss":loss,
                     "d_loss_d_left_reward_unweighted":p-q,"d_loss_d_right_reward_unweighted":q-p})
    return {"loss":math.fsum(losses),"rewards":rewards,"pairs":rows,"gradients":gradients}


def independent_value(state, groups):
    """Logsumexp of two separately reconstructed rewards, without analytic helper calls."""
    group_values=[]
    for group in groups:
        values=[]
        for left,right,q in group["pairs"]:
            rleft = sum(state["w"][j]*state["features"][left][j] for j in range(2))+state["b"]
            rright = sum(state["w"][j]*state["features"][right][j] for j in range(2))+state["b"]
            maximum=max(rleft,rright)
            log_z=maximum+math.log(math.exp(rleft-maximum)+math.exp(rright-maximum))
            values.append(-q*(rleft-log_z)-(1-q)*(rright-log_z))
        group_values.append(sum(values)/len(values))
    return sum(group_values)/len(group_values)


def finite_difference(state, groups, h, analytic):
    coordinates=[("w",j) for j in range(2)]+[("b",)]+[("features",key,j) for key in state["features"] for j in range(2)]
    rows=[]
    def owner(obj, coordinate):
        for key in coordinate[:-1]: obj=obj[key]
        return obj,coordinate[-1]
    for coordinate in coordinates:
        plus,minus=copy.deepcopy(state),copy.deepcopy(state)
        obj,key=owner(plus,coordinate); obj[key]+=h
        obj,key=owner(minus,coordinate); obj[key]-=h
        numerical=(independent_value(plus,groups)-independent_value(minus,groups))/(2*h)
        obj,key=owner(analytic,coordinate); expected=obj[key]
        rows.append({"coordinate":list(coordinate),"analytic":expected,"numerical":numerical,"error":abs(expected-numerical)})
    return rows


def compare(a,b,tolerance=1e-12):
    if isinstance(a,dict): return a.keys()==b.keys() and all(compare(a[k],b[k],tolerance) for k in a)
    if isinstance(a,list): return len(a)==len(b) and all(compare(x,y,tolerance) for x,y in zip(a,b))
    return math.isclose(a,b,rel_tol=0,abs_tol=tolerance)


def probe(state,f):
    data=f["heldout_probe"]
    left=score(state,data["left"]["features"]); right=score(state,data["right"]["features"])
    return {"left_reward":left,"right_reward":right,"difference":left-right,
            "probability_left":sigmoid(left-right),"loss":pair_loss(left-right,data["label_left_preferred"])}


def main():
    assert sha256(FIXTURE.read_bytes()).hexdigest()==FIXTURE_SHA, "Predeclared fixture changed"
    f=json.loads(FIXTURE.read_text(encoding="utf-8")); validate(f)
    state=make_state(f); before=evaluate(state,f["groups"]); flat=evaluate(state,f["groups"],False)
    checks=[]
    def check(name,condition,detail):
        assert condition,name
        checks.append({"name":name,"passed":True,"detail":detail})
    check("predeclared_counts",len(f["groups"])==2 and len(state["features"])==5 and len(before["pairs"])==4,{"prompts":2,"candidates":5,"pairs":4})
    check("group_pair_coefficients",[row["weight"] for row in before["pairs"]]==[1/6,1/6,1/6,1/2],[1/6,1/6,1/6,1/2])
    check("grouped_and_flat_different",not math.isclose(before["loss"],flat["loss"],abs_tol=1e-6),{"grouped":before["loss"],"flat":flat["loss"]})
    check("independent_forward",math.isclose(before["loss"],independent_value(state,f["groups"]),abs_tol=1e-14),before["loss"])
    fd=finite_difference(state,f["groups"],f["finite_difference_step"],before["gradients"])
    check("all_13_central_differences",len(fd)==13 and max(r["error"] for r in fd)<f["finite_difference_tolerance"],max(r["error"] for r in fd))
    check("shared_bias_gradient_zero",before["gradients"]["b"]==0.,0.)
    # Translation of the two candidate feature vectors together does not affect a single pair.
    single_groups=[{"id":"A-vs-B","pairs":[["A","B",1.]]}]
    single=evaluate(state,single_groups)
    shifted=copy.deepcopy(state); shifted["b"]+=7
    shift_result=evaluate(shifted,f["groups"])
    check("global_shift_invariance",compare(before["gradients"],shift_result["gradients"]) and math.isclose(before["loss"],shift_result["loss"],abs_tol=1e-12),7)
    local_probs=[]
    for index,g in enumerate(f["groups"]):
        c=f["checks"]["shifts"][index]
        for left,right,q in g["pairs"]:
            local_probs.append(sigmoid((before["rewards"][left]+c)-(before["rewards"][right]+c)))
    check("per_prompt_shift_invariance",compare(local_probs,[r["probability_left"] for r in before["pairs"]]),f["checks"]["shifts"])
    center=math.fsum(before["rewards"].values())/5
    centered=copy.deepcopy(state); centered["b"]-=center
    centered_result=evaluate(centered,f["groups"])
    check("centering_reference_mean",abs(math.fsum(centered_result["rewards"].values())/5)<1e-15,center)
    check("centering_probabilities",compare([r["probability_left"] for r in before["pairs"]],[r["probability_left"] for r in centered_result["pairs"]]),True)
    scaled_probs=[sigmoid(2*r["difference"]) for r in before["pairs"]]
    check("scale_changes_probability",all(p!=r["probability_left"] and p>.5 for p,r in zip(scaled_probs,before["pairs"])),scaled_probs)
    reverse=evaluate(state,[{"id":"reversed-label","pairs":[["A","B",0.]]}])
    expected_delta=[state["features"]["A"][j]-state["features"]["B"][j] for j in range(2)]
    observed_delta=[reverse["gradients"]["w"][j]-single["gradients"]["w"][j] for j in range(2)]
    check("reverse_label_gradient_difference",compare(expected_delta,observed_delta),observed_delta)
    swapped=evaluate(state,[{"id":"swapped","pairs":[["B","A",0.]]}])
    check("swap_candidate_and_label_invariance",math.isclose(single["loss"],swapped["loss"],abs_tol=1e-15) and compare(single["gradients"],swapped["gradients"]),True)
    check("soft_tie_stationary_at_equal",sigmoid(0)-.5==0 and math.isclose(pair_loss(0,.5),math.log(2)),math.log(2))
    extremes=[{"z":z,"p":sigmoid(z),"loss_y1":pair_loss(z,1),"loss_y0":pair_loss(z,0)} for z in f["checks"]["extreme_logits"]]
    check("extreme_logits_finite",all(math.isfinite(row[k]) for row in extremes for k in row),extremes)
    after_state=copy.deepcopy(state)
    after_state["w"]=[w-f["learning_rate"]*g for w,g in zip(state["w"],before["gradients"]["w"])]
    after_state["b"]-=f["learning_rate"]*before["gradients"]["b"]
    after=evaluate(after_state,f["groups"])
    # No monotonicity claim is made as an assertion; record the predeclared train/probe changes.
    calibration=[]
    for p in f["checks"]["calibration_probe"]["probabilities"]:
        ys=f["checks"]["calibration_probe"]["labels"]
        calibration.append({"p":p,"count":len(ys),"accuracy":sum((p>.5)==bool(y) for y in ys)/len(ys),
                            "nll":math.fsum(-y*math.log(p)-(1-y)*math.log1p(-p) for y in ys)/len(ys),
                            "brier":math.fsum((p-y)**2 for y in ys)/len(ys)})
    check("calibration_same_accuracy",calibration[0]["accuracy"]==calibration[1]["accuracy"]==.8,calibration)
    check("calibration_separate_scores",math.isclose(calibration[0]["brier"],.16) and math.isclose(calibration[1]["brier"],.1961),[r["brier"] for r in calibration])
    invalid=copy.deepcopy(f); invalid["groups"][0]["pairs"]=[]
    try: validate(invalid)
    except AssertionError: rejected=True
    else: rejected=False
    check("empty_group_rejected",rejected,True)
    invalid=copy.deepcopy(f); invalid["groups"][0]["pairs"][0][1]="D"
    try: validate(invalid)
    except AssertionError: rejected=True
    else: rejected=False
    check("cross_prompt_pair_rejected",rejected,True)
    invalid=copy.deepcopy(f); invalid["groups"][0]["pairs"][0][2]=1.5
    try: validate(invalid)
    except AssertionError: rejected=True
    else: rejected=False
    check("invalid_label_rejected",rejected,True)
    report={"schema":"reward-intro-result-v1","fixture_sha256":FIXTURE_SHA,"experiment_sha256":sha256(Path(__file__).read_bytes()).hexdigest(),
            "initial_state":state,"grouped_before":before,"flat_before":flat,"single_A_B":single,
            "finite_differences":fd,"after_state":after_state,"grouped_after":after,
            "length_probe":{"before":probe(state,f),"after":probe(after_state,f)},"calibration":calibration,
            "checks":checks,"check_count":len(checks),"passed":True,
            "scope":"One predeclared SGD update on manual features, all 13 analytic/FD coordinates; no LLM training, empirical language quality, hardware benchmark or model download."}
    data=json.dumps(report,ensure_ascii=False,indent=2)+"\n"
    if OUT.exists():
        assert OUT.read_text(encoding="utf-8")==data,"Existing results differ; preserve old record."
        status="verified_existing_identical"
    else:
        OUT.write_text(data,encoding="utf-8"); status="created"
    print(json.dumps({"status":status,"checks":len(checks),"fd_coordinates":len(fd),"max_fd_error":max(r["error"] for r in fd),
                      "loss_before":before["loss"],"loss_after":after["loss"],"weights_after":after_state["w"],"probe":report["length_probe"]},ensure_ascii=False))


if __name__ == "__main__":
    main()
