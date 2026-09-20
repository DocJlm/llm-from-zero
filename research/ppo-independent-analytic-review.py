"""Six bounded independent Lab61 review groups; no Torch, FD, or author imports."""
import ast
import copy
from fractions import Fraction as F
import hashlib
import json
import math
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
LAB = ROOT / "labs/61-ppo-clipping"
report_path = LAB / "outputs/cpu-formal-v1/report.json"
report = json.loads(report_path.read_text(encoding="utf-8"))
cfg = json.loads((LAB/"fixture.json").read_text(encoding="utf-8"))
saved = report["results"]
groups = []


def leaves(actual, expected):
    if isinstance(expected, dict):
        if not isinstance(actual, dict) or set(actual) != set(expected):
            return [(False, None)]
        return [r for key in expected for r in leaves(actual[key], expected[key])]
    if isinstance(expected, (list, tuple)):
        if not isinstance(actual, (list, tuple)) or len(actual) != len(expected):
            return [(False, None)]
        return [r for a,b in zip(actual, expected) for r in leaves(a,b)]
    if isinstance(expected, (int, float, F)) and not isinstance(expected, bool):
        if not isinstance(actual, (int,float,F)) or isinstance(actual,bool):
            return [(False,None)]
        error = abs(float(actual)-float(expected))
        return [(error <= 1e-12,error)]
    return [(type(actual) is type(expected) and actual == expected,None)]


def group(name, rows):
    records=[]
    for label, actual, expected in rows:
        comparisons=leaves(actual,expected)
        records.append({"name":label,"computed":actual,"expected":expected,
                        "passed":all(x[0] for x in comparisons),"leaf_comparisons":len(comparisons),
                        "max_absolute_error":max((x[1] or 0 for x in comparisons),default=0)})
    groups.append({"name":name,"checks":records})


def clipped_objective(ratio, advantage):
    # Explicit scalar branches, not min(raw, clamp(ratio)*advantage).
    if advantage > 0 and ratio > F(6,5):
        return advantage*F(6,5)
    if advantage < 0 and ratio < F(4,5):
        return advantage*F(4,5)
    return advantage*ratio


def bern_kl(q,p):
    return q*math.log(q/p)+(1-q)*math.log((1-q)/(1-p))


scalar_rows=[]
for row in saved["scalar"]["table"]:
    advantage,ratio=F(row["advantage"]),F(row["ratio"])
    result=str(clipped_objective(ratio,advantage))
    scalar_rows.append((f"A={advantage};ratio={ratio}",result,row["minimum"]))
for row in saved["scalar"]["zero_advantage"]:
    scalar_rows.append(("zero;ratio="+row["ratio"],str(clipped_objective(F(row["ratio"]),0)),row["value"]))
for row in saved["scalar"]["one_sided_slopes"]:
    a,r=F(row["advantage"]),F(row["ratio"])
    left=0 if (a>0 and r>F(6,5)) or (a<0 and r<=F(4,5)) else a
    right=0 if (a>0 and r>=F(6,5)) or (a<0 and r<F(4,5)) else a
    scalar_rows.append((f"slopes;A={a};ratio={r}",[str(left),str(right),left==right],
                        [row["left"],row["right"],row["differentiable"]]))
for row in saved["scalar"]["clip_only_wrong"]:
    a,r=F(row["advantage"]),F(row["ratio"])
    bounded = F(4,5) if r<F(4,5) else F(6,5) if r>F(6,5) else r
    scalar_rows.append((f"clip_only;A={a};ratio={r}",
                        [str(clipped_objective(r,a)),str(a*bounded)],[row["correct"],row["wrong"]]))
scalar_rows.append(("aggregate_min",{"elementwise_sum":str(clipped_objective(F(3,2),2)+clipped_objective(F(3,2),-2)),
                                   "min_after_sums":"0"},saved["scalar"]["aggregate_min_wrong"]))
for row in saved["counterexamples"]["hard_bound"]:
    p=row["p"]
    scalar_rows.append((f"same_objective_different_KL;p={p}",
                        [float((clipped_objective(2*p,1)+clipped_objective(2*(1-p),-1))/2),bern_kl(.5,p)],
                        [row["objective"],row["full_old_current_kl"]]))
group("01_scalar_piecewise_and_counterexamples",scalar_rows)

packed=cfg["packed"]
cells=[(i,j,packed["x"][i][j],packed["action_A_is_one"][i][j],packed["advantages"][i][j])
       for i in range(2) for j in range(4) if packed["valid"][i][j]]
