"""One bounded independent analytic review; no Torch or Lab60 imports."""
from pathlib import Path
import hashlib
import json
import math
import platform

ROOT = Path(__file__).resolve().parent.parent
LAB = ROOT / "labs/60-policy-divergence"
f = json.loads((LAB / "fixture.json").read_text(encoding="utf-8"))
saved = json.loads((LAB / "outputs/cpu-formal-v1/report.json").read_text(encoding="utf-8"))["observations"]
groups = []


def compare(name, values):
    checks = []
    for key, analytic, stored in values:
        if isinstance(analytic, (int, float)):
            error = abs(analytic - stored)
            ok = error <= 1e-12
        else:
            error, ok = None, analytic == stored
        checks.append({"quantity": key, "analytic": analytic, "saved": stored,
                       "absolute_error": error, "passed": ok})
    groups.append({"name": name, "comparisons": checks})


def divergence(q, p):
    return math.fsum(a * (math.log(a) - math.log(b)) for a, b in zip(q, p) if a)


def vec_rows(name, a, b):
    return [(f"{name}[{i}]", x, y) for i, (x, y) in enumerate(zip(a, b))]


s = f["single_prefix"]
c, o, r = (s[key] for key in ("current", "old", "reference"))
K = divergence(c, r)
H = -math.fsum(p * math.log(p) for p in c)
v = saved["single"]["values"]
compare("01_direction_and_entropy", [
    ("KL(c||r)", K, v["current_reference_kl"]),
    ("KL(r||c)", divergence(r, c), v["reference_current_kl"]),
    ("KL(old||c)", divergence(o, c), v["old_current_kl"]),
    ("entropy", H, v["entropy"]),
    ("uniform_reference", math.log(3) - H, v["uniform_reference_kl"]),
])

ell = [math.log(a / b) for a, b in zip(c, r)]
k2 = [e * e / 2 for e in ell]
k3 = [b / a - 1 + e for a, b, e in zip(c, r, ell)]
gap = f["support_cases"][0]
gap_active = [(q, p) for q, p in zip(gap["q"], gap["p"]) if q > 0]
gap_k1 = math.fsum(q * math.log(q / p) for q, p in gap_active)
gap_k3 = math.fsum(p - q + q * math.log(q / p) for q, p in gap_active)
compare("02_estimators_and_support_gap", [
    ("k1_mean", math.fsum(a*b for a,b in zip(c, ell)), saved["single"]["estimates"]["mean_k1"]),
    ("k2_mean", math.fsum(a*b for a,b in zip(c, k2)), saved["single"]["estimates"]["mean_k2"]),
    ("k3_mean", math.fsum(a*b for a,b in zip(c, k3)), saved["single"]["estimates"]["mean_k3"]),
    ("support_gap_KL", gap_k1, saved["support"][0]["kl"]),
    ("support_gap_k3", gap_k3, saved["support"][0]["k3_mean"]),
])

# Differentiate each finite summand with the softmax probability Jacobian.
# Neither an autograd package nor the author's closed-form oracle is imported.
jac = [[c[i] * (int(i == j) - c[j]) for j in range(3)] for i in range(3)]
full = [math.fsum(jac[i][j] * (ell[i] + 1) for i in range(3)) for j in range(3)]
old1 = [-math.fsum(o[i] * jac[i][j] / c[i] for i in range(3)) for j in range(3)]
old3 = [math.fsum((1 - o[i] / c[i]) * jac[i][j] for i in range(3)) for j in range(3)]
direct1 = [math.fsum(jac[i][j] for i in range(3)) for j in range(3)]
direct3 = [math.fsum((1 - r[i] / c[i]) * jac[i][j] for i in range(3)) for j in range(3)]
corrected3 = [direct3[j] + math.fsum(k3[i] * jac[i][j] for i in range(3)) for j in range(3)]
gradient_rows = []
for name, result in (("current_full", full), ("old_k1", old1), ("old_k3", old3),
                     ("current_direct_k1", direct1), ("current_direct_k3", direct3),
                     ("current_corrected_k3", corrected3)):
    gradient_rows += vec_rows(name, result, saved["single"]["gradients"][name]["gradient"])
gradient_rows.append(("corrected_k3_proxy_value", math.fsum(c[i]*k3[i]*(1+math.log(c[i])) for i in range(3)),
                      saved["single"]["gradients"]["current_corrected_k3"]["autograd_objective_value"]))
compare("03_fixed_old_and_current_gradients", gradient_rows)

t = f["tree"]
p, ref, old = (t[key] for key in ("current_probability_A", "reference_probability_A", "old_probability_A"))
paths = ((1, 1), (1, 0), (0, 1), (0, 0))
prob, reference_prob, derivatives, token_logs, future_samples = [], [], [], [], []
for first, second in paths:
    branch = 1 if first else 2
    a = p[0] if first else 1-p[0]
    b = p[branch] if second else 1-p[branch]
    ar = ref[0] if first else 1-ref[0]
    br = ref[branch] if second else 1-ref[branch]
    prob.append(a*b)
    reference_prob.append(ar*br)
    row = [0.0] * 3
    row[0] = (1 if first else -1) * p[0]*(1-p[0])*b
    row[branch] = a * (1 if second else -1) * p[branch]*(1-p[branch])
    derivatives.append(row)
    l0, l1 = math.log(a/ar), math.log(b/br)
    token_logs.append((l0,l1))
    score_row = [0.0] * 3
    score_row[0] = (first-p[0])*(l0+l1)
    score_row[branch] = (second-p[branch])*l1
    future_samples.append(score_row)
