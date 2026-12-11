"""Run selected fixed alignment exercise cells and compare the quantities read from each diagram."""
from contextlib import redirect_stdout
from hashlib import sha1, sha256
from io import StringIO
import json
import math
from pathlib import Path
from runpy import run_path

import torch

ROOT = Path(__file__).resolve().parents[2]
UPSTREAM = ROOT / ".references/datawhalechina/llm-algo-leetcode"
ASSETS = ROOT / ".references/algo-alignment-figures-20261211"
TOPIC = "topic_discussion/post_training_alignment/"
LAB62 = ROOT / "labs/62-group-relative-objectives/mechanisms.py"
NOTEBOOKS = {
    "14_RLHF_PPO_Memory": [5, 10, 7],
    "15_DPO_Loss_Tutorial": [7, 12, 9],
    "16_GRPO_Loss_Tutorial": [11, 8],
    "85_GRPO_Groupwise_Alignment_Project": [14, 11],
}


def inputs():
    manifest = json.loads((ROOT / "research/manifests/datawhalechina--llm-algo-leetcode.json").read_bytes())
    blobs = {r["path"]: r["blob_sha"] for r in manifest["files"]}
    references, functions = {}, {}

    def checked(name):
        data = (UPSTREAM / name).read_bytes()
        assert sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest() == blobs[name]
        references[name] = dict(blob=blobs[name], sha256=sha256(data).hexdigest())
        return data

    notes = {}
    for name, order in NOTEBOOKS.items():
        path = "02_PyTorch_Algorithms/" + name + ".ipynb"
        cells = json.loads(checked(path))["cells"]
        references[path]["executed"] = order
        for i, cell in enumerate(cells):
            if cell["cell_type"] == "markdown":
                notes[f"{path}#{i}"] = "".join(cell["source"])
        namespace = {}
        with redirect_stdout(StringIO()):
            for i in order:
                assert cells[i]["cell_type"] == "code"
                exec(compile("".join(cells[i]["source"]), path + f"#{i}", "exec"), namespace)
        functions[name[:2]] = namespace
    for prefix in ("", "docs/"):
        path = prefix + TOPIC + "07_visual_assets.md"
        notes[path] = checked(path).decode()
        assert notes[path].count("尚未生成") == 6
    figures = json.loads((ASSETS / "rendered.json").read_bytes())
    assert len(figures) == 11
    for row in figures:
        assert blobs[row["path"]] == row["blob"]
        assert sha256((ASSETS / (row["name"] + ".png")).read_bytes()).hexdigest() == row["render_sha256"]
        row["direct_svg_in_checked_notes"] = [k for k, v in notes.items() if row["name"] + ".svg" in v]
    return functions, dict(commit=manifest["commit"], inputs=references, figures=figures)


def ppo(actor):
    # Treat the selected log probabilities as independent variables, as in exercise 14.
    old = torch.tensor([[.25, .25], [.25, .25]], dtype=torch.float64).log()
    ratios = torch.tensor([[.6, 1.4], [.6, 1.4]], dtype=torch.float64)
    new = (old + ratios.log()).requires_grad_()
    advantage = torch.tensor([[1., 1.], [-1., -1.]], dtype=torch.float64)
    loss = actor(new, old, advantage)
    gradient, = torch.autograd.grad(loss, new)
    assert math.isclose(loss.item(), .1, abs_tol=1e-14)
    assert torch.allclose(gradient, torch.tensor([[-.15, 0.], [0., .35]], dtype=torch.float64),
                          atol=1e-14, rtol=0)
    return dict(loss=loss.item(), gradient=gradient.tolist())


def dpo(loss_fn):
    rows = {}
    for label, length in [("sum", 1), ("mean", 4)]:
        args = [torch.tensor([x], dtype=torch.float64) for x in (-4/length, -1, -4.8/length, -1.5)]
        loss, win, lose = loss_fn(*args, beta=.1)
        margin = (win - lose).item()
        assert abs(loss.item() - math.log1p(math.exp(-margin))) < 1e-14
        rows[label] = dict(margin=margin, loss=loss.item())
    assert rows["sum"]["margin"] > 0 > rows["mean"]["margin"]
    return rows


def grpo(loss_fn):
    rewards = torch.tensor([0., .0002, 1., 1., 4.], dtype=torch.float64)
    groups = torch.tensor([0, 0, 1, 1, 2])
    old = torch.zeros_like(rewards) - 1
    new = old.clone().requires_grad_()
    loss, advantages = loss_fn(new, old, rewards, groups, eps=1e-6)
    gradient, = torch.autograd.grad(loss, new)
    assert advantages.tolist() == [-1., 1., 0., 0., 0.]
    assert gradient.tolist() == [.2, -.2, 0., 0., 0.]
    lab = run_path(str(LAB62))["stats"]([0., .0002], 1e-6)["advantages"]
    return dict(advantages=advantages.tolist(), gradient=gradient.tolist(),
                epsilon_inside_sqrt=.0001 / math.sqrt(1e-8 + 1e-6),
                lab62_sample=lab["sample_std_advantage"], lab62_centered=lab["centered"],
                lab62_sha256=sha256(LAB62.read_bytes()).hexdigest())


def project(space):
    groups = [dict(group_size=1, reward_mean=.95, reward_std=0.),
              dict(group_size=5, reward_mean=.15, reward_std=.10)]
    base = dict(avg_group_size=3., reward_mean=.5, avg_std=.2, worst_group_mean=.08)
    summary = space["summarize_grpo_runs"](groups)
    decision = space["recommend_grpo_project_decision"](base, summary, min_reward_gain=.04, min_group_size=3.)
    pooled = sum(g["group_size"] * g["reward_mean"] for g in groups) / sum(g["group_size"] for g in groups)
    assert summary["reward_mean"] == .55 and decision["decision"] == "accept"
    assert pooled < base["reward_mean"] and min(g["group_size"] for g in groups) == 1
    return dict(groups=groups, baseline=base, summary=summary, pooled=pooled, decision=decision["decision"])


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    cells, report = inputs()
    report.update(torch=torch.__version__, device="cpu", ppo=ppo(cells["14"]["compute_actor_loss"]),
                  dpo=dpo(cells["15"]["dpo_loss"]), grpo=grpo(cells["16"]["compute_grpo_loss"]),
                  project=project(cells["85"]))
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(report, indent=2, allow_nan=False) + "\n").encode())
    print([f["direct_svg_in_checked_notes"] for f in report["figures"]])
    for name in ("ppo", "dpo", "grpo", "project"):
        print(name, report[name])
