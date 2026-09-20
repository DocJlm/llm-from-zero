"""Verify saved values/identities with stdlib only; no torch import or backward."""
import argparse
import hashlib
import json
from pathlib import Path
import checks

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


def main():
    p=argparse.ArgumentParser();p.add_argument("output_dir",type=Path);args=p.parse_args()
    file=args.output_dir/"report.json"
    report=json.loads(file.read_text(encoding="utf-8"))
    if report["schema"]!="advantage-estimators-report-v1" or report["status"]!="passed": raise ValueError("Unknown/incomplete report")
    expected=["fixture.json","mechanisms.py","oracle.py","checks.py","run_lab.py"]
    if [Path(row["path"]).name for row in report["sources"]]!=expected: raise ValueError("Source inventory")
    for row in report["sources"]+list(report["provenance"].values()):
        path=(ROOT/row["path"]).resolve()
        if not path.is_relative_to(ROOT): raise ValueError("Outside workspace")
        data=path.read_bytes()
        if len(data)!=row["bytes"] or hashlib.sha256(data).hexdigest()!=row["sha256"]: raise ValueError("Source identity mismatch: "+row["path"])
    fixture=json.loads((HERE/"fixture.json").read_text(encoding="utf-8"))
    if fixture!=report["fixture"]: raise ValueError("Fixture mismatch")
    checked=checks.check(report["results"])
    if checked!=report["verification"]: raise ValueError("Saved checks mismatch")
    print(json.dumps({"mode":"saved-verification-no-backward","report_sha256":hashlib.sha256(file.read_bytes()).hexdigest(),**checked},ensure_ascii=False))


if __name__=="__main__": main()
