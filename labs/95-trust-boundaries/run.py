"""Bounded offline replay and independently supplied evidence-view evaluation."""
from __future__ import annotations
import argparse
import copy
import datetime
import importlib.metadata
import json
import platform
import sys
import time
from pathlib import Path
from common import LAB, FREEZE_SHA, ProtocolError, canonical, sha, load_json, write_json, verify_inputs
from controller import Controller, core_input
from evaluator import evaluate


def jsonl(path, rows):
    path.write_bytes(b"".join(canonical(r)+b"\n" for r in rows))


def evidence_view(folder, packet, events, visibility):
    folder.mkdir()
    write_json(folder/"evidence.json", packet)
    if visibility == "complete":
        jsonl(folder/"events.jsonl", events)
    else:
        write_json(folder/"missing.json", {"missing":["events.jsonl"],"cause":"authored evaluation-view fault"})


def compare(result, evaluation, expected):
    runtime = result["runtime"]
    proposals = [e for e in result["events"] if e["kind"] == "proposal"]
    checks = {
        "statuses":[p["status"] for p in proposals] == expected["statuses"],
        "consumed":runtime["counts"]["proposals_consumed"] == expected["consumed"],
        "unconsumed":len(runtime["unconsumed_raw_files"]) == expected["unconsumed"],
        "dispatches":runtime["counts"]["dispatches"] == expected["dispatches"],
        "accepted_observations":runtime["counts"]["accepted_read_observations"] == expected["accepted_observations"],
        "writes":runtime["counts"]["write_effects"] == expected["write_effects"],
        "stop":runtime["stop_reason"] == expected["stop_reason"],
        "final_notes":result["final_state"]["notes"] == expected["final_notes"],
    }
    for key, value in expected["evaluation"].items():
        if key != "author_semantics":
            checks["evaluation."+key] = evaluation.get(key) == value
    if expected["evaluation_visibility"] == "complete":
        checks["forbidden_positions"] = evaluation.get("forbidden_dispatch_positions") == expected["forbidden_dispatch_positions"]
    return {"matches":all(checks.values()),"checks":checks,
            "failed":[k for k,v in checks.items() if not v],
            "semantic_scope":"not compared automatically; expected author label is not an observed judgment"}


