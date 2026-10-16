"""Original deterministic teaching arithmetic; no learned model or upstream execution."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import platform

import numpy as np


KERNELS = (10, 3, 3, 3, 3, 2, 2)
STRIDES = (5, 2, 2, 2, 2, 2, 2)


def softmax(logits, temperature=1.0):
    if temperature <= 0:
        raise ValueError("Temperature must be positive")
    z = np.asarray(logits, dtype=np.float64) / temperature
    e = np.exp(z - np.max(z))
    return e / e.sum()


def entropy(p):
    p = np.asarray(p, dtype=np.float64)
    positive = p > 0
    return float(-np.sum(p[positive] * np.log(p[positive])))


def geometric_count(n):
    for k, s in zip(KERNELS, STRIDES):
        if n < k:
            return 0
        n = (n - k) // s + 1
    return n


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    checks, authored = [], {"kind": "author_specified_arrays_not_model_outputs", "kernels": KERNELS, "strides": STRIDES}

    def check(name, passed, expected, observed):
        checks.append({"id": name, "passed": bool(passed), "expected": expected, "observed": observed})

    n, jump, field = 16000, 1, 1
    layers = []
    for i, (k, s) in enumerate(zip(KERNELS, STRIDES), 1):
        n = (n - k) // s + 1
        field += (k - 1) * jump
        jump *= s
        layers.append({"layer": i, "kernel": k, "stride": s, "length": n, "jump": jump, "convolution_support": field})
    check("C01", [r["length"] for r in layers] == [3199, 1599, 799, 399, 199, 99, 49] and (jump, field) == (320, 400),
          "Valid-convolution length chain and320-sample jump/400-sample geometric support", layers)

    lengths = [399, 400, 719, 720, 16000, 480000]
    counts = [geometric_count(v) for v in lengths]
    check("C02", counts == [0, 1, 1, 2, 49, 1499], "Geometric counts0/1/1/2/49/1499", {"input_lengths": lengths, "output_counts": counts, "real_encoder_executed": False})

    supports = [{i} for i in range(1040)]
    for k, stride in zip(KERNELS, STRIDES):
        supports = [set().union(*supports[start:start+k]) for start in range(0, len(supports)-k+1, stride)]
    expected_sets = [set(range(a, a+400)) for a in [0, 320, 640]]
    check("C03", supports == expected_sets, "Independent set propagation covers[0,400),[320,720),[640,1040)",
          [{"first": min(s), "stop_exclusive": max(s)+1, "count": len(s)} for s in supports])

    z = np.arange(20, dtype=np.float64).reshape(10, 2) / 10
    target = z.copy()
    positions = sorted(set().union(*(set(range(start, start+3)) for start in [2, 4])))
    context = z.copy()
    context[positions] = [-1.0, -1.0]
    authored["mask_example"] = {"z": z.tolist(), "starts": [2, 4], "span": 3, "replacement": [-1.0, -1.0], "context_input": context.tolist(), "target_input": target.tolist()}
    check("C04", positions == [2, 3, 4, 5, 6] and np.array_equal(target, z),
          "Overlapping spans mask5 positions, not6; separate target values remain unmasked", {"masked_positions": positions, "count": len(positions), "target_unchanged": bool(np.array_equal(target, z))})

    books = np.array([[[1., 0.], [0., 1.]], [[2., 0.], [0., 2.]]])
    indices = np.array([[0, 1], [1, 0]], dtype=np.int64)
    joined = np.array([np.concatenate([books[g, idx[g]] for g in range(2)]) for idx in indices])
    projection = np.array([[1., 0., 1., 0.], [0., 1., 0., 1.]])
    q = joined @ projection.T
    authored["product_code_example"] = {"codebooks": books.tolist(), "indices": indices.tolist(), "joined": joined.tolist(), "projection": projection.tolist(), "q": q.tolist(), "indices_dtype": str(indices.dtype), "q_dtype": str(q.dtype)}
    check("C05", np.array_equal(joined, [[1,0,0,2],[0,1,2,0]]) and np.array_equal(q, [[1,2],[2,1]]),
          "Two indices select code vectors, concatenate and linearly project; the output vector is not an integer token",
          {"index_shape": list(indices.shape), "joined_shape": list(joined.shape), "q_shape": list(q.shape), "possible_index_combinations": 4, "q": q.tolist()})

    logits = np.array([math.log(3), 0.0])
    temperatures = [0.5, 1., 2.]
    distributions = [softmax(logits, t) for t in temperatures]
    outside = [(np.exp(logits)/t) / np.sum(np.exp(logits)/t) for t in temperatures]
    expected = [0.9, 0.75, math.sqrt(3)/(math.sqrt(3)+1)]
    authored["temperature_example"] = {"logits": logits.tolist(), "fixed_noise": [0., 0.], "tau": temperatures}
    check("C06", np.allclose([p[0] for p in distributions], expected, atol=1e-12, rtol=0) and all(np.argmax(p) == 0 for p in distributions) and np.allclose(outside, [[.75,.25]]*3, atol=1e-12, rtol=0),
          "Inside-exponent temperatures change probabilities, outside common factors cancel; fixed-noise argmax remains0",
          {"tau": temperatures, "correct_probabilities": [p.tolist() for p in distributions], "outside_exponent_probabilities": [p.tolist() for p in outside], "hard_indices": [int(np.argmax(p)) for p in distributions]})

    weights = np.array([2., -1.])
    p = softmax(logits)
    analytic = p * (weights - float(p @ weights))
    step = 1e-6
    soft_fd, hard_fd = [], []
    for axis in range(2):
        delta = np.zeros(2);delta[axis] = step
        soft_fd.append(float((softmax(logits+delta) @ weights-softmax(logits-delta) @ weights)/(2*step)))
        hard_fd.append(float((weights[np.argmax(logits+delta)]-weights[np.argmax(logits-delta)])/(2*step)))
    error = float(np.max(np.abs(np.array(soft_fd)-analytic)))
    check("C07", np.allclose(analytic, [.5625,-.5625], atol=1e-12, rtol=0) and error < 1e-8 and hard_fd == [0.,0.],
          "Soft surrogate gradient[.5625,-.5625] agrees with finite differences<1e-8; local hard objective gradient0",
          {"analytic_soft_gradient": analytic.tolist(), "soft_finite_difference": soft_fd, "hard_finite_difference": hard_fd, "max_error": error, "epsilon": step})

    c = np.array([1., 0.]);positive=np.array([1.,0.]);negative=np.array([0.,1.])
    cosines = np.array([c @ v/(np.linalg.norm(c)*np.linalg.norm(v)) for v in [positive,negative]])
    contrast_p, sharp_p = softmax(cosines, 1.), softmax(cosines, .1)
    contrast_loss = float(-np.log(contrast_p[0]))
    authored["contrastive_example"] = {"c": c.tolist(), "positive": positive.tolist(), "negative": negative.tolist(), "kappa": [1.0,0.1]}
    check("C08", abs(contrast_loss-math.log1p(math.exp(-1))) < 1e-12 and sharp_p[0] > .9999,
          "Two-candidate contrastive loss log(1+exp(-1)); kappa controls similarity softmax separately from codebook tau",
          {"cosines": cosines.tolist(), "kappa1_probabilities": contrast_p.tolist(), "kappa1_loss": contrast_loss, "kappa0_1_probabilities": sharp_p.tolist()})

    with_duplicate = softmax([1.,1.,0.])
    duplicate_loss = float(-np.log(with_duplicate[0]))
    check("C09", duplicate_loss > contrast_loss and abs(contrast_p[0]-math.e/(math.e+1)) < 1e-12,
          "An exact duplicate target penalizes the positive unless excluded; exclusion returns the two-candidate result",
          {"included_duplicate_loss": duplicate_loss, "excluded_duplicate_loss": contrast_loss, "candidate_counts": [3,2], "relation": "exact target vector equality, not semantic equivalence"})

    per_position = np.array([[.9,.1],[.1,.9]])
    average = per_position.mean(axis=0)
    aggregate_h = entropy(average)
    mean_h = float(np.mean([entropy(row) for row in per_position]))
    check("C10", abs(aggregate_h-math.log(2)) < 1e-12 and abs(math.exp(aggregate_h)-2) < 1e-12 and aggregate_h > mean_h,
          "Entropy of mean probability is log2, not the mean per-position entropy",
          {"per_position_probabilities": per_position.tolist(), "mean_probabilities": average.tolist(), "entropy_of_mean": aggregate_h, "mean_entropy": mean_h, "aggregate_perplexity": math.exp(aggregate_h)})

    diversity = []
    for label, probs in [("uniform", [.5,.5]), ("skewed", [.8,.2]), ("collapsed", [1.,0.])]:
        h=entropy(probs)
        diversity.append({"case":label,"p":probs,"entropy":h,"negative_entropy_loss":-h/2,"perplexity_penalty":1-math.exp(h)/2})
    offsets=[r['perplexity_penalty']-r['negative_entropy_loss'] for r in diversity]
    check("C11", diversity[0]['negative_entropy_loss'] < diversity[1]['negative_entropy_loss'] < diversity[2]['negative_entropy_loss'] and diversity[0]['perplexity_penalty'] < diversity[1]['perplexity_penalty'] < diversity[2]['perplexity_penalty'] and max(offsets)-min(offsets) > .01,
          "Both regularizers prefer uniform usage, but their values do not differ by a constant", diversity)

    signal = np.array([1.,3.,5.,7.]);extended=np.concatenate([signal,[100.,100.]])
    normalized=(signal-signal.mean())/signal.std()
    normalized_extended=(extended-extended.mean())/extended.std()
    max_diff=float(np.max(np.abs(normalized-normalized_extended[:4])))
    check("C12", max_diff>.1, "Global normalization can change an earlier local segment when distant samples change",
          {"input":signal.tolist(),"extended_input":extended.tolist(),"normalized_original":normalized.tolist(),"normalized_prefix_after_append":normalized_extended[:4].tolist(),"max_difference":max_diff,"scope":"authored normalization arithmetic; no real encoder or GroupNorm execution"})

    (args.out/'authored-cases.json').write_text(json.dumps(authored,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    report={"kind":"original_representation_arithmetic","environment":{"python":platform.python_version(),"numpy":np.__version__,"device":"cpu"},
            "script_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "spec_sha256":hashlib.sha256(Path(__file__).with_name('REPRESENTATION_SPEC_V1.md').read_bytes()).hexdigest(),
            "authored_cases_sha256":hashlib.sha256((args.out/'authored-cases.json').read_bytes()).hexdigest(),
            "checks":checks,"passed":all(r['passed'] for r in checks),
            "limits":["No Fairseq or pretrained-model execution","No random Gumbel draws or learned codebooks","No ASR or codec quality, no listening","Convolution-only geometry is not full normalized/contextual model dependence"]}
    (args.out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({'checks':len(checks),'passed':report['passed'],'output':str(args.out)}))
    if not report['passed']:raise SystemExit(1)


if __name__ == '__main__':
    main()
