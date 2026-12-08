"""Run one frozen Lab109 DDIM generation job on the original full list of conditional slots."""
import argparse
import json
import platform
import shutil
import sys
import time
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import PIL
import torch

from b_first_train import LAB, MATERIAL, digest, job_table, peak_memory, read, save_json, setup, tensor_sha
from b_materials import classify
from b_models import Denoiser, FirstStage, seeded


def load_models(job, diffusion, first_stage):
    route, seed = job["route"], job["seed"]
    name = f"DT-{route}-{seed}"
    folder = diffusion / "train" / name
    trained = read(folder / "report.json")
    step = 0 if job["group"] == "Z" else 6000
    key = "raw" if step == 0 else "ema"
    path = folder / f"step-{step:04d}.pt"
    if (trained["job"] != name or trained["status"] != "complete" or trained["completed"] != 6000 or
            digest(path) != trained["checkpoints"][path.name] or job["checkpoint"] != f"{name}/{key}-{step}"):
        raise ValueError("The specified denoiser checkpoint is not the registered input")
    state = torch.load(path, map_location="cpu", weights_only=True)
    if (state["job"], state["seed"], state["completed"], state["binding"]) != (name, seed, step, trained["binding"]):
        raise ValueError("Checkpoint identity differs from its training report")
    if step == 0:
        assert all(torch.equal(p, state["ema"][n]) for n,p in state["raw"].items())
    bindings = state["binding"]
    for filename in ("b-plan-v1.json","b-design-v1.json","b_models.py"):
        assert digest(LAB / filename) == bindings["sources"][filename]
    denoiser = Denoiser(3 if route == "PIX" else 4).eval().requires_grad_(False)
    denoiser.load_state_dict(state[key])
    dev = read(diffusion / "evaluation" / f"DE-{route}-{seed}" / "report.json")
    if dev["job"] != f"DE-{route}-{seed}" or dev["checkpoint_sha256"] != trained["checkpoints"]["step-6000.pt"]:
        raise ValueError("Noise diagnostic does not identify the same trained denoiser")
    decoder = None
    scale = 1.
    identity = dict(denoiser_sha256=digest(path), denoiser_weights=key, training_binding=bindings,
                    dev_ema_given_below_zero=dev["dev_ema_given_below_zero"])
    if route != "PIX":
        at = first_stage / "train" / f"AT-{route}-{seed}" / "step-3000.pt"
        cache = first_stage / "evaluation" / f"X-{route}-{seed}" / "report.json"
        proof = read(cache)
        inputs = bindings["inputs"]
        if (proof["job"] != f"X-{route}-{seed}" or digest(cache) != inputs["export_sha256"] or
                not digest(at) == proof["checkpoint_sha256"] == inputs["weights_sha256"] or
                proof["result"]["runtime_scale"] != inputs["runtime_scale"]):
            raise ValueError("Decoder or latent scale does not match the denoiser")
        decoder = FirstStage(route).eval().requires_grad_(False)
        decoder.load_state_dict(torch.load(at, map_location="cpu", weights_only=True)["raw"])
        scale = inputs["runtime_scale"]
        identity.update(first_stage_sha256=digest(at), scale=scale, cache_receipt=digest(cache))
    return denoiser, decoder, scale, identity


