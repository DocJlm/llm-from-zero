"""Independent, deterministic reviewer arithmetic; no model or external service."""
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import random
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("reviewed_lab19", ROOT / "labs/19-mimo-v2-flash/mimo_v2_arithmetic.py")
lab = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(lab)


def probabilities(z):
    # Deliberately independent implementation; moderate input range in this check.
    exps = [math.exp(v) for v in z]
    return [v / sum(exps) for v in exps]


def divergence(z, q):
    return sum(p * math.log(p / t) for p, t in zip(probabilities(z), q))


def finite_difference(fn, z):
    h = 1e-5
    ans = []
    for j in range(len(z)):
        plus, minus = list(z), list(z)
        plus[j] += h
        minus[j] -= h
        ans.append((fn(plus) - fn(minus)) / (2*h))
    return ans


def error(a, b):
    return max(abs(x-y) for x, y in zip(a, b))


def main():
    rng = random.Random(619)
    worst_direct = worst_expectation = worst_frozen = worst_sink = 0
    for _ in range(60):
        size = rng.randint(2, 6)
        z = [rng.uniform(-2, 2) for _ in range(size)]
        p = probabilities(z)
        q = probabilities([rng.uniform(-2, 2) for _ in z])
        mu = probabilities([rng.uniform(-2, 2) for _ in z])
        numeric = finite_difference(lambda v: divergence(v, q), z)
        worst_direct = max(worst_direct, error(numeric, lab.direct_kl_gradient(p, q)))
        worst_expectation = max(worst_expectation, error(numeric, lab.expected_rollout_gradient(p, q, mu)))
        token = rng.randrange(size)
        weight, advantage = p[token]/mu[token], math.log(q[token]/p[token])
        frozen = finite_difference(lambda v: -weight*advantage*math.log(probabilities(v)[token]), z)
        worst_frozen = max(worst_frozen, error(frozen, lab.sample_score_gradient(p, q, mu, token)))
        sink = rng.uniform(-2, 2)
        values = [[rng.uniform(-3, 3) for _ in range(3)] for _ in z]
        normal = probabilities(z)
        normal_output = [sum(w*row[j] for w, row in zip(normal, values)) for j in range(3)]
        mass = sum(math.exp(v) for v in z)/(sum(math.exp(v) for v in z)+math.exp(sink))
        expected = [mass*x for x in normal_output]
        worst_sink = max(worst_sink, error(expected, lab.sink_attention(z, values, sink)["output"]))
    assert max(worst_direct, worst_expectation, worst_frozen, worst_sink) < 1e-7

    # Pull layer and width conditions from the independently cached config.
    config_path = ROOT / ".references/huggingface/XiaomiMiMo/MiMo-V2-Flash/1afd314a2406c282e0956375c34a676501c78649/config.json"
    raw = config_path.read_bytes()
    config = json.loads(raw)
    assert hashlib.sha256(raw).hexdigest() == "3f04b3a6c7edc7062e2501dd83a7726c73a1a0383494c7dd4a8a9ab6ca046d79"
    assert list(lab.LAYER_PATTERN) == config["hybrid_layer_pattern"]
    caches = []
    for length in (1, 64, 128, 129, 256, 32768, 262144):
        total = 0
        # K and V counted separately, using per-layer configuration.
        for local in config["hybrid_layer_pattern"]:
            heads = config["swa_num_key_value_heads" if local else "num_key_value_heads"]
            kd = config["swa_head_dim" if local else "head_dim"]
            vd = config["swa_v_head_dim" if local else "v_head_dim"]
            slots = min(length, config["sliding_window"]) if local else length
            total += heads*slots*kd*2 + heads*slots*vd*2
        assert total == lab.kv_budget(length)["main_bytes"]
        caches.append({"positions": length, "bytes": total, "GiB": total/2**30})

    # Both exact threshold endpoints must be retained; values outside dropped.
    p, q, mu = [.25, .75], [.5, .5], [.5, .5]
    assert lab.sample_score_gradient(p,q,mu,0,(.5,1.5)) == lab.sample_score_gradient(p,q,mu,0)
    assert lab.sample_score_gradient(p,q,mu,1,(.5,1.5)) == lab.sample_score_gradient(p,q,mu,1)
    mu = [.9, .1]
    discarded = lab.expected_rollout_gradient(p,q,mu,(.5,2))
    assert discarded == [0, 0]
    clamped = [sum(mu[k]*min(2,max(.5,p[k]/mu[k]))*math.log(p[k]/q[k])*(int(k==j)-p[j]) for k in range(2)) for j in range(2)]
    assert max(map(abs,clamped)) > .1

    z, q, mu, token = [.4,-.2,.8], [.2,.5,.3], [.6,.2,.2], 0
    p = probabilities(z)
    proper = lab.sample_score_gradient(p,q,mu,token)
    def unfrozen(v):
        prob = probabilities(v)[token]
        return -(prob/mu[token])*math.log(q[token]/prob)*math.log(prob)
    wrong = finite_difference(unfrozen, z)
    assert error(proper, wrong) > .1
    updated = [v-.1*g for v,g in zip(z,lab.direct_kl_gradient(p,q))]
    assert divergence(updated,q) < divergence(z,q)
    assert probabilities(updated)[1] > p[1]

    paths = [ROOT/"labs/19-mimo-v2-flash"/n for n in ("mimo_v2_arithmetic.py","check_examples.py","README.md")]
    paths += [ROOT/"docs/zh-cn"/part/"mimo-v2-flash.md" for part in ("models","papers","labs")]
    result = {
        "scope": "60 deterministic finite-difference/arithmetic cases; config cache checks; no MiMo forward pass or model training",
        "seed": 619,
        "worst_absolute_errors": {"direct_kl":worst_direct,"importance_expected":worst_expectation,"frozen_single_sample":worst_frozen,"sink_factorization":worst_sink},
        "cache_from_config": caches,
        "discard_counterexample": {"p": [.25,.75],"q": [.5,.5],"mu": [.9,.1],"bounds":[.5,2],"discard_gradient":discarded,"clamp_gradient":clamped},
        "stopgrad_counterexample": {"frozen":proper,"unfrozen":wrong},
        "exercise_update": {"old_kl":divergence(z,q),"new_kl":divergence(updated,q),"old_B":p[1],"new_B":probabilities(updated)[1]},
        "reviewed_file_sha256": {str(p.relative_to(ROOT)).replace("\\","/"):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
        "pdf_sha256": hashlib.sha256((ROOT/".references/papers/mimo-v2-flash-v2/source.pdf").read_bytes()).hexdigest(),
    }
    out = Path(__file__).with_name("mimo-v2-independent-check-results.json")
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__ == "__main__":
    main()
