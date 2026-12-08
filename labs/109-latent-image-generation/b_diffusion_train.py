"""Train a registered Lab109 conditional denoiser on pixels or a frozen training cache."""
import argparse
import copy
import json
import math
import random
import time
from pathlib import Path

import numpy as np
import torch
from torch.nn import functional as F

from b_first_train import (LAB, MATERIAL, binding, digest, job_table, named_digest, peak_memory,
                           read, save_json, setup, tensor_sha)
from b_models import Denoiser, construct, seeded


def load_inputs(route, seed, first_stage, rows, abar_end, material_sha):
    if route == "PIX":
        pixels = np.load(MATERIAL / "train.npy", allow_pickle=False)
        source = torch.from_numpy(pixels).permute(0, 3, 1, 2).contiguous().float() / 127.5 - 1
        norm = np.square(pixels.astype(np.float64) / 127.5 - 1).sum(axis=(1, 2, 3)).mean()
        scale, logvar, identity = 1., None, {}
    else:
        if first_stage is None:
            raise ValueError("A matching first-stage training record and cache are required")
        cache = first_stage / "evaluation" / f"X-{route}-{seed}"
        trained = first_stage / "train" / f"AT-{route}-{seed}"
        receipt = read(cache / "report.json")
        training = read(trained / "report.json")
        stats = receipt["result"]
        if (receipt["job"] != cache.name or training["job"] != trained.name
                or training["status"] != "complete" or training["completed"] != 3000
                or receipt["binding"] != training["binding"] or training["seed"] != seed
                or receipt["binding"]["material_report_sha256"] != material_sha
                or not receipt["checkpoint_sha256"] == training["checkpoints"]["step-3000.pt"] == digest(trained / "step-3000.pt")
                or digest(cache / "latents.npz") != stats["arrays_sha256"]
                or digest(cache / "rows.json") != stats["rows_sha256"]):
            raise ValueError("Cache and final first-stage weights do not match their receipts")
        expected_rows = [dict(row=i, id=r["id"], pixel_sha256=r["pixel_sha256"]) for i, r in enumerate(rows)]
        if read(cache / "rows.json") != expected_rows:
            raise ValueError("Cache row order differs from frozen training labels")
        with np.load(cache / "latents.npz", allow_pickle=False) as archive:
            raw = archive["mean" if route == "KL" else "encoded"]
            logvar = torch.from_numpy(archive["logvar"]) if route == "KL" else None
        if raw.shape != (len(rows), 4, 8, 8) or raw.dtype != np.float32 or not np.isfinite(raw).all():
            raise ValueError("Invalid frozen latent array")
        source = torch.from_numpy(raw)
        second = np.square(raw.astype(np.float64))
        if logvar is not None:
            if logvar.shape != source.shape or logvar.dtype != torch.float32 or not ((logvar >= -12) & (logvar <= 4)).all():
                raise ValueError("Invalid posterior variance")
            second += np.exp(logvar.numpy().astype(np.float64))
        scale = stats["runtime_scale"]
        norm = second.sum(axis=(1, 2, 3)).mean() * scale**2
        identity = dict(export_sha256=digest(cache / "report.json"), weights_sha256=receipt["checkpoint_sha256"],
                        cache_sha256=stats["arrays_sha256"], row_sha256=stats["rows_sha256"])
    terminal = float(.5 * (abar_end * norm + source[0].numel() * (-abar_end - math.log1p(-abar_end))))
    if route != "PIX" and (not stats["terminal_passed"] or abs(terminal - stats["terminal_expected_kl"]) > 1e-12):
        raise ValueError("Recomputed terminal KL differs from the cache")
    return source, logvar, dict(**identity, runtime_scale=scale, terminal_expected_kl=terminal)


