"""Bounded independent review. Stdlib only; no author suite, torch, or training."""
import ast
import copy
from datetime import datetime, timezone
import difflib
from fractions import Fraction as F
import hashlib
import itertools
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "labs/59-advantage-estimators"
DESIGN = ROOT / "research/reading/gae-independent-design.md"
EXPECTED_DESIGN = "83b5e86481f5e3db5cfe13f37514538d95559e9c5d6b7a623de4d11fd2cc2d2c"
EXPECTED_VERIFIER = "467aa84748369f862613e1418f6e93a087296f2047ffa58b2bee5bf0f277c230"


def identity(path):
    data = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest()}


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def close(x, y, tol=1e-12):
    if isinstance(y, (list, tuple)):
        assert len(x) == len(y)
        for a, b in zip(x, y):
            close(a, b, tol)
    else:
        assert math.isfinite(float(x)) and abs(float(x) - float(y)) <= tol, (x, y)


def recur(rewards, values, nexts, boot, trace, gamma, lam, valid=None):
    valid = valid or [1] * len(rewards)
    delta = [(F(r) + gamma * b * n - v) * m
             for r, v, n, b, m in zip(rewards, values, nexts, boot, valid)]
    out = [F(0)] * len(delta)
    following = F(0)
    for i in reversed(range(len(delta))):
        following = (delta[i] + gamma * lam * trace[i] * following) * valid[i]
        out[i] = following
    return delta, out


