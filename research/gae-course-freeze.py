"""Freeze or verify the author candidate, failed attempt and bounded Lab59 evidence."""
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
FREEZE=ROOT/"research/reading/gae-course-freeze.json"
LAB=ROOT/"labs/59-advantage-estimators"
PRIMARY="research/reading/gae-primary-freeze.json"


def identity(path):
    data=path.read_bytes()
    return {"path":path.relative_to(ROOT).as_posix(),"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}


def read(path):return json.loads(path.read_text(encoding="utf-8"))


def collect():
    products=[]
    for directory,pattern in [(ROOT/"research","gae-course-*"),(ROOT/"research/reading","gae-course-*")]:
        products.extend(p for p in directory.glob(pattern) if p.is_file() and p!=FREEZE)
    products.extend(p for p in LAB.rglob("*") if p.is_file() and "__pycache__" not in p.parts and p.suffix!=".pyc")
    products=sorted(set(products))
    report=read(LAB/"outputs/cpu-formal-v2/report.json")
    if identity(LAB/"outputs/cpu-formal-v2/report.json")["sha256"]!="2b601124b150a6fa5baa60438757ba7e6cdd91144f80655f23513d6ae298308b":raise ValueError("Formal report changed")
    if report["verification"]["check_count"]!=44 or report["status"]!="passed":raise ValueError("Mechanism checks changed")
    for row in report["sources"]+list(report["provenance"].values()):
        if identity(ROOT/row["path"])!=row:raise ValueError("Formal source changed: "+row["path"])
    failure=read(LAB/"outputs/cpu-formal-v1/failure.json")
    if failure["status"]!="failed":raise ValueError("Failure overwritten")
    for row in failure["sources"]:
        archived=identity(LAB/"outputs/cpu-formal-v1/sources"/Path(row["path"]).name)
        if archived["sha256"]!=row["sha256"] or archived["bytes"]!=row["bytes"]:raise ValueError("Failed source snapshot mismatch")
    chapter=identity(ROOT/"research/reading/gae-course-1103.md")
    py=read(ROOT/"research/reading/gae-course-chapter-check.json")
    math=read(ROOT/"research/reading/gae-course-math-check.json")
    if py["chapter_sha256"]!=chapter["sha256"] or math["chapter_sha256"]!=chapter["sha256"]:raise ValueError("Chapter checks stale")
    if py["status"]!="passed" or math["status"]!="passed":raise ValueError("Chapter checks failed")
    primary=identity(ROOT/PRIMARY)
    if primary["sha256"]!="8f6b507b8b1d42b3d4fefa664ecd2ead7cc12ab0e4bc4a06070fb11ea27a46a3":raise ValueError("Primary dependency changed")
    return [identity(p) for p in products],[primary],{"mechanism_checks":44,"complete_tree_paths_per_attempt":72,"iid_ordered_pairs_per_attempt":16,"formal_attempts":2,"successful_attempts":1,"optimizer_steps":0,"critic_fit_steps":0,"experiment_backward_calls_including_failed_attempt":6,"chapter_snippet_backward_calls":2,"python_blocks":2,"chapter_transfer_checks":17,"rendered_formulas":188,"detailed_exercises":6,"browser_acceptance":False,"independent_candidate_review":False}


def main():
    p=argparse.ArgumentParser();p.add_argument("--verify",action="store_true");args=p.parse_args()
    products,dependencies,scope=collect()
    if args.verify:
        old=read(FREEZE)
        if old["products"]!=products or old["dependencies"]!=dependencies or old["scope"]!=scope:raise ValueError("Freeze mismatch")
        mode="verified"
    else:
        packet={"schema":"gae-course-freeze-v1","created_utc":datetime.now(timezone.utc).isoformat(),"products":products,"dependencies":dependencies,"scope":scope,"limits":["Author candidate and bounded mechanism evidence only; root integration/independent review pending.","Known mathematics and published Lab58 inputs, no blind performance claim.","Failed attempt preserved with exact original generated-source identities; full intermediate values not saved in that failed runner.","No docs/old labs/old research/Git changes; primary source snapshots not copied into this package."]}
        with FREEZE.open("x",encoding="utf-8",newline="\n") as f:json.dump(packet,f,ensure_ascii=False,indent=2);f.write("\n")
        mode="created"
    print(json.dumps({"mode":mode,"products":len(products),"dependencies":len(dependencies),"freeze_sha256":identity(FREEZE)["sha256"],"scope":scope},ensure_ascii=False))


if __name__=="__main__":main()
