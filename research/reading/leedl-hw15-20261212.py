"""Replay reviewed definitions only. Never execute a whole notebook or a data cell."""
from collections import OrderedDict
import ast
import hashlib
import json
from pathlib import Path
import platform
import sys

import numpy as np
import torch
from torch import nn
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parents[2]
UP = ROOT / ".references/datawhalechina/leedl-tutorial"
EXT = ROOT / ".references/leedl-meta-20261212"
LEDGER = ROOT / "research/manifests"
OUT = LEDGER / "leedl-hw15-20261212.json"
CLASS = "https://colab.research.google.com/drive/1oKRpCYcU7P6qXHna05Kd9EkG6h1HtxdN?usp=sharing"
PAPER = "https://proceedings.mlr.press/v70/finn17a/finn17a.pdf"


def inputs():
    repo = json.loads((LEDGER / "datawhalechina--leedl-tutorial.json").read_bytes())
    assert repo["commit"] == "42006a081f7bd9b977bd830cc6baa9c83b1dfa07"
    index = {x["path"]: x["blob_sha"] for x in repo["files"]}
    home = UP / "Homework/HW15_MetaLearning"
    records, cells = {}, {}
    for name, path, expected, url in [
        ("slide", home / "HW15.pdf", "b448cb9b159301a2f92efb2e5cf03b07b10bbb355d39bb625cb4ca10b49e4fb1", None),
        ("local", home / "HW15-MetaLearning.ipynb", "a5f7069daf4619746a7889b42bd2311a6639d803ae3ea74da7888c736da6abc8", None),
        ("public", EXT / "public.ipynb", "f9e916e9843d360ee99b96eb1bbc9e7c0e7c2201c56a35fad6f659bbebc78fc7", CLASS),
        ("paper", EXT / "finn17a.pdf", "e9f197b4b3a18c7d5f693e87442ce8ec7837726b4218451eb726565799612353", PAPER),
    ]:
        data = path.read_bytes()
        sha = hashlib.sha256(data).hexdigest()
        assert sha == expected, path
        row = {"source": url, "bytes": len(data), "sha256": sha}
        if not url:
            rel = path.relative_to(UP).as_posix()
            blob = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
            assert index[rel] == blob
            row.update(source=f"https://github.com/{repo['repository']}/blob/{repo['commit']}/{rel}", blob=blob)
        if path.suffix == ".ipynb":
            cells[name] = ["".join(c["source"]) for c in json.loads(data)["cells"]]
            row.update(cells=len(cells[name]))
            assert cells[name][35 if name == "local" else 40].count("https://arxiv.org/abs/1909.09157") == 2
        records[name] = row
    return records, cells


def load_functions(source, indices):
    env = dict(torch=torch, nn=nn, F=F, OrderedDict=OrderedDict, np=np, device="cpu")
    names = {"Classifier", "ConvBlock", "ConvBlockFunction", "calculate_accuracy",
             "create_label", "BaseSolver", "MetaSolver", "get_meta_batch", "model_init"}
    for i in indices:
        nodes = [s for s in ast.parse(source[i]).body if isinstance(s, (ast.FunctionDef, ast.ClassDef))]
        assert nodes and all(s.name in names for s in nodes)
        exec(compile(ast.Module(nodes, []), f"hw15-cell-{i}", "exec"), env)
    assert names <= env.keys()
    return env


class Tiny(nn.Module):
    def __init__(self, start):
        super().__init__()
        self.w = nn.Parameter(torch.tensor(start, dtype=torch.float64))
        self.trace = []

    def forward(self, x):
        return self.functional_forward(x, {"w": self.w})

    def functional_forward(self, x, params):
        self.trace.append([x[-1].item(), params["w"].item()])
        return x * params["w"]


def trial(func, *, alpha=.4, steps=1, start=0., q=1., train=True, **kwargs):
    model = Tiny(start)
    optimizer = torch.optim.SGD(model.parameters(), lr=.5)
    x = torch.tensor([0., 2., 0., q], dtype=torch.float64).reshape(1, 4, 1)
    loss, _ = func(model, optimizer, x, 2, 1, 1,
                   lambda pred, y: .5 * (pred[:, 0] - y).square().sum(),
                   inner_train_step=steps, inner_lr=alpha, train=train, **kwargs)
    return dict(loss=loss.item(), trace=model.trace, after=model.w.item(),
                grad=model.w.grad.item() if model.w.grad is not None else None)