def run():
    assert identity(DESIGN)["sha256"] == EXPECTED_DESIGN
    original_verifier = LAB / "verify_saved.py"
    assert identity(original_verifier)["sha256"] == EXPECTED_VERIFIER
    report_path = LAB / "outputs/cpu-formal-v2/report.json"
    report = load(report_path)
    records = []

    def record(name, **detail):
        records.append({"number": len(records)+1, "name": name,
                        "status": "passed", **detail})

    mass = [F(2, 5), F(3, 5)]
    rewards = [F(-1), F(3)]
    scores = [F(3, 5), F(-2, 5)]
    target = sum(p*r*s for p, r, s in zip(mass, rewards, scores))
    rows = []
    for b in [F(0), F(7, 5), F(3, 5)]:
        g = [s*(r-b) for s, r in zip(scores, rewards)]
        mean = sum(p*x for p, x in zip(mass, g))
        variance = sum(p*(x-mean)**2 for p, x in zip(mass, g))
        assert mean == target == F(-24, 25)
        rows.append({"baseline": b, "mean": mean, "variance": variance})
    assert [r["variance"] for r in rows] == [F(54,625), F(96,625), F(0)]
    optimum = sum(p*r*s*s for p,r,s in zip(mass,rewards,scores)) / sum(p*s*s for p,s in zip(mass,scores))
    assert optimum == F(3,5)
    record("alternate-baseline-mean-and-variance", rows=rows, optimum=optimum)

    self_mean = loo = weight_sum = F(0)
    pair_rows = []
    for batch in itertools.product(range(2), repeat=3):
        probability = math.prod(mass[i] for i in batch)
        r = [rewards[i] for i in batch]
        s = [scores[i] for i in batch]
        self_value = sum(z*(x-sum(r)/3) for x,z in zip(r,s))/3
        loo_value = sum(z*(x-(sum(r)-x)/2) for x,z in zip(r,s))/3
        self_mean += probability*self_value
        loo += probability*loo_value
        weight_sum += probability
        pair_rows.append({"batch": batch, "probability": probability,
                          "self_mean": self_value, "loo": loo_value})
    assert self_mean == F(2,3)*target and loo == target and weight_sum == 1
    record("three-iid-self-mean-and-loo", batches=pair_rows,
           self_mean=self_mean, loo=loo)

    assert all(s*(r-r)==0 for s,r in zip(scores,rewards))
    assert (1-1)==0  # N=1 LOO denominator, no undefined division performed.
    record("action-dependent-baseline-and-n1", expectation=0, loo_n1="undefined")

    r = list(map(F, [2,-1,3]))
    v = [F(7,10),F(-1,5),F(11,10)]
    nxt = [F(-1,5),F(11,10),F(2,5)]
    gamma, lam = F(4,5),F(3,5)
    delta, advantage = recur(r,v,nxt,[1,1,1],[1,1,0],gamma,lam)
    explicit = [sum((gamma*lam)**j*delta[i+j] for j in range(3-i)) for i in range(3)]
    assert advantage == explicit
    assert delta == [F(57,50), F(2,25), F(111,50)]
    record("three-step-residual-sum", delta=delta, advantage=advantage)

    mixtures = []
    for start in range(3):
        length = 3-start
        weights = [(1-lam)*lam**(k-1) if k<length else lam**(k-1)
                   for k in range(1,length+1)]
        terms = [sum(gamma**j*r[start+j] for j in range(k))
                 + gamma**k*nxt[start+k-1]-v[start] for k in range(1,length+1)]
        assert sum(weights)==1
        value = sum(w*t for w,t in zip(weights,terms))
        assert value == advantage[start]
        mixtures.append({"start":start,"weights":weights,"k_step_advantages":terms,"mixture":value})
    assert mixtures[0]["weights"] == [F(2,5), F(6,25), F(9,25)]
    record("finite-lambda-tail-weight", rows=mixtures)

    zero = recur(r,v,nxt,[1,1,1],[1,1,0],gamma,F(0))[1]
    one = recur(r,v,nxt,[1,1,1],[1,1,0],gamma,F(1))[1]
    far = [sum(gamma**j*r[start+j] for j in range(3-start))
           +gamma**(3-start)*nxt[-1]-v[start] for start in range(3)]
    terminated = recur(r,v,nxt,[1,1,0],[1,1,0],gamma,F(1))[1]
    assert zero==delta and one==far
    assert one[0]-terminated[0] == gamma**3*nxt[-1]
    record("lambda-endpoints-and-nonzero-tail", td=zero, far=one,
           terminal=terminated, retained_tail=one[0]-terminated[0])

    errors = [F(3,10),F(-7,10),F(1,5),F(4,5)]
    errrows = []
    for l in [lam, F(1)]:
        original = recur(r,v,nxt,[1,1,1],[1,1,0],gamma,l)[1]
        changed = recur(r,[x+e for x,e in zip(v,errors)],
                        [x+e for x,e in zip(nxt,errors[1:])],
                        [1,1,1],[1,1,0],gamma,l)[1]
        formula = []
        for start in range(3):
            length = 3-start
            q = gamma*l
            formula.append(-errors[start]+gamma*(1-l)*sum(q**(j-1)*errors[start+j]
                            for j in range(1,length))+gamma*q**(length-1)*errors[-1])
        difference = [b-a for a,b in zip(original,changed)]
        assert difference == formula
        errrows.append({"lambda":l,"difference":difference,"formula":formula})
    record("finite-value-error-identity", rows=errrows)

    jr,jv,jn = r+[F(77)],v+[F(-2)],nxt+[F(0)]
    boot,trace = [1,1,1,0],[1,1,0,0]
    joined = recur(jr,jv,jn,boot,trace,gamma,lam)[1]
    wrong = recur(jr,jv,jn,boot,boot,gamma,lam)[1]
    assert joined[:3]==advantage and joined[3]==79
    assert [wrong[i]-joined[i] for i in range(3)] == [(gamma*lam)**(3-i)*79 for i in range(3)]
    record("terminal-truncation-two-mask", correct=joined, wrong_trace=wrong)

    padded = recur(jr+[F(0)],jv+[F(0)],jn+[F(0)],boot+[0],trace+[0],gamma,lam,[1,1,1,1,0])[1]
    assert padded[:4]==joined and padded[-1]==0
    assert sum(padded)/4==sum(joined)/4 and sum([1,1,1,1,0])==4
    record("padding-and-valid-denominator", padded=padded, valid_actions=4,
           note="Independent scalar contract; not a general variable-length implementation test")

    z = math.log(2/3)
    prob = .4
    coefficient = 5-2*z
    stop = -coefficient*(1-prob)
    attach = stop+2*math.log(prob)
    logp = lambda x: -math.log1p(math.exp(-x))
    stopped_loss = lambda x: -logp(x)*coefficient
    attached_loss = lambda x: -logp(x)*(5-2*x)
    h=1e-6
    derivatives = [(f(z+h)-f(z-h))/(2*h) for f in [stopped_loss,attached_loss]]
    close(derivatives,[stop,attach],2e-8)
    close(attach-stop,2*math.log(prob))
    record("shared-parameter-analytic-and-fd", stopped=stop, attached=attach,
           differences=derivatives, extra_derivative=attach-stop)

    data = report["results"]
    expected_variances = ["125/81","53/81","1/2","1145/81"]
    assert [row["variance"] for row in data["baseline"]["rows"]] == expected_variances
    assert all(row["mean"]=="5/9" for row in data["baseline"]["rows"])
    expected_table = {
        ("exact","0"):("0.522222","0.136358"),
        ("exact","4/5"):("0.522222","0.395558"),
        ("exact","1"):("0.522222","0.541358"),
        ("common-child-error","0"):("0.522222","1.158580"),
        ("common-child-error","4/5"):("0.522222","0.417247"),
        ("common-child-error","1"):("0.522222","0.456914"),
        ("asymmetric-error","0"):("1.122222","0.425247"),
        ("asymmetric-error","4/5"):("0.642222","0.356980"),
        ("asymmetric-error","1"):("0.522222","0.456914"),
    }
    got = {(row["critic"],row["lambda"]):(f'{row["mean_start_discounted"][0]:.6f}',f'{row["root_variance"]:.6f}')
           for row in data["tree"] if row["gamma"]=="9/10"}
    assert got == expected_table
    record("chapter-table-transcription", baseline_variances=expected_variances,
           nine_rows=[{"critic":k[0],"lambda":k[1],"mean":v[0],"variance":v[1]} for k,v in got.items()])

    actor=data["actor"]
    probabilities=[1/3,3/4,1/4]
    grad=[0.]*3
    loss=0.
    for states,actions,adv,logs in zip(actor["states"],actor["actions"],actor["advantages"],actor["log_probs"]):
        for t,(s,a,coefficient,lp) in enumerate(zip(states,actions,adv,logs)):
            weight=[1.,.9][t]/8
            loss-=weight*lp*coefficient
            grad[s]-=weight*(a-probabilities[s])*coefficient
    close(loss,actor["loss"])
    close(grad,actor["loss_gradient"])
    close(loss,.418970560604444)
    close(grad,[-.449861111111111,-.309375,-.2953125])
    record("saved-actor-independent-score-sum", loss=loss,gradient=grad,
           note="Consumes saved advantages; no fresh whole-tree oracle or backward")

    freeze_path=ROOT/"research/reading/gae-course-freeze.json"
    freeze=load(freeze_path)
    audited=[]
    for row in freeze["products"]+freeze["dependencies"]:
        actual=identity(ROOT/row["path"])
        assert actual==row,(row,actual)
        audited.append(actual)
    record("author-freeze-identities", products=len(freeze["products"]),
           dependencies=len(freeze["dependencies"]), identities=audited,
           freeze=identity(freeze_path))

    failure_path=LAB/"outputs/cpu-formal-v1/failure.json"
    failure=load(failure_path)
    archive=LAB/"outputs/cpu-formal-v1/sources"
    archived=[]
    source_diffs={}
    for row in failure["sources"]:
        old=archive/Path(row["path"]).name
        oldid=identity(old)
        assert oldid["sha256"]==row["sha256"] and oldid["bytes"]==row["bytes"]
        archived.append(oldid)
        new=LAB/old.name
        if old.read_bytes()!=new.read_bytes():
            source_diffs[old.name]="".join(difflib.unified_diff(old.read_text(encoding="utf-8").splitlines(True),new.read_text(encoding="utf-8").splitlines(True),fromfile="v1",tofile="v2"))
    assert set(source_diffs)=={"mechanisms.py","run_lab.py"}
    assert failure["fixture"]==report["fixture"]
    assert "partial_results" not in failure
    failed_delta=1.5666666507720945
    absolute_error=abs(failed_delta-float(F(47,30)))
    assert absolute_error>1e-12
    record("v1-archive-and-precision-failure", sources=archived,source_diffs=source_diffs,
           recorded_value=failed_delta,expected="47/30",absolute_error=absolute_error,
           no_saved_intermediate_arrays=True)

    # Execute only the original main() guard prefix after report loading and
    # before checked=checks.check(...). No import or invocation of checks/oracle.
    source=original_verifier.read_text(encoding="utf-8")
    main=next(node for node in ast.parse(source).body if isinstance(node,ast.FunctionDef) and node.name=="main")
    def assignment_to(node,name):
        return isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in node.targets)
    start=next(i for i,n in enumerate(main.body) if assignment_to(n,"report"))+1
    end=next(i for i,n in enumerate(main.body) if assignment_to(n,"checked"))
    guard=ast.Module(body=copy.deepcopy(main.body[start:end]),type_ignores=[])
    code=compile(ast.fix_missing_locations(guard),"original-verify-saved-guard-prefix","exec")
    def guard_result(variant):
        namespace={"report":variant,"ROOT":ROOT,"HERE":LAB,"Path":Path,
                   "hashlib":hashlib,"json":json}
        try:
            exec(code,namespace)
            return {"accepted_by_guard":True}
        except Exception as error:
            return {"accepted_by_guard":False,"exception":type(error).__name__,"message":str(error)}
    prefix_result=guard_result(copy.deepcopy(report))
    assert prefix_result["accepted_by_guard"]
    record("original-guard-positive-control",result=prefix_result,
           executed_first_line=main.body[start].lineno,
           executed_last_line=main.body[end-1].end_lineno,
           excluded_remainder=ast.unparse(ast.Module(body=main.body[end:],type_ignores=[])))

    def unchanged_numeric_payload(mutated):
        return mutated["results"]==report["results"] and mutated["verification"]==report["verification"]
    mutated=copy.deepcopy(report)
    mutated.update(device="cuda",dtype="float16",threads=9)
    result=guard_result(mutated)
    assert unchanged_numeric_payload(mutated) and result["accepted_by_guard"]
    record("guard-misses-runtime-metadata",result=result,changed={k:mutated[k] for k in ["device","dtype","threads"]},
           numeric_payload_unchanged=True,finding=True)
    mutated=copy.deepcopy(report)
    mutated["provenance"]={}
    result=guard_result(mutated)
    assert unchanged_numeric_payload(mutated) and result["accepted_by_guard"]
    record("guard-misses-provenance-inventory",result=result,changed={"provenance":{}},
           numeric_payload_unchanged=True,finding=True)
    mutated=copy.deepcopy(report)
    index=next(i for i,row in enumerate(mutated["sources"]) if Path(row["path"]).name=="mechanisms.py")
    mutated["sources"][index]=identity(archive/"mechanisms.py")
    result=guard_result(mutated)
    assert unchanged_numeric_payload(mutated) and result["accepted_by_guard"]
    record("guard-accepts-different-known-v1-source",result=result,
           source=mutated["sources"][index],numeric_payload_unchanged=True,finding=True)

    assert len(records)==18
    return {"schema":"gae-independent-check-v1","created_utc":datetime.now(timezone.utc).isoformat(),
            "status":"passed-with-three-guard-findings","design":identity(DESIGN),
            "script":identity(Path(__file__).resolve()),"verifier":identity(original_verifier),
            "report":identity(report_path),"check_count":len(records),"checks":records,
            "budget":{"sgd":0,"critic_fit":0,"backward":0,"author_suite_runs":0,
                      "independent_shared_derivative_fd_coordinates":2},
            "limits":["Only original verifier guard prefix actually executed; unchanged suffix analyzed statically.",
                      "No author training/recompute; report source identities and selected output arithmetic checked.",
                      "Independent masks/GAE scalar code does not execute the tensor implementation."]}


if __name__=="__main__":
    output=ROOT/"research/reading/gae-independent-results-v1.json"
    assert not output.exists(), "Refuse to overwrite independent evidence"
    try:
        result=run()
    except Exception:
        import traceback
        result={"status":"failed","traceback":traceback.format_exc(),"script":identity(Path(__file__).resolve())}
        with output.open("x",encoding="utf-8",newline="\n") as file:
            json.dump(result,file,ensure_ascii=False,indent=2,default=str);file.write("\n")
        raise
    with output.open("x",encoding="utf-8",newline="\n") as file:
        json.dump(result,file,ensure_ascii=False,indent=2,default=str);file.write("\n")
    print(json.dumps({"status":result["status"],"checks":result["check_count"],"budget":result["budget"],"output":identity(output)},ensure_ascii=False))