snapshots=(("old_point",0.,0.),("inside",.1,-.1),("mixed",math.log(3),math.log(3)))
point_rows=[]
computed={}
for stored,(name,b,w) in zip(saved["points"],snapshots):
    terms=[];ratio=[];event_gradients=[];ps=[]
    for i,j,x,a,adv in cells:
        p=1/(1+math.exp(-b-w*x));selected=p if a else 1-p
        rr=2*selected
        value=float(clipped_objective(rr,adv));terms.append(value);ratio.append(rr);ps.append(p)
        platform=(adv>0 and rr>1.2) or (adv<0 and rr<.8)
        # Differentiate selected action probability directly, then r=2*selected.
        d=0. if platform else 2*adv*(1 if a else -1)*p*(1-p)
        event_gradients.append([d,d*x])
    objective=sum(terms)/6
    objective_gradient=[sum(g[k] for g in event_gradients)/6 for k in range(2)]
    computed[name]={"p":ps,"ratio":ratio,"terms":terms,"gradient":objective_gradient,
                    "event_gradients":event_gradients}
    point_rows += [(name+";selected_probabilities",ps,[stored["probability_a"][i][j] for i,j,*_ in cells]),
                   (name+";ratios",ratio,[stored["ratio"][i][j] for i,j,*_ in cells]),
                   (name+";terms",terms,[stored["objective_terms"][i][j] for i,j,*_ in cells]),
                   (name+";loss",-objective,stored["loss"]),
                   (name+";loss_gradient",[-g for g in objective_gradient],stored["loss_gradient"])]
group("02_shared_parameter_snapshots",point_rows)

mixed=computed["mixed"];m=saved["points"][2]
outside=[r<.8 or r>1.2 for r in mixed["ratio"]]
platform=[(a>0 and r>1.2) or (a<0 and r<.8) for r,(*_,a) in zip(mixed["ratio"],cells)]
local=[sum(mixed["event_gradients"][n][k] for n,c in enumerate(cells) if c[2]==0)/6 for k in range(2)]
pad_values=[stored["objective_terms"][i][j] for stored in saved["points"]
            for i in range(2) for j in range(4) if not packed["valid"][i][j]]
group("03_platform_shared_direction_and_padding",[
    ("valid_count",len(cells),6),("pad_count",8-len(cells),2),("denominator",packed["denominator"],6),
    ("rows_are_not_episodes",packed["rows_are_episodes"],False),
    ("outside_fraction",sum(outside)/6,m["clip_fraction"]),
    ("platform_fraction",sum(platform)/6,m["plateau_fraction"]),
    ("platform_own_loss_gradient",[-g for g in local],saved["shared_plateau"]["self_loss_gradient"]),
    ("mixed_exact_gradient",mixed["gradient"],[float(F(41,150)),float(F(-59,150))]),
    ("probability_direction",.75*.25*mixed["gradient"][0],saved["shared_plateau"]["probability_directional_derivative"]),
    ("all_PAD_objectives",pad_values,[0.]*6),
])

diagnostic_rows=[]
for stored,(name,b,w) in zip(saved["points"],snapshots):
    ps=[1/(1+math.exp(-b-w*x)) for x in cfg["contexts"]]
    kval=sum(bern_kl(.5,p) for p in ps)/3
    entropy=-sum(p*math.log(p)+(1-p)*math.log1p(-p) for p in ps)/3
    ref=sum(bern_kl(p,.25) for p in ps)/3
    diagnostic_rows.append((name+";diagnostics",[kval,entropy,ref,kval>.015],
                           [stored["diagnostics"][k] for k in ("full_old_current_kl","entropy","full_current_reference_kl","exceeds_1_5_target")]))
    diagnostic_rows.append((name+";exact_enumerated_k1",kval,stored["diagnostics"]["sampled_k1"]))
diagnostic_rows += [("negative_sample",[math.log(2/3),bern_kl(.5,.75)],
                     [saved["counterexamples"]["negative_sample"][k] for k in ("k1","full_kl")]),
                    ("old_current_reference_identity",[1.,0.,bern_kl(.5,.25)],
                     [saved["counterexamples"]["reference_roles"][k] for k in ("ratio","old_current_kl","current_reference_kl")])]
group("04_KL_entropy_roles_threshold",diagnostic_rows)


