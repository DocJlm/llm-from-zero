"""Fixed paths and JSON identity only; never imports numerical mechanisms."""
import hashlib
import json
import math
from pathlib import Path

LAB = Path(__file__).resolve().parent
ROOT = LAB.parent.parent
# Reader documentation can be updated after a run without changing its generator.
SOURCE_NAMES = ("run_lab.py", "mechanisms.py", "reference.py", "checks.py",
                "protocol.py", "config.json")
CONTRACTS = {
    "research/reading/training-systems-sharding-design.md":
        "156502acc83e61b87af75f8246ee304f81aacc760e45be9d1514597de2ef5963",
    "research/reading/training-systems-sharding-design.json":
        "464f734272f17e2c9ec519762aee550d30c52f3e1909cd2ecdf855c228540ef8",
    "research/reading/training-systems-sharding-notes.md":
        "5b4e00dde8bb69fa62372808217f4244ccf5e166116562adea0dd1ea29fd4b64",
}
EXPECTED_COSTS = {
    "all_gather": 3, "mean_reduce_scatter": 2,
    "reference_coordinate_update": 13, "candidate_coordinate_update": 13,
    "sqrt": 26, "checkpoint_write": 1, "checkpoint_read": 1,
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def reject_constant(value):
    raise ValueError("Nonfinite JSON constant: " + value)


def decode(data):
    return json.loads(data.decode("utf-8"), parse_constant=reject_constant)


def safe_json(value):
    """Retain a failed nonfinite intermediate explicitly instead of losing progress."""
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
    # Result-supplied paths never select files or Python modules.
    records = {}
    for name in SOURCE_NAMES:
        path = LAB / name
        records[path.relative_to(ROOT).as_posix()] = digest(path.read_bytes())
    for relative, expected in CONTRACTS.items():
        identity = digest((ROOT / relative).read_bytes())
        require(identity["sha256"] == expected, "Frozen contract changed: " + relative)
        records[relative] = identity
    return records


def load_config():
    config = decode((LAB / "config.json").read_bytes())
    frozen = decode((ROOT / "research/reading/training-systems-sharding-design.json").read_bytes())
    require(config["fixture"] == frozen, "Configuration differs from frozen fixture")
    require(config["schema"] == "lab73-config-v1", "Unknown configuration")
    return config["fixture"]


def verify_saved(directory):
    """Read identities and saved declarations; zero AG/RS/update/sqrt calls."""
    directory = Path(directory).resolve()
    require(not (directory / "failure.json").exists(), "Failure marker present")
    manifest = decode((directory / "manifest.json").read_bytes())
    require(manifest["schema"] == "lab73-manifest-v1" and manifest["complete"] is True,
            "No complete manifest")
    require(manifest["sources"] == source_identities(), "Source identity differs")
    require(set(manifest["artifacts"]) == {"checkpoint.json", "report.json", "progress.json"},
            "Unexpected result artifact set")
    decoded = {}
    for name in ("checkpoint.json", "report.json", "progress.json"):
        data = (directory / name).read_bytes()
        require(digest(data) == manifest["artifacts"][name], "Artifact changed: " + name)
        decoded[name] = decode(data)
    report = decoded["report.json"]
    require(report == decoded["progress.json"], "Final progress and report differ")
    require(report["complete"] is True and report["sources"] == manifest["sources"],
            "Incomplete or unbound report")
    require([c["id"] for c in report["checks"]] == list(range(1, 9)), "Check IDs differ")
    require(all(c["status"] == "passed" for c in report["checks"]), "Saved check not passed")
    require(all(c["details"] and all(d["passed"] is True for d in c["details"])
                for c in report["checks"]), "Saved detail not passed")
    require(len(report["comparisons"]) == 52 and
            all(row["passed"] is True for row in report["comparisons"]), "Comparison record differs")
    require([(r["field"], r["coordinate"]) for r in report["comparisons"]] ==
            [(field, j) for field in ("g", "p", "m", "v") for j in range(13)],
            "Comparison coordinates differ")
    require(report["fixture"] == load_config(), "Saved fixed fixture differs")
    for key, expected in EXPECTED_COSTS.items():
        require(report["costs"][key] == {"attempted": expected, "completed": expected},
                "Saved cost differs: " + key)
    require(report["zero_work"] == dict.fromkeys(
        ("model_forward", "model_backward", "torch", "real_communication", "workers", "timing"), 0),
        "Unexpected real workload")
    require(decoded["checkpoint.json"] == report["checkpoint"]["saved_state"],
            "Checkpoint content not bound to saved state")
    require(report["checkpoint"]["roundtrip_equal"] is True and
            report["checkpoint"]["restored_alias_is"] == [True, True], "Saved restore check differs")
    return {"complete": True, "mode": "readonly_saved_identity_and_structure",
            "mechanism_calls": 0, "updates": 0, "sqrt_calls": 0,
            "manifest_identity": digest((directory / "manifest.json").read_bytes()),
            "scope": "Bound saved records, not a numerical recomputation or signature."}
