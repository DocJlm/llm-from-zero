"""One bounded replay; reference judgments are not loaded here."""
from __future__ import annotations

import argparse
from collections import Counter
import copy
from datetime import datetime, timezone
import json
from pathlib import Path
import tempfile
import time
from unittest.mock import patch

from answers import (Engine, HERE, ROOT, FREEZE, Rejected, binding, checked_bytes,
                     frozen_binding, identity, json_bytes, read_bound, read_frozen, require, sha)


def reserve_output(path):
    path = Path(path)
    require(not path.exists(), "output_exists", str(path))
    try:
        path.mkdir(parents=True, exist_ok=False)
    except FileExistsError as exc:
        raise Rejected("output_exists", str(path)) from exc
    return path


def write_bytes(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(raw)


def write_json(path, value):
    write_bytes(path, json_bytes(value))


def load_replay_inputs():
    requests = json.loads(read_frozen("requests.json"))
    fixtures = [json.loads(line) for line in read_frozen("responses.jsonl").decode("utf-8").splitlines()]
    invalid = json.loads(read_frozen("invalid-inputs.json"))
    require(len({r["request_id"] for r in requests}) == len(requests), "duplicate_request")
    require(len({f["fixture_id"] for f in fixtures}) == len(fixtures), "duplicate_fixture")
    require(all(f["origin"] == "authored_response_fixture" for f in fixtures), "fixture_origin")
    require(all(f["request_id"] in {r["request_id"] for r in requests} for f in fixtures),
            "unknown_fixture_request")
    return requests, fixtures, invalid


def fixture_check(engine, packets, fixture):
    packet = packets[fixture["request_id"]]
    # A transport would bind this from its pending request. The authored file supplies
    # only the envelope request ID; never treat model-authored JSON as transport metadata.
    envelope = packets[fixture["envelope_request_id"]]
    return engine.check(packet, fixture["raw_response"].encode("utf-8"), fixture["event"],
                        fixture["envelope_request_id"], envelope["packet_id"])


def invalid_check(engine, packets, requests, fixtures, case):
    """Faults are in copies or temporary files; source/config originals stay unchanged."""
    before = engine.state()
    error, detail = None, ""
    by_request = {r["request_id"]: r for r in requests}
    by_fixture = {f["fixture_id"]: f for f in fixtures}
    packet = packets["R01"]
    original_read = Path.read_bytes
    try:
        kind = case["kind"]
        if kind == "request_patch":
            request = copy.deepcopy(by_request[case["base_request"]])
            request.update(case["patch"])
            engine.prepare(request)
        elif kind in {"source_bytes_tamper", "template_tamper"}:
            expected = (engine.sources["sources"][case["source"]]["file"] if kind == "source_bytes_tamper"
                        else frozen_binding("template.json"))
            target = (ROOT / expected["path"]).resolve()
            def tampered(path):
                raw = original_read(path)
                return raw + b"\n" if path.resolve() == target else raw
            with patch.object(Path, "read_bytes", tampered):
                if kind == "source_bytes_tamper":
                    engine.prepare(by_request["R01"])
                else:
                    Engine()
        elif kind == "model_file_binding_tamper":
            expected = copy.deepcopy(engine.config["model_files"][0])
            expected["sha256"] = "0" * 64
            read_bound(ROOT, expected, "model_file_hash_mismatch")
        elif kind == "output_already_exists":
            with tempfile.TemporaryDirectory(prefix="lab91-existing-") as directory:
                sentinel = Path(directory) / "keep.txt"
                sentinel.write_bytes(b"preserve")
                try:
                    reserve_output(directory)
                finally:
                    require(sentinel.read_bytes() == b"preserve", "existing_output_modified")
        elif kind in {"raw_invalid_utf8", "raw_bom"}:
            error = engine.check(packet, bytes.fromhex(case["raw_hex"]), "stop",
                                 "R01", packet["packet_id"])["status"]
        elif kind == "envelope_unknown_event":
            fixture = copy.deepcopy(by_fixture[case["base_fixture"]])
            fixture["event"] = case["event"]
            error = fixture_check(engine, packets, fixture)["status"]
        elif kind in {"rendered_packet_tamper", "source_registry_tamper"}:
            altered = copy.deepcopy(packet)
            if kind == "rendered_packet_tamper":
                altered["encoding"]["rendered"] += "extra"
            else:
                altered["registry"][0]["text"] += "extra"
            error = engine.check(altered, by_fixture["F01"]["raw_response"].encode("utf-8"),
                                 "stop", "R01", packet["packet_id"])["status"]
        else:
            raise ValueError("Unimplemented invalid fixture: " + kind)
    except Rejected as exc:
        error, detail = exc.code, exc.detail
    after = engine.state()
    return {"id": case["id"], "kind": case["kind"], "status": error or "unexpectedly_accepted",
            "detail": detail, "expected": case["expected"], "matches_expected": error == case["expected"],
            "state_before": before, "state_after": after, "state_unchanged": before == after}


def run(output):
    # Reserve first: an existing result is rejected before tokenizer construction.
    output = reserve_output(Path(output).resolve())
    start = time.perf_counter()
    started = datetime.now(timezone.utc).isoformat()
    engine = Engine()
    requests, fixtures, invalid = load_replay_inputs()
    packets = {r["request_id"]: engine.prepare(r) for r in requests}
    checks = {f["fixture_id"]: fixture_check(engine, packets, f) for f in fixtures}
    faults = [invalid_check(engine, packets, requests, fixtures, c) for c in invalid]
    require(all(x["matches_expected"] and x["state_unchanged"] for x in faults),
            "invalid_input_check_failed")
    # Verify frozen source inputs at the end as well; no packet/response routine opens
    # the analysis-only expectations file.
    inputs = json.loads((ROOT / FREEZE).read_bytes())["files"]
    for spec in inputs:
        if Path(spec["path"]).name != "expectations.json":
            read_bound(ROOT, spec, "configuration_hash_mismatch")
            write_bytes(output / "inputs" / Path(spec["path"]).name, (ROOT / spec["path"]).read_bytes())
    write_bytes(output / "inputs" / "freeze.json", (ROOT / FREEZE).read_bytes())
    source_bindings = [engine.sources["report"]]
    source_bindings += [s["file"] for s in engine.sources["sources"].values() if s["kind"] == "lab90_saved"]
    source_bindings += engine.raw_config["bindings"]
    for spec in source_bindings:
        raw = read_bound(ROOT, spec, "source_hash_mismatch")
        write_bytes(output / "source-snapshots" / spec["path"], raw)
    for path in sorted(HERE.glob("*.py")):
        write_bytes(output / "code" / path.name, path.read_bytes())
    for name in ("README.md", "requirements-win-cpu.lock.txt"):
        write_bytes(output / "code" / name, (HERE / name).read_bytes())
    for rid, packet in packets.items():
        write_json(output / "packets" / f"{rid}.json", packet)
        if packet["encoding"] is not None:
            write_bytes(output / "prompts" / f"{rid}.txt", packet["encoding"]["rendered"].encode("utf-8"))
    for fixture in fixtures:
        fid = fixture["fixture_id"]
        write_bytes(output / "raw-responses" / f"{fid}.utf8", fixture["raw_response"].encode("utf-8"))
        write_json(output / "checks" / f"{fid}.json", checks[fid])
    write_json(output / "invalid-checks.json", faults)
    artifacts = [binding(p, output) for p in sorted(output.rglob("*")) if p.is_file()]
    report = {
        "schema_version": "grounded-replay-v1", "started_utc": started,
        "elapsed_seconds": time.perf_counter() - start,
        "timing_scope": "Engine setup, file checks, all packets, authored responses, faults, and artifact writes; not model inference",
        "contract_id": engine.contract_id, "contract": engine.contract,
        "counts": {"requests": len(packets), "authored_response_fixtures": len(fixtures),
                   "invalid_inputs": len(faults), "encoding_calls": engine.encoding_calls,
                   "packet_statuses": dict(Counter(p["status"] for p in packets.values())),
                   "response_statuses": dict(Counter(c["status"] for c in checks.values())),
                   "deliverable_responses": sum(c["deliverable"] for c in checks.values())},
        "requests": [{"request_id": rid, "packet_id": p["packet_id"], "status": p["status"],
                      "included_ids": [r["id"] for r in p["registry"]],
                      "input_tokens": p["encoding"]["input_tokens"] if p["encoding"] else None}
                     for rid, p in packets.items()],
        "responses": [{"fixture_id": fid, "status": c["status"], "raw_sha256": c["raw_sha256"]}
                      for fid, c in checks.items()],
        "artifacts": artifacts,
        "models": {"tokenizer_executed": True, "weights_loaded": False, "forward_calls": 0,
                   "paid_API_calls": 0, "lab90_rerun": False},
        "semantic_support": "not_reviewed; mechanical passage matching is not entailment",
        "source_scope": engine.config["source_scope"],
        "analysis_expectations_loaded": False,
    }
    write_json(output / "report.json", report)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        report = run(args.output)
        print(json.dumps(report["counts"], ensure_ascii=False, indent=2))
    except Rejected as exc:
        print(json.dumps({"status": "rejected", "code": exc.code, "detail": exc.detail}, ensure_ascii=False))
        raise SystemExit(2)
