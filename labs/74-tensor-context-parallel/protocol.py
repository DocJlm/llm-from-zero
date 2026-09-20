"""Standard-library storage and read-only verification, with fixed source paths."""
import hashlib
import json
import math
from pathlib import Path

LAB = Path(__file__).resolve().parent
ROOT = LAB.parent.parent
SOURCE_NAMES = ("run_lab.py", "protocol.py", "scalar_ops.py", "mlp.py",
                "context_attention.py", "references.py", "checks.py", "config.json")
CONTRACTS = {
    "research/reading/training-systems-tensor-parallel-design.md":
        "ff8aeea1e9f7525a51e767741663c34e9a1cc7948488f4054c5dfd35a24a9893",
    "research/reading/training-systems-tensor-parallel-design.json":
        "3ff7b4feed10a82b4ed22ed110b0ce9b1939688868fa3a88cef1ae09e6cf8f01",
    "research/reading/training-systems-tensor-parallel-notes.md":
        "e6af9b330397a0df6d1a2889aa61738c8bdfd7440e7a3fc0e2e9d0b286bf953c",
}
PATHS = (("mlp_dense", "reference"), ("mlp_tp", "candidate"), ("mlp_tp_sp", "candidate"),
         ("attention_dense", "reference"), ("attention_cp", "candidate"))
ZERO_FIELDS = ("optimizer_steps", "random_draws", "finite_difference_coordinates",
               "distributed_workers", "real_collectives", "timing_runs")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def reject_constant(value):
    raise ValueError("Nonfinite JSON token: " + value)


def decode(data):
    return json.loads(data.decode("utf-8"), parse_constant=reject_constant)


def safe_json(value):
    if isinstance(value, float) and not math.isfinite(value):
        return {"nonfinite": repr(value)}
    if isinstance(value, dict):
        return {str(k): safe_json(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [safe_json(v) for v in value]
    return value


def encode(value):
    return (json.dumps(safe_json(value), ensure_ascii=False, indent=2,
                       allow_nan=False) + "\n").encode("utf-8")


def write_json(path, value, exclusive=False):
    data = encode(value)
    if exclusive:
        with path.open("xb") as stream:
            stream.write(data)
    else:
        temporary = path.with_name(path.name + ".tmp")
        with temporary.open("wb") as stream:
            stream.write(data)
        temporary.replace(path)
    return digest(data)


def source_identities():
    identities = {}
    for name in SOURCE_NAMES:
        path = LAB / name
        identities[path.relative_to(ROOT).as_posix()] = digest(path.read_bytes())
    for relative, expected in CONTRACTS.items():
        identity = digest((ROOT / relative).read_bytes())
        require(identity["sha256"] == expected, "Frozen contract changed: " + relative)
        identities[relative] = identity
    return identities


def load_config():
    config = decode((LAB / "config.json").read_bytes())
    original = (ROOT / "research/reading/training-systems-tensor-parallel-design.json").read_bytes()
    require(config["schema"] == "lab74-config-v1", "Unknown config")
    require(config["fixture"] == decode(original), "Config differs from fixed input")
    return config["fixture"], original


def verify_saved(directory):
    """No Torch, Lab mechanism import, F/B replay or transcendental evaluation."""
    directory = Path(directory).resolve()
    require(not (directory / "failure.json").exists(), "Failure marker present")
    manifest = decode((directory / "manifest.json").read_bytes())
    require(manifest["schema"] == "lab74-manifest-v1" and manifest["complete"] is True,
            "No complete manifest")
    require(manifest["sources"] == source_identities(), "Code/config/contract changed")
    require(set(manifest["artifacts"]) == {"input.json", "report.json", "progress.json"},
            "Unexpected artifact set")
    data = {}
    for name in ("input.json", "report.json", "progress.json"):
        raw = (directory / name).read_bytes()
        require(digest(raw) == manifest["artifacts"][name], "Changed artifact: " + name)
        data[name] = decode(raw)
    fixture, input_bytes = load_config()
    require(manifest["artifacts"]["input.json"] == digest(input_bytes), "Input byte identity differs")
    report = data["report.json"]
    require(report == data["progress.json"] and report["complete"] is True, "Incomplete final records")
    require(report["fixture"] == data["input.json"] == fixture, "Input binding differs")
    require(report["sources"] == manifest["sources"], "Report source identity differs")
    require([(p["id"], p["kind"]) for p in report["paths"]] == list(PATHS), "Path set differs")
    for path in report["paths"]:
        for phase in ("forward", "backward"):
            require(path["calls"][phase] == {"attempted": 1, "completed": 1}, "Incomplete path phase")
        require(path["complete"] is True, "Incomplete path")
    require(report["costs"]["autograd"] == {"attempted": 2, "completed": 2}, "Autograd count differs")
    for name, expected in (("sqrt", 5), ("erf", 32), ("exp", 42)):
        require(report["costs"]["candidate_scalar_math"][name] ==
                {"attempted": expected, "completed": expected}, "Saved candidate call count differs")
    require(report["costs"]["zero_work"] == dict.fromkeys(ZERO_FIELDS, 0), "Unexpected workload")
    require(len(report["checks"]) == 7 and all(c["status"] == "passed" and c["details"] and
            all(d["passed"] is True for d in c["details"]) for c in report["checks"]), "Saved check incomplete")
    require(len(report["comparisons"]) == 207 and all(c["passed"] is True for c in report["comparisons"]),
            "Saved comparison record incomplete")
    require(len({(row["field"], tuple(row["coordinate"])) for row in report["comparisons"]}) == 207,
            "Duplicated comparison coordinates")
    return {"complete": True, "mode": "readonly_identity_and_saved_structure", "torch_imports": 0,
            "forward": 0, "backward": 0, "autograd": 0, "candidate_scalar_math": 0,
            "scope": "Bound saved records only; no mathematical replay or signature."}