def identity(path):
    path=Path(path).resolve();data=path.read_bytes()
    return {"path":path.relative_to(ROOT).as_posix(),"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}


freeze=json.loads((ROOT/"research/reading/ppo-course-numerical-freeze.json").read_text(encoding="utf-8"))
storage=json.loads((LAB/"outputs/cpu-formal-v1/storage-checks.json").read_text(encoding="utf-8"))
frozen_rows=[("product;"+row["path"],identity(ROOT/row["path"]),row) for row in freeze["products"]]
frozen_rows += [("product_count",len(freeze["products"]),18),
                ("original_report_SHA",identity(report_path)["sha256"],"7c6b0147fcf7028bd3c34e85c9dd48b77085c0fd5a32f26e4dad647d5ddfff3b"),
                ("original_storage_binding",identity(report_path),storage["report"])]
archive=LAB/"archived-source/cpu-formal-v1/verify_saved.py"
arch_id=identity(archive)
frozen_rows.append(("old_archive_matches_generated_bytes",[arch_id["bytes"],arch_id["sha256"]],
                    [report["sources"][-1]["bytes"],report["sources"][-1]["sha256"]]))
group("05_frozen_package_and_history",frozen_rows)

# Execute only the actual mapping function AST, with a source-inventory-only
# continuation. This deliberately cannot call protocol.verify's numerical body,
# imports, oracle.differences, autograd, or any complete saved verifier.
verify_path=LAB/"verify_saved.py"
parsed=ast.parse(verify_path.read_text(encoding="utf-8"))
legacy=next(ast.literal_eval(node.value) for node in parsed.body if isinstance(node,ast.Assign)
            and any(isinstance(t,ast.Name) and t.id=="LEGACY_TOOL" for t in node.targets))
function=next(n for n in parsed.body if isinstance(n,ast.FunctionDef) and n.name=="verify_generation")
source_names=[Path(row["path"]).name for row in report["sources"]]
current_sources=[identity(LAB/name) for name in source_names]


def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False)


def inventory_only(mapped):
    if canonical(mapped["sources"]) != canonical(current_sources):
        raise ValueError("Exact source identity/inventory (isolated continuation)")
    return "source-inventory-only; numerical continuation not executed"


namespace={"Path":Path,"copy":copy,"__file__":str(verify_path),"LEGACY_TOOL":legacy,
           "ARCHIVE":archive,"protocol":SimpleNamespace(identity=identity,canonical=canonical,
                           SOURCE_NAMES=source_names,verify=inventory_only)}
exec(compile(ast.Module(body=[function],type_ignores=[]),str(verify_path),"exec"),namespace)
compat=namespace["verify_generation"]
compat_rows=[]
original=copy.deepcopy(report)
_,mapping=compat(report)
compat_rows += [("known_historical_mapping",mapping["historical_archive"],arch_id),
                ("input_report_not_mutated",report==original,True)]
current_report=copy.deepcopy(report);current_report["sources"][-1]=identity(verify_path)
_,current_mapping=compat(current_report)
compat_rows.append(("current_identity_needs_no_mapping",current_mapping["historical_archive"],None))


def rejected(label,changed):
    try:
        compat(changed)
    except ValueError:
        outcome=True
    else:
        outcome=False
    compat_rows.append((label,outcome,True))


for field,value in (("path","labs/elsewhere/verify_saved.py"),("bytes",1317),("sha256","0"*64)):
    changed=copy.deepcopy(report);changed["sources"][-1][field]=value
    rejected("legacy_unknown_"+field,changed)
for index in range(6):
    changed=copy.deepcopy(report);changed["sources"][index]["sha256"]="0"*64
    rejected("other_source_remains_exact;"+source_names[index],changed)
changed=copy.deepcopy(report);changed["sources"][-1]["extra"]=True
rejected("legacy_extra_key",changed)
changed=copy.deepcopy(report);changed["sources"].pop(0)
rejected("source_missing",changed)
changed=copy.deepcopy(report);changed["sources"][0],changed["sources"][1]=changed["sources"][1],changed["sources"][0]
rejected("source_order_changed",changed)
group("06_isolated_exact_legacy_mapping",compat_rows)

records=[row for g in groups for row in g["checks"]]
result={"status":"passed" if all(row["passed"] for row in records) else "failed",
        "group_count":len(groups),"named_comparisons":len(records),
        "leaf_comparisons":sum(row["leaf_comparisons"] for row in records),
        "max_absolute_error":max(row["max_absolute_error"] for row in records),
        "new_autograd_calls":0,"new_finite_difference_evaluations":0,"training_steps":0,"random_draws":0,
        "author_module_imports":0,"compatibility_only_function_calls":14,
        "compatibility_scope":"actual verify_generation AST with independent source-only continuation; no complete verifier called",
        "report_identity_after_review":identity(report_path),
        "review_script_identity":identity(Path(__file__)),"groups":groups}
out=ROOT/"research/reading/ppo-independent-analytic-results.json"
with out.open("x",encoding="utf-8",newline="\n") as handle:
    handle.write(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+"\n")
print(json.dumps({k:result[k] for k in ("status","group_count","named_comparisons","leaf_comparisons","max_absolute_error","new_autograd_calls","new_finite_difference_evaluations")}))
if result["status"]!="passed":raise SystemExit(1)