sequence_gradient = [math.fsum(derivatives[i][j]*(1+math.log(prob[i]/reference_prob[i])) for i in range(4)) for j in range(3)]
local = [divergence([a,1-a],[b,1-b]) for a,b in zip(p,ref)]
prefix_extra = p[0]*(1-p[0])*(local[1]-local[2])
frozen_root = p[0]*(1-p[0])*math.log(p[0]*(1-ref[0])/(ref[0]*(1-p[0])))
future = [math.fsum(prob[i]*future_samples[i][j] for i in range(4)) for j in range(3)]
st = saved["tree"]
compare("04_sequence_and_prefix", [
    ("sequence_KL", divergence(prob,reference_prob), st["sequence_kl"]),
    ("prefix_chain", local[0]+p[0]*local[1]+(1-p[0])*local[2], st["prefix_chain_kl"]),
    ("old_prefix", local[0]+old[0]*local[1]+(1-old[0])*local[2], st["old_prefix_value"]),
    ("root_prefix_derivative", prefix_extra, st["root_prefix_derivative"]),
    ("frozen_root", frozen_root, st["frozen_prefix"]["gradient"][0]),
] + vec_rows("sequence_gradient", sequence_gradient, st["full"]["gradient"])
  + vec_rows("future_score", future, st["future_score_gradient"]))

d = f["variable_length_layout"]
a,b = d["current_continue_probability"],d["current_second_A_probability"]
ar,br = d["reference_continue_probability"],d["reference_second_A_probability"]
lp = [a*b,a*(1-b),1-a]
lr = [ar*br,ar*(1-br),1-ar]
row_sums = [math.log(x/y) for x,y in zip(lp,lr)]
sl = saved["layout_before"]
compare("05_variable_length_reductions", [
    ("episode_sum_mean", math.fsum(row_sums)/3, sl["episode_sum_mean"]),
    ("whole_token_mean", math.fsum(row_sums)/5, sl["whole_token_mean"]),
    ("per_episode_length_mean", (row_sums[0]/2+row_sums[1]/2+row_sums[2])/3, sl["per_episode_length_mean"]),
    ("true_sequence_KL", divergence(lp,lr), sl["true_sequence_kl"]),
] + vec_rows("fixed_batch_parameter_gradient", [(2*(1-a)-a)/5,((1-b)-b)/5], sl["parameter_gradient"]))

R,beta,scale = s["reward"],s["beta"],s["reward_and_beta_scale"]
reward_value = math.fsum(a*b for a,b in zip(c,R))
reward_gradient = [math.fsum(jac[i][j]*R[i] for i in range(3)) for j in range(3)]
reward_rows = []
for name,ra,ba in (("base",1,1),("scale_both",scale,scale),("scale_reward_only",scale,1)):
    stored = saved["single"]["reward_objectives"][name]
    reward_rows.append((name+"_value",ra*reward_value-ba*beta*K,stored["autograd_objective_value"]))
    reward_rows += vec_rows(name+"_gradient",[ra*reward_gradient[j]-ba*beta*full[j] for j in range(3)],stored["gradient"])
compare("06_reward_scaling",reward_rows)

missing = f["support_cases"][1]
infinite = any(q>0 and p==0 for q,p in zip(missing["q"],missing["p"]))
compare("07_missing_comparison_support",[("necessarily_infinite", "infinite" if infinite else "finite",saved["support"][1]["status"])])

all_checks = [c for g in groups for c in g["comparisons"]]
paths_to_bind = ["research/reading/kl-course-1104.md", "research/kl-independent-analytic-review.py"]
paths_to_bind += ["labs/60-policy-divergence/"+n for n in ("mechanisms.py","oracle.py","checks.py","run_lab.py","verify_saved.py","fixture.json","sources.json","requirements.txt","README.md","outputs/cpu-formal-v1/report.json","outputs/cpu-formal-v1/identity.json")]
identities = [{"path":p,"sha256":hashlib.sha256((ROOT/p).read_bytes()).hexdigest()} for p in paths_to_bind]
result = {"status":"passed" if all(c["passed"] for c in all_checks) else "failed",
          "method":"independent finite scalar differentiation and enumeration; no author module imports",
          "python":platform.python_version(),"group_count":len(groups),"scalar_or_status_comparisons":len(all_checks),
          "max_absolute_error":max(c["absolute_error"] or 0 for c in all_checks),
          "new_autograd_calls":0,"new_finite_difference_evaluations":0,"training_steps":0,"random_draws":0,
          "reviewed_identities":identities,"groups":groups}
destination = ROOT / "research/reading/kl-independent-analytic-results.json"
with destination.open("x",encoding="utf-8",newline="\n") as handle:
    handle.write(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+"\n")
print(json.dumps({k:result[k] for k in ("status","group_count","scalar_or_status_comparisons","max_absolute_error","new_autograd_calls","new_finite_difference_evaluations")},ensure_ascii=False))
if result["status"] != "passed":
    raise SystemExit(1)
