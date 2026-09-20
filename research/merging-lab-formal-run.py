"""Record source identity, then perform the approved fixed run exactly once."""
from __future__ import annotations
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/"labs/57-model-merging"
READING=ROOT/"research/reading"


def save_new(path,obj):
    with path.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(obj,f,ensure_ascii=False,indent=2,allow_nan=False)
        f.write("\n")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    manifest=READING/"merging-lab-formal-run-plan.json"
    if manifest.exists():
        raise FileExistsError("Formal run plan already exists; inspect its recorded history instead of rerunning")
    identities=[{"path":p.relative_to(ROOT).as_posix(),"sha256":sha(p)} for p in sorted(LAB.iterdir()) if p.is_file()]
    save_new(manifest,{"status":"fixed_run_predeclared_before_any_main_candidate_forward","created_utc":datetime.now(timezone.utc).isoformat(),"design_freeze_sha256":sha(READING/"merging-lab-design-freeze.json"),"fixture_sha256":sha(LAB/"fixture.json"),"inputs":identities,"preflight":{"author_mechanism_checks":25,"status":"previous_stdout_execution_passed","scope":"separate tiny mechanisms and main fixture metadata only","independent_review":"child reports 52 separate-fixture checks passed and protocol read with no blocking issue; result saved separately"},"rules":{"do_not_change_fixture_or_seeds":True,"formal_validation_records":25,"selectable_names":17,"final_comparison_names":12,"validation_replay_in_finalize":"integrity audit of already disclosed validation, no new recipe choice"}})
    runs=[]
    commands=[
        [sys.executable,"-B","-X","utf8",str(LAB/"run_lab.py"),"select","--out",str(LAB/"results/reference-v1/validation")],
        [sys.executable,"-B","-X","utf8",str(LAB/"run_lab.py"),"finalize","--selection",str(LAB/"results/reference-v1/validation/selection.json"),"--out",str(LAB/"results/reference-v1/holdout")],
    ]
    for argv in commands:
        started=time.perf_counter()
        proc=subprocess.run(argv,cwd=ROOT,capture_output=True,text=True,encoding="utf-8")
        record={"argv":argv,"returncode":proc.returncode,"wall_seconds":time.perf_counter()-started,"stdout":proc.stdout,"stderr":proc.stderr}
        runs.append(record)
        print(proc.stdout,end="")
        if proc.stderr:
            print(proc.stderr,file=sys.stderr,end="")
        if proc.returncode:
            save_new(READING/"merging-lab-formal-run-execution.json",{"status":"failed_with_artifacts_retained","runs":runs})
            raise RuntimeError("Formal command failed; preserve plan and failed outputs")
    for identity in identities:
        assert sha(ROOT/identity["path"])==identity["sha256"],identity["path"]
    save_new(READING/"merging-lab-formal-run-execution.json",{"status":"fixed_run_completed","runs":runs,"all_input_source_hashes_unchanged":True,"cost_scope":"Actual subprocess wall time includes start-up and finalize validation replay; not a model throughput/hardware benchmark."})


if __name__=="__main__":
    main()