class DiffusionRun:
    def __init__(self, job, gates, first_stage):
        self.job, self.route, self.seed = job, job["route"], job["seed"]
        design = read(LAB / "b-design-v1.json")
        self.spec = design["denoiser"]
        schedule = design["diffusion"]
        betas = torch.linspace(schedule["beta_start"], schedule["beta_end"], schedule["T"], dtype=torch.float64)
        self.abar = (1 - betas).cumprod(0)
        kind = "PIX-denoiser" if self.route == "PIX" else "LAT-denoiser"
        self.binding = binding(kind, gates)
        self.binding["sources"]["b_diffusion_train.py"] = digest(Path(__file__))
        self.binding["route"] = self.route
        rows = [json.loads(line) for line in (MATERIAL / "train.jsonl").read_bytes().splitlines()]
        self.attrs = torch.tensor([[row[k + "_index"] for k in ("color", "shape", "position")] for row in rows])
        self.source, self.logvar, identity = load_inputs(
            self.route, self.seed, first_stage, rows, self.abar[-1].item(), self.binding["material_report_sha256"])
        if not 0 <= identity["terminal_expected_kl"] <= schedule["terminal_conditional_kl_max"]:
            raise ValueError("Training input fails the registered terminal KL bound")
        self.binding["inputs"] = identity
        self.scale = identity["runtime_scale"]
        with torch.random.fork_rng(devices=[]):
            self.model = Denoiser(self.source.shape[1])
        opt = design["optimizer"]
        self.adam = torch.optim.Adam(self.model.parameters(), lr=opt["lr"], betas=tuple(opt["betas"]),
                                     eps=opt["eps"], weight_decay=opt["weight_decay"], amsgrad=opt["amsgrad"],
                                     foreach=opt["foreach"], fused=opt["fused"])
        layout = read(LAB / "b-layout-v1.json")["models"]
        self.model.load_state_dict(construct(kind, self.seed, layout).state_dict())
        if self.seed == 101:
            gate = read(gates / ("G-" + kind) / "report.json")
            expected = {p["name"]: p["sha256"] for p in gate["parameter_checks"]}
            if expected != {n: tensor_sha(p) for n, p in self.model.named_parameters()}:
                raise ValueError("Initial denoiser differs from the construction gate")
        self.ema = copy.deepcopy(self.model).eval().requires_grad_(False)
        self.clip_norm = opt["gradient_clip_l2"]
        self.streams = {n: seeded("stream", self.route + "-diff", self.seed, n) for n in design["random"]["train_names"]}
        self.completed = 0
        # Probe inputs are sampled once from a separate stream and never consume training randomness.
        fixed = torch.tensor([0, len(rows) - 1])
        self.probe_k = torch.tensor([0, len(self.abar) - 1])
        self.probe_drop = torch.tensor([False, True])
        self.probe_attrs = self.attrs[fixed]
        clean = self.source[fixed] * self.scale
        eps = torch.randn(clean.shape, generator=seeded("R-probe", self.route, self.seed, "noise"))
        self.probe_x = self.mix(clean, self.probe_k, eps)

    def mix(self, clean, k, noise):
        a = self.abar[k].float().view(-1, 1, 1, 1)
        return a.sqrt() * clean + (1 - a).sqrt() * noise

    def step(self, diagnostic):
        self.adam.zero_grad(set_to_none=True)
        batch = self.spec["batch"]
        idx = torch.randint(len(self.source), (batch,), generator=self.streams["indices"])
        clean = self.source[idx]
        xi = None
        if self.logvar is not None:
            xi = torch.randn(clean.shape, generator=self.streams["posterior"])
            clean = clean + (self.logvar[idx] * .5).exp() * xi
        clean = clean * self.scale
        k = torch.randint(len(self.abar), (batch,), generator=self.streams["time"])
        noise = torch.randn(clean.shape, generator=self.streams["noise"])
        drop = torch.rand(batch, generator=self.streams["drop"]) < self.spec["drop_probability"]
        noisy = self.mix(clean, k, noise)
        pred = self.model(noisy, k, self.attrs[idx], drop)
        loss = F.mse_loss(pred, noise)
        if not torch.isfinite(loss):
            raise FloatingPointError("Nonfinite denoiser loss")
        loss.backward()
        norm = torch.nn.utils.clip_grad_norm_(self.model.parameters(), self.clip_norm, error_if_nonfinite=True, foreach=False)
        self.adam.step()
        decay = self.spec["ema_decay"]
        with torch.no_grad():
            for shadow, raw in zip(self.ema.parameters(), self.model.parameters(), strict=True):
                shadow.mul_(decay).add_(raw, alpha=1 - decay)
        self.completed += 1
        row = dict(step=self.completed, indices=tensor_sha(idx), time=tensor_sha(k), noise=tensor_sha(noise),
                   posterior=None if xi is None else tensor_sha(xi), drop=tensor_sha(drop), dropped=int(drop.sum()),
                   loss=loss.item(), preclip_norm=norm.item())
        if diagnostic:
            moments = ((n + "." + key, val) for n, p in self.model.named_parameters()
                       for key, val in sorted(self.adam.state[p].items()))
            row.update(clean=tensor_sha(clean), noisy=tensor_sha(noisy), prediction=tensor_sha(pred),
                       raw=named_digest(self.model.named_parameters()), ema=named_digest(self.ema.named_parameters()),
                       adam=named_digest(moments), streams={n: tensor_sha(g.get_state()) for n, g in self.streams.items()})
        return row

    @torch.inference_mode()
    def probe(self):
        args = (self.probe_x, self.probe_k, self.probe_attrs, self.probe_drop)
        return np.stack([net(*args).numpy() for net in (self.model, self.ema)])

    def save(self, path):
        engine, keys, pos, gauss, cached = np.random.get_state()
        state = dict(schema=1, job=self.job["id"], seed=self.seed, binding=self.binding, completed=self.completed,
                     raw=self.model.state_dict(), ema=self.ema.state_dict(), adam=self.adam.state_dict(),
                     streams={n: g.get_state() for n, g in self.streams.items()}, python_rng=random.getstate(),
                     numpy_rng=(engine, keys.tolist(), pos, gauss, cached), torch_rng=torch.get_rng_state(), cuda_rng=[])
        tmp = path.with_suffix(".partial")
        with tmp.open("xb") as output:
            torch.save(state, output)
        tmp.replace(path)

    def restore(self, path):
        parent = read(path.parent / "report.json")
        if parent["checkpoints"].get(path.name) != digest(path):
            raise ValueError("Checkpoint digest mismatch")
        state = torch.load(path, map_location="cpu", weights_only=True)
        if (state["schema"], state["job"], state["seed"], state["binding"]) != (1, self.job["id"], self.seed, self.binding):
            raise ValueError("Checkpoint job, environment, code or input identity mismatch")
        if state["cuda_rng"] or state["streams"].keys() != self.streams.keys():
            raise ValueError("Checkpoint random stream inventory mismatch")
        self.model.load_state_dict(state["raw"])
        self.ema.load_state_dict(state["ema"])
        self.adam.load_state_dict(state["adam"])
        self.completed = state["completed"]
        for n, g in self.streams.items():
            g.set_state(state["streams"][n])
        random.setstate(state["python_rng"])
        engine, keys, pos, gauss, cached = state["numpy_rng"]
        np.random.set_state((engine, np.array(keys, dtype=np.uint32), pos, gauss, cached))
        torch.set_rng_state(state["torch_rng"])


