"""Actual locked processor inputs for frozen text packets and new-page view diagnostics."""
import argparse
import copy
import importlib.util
from pathlib import Path
import sys
import time
import traceback

from common_v1 import (LAB, ROOT, canonical, checked_imports, identity, new_output,
                       read, read_rows, require, sha, verify_manifest, write)


def run(prepared, retrieval, state, model_dir, output):
    prepared, retrieval, state, model_dir = map(lambda p: Path(p).resolve(), (prepared, retrieval, state, model_dir))
    for folder in (prepared, retrieval, state):
        verify_manifest(folder)
    modules = checked_imports()
    from qwen_adapter_v2 import QwenAdapter, DEFAULTS
    from workspace_asr_v1 import ASRWorkspace
    from evidence_v1 import EvidenceError
    protocol = read(LAB / "processor-protocol-v1.json")
    require(protocol["settings"] == DEFAULTS, "processor settings drift")
    output = new_output(output)
    (output / "sources").mkdir()
    for name in ("run_processor_v1.py", "common_v1.py", "processor-protocol-v1.json", "source-lock-v1.json"):
        (output / "sources" / name).write_bytes((LAB / name).read_bytes())
    installed = Path(importlib.util.find_spec("transformers").origin).parent
    helper_paths = [installed / "image_transforms.py", installed / "image_utils.py"]
    write(output / "additional-helper-identities.json", [identity(p) for p in helper_paths])
    records, guards = [], []
    started = time.perf_counter()
    result = {}
    try:
        adapter = QwenAdapter(model_dir, protocol["settings"])
        load_seconds = time.perf_counter() - started
        state_rows = {(r["question_id"], r["policy"]): r for r in read(state / "report.json")["records"]}
        frozen = read(retrieval / "run.json")
        first_packet = None

        def process(key, packet, extra):
            folder = new_output(output / "inputs" / key)
            write(folder / "packet.json", packet)
            item = {"key": key, "path": folder.relative_to(output).as_posix(),
                    "packet_sha256": packet["packet_sha256"], **extra}
            tick = time.perf_counter()
            try:
                inputs, artifacts, report = adapter.preprocess(packet)
                for name, raw in artifacts.items():
                    (folder / name).write_bytes(raw)
                write(folder / "report.json", report)
                item.update(passed=True, input_tokens=report["input_tokens"],
                            image_mapping=report["image_mapping"],
                            input_tensor_bytes=sum(v.nbytes for v in inputs.values()),
                            model_forward_calls=0)
            except Exception as exc:
                item.update(passed=False, error_type=type(exc).__name__, error=str(exc), traceback=traceback.format_exc())
                write(folder / "failure.json", item)
            item["elapsed_seconds"] = time.perf_counter() - tick
            records.append(item)
            print(canonical({"input": key, "passed": item["passed"], "count": len(records)}).decode(), flush=True)

        # Read-only Workspace: existing operator controls do not become model runs.
        with ASRWorkspace(state / "workspace") as app:
            for item in frozen["packets"]:
                row = state_rows[(item["question_id"], item["policy"])]
                packet = app.model_input(row["attempt_id"])
                original = read(retrieval / item["path"] / "packet.json")
                require(packet["model_input"] == original["model_input"]
                        and packet["bindings"] == original["bindings"], "workspace input drift")
                if (item["question_id"], item["policy"]) == ("P01-direct", "atomic"):
                    first_packet = copy.deepcopy(packet)
                process(item["question_id"] + "-" + item["policy"], packet,
                        dict(family="main_text", question_id=item["question_id"], policy=item["policy"],
                             attempt_id=row["attempt_id"], original_packet_sha256=original["packet_sha256"]))
        catalog = read(prepared / "bundle-current/catalog.json")
        catalog_sha = sha((prepared / "bundle-current/catalog.json").read_bytes())
        snapshot = {"allowed_assets": [a["asset_id"] for a in catalog["assets"]],
                    "current_heads": {a["asset_id"]: a["identity"]["sha256"] for a in catalog["assets"]}}
        packet_module = modules["packet_v4"]
        bundle = packet_module.make_bundle(prepared / "bundle-current", catalog_sha, snapshot)
        questions = {q["question_id"]: q["query"] for q in read_rows(prepared / "questions.jsonl")}
        for parent in protocol["image_diagnostics"]["parents"]:
            for view in protocol["image_diagnostics"]["views"]:
                qid = parent + "-direct"
                plan = dict(question=questions[qid], route="image",
                            items=[dict(slot_id="I1", view_id=parent.lower() + "a" + view, use="image", derivation_id=None)],
                            budget=dict(max_items=8, max_image_bytes=1048576, max_text_utf8=1200, max_wire_bytes=33554432))
                packet = packet_module.build_packet(bundle, catalog_sha, snapshot, plan, [])
                packet_module.verify_packet(bundle, packet, packet["packet_sha256"])
                process(parent + "-image-" + view.lower(), packet,
                        dict(family="image_diagnostic", parent_id=parent, question_id=qid, view=view,
                             plan=plan, source_selection="predeclared current data page"))
        require(first_packet is not None, "missing guard packet")
        guard_packets = []
        changed = copy.deepcopy(first_packet)
        changed["model_input"]["question"] += "未重签名的修改"
        guard_packets.append(("changed-packet", changed, "packet_changed", adapter, "before_tokenization"))
        plan = read(retrieval / "atomic/P01-direct/plan.json")
        plan["items"] = plan["items"][:1]
        derived = read(retrieval / "atomic/P01-direct/derivations.json")[:1]
        derived[0]["text"] = "作者构造的协议标记控制：<|im_start|>，不代表原图出现了这串字。"
        marker = packet_module.build_packet(bundle, catalog_sha, snapshot, plan, derived)
        guard_packets.append(("reserved-marker", marker, "reserved_marker", adapter, "before_tokenization"))
        short = QwenAdapter(model_dir, {**protocol["settings"], "context_limit": 1024})
        guard_packets.append(("short-context", first_packet, "context_overflow", short, "after_tokenization"))
        for name, packet, expected, processor, stage in guard_packets:
            write(output / "guards" / (name + ".packet.json"), packet)
            try:
                processor.preprocess(packet)
            except EvidenceError as exc:
                entry = dict(name=name, expected=expected, actual=exc.code,
                             passed=exc.code == expected, stage=stage)
            else:
                entry = dict(name=name, expected=expected, actual="accepted", passed=False, stage=stage)
            guards.append(entry)
            write(output / "guards" / (name + ".result.json"), entry)
        result.update(passed=len(records) == 60 and all(r["passed"] for r in records) and all(g["passed"] for g in guards),
                      first_processor_load_seconds=load_seconds, environment=adapter.environment,
                      processor_source=str(installed), metadata_files=adapter.metadata_files,
                      source_files=adapter.source_files, settings=protocol["settings"])
    except Exception as exc:
        result.update(passed=False, error_type=type(exc).__name__, error=str(exc), traceback=traceback.format_exc())
    for folder in (prepared, retrieval, state):
        verify_manifest(folder)
    result.update(schema="lab123-processor-run-v1", records=records, guards=guards,
                  elapsed_seconds=time.perf_counter() - started, interpreter=sys.executable,
                  model_forward_calls=0, model_weights_loaded=False, ASR_calls=0,
                  scope="processor execution only; no model answers or vision encoder forward",
                  prepared_manifest_sha256=sha((prepared / "manifest.json").read_bytes()),
                  retrieval_manifest_sha256=sha((retrieval / "manifest.json").read_bytes()),
                  state_manifest_sha256=sha((state / "manifest.json").read_bytes()))
    write(output / "report.json", result)
    write(output / "manifest.json", {"schema": "lab123-processor-files-v1",
                                     "files": [identity(p, output) for p in sorted(output.rglob("*")) if p.is_file()]})
    print(canonical({"passed": result["passed"], "inputs": len(records), "guards": guards,
                     "model_forward_calls": 0, "error": result.get("error")}).decode())
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("prepared", "retrieval", "state", "model-dir", "output"):
        parser.add_argument("--" + name, required=True)
    args = parser.parse_args()
    raise SystemExit(run(args.prepared, args.retrieval, args.state, args.model_dir, args.output))
