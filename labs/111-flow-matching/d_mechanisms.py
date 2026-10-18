"""New bounded flow-specific distribution/reduction/resume fixtures, no learned model run."""
from pathlib import Path
import ast
import hashlib
import json
import math
import types
import numpy as np
import scipy
from scipy.optimize import linear_sum_assignment
import torch

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent


def ident(p):
    raw = p.read_bytes()
    return {"path": p.relative_to(ROOT).as_posix(), "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def main():
    out = HERE / "results/d-mechanisms-v1"
    assert not out.exists(), "Preserve original evidence."
    out.mkdir()
    report = {"scope": "global assignment, weighted affine gradients and parameter-free ODE checkpoint fixtures",
              "checks": [], "torch": torch.__version__, "scipy": scipy.__version__, "optimizer_updates": 0,
              "learned_model_runs": 0, "GPU_used": False, "process_group_created": False, "DDP_executed": False,
              "real_CUDA_autocast_verified": False, "old_completed_checks_rerun": False, "inputs": [ident(Path(__file__))]}
    def check(name, value, detail):
        report["checks"].append({"name": name, "passed": bool(value), "detail": detail})
    try:
        folder = HERE / "results/materials-first-v1/M8"
        npath, ypath = folder / "diag-dev-noise.npy", folder / "diag-dev-target.npy"
        report["inputs"] += [ident(npath), ident(ypath)]
        noise, data = np.load(npath, allow_pickle=False)[:64], np.load(ypath, allow_pickle=False)[:64]
        cost = ((noise[:, None, :]-data[None, :, :])**2).sum(-1)
        r, global_columns = linear_sum_assignment(cost)
        local_columns = np.empty(64, dtype=int)
        for rank in range(4):
            first = rank*16
            _, cols = linear_sum_assignment(cost[first:first+16, first:first+16])
            local_columns[first:first+16] = cols+first
        global_cost, local_cost = float(cost[r, global_columns].sum()), float(cost[r, local_columns].sum())
        np.savez(out / "assignment.npz", global_columns=global_columns, local_columns=local_columns, cost_matrix=cost)
        check("global_assignment_is_not_four_independent_assignments", global_cost < local_cost and sorted(local_columns.tolist()) == list(range(64)),
              {"global_cost": global_cost, "local_cost": local_cost, "changed_source_matches": int((global_columns != local_columns).sum()),
               "both_target_multisets_preserved": True, "note": "64-point new fixture; not the old six-point exhaustive test"})
        n = torch.from_numpy(noise)
        y = torch.from_numpy(data)
        t = (.02+.96*(torch.arange(64, dtype=torch.float64)+.5)/64).reshape(-1, 1)
        x = t*y+(1-t)*n
        features = torch.cat([x, torch.ones(64, 1, dtype=torch.float64)], dim=1)
        initial = torch.tensor([[.03, -.02], [.04, .01], [-.05, .07]], dtype=torch.float64)
        valid = (torch.arange(64) < 53).double()
        def objective(theta, indices, converted=False):
            residual = features[indices] @ theta
            if converted:
                error = -residual/t[indices] - (y[indices]-n[indices])
                return error.square().mean(-1)
            error = x[indices]+residual-n[indices]
            return error.square().mean(-1)/t[indices, 0].square()
        theta = initial.clone().requires_grad_()
        indices = torch.arange(64)
        loss = (objective(theta, indices)*valid).sum()/53
        full_grad, = torch.autograd.grad(loss, theta)
        theta2 = initial.clone().requires_grad_()
        converted_loss = (objective(theta2, indices, True)*valid).sum()/53
        converted_grad, = torch.autograd.grad(converted_loss, theta2)
        err = float((converted_grad-full_grad).abs().max())
        check("weighted_noise_residual_and_converted_velocity_gradient", err < 1e-11 and abs(float(loss-converted_loss)) < 1e-11,
              {"max_abs_gradient_error": err, "native_weighted_loss": float(loss.detach()), "converted_loss": float(converted_loss.detach()),
               "valid_slots": 53, "precision": "FP64", "model": "explicit six-parameter affine residual, not M64 training"})
        rank_grad = []
        for rank in range(4):
            theta_r = initial.clone().requires_grad_()
            local_loss = torch.zeros((), dtype=torch.float64)
            for a in range(2):
                ids = torch.arange((a*4+rank)*8, (a*4+rank+1)*8)
                local_loss = local_loss + 4/53*(objective(theta_r, ids)*valid[ids]).sum()
            grad, = torch.autograd.grad(local_loss, theta_r)
            rank_grad.append(grad)
        averaged = torch.stack(rank_grad).mean(0)
        err = float((averaged-full_grad).abs().max())
        wrong = full_grad / float((valid/t[:,0].square()).sum()/53)
        check("rank_average_uses_W_over_valid_count_not_weight_sum", err < 1e-11 and not torch.allclose(wrong, full_grad),
              {"max_abs_error": err, "W": 4, "micro": 8, "accumulation": 2, "valid_denominator": 53,
               "incorrect_weight_normalization_gradient_ratio": float(wrong.norm()/full_grad.norm()), "DDP_collective_simulated_by_arithmetic": True})

        source = ROOT / ".references/multimodal-flow/sd3-solvers-v1/sd3-ref/sd3_impls.py"
        report["inputs"].append(ident(source))
        names = {"ModelSamplingDiscreteFlow", "BaseModel", "CFGDenoiser", "append_dims", "to_d", "sample_euler"}
        tree = ast.parse(source.read_text(encoding="utf8"))
        nodes = [n for n in tree.body if isinstance(n, (ast.ClassDef, ast.FunctionDef)) and n.name in names]
        for node in nodes:
            if node.name == "sample_euler":
                node.decorator_list = [d for d in node.decorator_list if not (isinstance(d, ast.Call) and isinstance(d.func, ast.Attribute) and d.func.attr == "autocast")]
        ns = {"torch": torch, "math": math}
        exec(compile(ast.Module(body=nodes, type_ignores=[]), str(source), "exec"), ns)
        calls = 0
        class Core:
            def __call__(self, x, timestep, context, y):
                nonlocal calls
                calls += 1
                return x*.25+torch.full_like(x, .125)
        wrapper = types.SimpleNamespace(get_dtype=lambda: torch.float16, diffusion_model=Core(), model_sampling=ns["ModelSamplingDiscreteFlow"](shift=3))
        class Wrapper:
            def apply_model(self, x, sigma, c_crossattn=None, y=None):
                return ns["BaseModel"].apply_model(wrapper, x, sigma, c_crossattn, y)
        model = ns["CFGDenoiser"](Wrapper())
        init = torch.arange(4, dtype=torch.float16).reshape(1,1,2,2)/4
        sigmas = torch.tensor([1., .85, .314159, .02, 0.], dtype=torch.float32)
        cond = {"c_crossattn": torch.zeros(1,2,3, dtype=torch.float16), "y": torch.zeros(1,2,dtype=torch.float16)}
        args = {"cond": cond, "uncond": cond, "cond_scale": 1.}
        full = ns["sample_euler"](model, init.clone(), sigmas, args)
        prefix = ns["sample_euler"](model, init.clone(), sigmas[:3], args)
        checkpoint = out / "toy-state.pt"
        torch.save({"x": prefix, "s_in": init.new_ones([1]), "remaining_sigmas": sigmas[2:], "next_step": 2}, checkpoint)
        state = torch.load(checkpoint, map_location="cpu", weights_only=True)
        resumed = state["x"].clone()
        with torch.no_grad():
            for a,b in zip(state["remaining_sigmas"][:-1], state["remaining_sigmas"][1:]):
                d = ns["to_d"](resumed, a, model(resumed, a*state["s_in"], **args))
                resumed = resumed+d*(b-a)
        incorrect = ns["sample_euler"](model, state["x"].clone(), state["remaining_sigmas"], args)
        gap = float((incorrect-full).abs().max())
        check("checkpoint_must_restore_original_s_in_dtype", torch.equal(full, resumed) and not torch.equal(full, incorrect),
              {"correct_bitwise_equal": torch.equal(full, resumed), "incorrect_rebuilt_s_in_max_abs_error": gap,
               "x_dtype_at_checkpoint": str(state["x"].dtype), "saved_s_in_dtype": str(state["s_in"].dtype),
               "parameter_free_core_calls": calls, "real_CUDA_or_model_resume": False,
               "source_modification": "only sample_euler CUDA autocast decorator removed; no_grad retained"})
        report["parameter_free_core_calls"] = calls
        report["passed"] = all(c["passed"] for c in report["checks"])
    except Exception as exc:
        report["passed"] = False; report["exception"] = {"type": type(exc).__name__, "message": str(exc)}
        raise
    finally:
        report["files"] = [ident(p) for p in sorted(out.iterdir()) if p.is_file() and p.name != "report.json"]
        (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)+"\n", encoding="utf8", newline="\n")
        print(json.dumps({"passed": report.get("passed"), "checks": len(report["checks"]), "model_results": None}))
    assert report["passed"]


if __name__ == "__main__":
    main()
