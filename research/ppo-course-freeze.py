"""Freeze only 1105 author products; verify immutable numerical/design dependencies."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
TARGET=ROOT/"research/reading/ppo-course-freeze.json"
PRODUCTS=["research/reading/ppo-course-1105.md",
 "research/reading/ppo-course-chapter-check-plan.md",
 "research/ppo-course-chapter-check.py","research/ppo-course-math-check.mjs",
 "research/reading/ppo-course-chapter-check.json","research/reading/ppo-course-math-check.json",
 "research/reading/ppo-course-execution-ledger.md","research/reading/ppo-course-handoff.md",
 "research/ppo-course-freeze.py"]
DEPENDENCIES=["research/reading/ppo-course-numerical-freeze.json",
              "research/reading/ppo-course-design-freeze.json"]
SOURCES=["docs/.vitepress/math-output.mjs","package.json"]

def identity(path):
    b=(ROOT/path).read_bytes()
    return {"path":path,"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}

def verify_dependency(path):
    packet=json.loads((ROOT/path).read_text(encoding="utf-8"))
    rows=packet.get("products",[])+packet.get("sources",[])+packet.get("dependencies",[])
    for row in rows:assert identity(row["path"])==row,row
    return {"path":path,"verified_identity_count":len(rows)}

def main():
    parser=argparse.ArgumentParser();parser.add_argument("--verify",action="store_true");args=parser.parse_args()
    deps=[verify_dependency(p) for p in DEPENDENCIES]
    if not args.verify:
        assert not TARGET.exists(),"Do not overwrite author freeze"
        assert identity(PRODUCTS[0])["sha256"]=="95d5d0cbc12b670dc0f1192f3e954454764d9c24d41f8028e44a3486ab81b298"
        packet={"schema":"ppo-course-author-freeze-v1","created_utc":datetime.now(timezone.utc).isoformat(),
          "status":"author-complete-awaiting-independent-review-and-integration",
          "products":[identity(p) for p in PRODUCTS],"sources":[identity(p) for p in SOURCES],
          "dependencies":[identity(p) for p in DEPENDENCIES],
          "scope":{"formulas":147,"exercises":6,"chapter_python_blocks":1,"lab_named_checks":32,
                   "formal_autograd_calls":5,"formal_fd_coordinates":6,"optimizer_steps":0,
                   "critic_fit_steps":0,"rollout_samples":0,"additional_chapter_forward_executions":1,
                   "website_acceptance":False}}
        with TARGET.open("x",encoding="utf-8",newline="\n") as f:json.dump(packet,f,ensure_ascii=False,indent=2);f.write("\n")
    packet=json.loads(TARGET.read_text(encoding="utf-8"))
    for row in packet["products"]+packet["sources"]+packet["dependencies"]:
        assert identity(row["path"])==row,row
    print(json.dumps({"status":"verified","products":len(packet["products"]),"sources":len(packet["sources"]),
                      "dependencies":deps,"freeze":identity(TARGET.relative_to(ROOT).as_posix())},ensure_ascii=False))

if __name__=="__main__":main()