def meta_grid(meta):
    rows = []
    for a in (0., .1, .25, .4):
        for n in (0, 1, 2, 3, 10):
            params = dict(steps=n, alpha=a)
            exact = trial(meta, **params)
            fo = trial(meta, **params, FO=True)
            assert exact["trace"] == fo["trace"] and exact["loss"] == fo["loss"]
            def loss_at(w):
                val = trial(meta, start=w, train=False, **params)
                assert val["grad"] is None and val["after"] == w
                return val["loss"]
            h = 1e-5
            diff = (loss_at(h) - loss_at(-h)) / (2*h)
            slope = (1 - 4*a)**n
            g = .5 * (1 - slope) - 1
            assert abs(fo["grad"] - g) < 1e-12
            assert abs(exact["grad"] - slope*g) < 1e-12
            assert abs(diff - exact["grad"]) < 1e-9
            rows.append(dict(alpha=a, steps=n, finite_difference=diff, loss=exact["loss"],
                             adapted=exact["trace"][-1][1], exact=exact["grad"], first_order=fo["grad"],
                             next_exact=loss_at(exact["after"]), next_first_order=loss_at(fo["after"])))
    return rows


def check_variant(name, env):
    base = env["BaseSolver"]
    assert trial(base) == trial(base, q=3.)
    val = trial(base, train=False)
    assert val["trace"] == [[2., 0.], [1., .8]] and val["after"] == 0.
    result = dict(base_train=trial(base), base_val=val)
    loader = torch.utils.data.DataLoader(torch.arange(10).view(5, 2, 1, 1, 1).expand(-1, -1, 1, 28, 28),
                                         batch_size=5, shuffle=False)
    try:
        groups, _ = env["get_meta_batch"](2, 1, 1, loader, iter(loader))
        order = groups[:, :, 0, 0, 0].tolist()
        assert order == [[0, 2, 4, 6, 8, 1, 3, 5, 7, 9]] * 2
        result["batch_order"] = order
    except AttributeError as exc:
        assert name == "public" and "next" in str(exc)
        result["batch_error"] = str(exc)
    torch.manual_seed(15)
    net = env["Classifier"](1, 5).eval()
    x = torch.rand(5, 1, 28, 28)
    changed = x.clone()
    changed[1:] = 0
    with torch.no_grad():
        weights = OrderedDict(net.named_parameters())
        def delta(fn):
            return (fn(x)[0] - fn(changed)[0]).abs().max().item()
        result["first_max_delta_eval"] = delta(net)
        result["first_max_delta_functional"] = delta(lambda data: net.functional_forward(data, weights))
    assert result["first_max_delta_eval"] == 0 and result["first_max_delta_functional"] > 1e-4
    return result


def main():
    if not __debug__:
        raise RuntimeError("This replay needs assertions enabled")
    torch.set_num_threads(1)
    refs, cells = inputs()
    report = dict(inputs=refs, python=platform.python_version(), torch=torch.__version__,
                  numpy=np.__version__, device="cpu", replay_sha256=hashlib.sha256(Path(__file__).read_bytes().replace(b"\r\n", b"\n")).hexdigest())
    for name, ids in [("local", [6, 8, 10, 12, 18, 20, 26, 28]), ("public", [11, 13, 15, 17, 21, 23, 30, 32])]:
        env = load_functions(cells[name], ids)
        result = check_variant(name, env)
        result["definition_cells_zero_based"] = ids
        if name == "public":
            for n, error in [(1, NotImplementedError), (0, NameError)]:
                try:
                    trial(env["MetaSolver"], steps=n)
                except error as exc:
                    result[f"meta_with_{n}_steps"] = [type(exc).__name__, str(exc)]
                else:
                    raise AssertionError("expected the worksheet placeholder")
        else:
            result["gradient_check"] = meta_grid(env["MetaSolver"])
            cell = ast.parse(cells[name][31])
            lr_assignments = [n for n in ast.walk(cell) if isinstance(n, ast.Assign)
                              and any(isinstance(t, ast.Name) and t.id == "meta_lr" for t in n.targets)
                              and isinstance(n.value, ast.Constant)]
            init, fo = sorted(lr_assignments, key=lambda n: n.lineno)
            call, = [n for n in cell.body if isinstance(n, ast.Assign) and isinstance(n.value, ast.Call)
                     and isinstance(n.value.func, ast.Name) and n.value.func.id == "model_init"]
            assert init.lineno < call.lineno < fo.lineno
            env.update(n_way=5, meta_lr=init.value.value)
            _, optimizer, _ = env["model_init"]()
            env.update(meta_lr=fo.value.value)
            result["FO_simulated_assignments"] = dict(lines=[init.lineno, call.lineno, fo.lineno],
                variable=env["meta_lr"], optimizer=optimizer.param_groups[0]["lr"])
            assert result["FO_simulated_assignments"]["optimizer"] == .001
        report[name] = result
    encoded = (json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    if sys.argv[1:] == ["--write"]:
        OUT.write_bytes(encoded.encode("utf-8"))
    elif sys.argv[1:] or json.loads(OUT.read_bytes()) != report:
        raise SystemExit("Use --write only after reviewing changed evidence")
    print("Verified both variants and 20 gradient pairs")
    print(report["local"]["gradient_check"][16])
    print(report["local"]["FO_simulated_assignments"], report["public"])


if __name__ == "__main__":
    main()
