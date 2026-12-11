"""Check V3.2 equations 7–9 by enumeration, using the book's two fixed lab implementations."""
from hashlib import sha256
import json
import math
from pathlib import Path
from runpy import run_path

import torch

ROOT = Path(__file__).resolve().parents[2]
POLICY = ROOT / "labs/60-policy-divergence"
GROUP = ROOT / "labs/62-group-relative-objectives/mechanisms.py"


def single_prefix(sample, lab, baseline):
    old = lab["tensor"](sample["old"])
    reference = lab["tensor"](sample["reference"])
    logits = lab["tensor"]([math.log(p) for p in sample["current"]], grad=True)
    current = logits.softmax(0)
    k3 = lab["ks"](current, reference)[2]
    ratio = current / old
    values = {
        "exact": lab["kl"](current, reference),
        "old_only": (old * k3).sum(),
        "detached": (old * ratio.detach() * k3).sum(),
        "equation_7": (old * ratio * k3).sum(),
    }
    answers = {}
    for name, loss in values.items():
        grad, = torch.autograd.grad(loss, logits, retain_graph=True)
        answers[name] = dict(value=loss.item(), gradient=grad.tolist())

    exact = answers["exact"]
    for name, target in [("equation_7", "current_full"), ("detached", "current_direct_k3")]:
        assert abs(answers[name]["value"] - exact["value"]) < 1e-14
        assert math.dist(answers[name]["gradient"], baseline["gradients"][target]["gradient"]) < 1e-14
    analytic = [p * (math.log(p / ref) - exact["value"]) for p, ref in zip(sample["current"], sample["reference"])]
    assert math.dist(analytic, answers["equation_7"]["gradient"]) < 1e-14
    assert math.dist(analytic, answers["detached"]["gradient"]) > .01
    return answers


def tree_expectations(tree, baseline):
    # Enumerate two decisions. The first action determines which prefix will be visited.
    old, current, ref = [tree[key + "_probability_A"] for key in ("old", "current", "reference")]
    def action(p, state, token):
        return p[state] if token == "A" else 1 - p[state]

    paths = []
    for first, second in tree["paths"]:
        probability, prefix_ratio = 1., 1.
        local_only, cumulative = 0., 0.
        for state, token in [(0, first), (1 if first == "A" else 2, second)]:
            o, q, r = [action(p, state, token) for p in (old, current, ref)]
            probability *= o
            weighted = (q / o) * (r / q - math.log(r / q) - 1)
            local_only += weighted
            cumulative += prefix_ratio * weighted
            prefix_ratio *= q / o
        paths.append(dict(path=first+second, old_mass=probability, local_only=local_only, cumulative=cumulative))
    result = {k: sum(p["old_mass"] * p[k] for p in paths) for k in ("local_only", "cumulative")}
    assert abs(result["cumulative"] - baseline["sequence_kl"]) < 1e-14
    assert abs(result["local_only"] - baseline["old_prefix_value"]) < 1e-14
    assert abs(result["local_only"] - result["cumulative"]) > .001
    return dict(paths=paths, expected=result, direct_sequence_kl=baseline["sequence_kl"])


def sequence_masks(sample):
    # Synthetic policy is prefix-independent in this four-response example.
    responses = ["A", "AC", "AA", "CC"]
    rewards = [0, 0, 1, 1]
    stats = run_path(str(GROUP))["stats"](rewards, 0)
    advantages = stats["advantages"]["centered"]
    assert advantages == [-.5, -.5, .5, .5]
    delta, beta, epsilon = .2, sample["beta"], .2
    rows = []
    for response, advantage in zip(responses, advantages):
        indices = [sample["event_ids"].index(x) for x in response]
        ratios = [sample["current"][i] / sample["old"][i] for i in indices]
        divergence = -sum(math.log(r) for r in ratios) / len(response)
        keep = int(not (advantage < 0 and divergence > delta))
        surrogate = 0.
        penalty = 0.
        for i, ratio in zip(indices, ratios):
            clipped = max(1 - epsilon, min(1 + epsilon, ratio))
            surrogate += min(ratio * advantage, clipped * advantage)
            u = sample["reference"][i] / sample["current"][i]
            penalty += beta * ratio * (u - math.log(u) - 1)
        objective = (keep * surrogate - penalty) / len(response)
        rows.append(dict(response=response, advantage=advantage, log_mean=divergence, mask=keep,
                         surrogate=surrogate / len(response), penalty=penalty / len(response), objective=objective))
    assert [r["mask"] for r in rows] == [0, 1, 1, 1]
    assert rows[0]["objective"] == -rows[0]["penalty"] < 0
    assert rows[3]["log_mean"] < 0
    return dict(delta=delta, epsilon=epsilon, beta=beta, rewards=rewards, rows=rows,
                group_mean=sum(r["objective"] for r in rows) / len(rows))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    lab = run_path(str(POLICY / "mechanisms.py"))
    fixture = run_path(str(POLICY / "oracle.py"))["load_fixture"]()
    baseline = lab["measure"](fixture)
    source = json.loads((ROOT / "research/manifests/dsa-history-20261211.json").read_bytes())["report"]
    files = [POLICY / "fixture.json", POLICY / "mechanisms.py", POLICY / "oracle.py", GROUP]
    result = dict(report=source, torch=torch.__version__, device="cpu",
                  sha256={f.relative_to(ROOT).as_posix(): sha256(f.read_bytes()).hexdigest() for f in files},
                  single_prefix=single_prefix(fixture["single_prefix"], lab, baseline["single"]),
                  tree=tree_expectations(fixture["tree"], baseline["tree"]),
                  masks=sequence_masks(fixture["single_prefix"]))
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(result, indent=2, allow_nan=False) + "\n").encode())
    print(result["single_prefix"], result["tree"]["expected"], result["masks"])
