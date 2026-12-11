"""Replay specific arithmetic claims using the original four labs on CPU."""
from fractions import Fraction
from importlib import import_module, util
from itertools import combinations
import math
from pathlib import Path
import platform
import sys

import torch

from part17_reader_zip import HERE, ROOT, digest, read, write

routes = import_module("study-routes-links")
RESULT = HERE / "study-routes-examples.json"


def replay():
    inputs = {}
    def lab(loc):
        path = ROOT / "labs" / loc
        inputs[loc] = digest(path)
        spec = util.spec_from_file_location(path.parent.name, path)
        mod = util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    small = lab("193-microbatch-reduction/inspect_run.py")
    olmo = lab("47-olmo-training/mechanisms.py")
    mimo = lab("18-mimo-evidence/mimo_evidence.py")
    gemini = lab("42-gemini-evaluation/mechanisms.py")
    manifest = read(routes.AFTER)
    assert manifest["commit"] == routes.EDIT
    def passage(label, snippet):
        r, = [x for x in manifest["passages"] if any(t[0] == label for t in x["links"])]
        line = (ROOT / "docs/zh-cn" / (r["slug"] + ".md")).read_text("utf8").splitlines()[r["line"] - 1]
        assert snippet in line
        return r["slug"] + "#" + r["anchor"]

    # Keep the sum of weights at one. Check every way to split eight valid positions.
    ratios = []
    for n in range(1, 8):
        xs = [list(range(n)), list(range(n, 8))]
        sample = dict(inputs=xs, labels=xs)
        mask = [[True] * len(r) for r in xs]
        def weights(name):
            return [w for _, _, w in small.contributions(sample, mask, name)]
        token, micro = weights("token_mean"), weights("micro_mean")
        assert token == [1/8] * 8 and math.isclose(sum(micro), 1)
        assert micro == [1/(2*n)] * n + [1/(2*(8-n))] * (8-n)
        ratio = Fraction(8-n, n)
        assert math.isclose(micro[0]/micro[-1], float(ratio))
        ratios.append([n, 8-n, str(ratio)])
    assert ratios[1] == [2, 6, "3"]

    # Set logsumexp to 2 using an uneven, exactly normalized pair of probabilities.
    scores = torch.tensor([[2 + math.log(.25), 2 + math.log(.75)]], dtype=torch.float64, device="cpu")
    labels = torch.tensor([1], device="cpu")
    loss = []
    for offset in (0., -1., -2., -3.):
        shift = torch.tensor(offset, dtype=scores.dtype, device="cpu", requires_grad=True)
        ce, z = olmo.losses(scores + shift, labels, multiplier=1.)
        dc, = torch.autograd.grad(ce, shift, retain_graph=True)
        dz, = torch.autograd.grad(z, shift)
        actual = [t.item() for t in (ce, z, dc, dz)]
        target = [-math.log(.75), (2+offset)**2, 0., 2*(2+offset)]
        assert all(math.isclose(a, b, abs_tol=1e-12, rel_tol=0.) for a,b in zip(actual, target, strict=True))
        loss.append([offset, *actual])
    assert [round(r[2]) for r in loss[:2]] == [4, 1]

    # Enumerate success subsets without the two labs' closed forms.
    events = 0
    worst = 0.
    for n in range(1, 13):
        for k in range(1, n+1):
            first = [group[0] for group in combinations(range(n), k)]
            for c in range(n+1):
                exact = Fraction(sum(i < c for i in first), len(first))
                assert mimo.pass_at_k(n, c, k) == exact
                worst = max(worst, abs(gemini.pass_at_k(n, c, k) - float(exact)))
                events += 1
    assert worst < 1e-14
    assert mimo.pass_at_k(4, 1, 1) == Fraction(1,4)
    assert mimo.pass_at_k(4, 1, 2) == Fraction(3,6)
    assert mimo.pass_at_k(6, 1, 6) == 1

    summaries = []
    for inputs_one, expected in [([1,1,0], [2/3,1,2/3,1]), ([.5,.5,0], [1/3,.5,0,0])]:
        r = gemini.summarize_attempts([inputs_one])
        values = [r[key] for key in ("mean_single_attempt_score", "oracle_best_partial_score",
                                     "mean_single_attempt_full_success", "tasks_with_any_full_success")]
        assert values == expected
        summaries.append(dict(input=inputs_one, **r))

    return dict(commit=routes.EDIT, script=digest(Path(__file__)), python=platform.python_version(),
                torch=torch.__version__, device="cpu", inputs=inputs, model_runs=0,
                microbatch=dict(source=passage("小批次实验", "前一份中每个目标的权重是后一份的三倍"),
                                columns=["left", "right", "left_to_right_position_weight"], rows=ratios),
                z_loss=dict(source=passage("单参数循环", "从 4 降到 1"), multiplier=1,
                            columns=["shift", "ce", "z", "d_ce", "d_z"], rows=loss),
                subsets=dict(source=passage("两两组合实验", "按次平均的分子贡献一次"),
                             one_success_of_four={"k1":"1/4", "k2":"3/6"}, maximum_n=12,
                             cases=events, max_abs_error=worst),
                scores=dict(source=passage("允许部分得分时的三种统计", "改成只得半分"), rows=summaries))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable checks")
    result = replay()
    if sys.argv[1:] == ["--write"]:
        write(RESULT, result)
    else:
        assert not sys.argv[1:] and result == read(RESULT)
    print(result["microbatch"]["rows"][1], result["z_loss"]["rows"][:2], result["subsets"])
