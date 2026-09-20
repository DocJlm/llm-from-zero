"""Fixed source identity and read-only saved-package validation, with no scheduler import."""
import hashlib
import json
from pathlib import Path

LAB = Path(__file__).resolve().parent
ROOT = LAB.parent.parent
SOURCE_NAMES = ("scheduler.py", "checker.py", "protocol.py", "renderer.py", "viewer.html", "run_lab.py", "config.json")
CONTRACTS = {
    "research/reading/training-systems-pipeline-design.md": "596abfa1b4fb0ce31be2392ebb2a671975f54b9a06ba986bb57794be638be187",
    "research/reading/training-systems-pipeline-design.json": "e5327cad6f86782bdcc1b2907344a21cc1f73cfd9b8f9234214979de88a10620",
    "research/reading/training-systems-pipeline-reading.md": "60afb59f3800c0057e206dde3f2901ddc2efc276f16602f8da79f4b99cd98a99",
}
ZERO_FIELDS = ("actual_model_forward", "actual_model_backward", "optimizer_steps", "communication_calls",
               "sleep_calls", "random_draws", "fault_injections", "independent_second_simulations")
CASE_KEYS = ("balanced/fill_drain_fifo_backward", "balanced/synchronous_1f1b",
             "slow_stage_1/fill_drain_fifo_backward", "slow_stage_1/synchronous_1f1b")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def reject_constant(value):
    raise ValueError("Nonfinite JSON token: " + value)


def decode(data):
    return json.loads(data.decode("utf-8"), parse_constant=reject_constant)


def encode(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")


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
    original = (ROOT / "research/reading/training-systems-pipeline-design.json").read_bytes()
    current = (LAB / "config.json").read_bytes()
    require(current == original, "Lab config must preserve the frozen design bytes")
    fixture = decode(current)
    require(fixture["schema"] == "training-systems-pipeline-design/v1", "Unknown fixed fixture")
    return fixture, current


def verify_saved(directory):
    """Read JSON/HTML identities and existing declarations; zero scheduling/checker/render replay."""
    directory = Path(directory).resolve()
    require(not (directory / "failure.json").exists(), "Failure marker exists")
    manifest = decode((directory / "manifest.json").read_bytes())
    require(manifest["schema"] == "lab75-manifest-v1" and manifest["complete"] is True, "Incomplete manifest")
    require(manifest["sources"] == source_identities(), "Source or contract identity changed")
    names = ("input.json", "report.json", "progress.json", "timeline.html")
    require(set(manifest["artifacts"]) == set(names), "Unexpected artifact set")
    raw = {}
    for name in names:
        raw[name] = (directory / name).read_bytes()
        require(digest(raw[name]) == manifest["artifacts"][name], "Changed artifact: " + name)
    config, original = load_config()
    require(raw["input.json"] == original, "Input bytes differ")
    require(raw["report.json"] == raw["progress.json"], "Final progress/report differ")
    report = decode(raw["report.json"])
    require(report["complete"] is True and report["stage"] == "complete", "Incomplete report")
    require(report["fixture"] == config and report["sources"] == manifest["sources"], "Report identity differs")
    require(report["input_identity"] == digest(original), "Input identity differs")
    require([case["id"] for case in report["cases"]] == list(CASE_KEYS), "Case set differs")
    for case in report["cases"]:
        require(case["status"] == "complete" and case["calls"] == {"attempted": 1, "completed": 1}, "Incomplete case")
        timeline = case["timeline"]
        require(timeline["complete"] is True and len(timeline["events"]) == 64, "Incomplete saved events")
        require(len({e["id"] for e in timeline["events"]}) == 64 and
                all(e["status"] == "completed" for e in timeline["events"]), "Event coverage record incomplete")
        require(timeline["event_calls"] == {"attempted": 64, "completed": 64}, "Saved event cost differs")
        require(len(case["checks"]) == 6 and all(c["status"] == "passed" and c["details"] and
                all(d["passed"] is True for d in c["details"]) for c in case["checks"]), "Saved relation check incomplete")
    require(report["costs"]["simulations"] == {"attempted": 4, "completed": 4}, "Simulation cost differs")
    require(report["costs"]["events"] == {"attempted": 256, "completed": 256}, "Event cost differs")
    require(report["costs"]["zero_work"] == dict.fromkeys(ZERO_FIELDS, 0), "Unexpected workload")
    require(report["render_calls"] == {"attempted": 1, "completed": 1}, "Saved render cost differs")
    require(report["visualization"] == {"file": "timeline.html", **digest(raw["timeline.html"])}, "HTML identity differs")
    require(all(c["passed"] is True for c in report["package_checks"]) and report["package_checks"], "Package check incomplete")
    return {"complete": True, "mode": "readonly_saved_identity_and_declarations", "simulations": 0,
            "event_generation": 0, "model_forward_backward": 0, "html_generation": 0,
            "scope": "Saved identities and passed records; no relation-checker replay, schedule replay, browser execution or signature."}
