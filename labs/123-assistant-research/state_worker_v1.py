"""One local process per control write or independent reopen; never call a model."""
import argparse
import base64
import os
from pathlib import Path
import time
import traceback

from common_v1 import (LAB, canonical, checked_imports, new_output, read, require,
                       sha, write)


def run(request, output):
    output = new_output(output)
    checked_imports()
    from legacy_bridge_v1 import Runtime, obj
    from workspace_asr_v1 import ASRWorkspace
    workspace = Path(request["workspace"]).resolve()
    result = {"action": request["action"], "pid": os.getpid(), "operations": [],
              "candidate_origin": "authored mechanism control", "model_calls": 0}
    started = time.perf_counter()
    try:
        if request["action"] == "init":
            with Runtime(workspace, initialize=True) as app:
                task = app.create_task(obj("task_create", task_id="research-main",
                                          title="Lab123新材料保存机制", operation_id="create-main"))
                result["operations"].append(task)
            with ASRWorkspace(workspace, enable=True) as app:
                adopted = app.adopt_bundle(request["bundle"], request["catalog_sha256"], 0, "adopt-main")
                result["operations"].append(adopted)
                result["status"] = app.status()
        elif request["action"] == "control":
            prefix = Path(request["packet_folder"]).resolve()
            original, plan, derivations = read(prefix / "packet.json"), read(prefix / "plan.json"), read(prefix / "derivations.json")
            key = request["key"]
            with ASRWorkspace(workspace, writable=True) as app:
                prepared = app.prepare("research-main", original["catalog_sha256"], plan, derivations, "prepare-" + key)
                result["operations"].append(prepared)
                aid, pid = prepared["result"]["attempt_id"], prepared["result"]["packet_sha256"]
                actual = app.model_input(aid)
                require(actual["model_input"] == original["model_input"]
                        and actual["bindings"] == original["bindings"]
                        and actual["catalog_sha256"] == original["catalog_sha256"],
                        "workspace changed frozen projection")
                first = actual["model_input"]["content"][0]
                require(first["modality"] == "text", "expected text slot")
                candidate = {"packet_sha256": pid, "answer_type": "answer",
                             "claims": [{"text": "机制控制，仅复录资料原文：" + first["text"],
                                         "citations": [{"slot_id": first["slot_id"], "kind": "derived_quote", "quote": first["text"]}]}],
                             "follow_up": None}
                raw = canonical(candidate)
                (output / "candidate.raw").write_bytes(raw)
                submitted = app.submit_candidate(aid, raw, "submit-" + key)
                result["operations"].append(submitted)
                require(submitted["result"]["mechanical_status"] == "passed", "control rejected")
                save_request = dict(attempt_id=aid, note_id="note-" + key, expected_note_revision=0,
                                    title="机制控制：复录资料片段，不是问答结果",
                                    annotation="作者给定的引用与保存控制；未经语义审核，不是模型回答。",
                                    operation_id="save-" + key)
                saved = app.save_note(**save_request)
                result["operations"].append(saved)
                note = app.read_note(save_request["note_id"])
                require(note["note"]["review_snapshot"] == {"overall": "unreviewed"}, "unexpected review")
                require(app.read_attempt(aid)["candidate"]["origin"] == "operator_supplied", "origin changed")
                result.update(attempt_id=aid, packet_sha256=pid, candidate_sha256=sha(raw),
                              model_input_sha256=sha(canonical(actual["model_input"])),
                              original_packet_sha256=original["packet_sha256"], note=note,
                              save_request=save_request, save_receipt=saved,
                              semantic_review=None)
        elif request["action"] == "observe":
            expected = read(request["control_report"])
            with ASRWorkspace(workspace) as app:
                attempt = app.read_attempt(expected["attempt_id"])
                note = app.read_note(expected["save_request"]["note_id"])
                receipt = app.operation(expected["save_request"]["operation_id"])
                result.update(attempt=attempt, note=note, save_receipt=receipt)
                require(note == expected["note"] and receipt == expected["save_receipt"], "reopen differs")
                require(sha(base64.b64decode(attempt["candidate_body_base64"])) == expected["candidate_sha256"], "candidate bytes differ")
                require(attempt["review"] is None and attempt["candidate"]["origin"] == "operator_supplied", "control review/origin")
                require(sha(canonical(attempt["packet"]["model_input"])) == expected["model_input_sha256"], "reopen projection")
        else:
            raise ValueError("unknown action")
        result["passed"] = True
    except Exception as exc:
        result.update(passed=False, error_type=type(exc).__name__, error=str(exc), traceback=traceback.format_exc())
    result["elapsed_seconds"] = time.perf_counter() - started
    write(output / "report.json", result)
    print(canonical({"passed": result["passed"], "action": request["action"], "pid": result["pid"]}).decode())
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    raise SystemExit(run(read(args.request), args.output))
