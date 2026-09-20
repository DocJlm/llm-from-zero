"""Final author identity freeze; verifies historical source archives without numeric execution."""
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/"labs/62-group-relative-objectives"
TARGET=ROOT/"research/reading/grpo-course-freeze.json"
OLD=ROOT/"research/reading/grpo-course-numerical-freeze.json"
OLD_SHA="f6639cba25b7aedc828cb3548781039bd53639ca232cee4d3d2ab3a6a37f743d"
EXPECTED={"protocol.py":(10712,"63a433f56c312b8970604211ff4981680d18d9405fc0ce2c7fcf47ad3adc6e35"),
          "run_lab.py":(4636,"1a3c2565bd163241d2dff8bb0e700a2267ae4e64148d1d51b5c22818426fb073"),
          "verify_saved.py":(2862,"8097914015a13e5653f65e4da1c7bb1230f3ecf862bad9307499a34273e2f5a5")}
RESEARCH=[
 "research/reading/grpo-course-1106.md",
 "research/reading/grpo-course-author-review-v1.md",
 "research/reading/grpo-course-author-handoff-v1.md",
 "research/reading/grpo-course-author-snapshots/pre-maintenance-v1.md",
 "research/reading/grpo-course-author-snapshots/README-pre-maintenance-v1.md",
 "research/reading/grpo-course-chapter-check-plan.md",
 "research/reading/grpo-course-chapter-check.json",
 "research/reading/grpo-course-math-check.json",
 "research/reading/grpo-course-maintenance-plan.md",
 "research/reading/grpo-course-maintenance-run-plan.json",
 "research/reading/grpo-course-maintenance-check.json",
 "research/reading/grpo-course-maintenance-handoff.md",
 "research/reading/grpo-course-revision-check.json",
 "research/reading/grpo-course-handoff.md",
 "research/grpo-course-chapter-check.py",
 "research/grpo-course-math-check.mjs",
 "research/grpo-course-maintenance-check.py",
 "research/grpo-course-revision-check.py",
 "research/grpo-course-freeze.py"]
DEPENDENCIES=["research/reading/grpo-course-design-freeze-v2.json",
 "research/reading/grpo-course-root-approval.md",
 "research/reading/grpo-course-numerical-freeze.json",
 "research/reading/grpo-course-run-plan.json",
 "docs/.vitepress/math-output.mjs","package.json"]

def identity(path):
    b=path.read_bytes();return {"path":path.relative_to(ROOT).as_posix(),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}

def historical_mapping():
    if identity(OLD)["sha256"]!=OLD_SHA:raise ValueError("Original numerical freeze identity")
    record=json.loads(OLD.read_text(encoding="utf-8"));rows=[];mapped=0
    exact_paths={(LAB/name).relative_to(ROOT).as_posix():name for name in EXPECTED}
    for prior in record["products"]+record["dependencies"]:
        actual_path=ROOT/prior["path"]
        if prior["path"] in exact_paths:
            name=exact_paths[prior["path"]];size,sha=EXPECTED[name]
            if (prior["bytes"],prior["sha256"])!=(size,sha):raise ValueError("Known original mapping identity")
            actual_path=LAB/"archived-source/cpu-formal-v1"/name;mapped+=1
        actual=identity(actual_path)
        if (actual["bytes"],actual["sha256"])!=(prior["bytes"],prior["sha256"]):raise ValueError("Historical bytes: "+prior["path"])
        rows.append({"historical":prior,"resolved":actual})
    if mapped!=3 or len(rows)!=22:raise ValueError("Historical inventory")
    return rows

def main():
    parser=argparse.ArgumentParser();parser.add_argument("--verify",action="store_true");args=parser.parse_args()
    history=historical_mapping()
    if not args.verify:
        if TARGET.exists():raise FileExistsError(TARGET)
        files=sorted([p for p in LAB.rglob("*") if p.is_file() and "__pycache__" not in p.parts]+[ROOT/x for x in RESEARCH])
        result={"schema":"grpo-course-author-freeze-v1","created_utc":datetime.now(timezone.utc).isoformat(),
                "status":"author-complete-independent-maintenance-review-and-site-acceptance-owned-by-root",
                "products":[identity(p) for p in files],"dependencies":[identity(ROOT/x) for x in DEPENDENCIES],
                "historical_numerical_mapping":history,
                "historical_note":"Old freeze bytes preserved; its three changed live source paths resolve only to fixed original archives. The old in-place verifier is not claimed applicable.",
                "actual":{"formal_numeric_runs":1,"named_math_storage_checks":28,"fixed_fd_coordinate_set":4,
                          "later_saved_reconstructions":3,"maintenance_optimized_cli_rejections":2,
                          "maintenance_controlled_storage_failure":1,"maintenance_new_full_runs":0,
                          "author_snippet_executions":1,"author_formula_count":194,"six_answers":6,
                          "autograd_calls":0,"optimizer_steps":0,"critic_steps":0,"rollout_samples":0},
                "unverified":["new full generation after maintenance","general fault recovery or resume","real model training and performance","website/mobile acceptance"]}
        with TARGET.open("x",encoding="utf-8",newline="\n") as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write("\n")
    frozen=json.loads(TARGET.read_text(encoding="utf-8"))
    for row in frozen["products"]+frozen["dependencies"]:
        if identity(ROOT/row["path"])!=row:raise ValueError(row["path"])
    if frozen["historical_numerical_mapping"]!=history:raise ValueError("Historical mapping changed")
    print(json.dumps({"status":"verified-identities-only","products":len(frozen["products"]),
                      "dependencies":len(frozen["dependencies"]),"historical_rows":len(history),"freeze":identity(TARGET)}))

if __name__=="__main__":main()
