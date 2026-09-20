"""Verify saved values/identities with stdlib only; no torch import or backward."""
import argparse
import hashlib
import json
from pathlib import Path
import checks

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


def verify_identity(report):
    """Bind the saved numbers to the fixed source paths and declared run scope."""
    if report["schema"]!="advantage-estimators-report-v1" or report["status"]!="passed":
        raise ValueError("Unknown/incomplete report")
    expected=[f"labs/59-advantage-estimators/{name}" for name in
              ["fixture.json","mechanisms.py","oracle.py","checks.py","run_lab.py"]]
    if [row["path"] for row in report["sources"]]!=expected:
        raise ValueError("Source inventory: exact current paths required")
    provenance_paths={"design":"research/reading/gae-course-lab59-design.md",
                      "approval":"research/reading/gae-course-lab59-approval.md"}
    if set(report["provenance"])!=set(provenance_paths):
        raise ValueError("Provenance inventory")
    for key,path in provenance_paths.items():
        if report["provenance"][key]["path"]!=path:
            raise ValueError("Provenance path: "+key)
    for row in report["sources"]+list(report["provenance"].values()):
        data=(ROOT/row["path"]).read_bytes()
        actual={"path":row["path"],"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}
        if row!=actual:
            raise ValueError("Source identity mismatch: "+row["path"])
    fixture=json.loads((HERE/"fixture.json").read_text(encoding="utf-8"))
    if fixture!=report["fixture"]:
        raise ValueError("Fixture mismatch")
    for key,want in {"device":"cpu","dtype":"float64","threads":1}.items():
        if report[key]!=want or report[key]!=fixture[key]:
            raise ValueError("Run metadata mismatch: "+key)
    if not isinstance(report["python"],str) or not report["python"].startswith("3.12."):
        raise ValueError("Expected recorded Python 3.12 series")
    if not isinstance(report["torch"],str) or not report["torch"].startswith("2.8."):
        raise ValueError("Expected recorded PyTorch 2.8 series")
    if fixture["sgd_steps"]!=0 or fixture["critic_fit_steps"]!=0:
        raise ValueError("Fixed experiment does not train parameters")
    required={"optimizer_steps":0,"critic_fit_steps":0,"complete_tree_paths":72,
              "iid_ordered_path_pairs":16,"check_count":44,"status":"passed"}
    if any(report["verification"].get(key)!=want for key,want in required.items()):
        raise ValueError("Recorded check scope mismatch")
    if any(report["results"][key]["optimizer_steps"]!=0 for key in ["actor","shared"]):
        raise ValueError("Recorded probe optimizer budget mismatch")


def main():
    p=argparse.ArgumentParser();p.add_argument("output_dir",type=Path);args=p.parse_args()
    file=args.output_dir/"report.json"
    report=json.loads(file.read_text(encoding="utf-8"))
    verify_identity(report)
    checked=checks.check(report["results"])
    if checked!=report["verification"]: raise ValueError("Saved checks mismatch")
    print(json.dumps({"mode":"saved-verification-no-backward","report_sha256":hashlib.sha256(file.read_bytes()).hexdigest(),**checked},ensure_ascii=False))


if __name__=="__main__": main()
