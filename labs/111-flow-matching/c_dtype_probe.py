"""New half-to-float sampler-interface probe, CPU helpers only, no pretrained network."""
from pathlib import Path
import ast
import hashlib
import json
import math
import types
import torch

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent


def ident(path):
    raw = (ROOT / path).read_bytes()
    return {"path": path, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def main():
    output = HERE / "results/c-dtype-probe-v1.json"
    if output.exists():
        raise FileExistsError("Preserve first dtype probe.")
    path = ".references/multimodal-flow/sd3-solvers-v1/sd3-ref/sd3_impls.py"
    tree = ast.parse((ROOT / path).read_text(encoding="utf8"))
    names = {"ModelSamplingDiscreteFlow", "BaseModel", "CFGDenoiser", "append_dims", "to_d", "sample_euler"}
    nodes = [n for n in tree.body if isinstance(n, (ast.ClassDef, ast.FunctionDef)) and n.name in names]
    for n in nodes:
        if n.name == "sample_euler":
            n.decorator_list = [d for d in n.decorator_list if not (isinstance(d, ast.Call) and isinstance(d.func, ast.Attribute) and d.func.attr == "autocast")]
    ns = {"torch": torch, "math": math}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), path, "exec"), ns)
    calls = []
    class FakeCore:
        def __call__(self, x, timestep, context, y):
            calls[-1].update(core_input_dtype=str(x.dtype), core_timestep_dtype=str(timestep.dtype))
            return x*.25+torch.full_like(x, .125)
    wrapper = types.SimpleNamespace(get_dtype=lambda: torch.float16, diffusion_model=FakeCore(),
                                    model_sampling=ns["ModelSamplingDiscreteFlow"](shift=3))
    class RecordingWrapper:
        def apply_model(self, x, sigma, c_crossattn=None, y=None):
            calls.append({"state_dtype": str(x.dtype), "model_sigma_dtype": str(sigma.dtype), "model_sigma": float(sigma[0])})
            result = ns["BaseModel"].apply_model(wrapper, x, sigma, c_crossattn, y)
            calls[-1]["denoised_dtype"] = str(result.dtype)
            return result
    x = torch.arange(4, dtype=torch.float16).reshape(1, 1, 2, 2)/4
    sigmas = torch.tensor([1., .314159, .001, 0.], dtype=torch.float32)
    cond = {"c_crossattn": torch.zeros(1, 2, 3, dtype=torch.float16), "y": torch.zeros(1, 2, dtype=torch.float16)}
    result = ns["sample_euler"](ns["CFGDenoiser"](RecordingWrapper()), x, sigmas,
                               extra_args={"cond": cond, "uncond": cond, "cond_scale": 1.})
    passed = len(calls) == 3 and [c["state_dtype"] for c in calls] == ["torch.float16", "torch.float32", "torch.float32"]
    passed = passed and all(c["model_sigma_dtype"] == "torch.float16" and c["core_input_dtype"] == "torch.float16" and c["denoised_dtype"] == "torch.float32" for c in calls)
    passed = passed and result.dtype == torch.float32 and calls[1]["model_sigma"] != float(sigmas[1]) and torch.isfinite(result).all().item()
    data = {"passed": bool(passed), "checks": 1, "torch": torch.__version__, "calls": calls,
            "solver_grid_FP32": sigmas.tolist(), "output_dtype": str(result.dtype), "output": result.tolist(),
            "inputs": [ident(path), ident("labs/111-flow-matching/c_dtype_probe.py")],
            "scope": "selected real wrappers and sampler with fake parameter-free core; only CUDA autocast decorator removed, no_grad kept",
            "learned_weight_models": 0, "fake_core_calls": 3, "fake_branch_samples": 6, "GPU_used": False,
            "real_CUDA_autocast_verified": False, "old_A_checks_rerun": False}
    output.write_text(json.dumps(data, ensure_ascii=False, indent=2)+"\n", encoding="utf8", newline="\n")
    print(json.dumps({"passed": bool(passed), "calls": calls, "result_dtype": str(result.dtype)}))
    assert passed


if __name__ == "__main__":
    main()
