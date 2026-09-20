"""Rebuild saved formulas and verify identities with stdlib; no backward/steps."""
import argparse
import json
from pathlib import Path
import protocol


def main():
    p=argparse.ArgumentParser();p.add_argument("output_dir",type=Path);args=p.parse_args()
    path=args.output_dir/"report.json"
    report=json.loads(path.read_text(encoding="utf-8"))
    checks=protocol.verify(report)
    storage=json.loads((args.output_dir/"storage-checks.json").read_text(encoding="utf-8"))
    if set(storage)!={"status","checks","check_count","report","counter"}:raise ValueError("Storage schema")
    if storage["status"]!="passed" or storage["check_count"]!=9:raise ValueError("Storage check count")
    if [row["name"] for row in storage["checks"]]!=checks["checks"][23:]:raise ValueError("Storage check names")
    if any(row["status"]!="passed" for row in storage["checks"]):raise ValueError("Storage not passed")
    if storage["report"]!=protocol.identity(path) or storage["counter"]!={"autograd_calls":5}:raise ValueError("Storage report identity")
    print(json.dumps({"status":"verified","report":protocol.identity(path),"mechanism_checks":checks["check_count"],
                      "mode":"stdlib-formula-reconstruction-no-backward","new_optimizer_steps":0},ensure_ascii=False))


if __name__=="__main__":main()
