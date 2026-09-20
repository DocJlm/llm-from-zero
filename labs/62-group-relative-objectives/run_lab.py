"""One approved run: exact finite groups, four FD coordinates, no training."""
if not __debug__:
    raise RuntimeError("Lab62 requires normal Python; -O/-OO/PYTHONOPTIMIZE disable required checks.")

import argparse
from datetime import datetime,timezone
import json
from pathlib import Path
import platform
import sys
import traceback
import mechanisms
import oracle
import checks
import protocol


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--output-dir",type=Path,required=True,help="New directory inside the repository")
    args=p.parse_args();output=protocol.output_directory(args.output_dir)
    state={"context":{"started_utc":datetime.now(timezone.utc).isoformat(),"command":sys.argv},
       "results":{},"counters":protocol.COUNTERS.copy(),"completed_stages":[],
       "current_stage":"input_identity","current_unit":None,"available_partial":None}
    snapshots=[]
    try:
        cfg=protocol.fixture();sources,provenance=protocol.identities()
        plan=json.loads((protocol.ROOT/protocol.PROVENANCE["run_plan"]).read_text(encoding="utf-8"))
        if protocol.canonical(plan["generation_sources"])!=protocol.canonical(sources):raise ValueError("Source plan changed")
        state["context"].update(fixture=cfg,generation_sources=sources,provenance=provenance)
        snapshots.append(protocol.finish_stage(output,state,"input_identity"))
        state["current_stage"]="ordered_groups"
        mechanisms.ordered_groups(cfg,state)
        snapshots.append(protocol.finish_stage(output,state,"ordered_groups"))
        state["current_stage"]="counted_groups"
        oracle.count_rows(cfg,state)
        snapshots.append(protocol.finish_stage(output,state,"counted_groups"))
        state["current_stage"]="objectives_and_gradients"
        mechanisms.evaluate_all(cfg,state)
        state["results"]["exact_means"]=oracle.exact_centered_means(cfg)
        snapshots.append(protocol.finish_stage(output,state,"objectives_and_gradients"))
        state["current_stage"]="finite_differences"
        mechanisms.finite_differences(cfg,state)
        snapshots.append(protocol.finish_stage(output,state,"finite_differences"))
        state["current_stage"]="dynamic_and_length_metadata"
        mechanisms.metadata(cfg,state)
        snapshots.append(protocol.finish_stage(output,state,"dynamic_and_length_metadata"))
        verified=checks.numeric(state["results"],cfg)
        report={"schema":"group-relative-report-v1","status":"numeric-complete",
            "generation_sources":sources,"provenance":provenance,"fixture":cfg,"scope":protocol.SCOPE.copy(),
            "results":state["results"],"verification":verified,
            "execution":{"started_utc":state["context"]["started_utc"],
                "numeric_finished_utc":datetime.now(timezone.utc).isoformat(),"command":sys.argv,
                "environment":{"python":platform.python_version(),"device":"cpu","arithmetic":"stdlib Fraction and binary64"},
                "counters":state["counters"].copy(),"completed_stages":state["completed_stages"].copy(),
                "stage_snapshots":snapshots.copy()}}
        protocol.write_new(output/"report.json",report)
        state["current_stage"]="storage_contract"
        state["storage_checks"]=[]
        state["available_partial"]={"kind":"storage-contract","variants":[],
            "checks_started":0,"checks_completed":0,"variants_started":0,"variants_completed":0}
        protocol.storage_contract(report,output,state)
        storage_stage=protocol.finish_stage(output,state,"storage_contract")
        storage={"schema":"group-relative-storage-v1","status":"passed","checks":state["storage_checks"],
            "check_count":3,"named_check_total":28,"report":protocol.identity(output/"report.json"),
            "storage_stage":storage_stage,"audit_counters":protocol.AUDIT.copy(),
            "finished_utc":datetime.now(timezone.utc).isoformat()}
        protocol.write_new(output/"storage-checks.json",storage)
        print(json.dumps({"status":"passed","report":protocol.identity(output/"report.json"),
            "checks":28,"finite_difference_coordinates":4,"autograd_calls":0,"optimizer_steps":0,
            "counters":state["counters"],"max_fd_error":verified["max_finite_difference_error"]},ensure_ascii=False))
    except Exception:
        evidence={"schema":"group-relative-failure-v1","status":"failed","state":state,
            "completed_snapshot_identities":snapshots,"audit_counters":protocol.AUDIT.copy(),
            "failed_utc":datetime.now(timezone.utc).isoformat(),"exception":traceback.format_exc(),
            "boundary":"Only completed or available partial units; unfinished arrays are not fabricated."}
        try:protocol.write_new(output/"failure.json",protocol.sanitize(evidence))
        except Exception:print("Failure evidence write also failed:\n"+traceback.format_exc(),file=sys.stderr)
        raise

if __name__=="__main__":main()
