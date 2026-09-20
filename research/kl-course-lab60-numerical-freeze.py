"""Freeze the completed numerical package, excluding editable README/chapter."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"research/reading/kl-course-lab60-numerical-freeze.json"


def identity(relative):
    data=(ROOT/relative).read_bytes()
    return {"path":relative,"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}


def paths():
    result=["labs/60-policy-divergence/"+p for p in ["mechanisms.py","oracle.py","checks.py","run_lab.py","verify_saved.py","fixture.json","requirements.txt","sources.json"]]
    for directory in ["cpu-formal-v1","cpu-foreign-v1"]:
        result.extend("labs/60-policy-divergence/outputs/"+directory+"/"+p for p in ["identity.json","report.json"])
    result.extend(p.relative_to(ROOT).as_posix() for p in sorted((ROOT/"research/reading/kl-course-lab60-behavior-v1").rglob("*.json")))
    result.extend(["research/kl-course-lab60-prepare.py","research/kl-course-lab60-behavior.py",
                   "research/kl-course-lab60-numerical-freeze.py","research/reading/kl-course-approval.md",
                   "research/reading/kl-course-lab60-numerical-handoff.md"])
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify",action="store_true")
    args=parser.parse_args()
    if args.verify:
        manifest=json.loads(OUT.read_text(encoding="utf-8"))
        if [p["path"] for p in manifest["products"]]!=paths():
            raise ValueError("numerical file set changed")
        for item in manifest["products"]:
            if identity(item["path"])!=item:
                raise ValueError("file changed: "+item["path"])
    else:
        manifest={"schema":"kl-course-lab60-numerical-freeze-v1",
                  "status":"author_checks_complete_course_and_independent_review_pending",
                  "products":[identity(p) for p in paths()],
                  "scope":{"distinct_checks":39,"core_checks":28,"behavior_checks":11,
                           "successful_equivalent_runs":2,"autograd_calls_total":30,
                           "distinct_difference_coordinates":6,"optimizer_steps":0,"random_draws":0},
                  "known_limit":"Exception handling does not guarantee saving all intermediate arrays after a mathematical assertion failure.",
                  "excluded_editable_files":["labs/60-policy-divergence/README.md","research/reading/kl-course-1104.md"]}
        with OUT.open("x",encoding="utf-8",newline="\n") as handle:
            handle.write(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps({"status":"verified" if args.verify else "created","products":len(manifest["products"]),
                      "freeze":identity(OUT.relative_to(ROOT).as_posix())}))


if __name__=="__main__":
    main()