def schedule(spec, steps):
    total = spec["T"]
    abar = (1 - torch.linspace(spec["beta_start"], spec["beta_end"], total, dtype=torch.float64)).cumprod(0)
    abar = torch.cat((torch.ones(1, dtype=torch.float64), abar)).float()
    times = [1 + i * (total - 1) // (steps - 1) for i in reversed(range(steps))] + [0]
    return abar, times


def denoise_batch(model, initial, attrs, abar, times, route, cfg, trace=False):
    x = initial
    n = len(x)
    drop = torch.zeros(n, dtype=torch.bool)
    saved = {}
    if cfg != 1:
        stacked_attrs = torch.cat((attrs, attrs))
        stacked_drop = torch.cat((~drop, drop))
    for i, (t, u) in enumerate(zip(times, times[1:])):
        k = torch.full((n,), t - 1, dtype=torch.int64)
        if cfg == 1:
            given = model(x, k, attrs, drop)
            eps = given
        else:
            unconditional, given = model(torch.cat((x,x)), torch.cat((k,k)), stacked_attrs, stacked_drop).chunk(2)
            eps = unconditional + cfg * (given - unconditional)
        a, b = abar[t], abar[u]
        x0 = (x - (1-a).sqrt() * eps) / a.sqrt()
        effective = eps
        if route == "PIX":
            x0 = x0.clamp(-1,1)
            effective = (x - a.sqrt() * x0) / (1-a).sqrt()
        if trace:
            for name, value in (("input",x),("given",given),("guided",eps),("x0",x0),("effective",effective)):
                saved.setdefault(name,[]).append(value[0].numpy().copy())
            if cfg != 1:
                saved.setdefault("null",[]).append(unconditional[0].numpy().copy())
        x = b.sqrt() * x0 + (1-b).sqrt() * effective
        if trace and i+1 == (len(times)-1)//2:
            saved["midpoint_batch"] = x.numpy().copy()
    return x, {k: np.stack(v) if isinstance(v, list) else v for k,v in saved.items()}


def decode(route, decoder, endpoint, scale):
    if decoder is None:
        return endpoint, None
    z = endpoint / scale
    codes = None
    if route == "VQ":
        distances = (z.permute(0,2,3,1).unsqueeze(-2) - decoder.codebook.weight).square().sum(-1)
        codes = distances.argmin(-1)
        z = decoder.codebook(codes).permute(0,3,1,2)
    return decoder.decoder(z), codes


def score(image, slot, requested, refs, library, radius):
    x = image.transpose(1,2,0).astype(np.float64) * .5 + .5
    finite = bool(np.isfinite(x).all())
    bounded = finite and x.min() >= 0 and x.max() <= 1
    row = dict(slot=slot, requested=requested, completed=True, finite=finite, bounded=bool(bounded),
               accepted=False, matched=False, nearest=None, variant=None, distance=None, runner_up=None,
               tied=None, error=None)
    if not bounded:
        row["error"] = "outside_range" if finite else "nonfinite"
        return row
    found = classify(x, library, radius)
    nearest = refs[found["nearest"]]
    row.update(accepted=bool(found["accepted"]), matched=bool(found["accepted"] and nearest["condition_id"] == requested),
               nearest=nearest["id"], variant=nearest["variant"], distance=found["distance"],
               runner_up=found["runner_up"], tied=bool(found["tied"]))
    return row


class Experiment:
    def __init__(self, job, diffusion, first_stage):
        self.job = job
        self.route = job["route"]
        self.model, self.decoder, self.scale, identity = load_models(job, diffusion, first_stage)
        design = read(LAB / "b-design-v1.json")
        self.spec = design["evaluation"]
        self.abar, self.times = schedule(design["diffusion"], job["steps"])
        shape = (3,32,32) if self.route == "PIX" else (4,8,8)
        family = "PIX" if self.route == "PIX" else "LAT"
        self.start = torch.randn((job["slots"], *shape), generator=seeded("sample", family, job["sampling_seed"]))
        assert digest(MATERIAL/"report.json") == identity["training_binding"]["material_report_sha256"]
        files = {Path(r["path"]).name:r["sha256"] for r in read(MATERIAL/"report.json")["artifacts"]}
        for n in ("evaluation-library.npy","evaluation-library.jsonl","scorer-contract.json"):
            assert digest(MATERIAL/n) == files[n]
        self.refs = [json.loads(line) for line in (MATERIAL/"evaluation-library.jsonl").read_bytes().splitlines()]
        self.library = np.load(MATERIAL/"evaluation-library.npy").astype(np.float64)/255
        self.radius = read(MATERIAL/"scorer-contract.json")["acceptance_radius"]
        self.conditions = list(dict.fromkeys(r["condition_id"] for r in self.refs))
        assert len(self.conditions) == 24 and job["slots"] == 128 * len(self.conditions) and job["batch"] == 32
        self.binding = dict(job=job, sources={p:digest(LAB/p) for p in ("b_conditional_sample.py","b_materials.py","b_models.py")},
                            models=identity, initial_sha256=tensor_sha(self.start), initial_shape=list(self.start.shape),
                            start_family=family, times=self.times, radius=self.radius, material_sha256=digest(MATERIAL/"report.json"))
        self.binding["sampling_environment"] = dict(python=platform.python_version(), os=platform.platform(),
            base_executable_sha256=digest(Path(sys._base_executable)), torch=str(torch.__version__), numpy=np.__version__,
            pillow=PIL.__version__, threads=torch.get_num_threads(), deterministic=torch.are_deterministic_algorithms_enabled())

    def generate(self, condition, path):
        job = self.job
        requested = self.conditions[condition]
        attrs = torch.tensor([condition//8, (condition//4)%2, condition%4]).expand(job["batch"],-1)
        refs = [r for r in self.refs if r["condition_id"] == requested]
        assert [r["variant"] for r in refs] == list(range(16))
        assert [refs[0][k+"_index"] for k in ("color","shape","position")] == attrs[0].tolist()
        images, endpoints, code_arrays, rows = [], [], [], []
        for i in range(0,128,job["batch"]):
            begin = 128*condition+i
            x = self.start[begin:begin+job["batch"]]
            end, trace = denoise_batch(self.model,x,attrs,self.abar,self.times,self.route,job["cfg_scale"],trace=begin==0)
            image, codes = decode(self.route,self.decoder,end,self.scale)
            images.append(image.numpy())
            if self.decoder is not None:
                endpoints.append(end.numpy())
            if codes is not None:
                code_arrays.append(codes.numpy().astype(np.uint8))
            if trace:
                np.savez_compressed(path/"trajectory.npz", **trace)
            rows.extend(score(im, begin+j, requested, self.refs, self.library, self.radius) for j,im in enumerate(image.numpy()))
        arrays = {"image":np.concatenate(images)}
        if endpoints:
            arrays["terminal_latent"] = np.concatenate(endpoints)
        if code_arrays:
            arrays["codes"] = np.concatenate(code_arrays)
        np.savez_compressed(path/"outputs.npz", **arrays)
        with (path/"slots.jsonl").open("x",encoding="utf8",newline="\n") as f:
            for row in rows:
                f.write(json.dumps(row,allow_nan=False)+"\n")
        hashes = {p.name:digest(p) for p in path.iterdir() if p.is_file()}
        save_json(path/"receipt.json", dict(condition=condition, requested=requested,
                  initial_sha256=tensor_sha(self.start[condition*128:(condition+1)*128]),files=hashes))
        return rows

    def condition_metrics(self, number, rows):
        requested = self.conditions[number]
        templates = [r for r in self.refs if r["condition_id"] == requested]
        holdout = all(r["split"] == "combination_holdout" for r in templates)
        support = [r["variant"] for r in templates if holdout or r["split"]=="train"]
        assert len(support) == (16 if holdout else 12)
        correct = Counter(r["variant"] for r in rows if r["matched"])
        bins = [correct[v] for v in support]
        counts = {key:sum(r[key] for r in rows) for key in ("completed","finite","bounded","accepted","matched")}
        extra = 128 - sum(bins)
        tv = .5 * (sum(abs(n/128 - 1/len(support)) for n in bins) + extra/128)
        coverage = sum(n>0 for n in bins)
        prefix = "holdout" if holdout else "seen"
        criteria = self.spec["quality_thresholds"]
        meets = (len(rows)==128 and counts["matched"]/128 >= criteria[prefix+"_success"]
                 and coverage >= criteria[prefix+"_coverage"] and tv <= criteria[prefix+"_tv"])
        return dict(condition=requested, split=prefix, planned=128, **counts, support=support, counts=bins, other=extra,
                    coverage=coverage, legal_coverage=len(correct), tv=tv, passed=meets,
                    content_match_rate=counts["matched"]/len(rows) if rows else None, delivery_match_rate=counts["matched"]/128)


def saved_rows(folder, number, exp, original):
    receipt = read(folder / "receipt.json")
    assert digest(folder/"receipt.json") == original["receipt_sha256"]
    assert receipt["condition"]==number and receipt["requested"]==exp.conditions[number]
    assert receipt["initial_sha256"]==tensor_sha(exp.start[number*128:(number+1)*128])
    assert set(receipt["files"]) == ({"outputs.npz","slots.jsonl","trajectory.npz"} if number==0 else {"outputs.npz","slots.jsonl"})
    assert all(digest(folder/n)==h for n,h in receipt["files"].items())
    rows = [json.loads(line) for line in (folder/"slots.jsonl").read_bytes().splitlines()]
    assert [r["slot"] for r in rows] == list(range(number*128,(number+1)*128))
    assert all(r["requested"] == exp.conditions[number] for r in rows)
    return rows


@torch.inference_mode()
def run(a):
    job = job_table()[a.job]
    setup(job["seed"])
    exp = Experiment(job,a.diffusion,a.first_stage)
    previous = None
    if a.resume_from:
        previous = read(a.resume_from/"report.json")
        if read(a.resume_from/"plan.json") != exp.binding or previous["plan_sha256"] != digest(a.resume_from/"plan.json"):
            raise ValueError("Previous samples used a different initial tensor, model or protocol")
    out = a.out
    if out.is_dir() and a.resume_from is None and a.stop_after_conditions == 24:
        plan_file = out / "plan.json"
        existing = read(out/"report.json")
        if (existing["status"] != "complete" or existing["plan_sha256"] != digest(plan_file)
                or read(plan_file) != exp.binding or len(existing["shards"]) != len(exp.conditions)):
            raise ValueError("Choose a new directory for a different or unfinished sampling job")
        for i, name in enumerate(exp.conditions):
            rows = saved_rows(out/name,i,exp,existing["shards"][name])
            if exp.condition_metrics(i,rows) != existing["condition_results"][i]:
                raise ValueError("Saved condition scores differ from their full slot records")
        print(a.job,"verified existing complete job",flush=True)
        return
    out.mkdir(parents=True,exist_ok=False)
    save_json(out/"plan.json", exp.binding)
    shards = {}
    begin = time.monotonic()

    def report(status, error=None):
        conditions = [exp.condition_metrics(i, rows) for i,rows in enumerate(all_rows)]
        counts = {key:sum(row[key] for row in conditions) for key in ("planned","completed","finite","bounded","accepted","matched")}
        completed = counts["completed"]
        return dict(job=job["id"],status=status,plan_sha256=digest(out/"plan.json"),error=error,**counts,
                    condition_results=conditions, shards=shards, content_match_rate=counts["matched"]/completed if completed else None,
                    delivery_match_rate=counts["matched"]/counts["planned"], passed_all_conditions=all(c["passed"] for c in conditions),
                    completed_forward_calls=completed//job["batch"]*job["steps"],
                    completed_branch_example_evals=completed*job["steps"]*(1 if job["cfg_scale"]==1 else 2),
                    completed_decoder_examples=completed if exp.decoder is not None else 0,
                    unfinished_slots=[i for i in range(job["slots"]) if not all_rows[i//128]],
                    seconds_this_invocation=time.monotonic()-begin, peak_process_bytes=peak_memory())
    all_rows = [[] for _ in exp.conditions]
    try:
        for i, name in enumerate(exp.conditions):
            with TemporaryDirectory(dir=out) as tmp:
                shard = Path(tmp)/name
                if previous is not None and name in previous["shards"]:
                    shutil.copytree(a.resume_from/name,shard)
                    rows = saved_rows(shard,i,exp,previous["shards"][name])
                else:
                    shard.mkdir()
                    rows = exp.generate(i,shard)
                shard.rename(out/name)
            all_rows[i] = rows
            shards[name] = dict(receipt_sha256=digest(out/name/"receipt.json"))
            save_json(out/"report.json", report("running"))
            if i+1 == a.stop_after_conditions or time.monotonic()-begin >= a.wall_seconds:
                break
        status = "complete" if len(shards)==len(exp.conditions) else "interrupted"
        result = report(status)
        if status == "complete":
            assert result["completed_forward_calls"]==job["forward_API_calls"]
            assert result["completed_branch_example_evals"]==job["branch_example_evals"]
            assert result["completed_decoder_examples"]==job["final_decoder_examples"]
        save_json(out/"report.json",result)
        print(a.job,status,result["completed"],result["accepted"],result["matched"],flush=True)
    except Exception as exc:
        save_json(out/"report.json", report("failed",repr(exc)))
        raise


if __name__ == "__main__":
    jobs = job_table()
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--job",choices=[n for n,j in jobs.items() if j["group"] in ("S","Z")],required=True)
    for name in ("diffusion","first-stage","out"):
        p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--resume-from",type=Path)
    p.add_argument("--stop-after-conditions",type=int,choices=range(1,25),default=24)
    p.add_argument("--wall-seconds",type=float,default=3600.)
    args=p.parse_args()
    if not np.isfinite(args.wall_seconds) or args.wall_seconds<=0:
        p.error("Use a positive finite wall-clock limit")
    run(args)
