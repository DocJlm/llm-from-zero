"""One targeted follow-up; preserve the FP64 failure and all previous results."""
from __future__ import annotations
import abc
import ast
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "labs/111-flow-matching/results/a-likelihood-fp32-v1.json"
assert not OUT.exists()
sys.path.insert(0, str(ROOT / ".references/multimodal-flow/sd3-solvers-v1/torchdiffeq-src"))
import torch
from torchdiffeq import odeint
torch.set_num_threads(1)
EXTRACTIONS = []


def identity(p):
    b = (ROOT / p).read_bytes()
    return {"path": p, "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()}


original = "labs/111-flow-matching/results/a-solvers-sd3-v1.json"
before = identity(original)
original_report = json.loads((ROOT / original).read_text(encoding="utf-8"))
fail = [c for c in original_report["cases"] if not c["passed"]]
assert len(fail) == 1 and fail[0]["message"] == "expected scalar type Double but found Float"
# Reuse the extraction utility definition only. Do not import/run its 16 cases.
source = ast.parse((ROOT / "labs/111-flow-matching/a_solvers_sd3.py").read_text(encoding="utf-8"))
helper = next(n for n in source.body if isinstance(n, ast.FunctionDef) and n.name == "extract")
exec(compile(ast.fix_missing_locations(ast.Module(body=[helper], type_ignores=[])), "extraction-helper-only", "exec"))
ns = {"torch": torch, "nn": torch.nn, "ABC": abc.ABC, "abstractmethod": abc.abstractmethod, "odeint": odeint}
base = ".references/multimodal-flow/primary-v1/repo/flow_matching/"
extract(base + "solver/solver.py", ["Solver"], ns)
extract(base + "utils/utils.py", ["gradient"], ns)
extract(base + "solver/ode_solver.py", ["ODESolver"], ns)
solver = ns["ODESolver"](lambda x, t: 0.2 * x)
x = torch.ones((3, 1, 2, 2), dtype=torch.float32, device="cpu")
logp = lambda z: -0.5 * (z.square() + math.log(2 * math.pi)).flatten(1).sum(-1)
expected_index_error = None
try:
    solver.compute_likelihood(x, log_p0=logp, step_size=1.0, exact_divergence=True)
except IndexError as exc:
    expected_index_error = str(exc)
torch.manual_seed(111)
source_point, actual = solver.compute_likelihood(x, log_p0=logp, step_size=0.05, method="midpoint", exact_divergence=False)
expected = logp(x * math.exp(-0.2)) - 0.8
error = float((actual - expected).abs().max())
probe_dtype = str(((torch.ones(1, dtype=torch.float64) < 0) * 2.0 - 1.0).dtype)
passed = bool(expected_index_error and actual.shape == (3,) and error < 1e-4 and probe_dtype == "torch.float32")
assert identity(original) == before
report = {"created_at": datetime.now(timezone.utc).isoformat(), "script": identity("labs/111-flow-matching/a_likelihood_fp32.py"),
          "previous_report": before, "previous_failure_preserved": True, "old_passed_cases_rerun": 0,
          "scope": "targeted FP32 image-shaped likelihood and exact-divergence boundary only",
          "source_extractions": EXTRACTIONS, "passed": passed, "completed_checks": 1,
          "input_shape": list(x.shape), "input_dtype": str(x.dtype),
          "expected_exact_branch_IndexError": expected_index_error, "Hutchinson_output_shape": list(actual.shape),
          "actual_log_density": actual.tolist(), "analytic_log_density": expected.tolist(), "max_error": error,
          "FP64_input_probe_expression_dtype": probe_dtype, "upstream_modified": False,
          "FP64_Hutchinson_supported_by_this_snapshot": False, "arbitrary_image_exact_divergence_supported": False,
          "learned_model_runs": 0, "optimizer_updates": 0, "GPU_used": False}
OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print(json.dumps({"passed": passed, "completed_checks": 1, "max_error": error, "previous_failure_preserved": True}))
assert passed
