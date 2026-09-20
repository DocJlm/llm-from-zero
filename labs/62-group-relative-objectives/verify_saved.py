"""One saved-audit CLI; current verification tool identity is separate from generation."""
if not __debug__:
    raise RuntimeError("Lab62 requires normal Python; -O/-OO/PYTHONOPTIMIZE disable required checks.")

import argparse
import json
from pathlib import Path
import checks
import protocol


def main():
    p=argparse.ArgumentParser();p.add_argument("output_dir",type=Path);args=p.parse_args()
    output=args.output_dir.resolve();path=output/"report.json"
    report=json.loads(path.read_text(encoding="utf-8"));verified=protocol.validate_report(report)
    storage=json.loads((output/"storage-checks.json").read_text(encoding="utf-8"))
    keys={"schema","status","checks","check_count","named_check_total","report","storage_stage","audit_counters","finished_utc"}
    if type(storage)!=dict or set(storage)!=keys:raise ValueError("Storage schema")
    if storage["schema"]!="group-relative-storage-v1" or storage["status"]!="passed":raise ValueError("Storage status")
    if storage["check_count"]!=3 or storage["named_check_total"]!=28:raise ValueError("Storage check count")
    if storage["report"]!=protocol.identity(path):raise ValueError("Original report binding")
    rows=storage["checks"]
    if type(rows)!=list or len(rows)!=3:raise ValueError("Storage rows")
    for i,row in enumerate(rows):
        if set(row)!=({"name","status","variants"} if i==1 else {"name","status"}):raise ValueError("Storage row schema")
    if [r["name"] for r in rows]!=checks.LABELS[25:] or any(r["status"]!="passed" for r in rows):raise ValueError("Storage check identity")
    variants=rows[1]["variants"]
    if type(variants)!=list or any(set(v)!={"name","rejected","exception"} for v in variants):raise ValueError("Mutation schema")
    if [v["name"] for v in variants]!=["old-probability","epsilon","valid-denominator","dynamic-budget","gradient","source-inventory"]:raise ValueError("Six mutations")
    if any(v["rejected"] is not True or v["exception"] not in ["ValueError","AssertionError","KeyError","TypeError"] for v in variants):raise ValueError("Mutation outcome")
    checks.close(storage["audit_counters"],{"report_validation_calls":7,"numeric_reconstructions_started":4,"numeric_reconstructions_completed":1})
    from datetime import datetime
    if datetime.fromisoformat(storage["finished_utc"])<datetime.fromisoformat(report["execution"]["numeric_finished_utc"]):raise ValueError("Storage time order")
    protocol.audit_snapshots(report,storage,output)
    print(json.dumps({"status":"verified","report":protocol.identity(path),"checks":28,
        "verification_tool":protocol.identity(Path(__file__).resolve()),
        "generation_identity_mode":protocol.accepted_generation(report),
        "generation_sources":report["generation_sources"],"audit_counters_this_process":protocol.AUDIT.copy(),
        "mode":"stdlib-reconstruction-four-fixed-FD-coordinates-no-training",
        "autograd_calls":0,"optimizer_steps":0,"max_fd_error":verified["max_finite_difference_error"]},ensure_ascii=False))

if __name__=="__main__":main()