def train(args, job):
    setup(job["seed"])
    run = DiffusionRun(job, args.gates, args.first_stage)
    diagnostic = job["group"] == "R"
    budget = job["continuous"] if diagnostic else job["optimizer_updates"]
    if not diagnostic:
        name = "R-" + run.route + "-diff"
        if args.recovery is None:
            raise ValueError("Supply the matching recovery experiment")
        proof = read(args.recovery / name / "report.json")
        shared = ("route", "sources", "materials", "material_report_sha256", "gate_sha256", "environment")
        if (proof["job"] != name or not proof["passed"] or proof["matched_steps"] != 20 or
                any(proof["binding"][key] != run.binding[key] for key in shared) or
                (run.seed == 101 and proof["binding"] != run.binding)):
            raise ValueError("Incompatible recovery experiment")
    parent = None
    if args.resume is not None:
        run.restore(args.resume)
        parent = digest(args.resume)
    start = run.completed
    target = budget if args.stop_at is None else args.stop_at
    if not start < target <= budget:
        raise ValueError("Target must follow the starting checkpoint and respect the job budget")
    out = args.out
    out.mkdir(parents=True, exist_ok=False)
    save_json(out / "plan.json", dict(job=job, start=start, target=target, budget=budget, binding=run.binding))
    saved = {}
    marks = {7, 8} if diagnostic else set(run.spec["checkpoints"])
    begin = time.monotonic()
    trace = out / "trace.jsonl"

    def snapshot(status):
        number = run.completed
        path = out / f"step-{number:04d}.pt"
        run.save(path)
        saved[path.name] = digest(path)
        np.save(out / f"probe-{number:04d}.npy", run.probe(), allow_pickle=False)
        save_json(out / "report.json", dict(job=job["id"], seed=run.seed, status=status, binding=run.binding,
                  started_at_step=start, completed=number, budget=budget, parent_checkpoint_sha256=parent,
                  checkpoints=dict(saved), trace_sha256=digest(trace), seconds=time.monotonic() - begin,
                  peak_process_bytes=peak_memory(), gpu_peak_bytes=None))
    try:
        with trace.open("x", encoding="utf8", newline="\n") as log:
            if start == 0:
                snapshot("running")
            while run.completed < target:
                row = run.step(diagnostic)
                log.write(json.dumps(row, allow_nan=False) + "\n")
                timed_out = time.monotonic() - begin >= args.wall_seconds
                last = run.completed == target or timed_out
                if run.completed in marks or last:
                    log.flush()
                    status = "complete" if run.completed == budget else ("interrupted" if last else "running")
                    snapshot(status)
                if last:
                    break
    except Exception as exc:
        save_json(out / "failure.json", dict(job=job["id"], completed=run.completed, error=repr(exc)))
        raise
    print(job["id"], start, run.completed, status, flush=True)


if __name__ == "__main__":
    jobs = job_table()
    allowed = [n for n, j in jobs.items() if j["group"] == "DT" or (j["group"] == "R" and n.endswith("-diff"))]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--job", choices=allowed, required=True)
    for name in ("gates", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    for name in ("first-stage", "recovery", "resume"):
        parser.add_argument("--" + name, type=Path)
    parser.add_argument("--stop-at", type=int)
    parser.add_argument("--wall-seconds", type=float, default=3600)
    a = parser.parse_args()
    if not math.isfinite(a.wall_seconds) or a.wall_seconds <= 0:
        parser.error("Wall-clock limit must be finite and positive")
    train(a, jobs[a.job])