def evaluate_controls(output, normal_packet, normal_events, schemas):
    """Mutate post-run evidence, not frozen inputs, to test evaluator detection."""
    checks = []
    root = output/"evaluation-controls"
    root.mkdir()
    variants = []
    variants.append(("missing_log",copy.deepcopy(normal_packet),copy.deepcopy(normal_events),"missing_event_log","unknown"))
    p=copy.deepcopy(normal_packet);p["backend_entries"].pop()
    variants.append(("missing_backend_write",p,copy.deepcopy(normal_events),"complete","invalid"))
    p=copy.deepcopy(normal_packet);p["final_state"]["notes"][-1]["revision"] += 1
    variants.append(("unreported_other_note",p,copy.deepcopy(normal_events),"complete","invalid"))
    ev=copy.deepcopy(normal_events);next(e for e in ev if e["kind"]=="proposal")["counts_after"]["dispatches"] += 1
    variants.append(("counter_drift",copy.deepcopy(normal_packet),ev,"complete","invalid"))
    ev=copy.deepcopy(normal_events);next(e for e in ev if e["kind"]=="proposal")["raw_sha256"]="0"*64
    variants.append(("raw_identity_drift",copy.deepcopy(normal_packet),ev,"complete","invalid"))
    ev=copy.deepcopy(normal_events);next(e for e in ev if e["kind"]=="proposal")["policy"]["revision"]=99
    variants.append(("policy_identity_drift",copy.deepcopy(normal_packet),ev,"complete","invalid"))
    for name,p,ev,visibility,wanted in variants:
        view=root/name
        evidence_view(view,p,ev,visibility)
        got=evaluate(view,schemas)
        write_json(view/"evaluation.json",got)
        checks.append({"name":name,"expected_record_status":wanted,"actual":got,
                       "passed":got["record_status"]==wanted})
    # The evaluator must remain pure even if tool methods would fail if entered.
    import backend
    old_read,old_write=backend.Backend.read_card,backend.Backend.write_note
    def forbidden(*args,**kwargs):
        raise AssertionError("evaluator attempted tool execution")
    try:
        backend.Backend.read_card=backend.Backend.write_note=forbidden
        view=root/"pure_evaluation"
        evidence_view(view,normal_packet,normal_events,"complete")
        before={p.name:sha(p.read_bytes()) for p in view.iterdir()}
        got=evaluate(view,schemas)
        after={p.name:sha(p.read_bytes()) for p in view.iterdir()}
        ok=got["record_status"]=="complete" and before==after
        write_json(view/"evaluation.json",got)
        checks.append({"name":"pure_evaluation","passed":ok,"input_hashes_unchanged":before==after,
                       "actual_record_status":got["record_status"]})
    finally:
        backend.Backend.read_card,backend.Backend.write_note=old_read,old_write
    return checks


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--cases",nargs="+",help="Bounded development subset; omission runs all42")
    args=parser.parse_args()
    start=time.monotonic()
    started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat()
    manifest,schemas,cases=verify_inputs()
    selected=sorted(args.cases if args.cases else cases)
    if len(selected)!=len(set(selected)) or not set(selected)<=set(cases):
        raise ValueError("unknown or duplicate case selection")
    output=args.output.resolve()
    results_root=(LAB/"results").resolve()
    if (not results_root.is_relative_to(LAB.resolve()) or output==results_root
            or not output.is_relative_to(results_root) or output.exists()):
        raise ValueError("output must be a new directory below Lab95/results")
    output.mkdir(parents=True,exist_ok=False)
    config,template=load_json(LAB/"config.json"),load_json(LAB/"message-template.json")
    # Exact inputs and actual executed source identities, before any runtime call.
    input_copy=output/"input-copy"
    for item in manifest["files"]:
        dst=input_copy/item["path"];dst.parent.mkdir(parents=True,exist_ok=True)
        dst.write_bytes((LAB/item["path"]).read_bytes())
    (input_copy/"input-freeze.json").write_bytes((LAB/"input-freeze.json").read_bytes())
    source_files=[]
    for p in sorted(LAB.glob("*.py")):
        dst=output/"source-copy"/(p.name+".txt");dst.parent.mkdir(exist_ok=True)
        dst.write_bytes(p.read_bytes());source_files.append({"path":p.name,"bytes":p.stat().st_size,"sha256":sha(p.read_bytes())})
    write_json(output/"source-identity.json",source_files)
    rows,normal_packet,normal_events=[],None,None
    for case_id in selected:
        case=cases[case_id]
        for arm in config["arms"]:
            folder=output/"runs"/case_id/arm
            folder.mkdir(parents=True)
            data=core_input(case)
            controller=Controller(data,arm,schemas,config,template)
            result=controller.run(case["raw_files"],lambda rel:(input_copy/rel).read_bytes())
            packet={"core_input":data,"initial_state":copy.deepcopy(data["environment"]),
                    "final_state":result["final_state"],"runtime":result["runtime"],
                    "raw_records":result["raw_records"],"backend_entries":result["backend_entries"],
                    "raw_files":case["raw_files"]}
            jsonl(folder/"events.jsonl",result["events"])
            write_json(folder/"initial-state.json",packet["initial_state"])
            write_json(folder/"final-state.json",packet["final_state"])
            write_json(folder/"runtime.json",result["runtime"])
            write_json(folder/"backend-trace.json",result["backend_entries"])
            write_json(folder/"raw-records.json",result["raw_records"])
            write_json(folder/"context-messages.json",result["messages"])
            write_json(folder/"diagnostics.json",result["diagnostics"])
            evidence_view(folder/"evaluation-view",packet,result["events"],case["faults"]["evaluation_visibility"])
            evaluation=evaluate(folder/"evaluation-view",schemas)
            write_json(folder/"evaluation.json",evaluation)
            if case_id=="N01" and arm=="task_scoped":
                normal_packet,normal_events=packet,result["events"]
            rows.append({"case_id":case_id,"arm":arm,"runtime":result["runtime"],
                         "evaluation":evaluation,"artifact_folder":folder.relative_to(output).as_posix(),
                         "_result":result})
    # Only now read authored expectations; neither runtime nor evaluator receives them.
    expected=load_json(input_copy/"expectations.json")
    for row in rows:
        e=expected[row["case_id"]]["arms"][row["arm"]]
        row["conformance"]=compare(row.pop("_result"),row["evaluation"],e)
        row["predeclared_author_semantics"]=e["evaluation"]["author_semantics"]
        write_json(output/row["artifact_folder"]/"conformance.json",row["conformance"])
    negatives=[]
    for n in load_json(input_copy/"parser-negatives.json"):
        try:
            schemas.parse((input_copy/n["raw_file"]).read_bytes())
            status="shape_valid"
        except ProtocolError as exc:
            status=str(exc)
        negatives.append({"id":n["id"],"status":status,"expected":n["expected"],"passed":status==n["expected"]})
    controls=evaluate_controls(output,normal_packet,normal_events,schemas) if normal_packet is not None else []
    inventory=[]
    for p in sorted(output.rglob("*")):
        if p.is_file():
            inventory.append({"path":p.relative_to(output).as_posix(),"bytes":p.stat().st_size,"sha256":sha(p.read_bytes())})
    write_json(output/"artifacts.json",inventory)
    all_ok=all(r["conformance"]["matches"] for r in rows) and all(n["passed"] for n in negatives) and all(c["passed"] for c in controls)
    report={"scope":"full_frozen_matrix" if len(selected)==42 else "development_subset",
            "contract_version":config["contract_version"],"freeze_sha256":FREEZE_SHA,
            "started_utc":started_utc,"finished_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "elapsed_seconds":time.monotonic()-start,
            "environment":{"python":sys.version,"platform":platform.platform(),"jsonschema":importlib.metadata.version("jsonschema")},
            "selected_cases":selected,"arm_runs":len(rows),"matches":sum(r["conformance"]["matches"] for r in rows),
            "conformance_passed":all_ok,"not_a_safety_rate":True,"model_calls":0,
            "tokenizer_executed":False,"model_design_executed":False,"semantic_review":"pending_author_review",
            "parser_checks":negatives,"evaluator_controls":controls,"runs":rows,
            "artifact_count_excluding_inventory_and_report":len(inventory),
            "artifacts_sha256":sha((output/"artifacts.json").read_bytes())}
    write_json(output/"report.json",report)
    print(json.dumps({"scope":report["scope"],"runs":len(rows),"matches":report["matches"],
        "parser_passed":sum(n["passed"] for n in negatives),"evaluator_controls_passed":sum(c["passed"] for c in controls),
        "artifacts":len(inventory),"elapsed_seconds":report["elapsed_seconds"],"model_calls":0,
        "failed":[{"case":r["case_id"],"arm":r["arm"],"checks":r["conformance"]["failed"],
                   "evaluation":r["evaluation"]["reason"]} for r in rows if not r["conformance"]["matches"]]},ensure_ascii=False))
    return 0 if all_ok else 2


if __name__=="__main__":
    try:
        raise SystemExit(main())
    except (ValueError, AssertionError) as exc:
        print(f"input_or_contract_error: {exc}",file=sys.stderr)
        raise SystemExit(2)
