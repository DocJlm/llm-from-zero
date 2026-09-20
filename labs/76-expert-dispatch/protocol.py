"""Source identities and saved-array verification; this module imports no Torch or candidate."""
import hashlib
import json
from pathlib import Path

LAB = Path(__file__).resolve().parent
ROOT = LAB.parent.parent
SOURCE_NAMES = ("candidate.py", "reference.py", "checks.py", "protocol.py", "run_lab.py", "config.json")
CONTRACTS = {
    "research/reading/training-systems-expert-parallel-design.md": "edae936781b8561cab3a5fe3066f00da9080f609ed2a484a6c24d70f6609ca81",
    "research/reading/training-systems-expert-parallel-design.json": "13c3ea5ff15e4c84a02504758a8a54edbd75db4e106ffba89aa850f903678ca1",
    "research/reading/training-systems-expert-parallel-notes.md": "5fef79cb9b66779a29c666a94fc3d013df5cc5f911b7d4bcea02a6022aeb1048",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def encode(value):
    return (json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2) + "\n").encode("utf-8")


def reject_constant(value):
    raise ValueError("Nonfinite JSON constant: " + value)


def decode(raw):
    return json.loads(raw.decode("utf-8"), parse_constant=reject_constant)


def write_json(path, value, exclusive=False):
    raw = encode(value)
    if exclusive:
        with path.open("xb") as stream:
            stream.write(raw)
    else:
        temporary = path.with_name(path.name + ".tmp")
        with temporary.open("wb") as stream:
            stream.write(raw)
        temporary.replace(path)
    return digest(raw)


def source_identities():
    result = {}
    for name in SOURCE_NAMES:
        path = LAB / name
        result[path.relative_to(ROOT).as_posix()] = digest(path.read_bytes())
    for relative, expected in CONTRACTS.items():
        identity = digest((ROOT / relative).read_bytes())
        require(identity["sha256"] == expected, "Frozen contract changed: " + relative)
        result[relative] = identity
    return result


def load_config():
    raw = (LAB / "config.json").read_bytes()
    original = (ROOT / "research/reading/training-systems-expert-parallel-design.json").read_bytes()
    require(raw == original, "Config must retain original frozen design bytes")
    result = decode(raw)
    require(result["schema"] == "training-systems-expert-parallel-design-v1", "Unknown fixture")
    return result, raw


def verify_saved(directory):
    """Read current trusted checks only; no report-directory import, dispatch, matmul or Torch."""
    directory = Path(directory).resolve()
    require(not (directory / "failure.json").exists(), "Failure marker exists")
    manifest = decode((directory / "manifest.json").read_bytes())
    sources = source_identities()
    require(manifest["schema"] == "lab76-manifest-v1" and manifest["complete"] is True, "Incomplete manifest")
    require(manifest["sources"] == sources, "Source identity differs")
    names = ("input.json", "report.json", "progress.json")
    require(set(manifest["artifacts"]) == set(names), "Unexpected artifact set")
    raw = {}
    for name in names:
        raw[name] = (directory / name).read_bytes()
        require(digest(raw[name]) == manifest["artifacts"][name], "Result bytes differ: " + name)
    config, config_raw = load_config()
    require(raw["input.json"] == config_raw, "Input differs")
    require(raw["report.json"] == raw["progress.json"], "Final progress and report differ")
    report = decode(raw["report.json"])
    require(report["schema"] == "lab76-report-v1" and report["complete"] is True and report["stage"] == "complete", "Incomplete report")
    require(report["config"] == config, "Report fixture differs")
    # This is the fixed local checks.py whose hash has already matched, never code in directory.
    import checks
    saved_checks, saved_pairs = report["checks"], report["comparisons"]
    require([c["name"] for c in saved_checks] == list(checks.GROUPS) and
            all(c["status"] == "passed" for c in saved_checks), "Saved check groups incomplete")
    fresh_checks, fresh_pairs = [], []
    checks.configuration(config, fresh_checks)
    checks.postprocess(report, fresh_checks, fresh_pairs, sources, digest(config_raw))
    require(fresh_checks == saved_checks, "Saved shape, metadata or copy-relation checks differ")
    require(fresh_pairs == saved_pairs and len(saved_pairs) == 33, "Saved scalar comparison records differ")
    return {"complete": True, "mode": "readonly_identity_shapes_metadata_and_saved_pair_arithmetic",
            "saved_scalar_pairs_checked": 33, "saved_check_groups": 7,
            "new_forward": 0, "new_backward": 0, "new_dispatch": 0, "new_matrix": 0,
            "torch_imports": 0, "file_writes": 0,
            "scope": "Copy/ID/shape and saved differences checked; no dispatch, matrix product, gradient or candidate replay."}
