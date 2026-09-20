"""Identity-only freeze for the stable Lab62 numerical package."""
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
TARGET=ROOT/"research/reading/grpo-course-numerical-freeze.json"

def identity(p):
    p=Path(p);b=p.read_bytes()
    return {"path":p.relative_to(ROOT).as_posix(),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}

def main():
    p=argparse.ArgumentParser();p.add_argument("--verify",action="store_true");a=p.parse_args()
    if not a.verify:
        if TARGET.exists():raise FileExistsError(TARGET)
        files=[f for f in (ROOT/"labs/62-group-relative-objectives").rglob("*")
               if f.is_file() and "__pycache__" not in f.parts and f.name not in {"README.md","requirements.txt"}]
        files += [ROOT/x for x in ["research/reading/grpo-course-implementation-preflight.md",
          "research/reading/grpo-course-run-plan.json","research/reading/grpo-course-numerical-handoff.md",
          "research/grpo-course-numerical-freeze.py"]]
        deps=[ROOT/x for x in ["research/reading/grpo-course-design-freeze-v2.json",
          "research/reading/grpo-course-root-approval.md"]]
        result={"schema":"grpo-course-numerical-freeze-v1","created_utc":datetime.now(timezone.utc).isoformat(),
           "status":"author-numerical-checks-complete-chapter-and-independent-review-pending",
           "products":[identity(f) for f in sorted(files)],
           "dependencies":[identity(f) for f in deps],"checks":28,"fd_coordinates":4,
           "autograd_calls":0,"optimizer_steps":0,"rollout_samples":0}
        with TARGET.open("x",encoding="utf-8",newline="\n") as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write("\n")
    result=json.loads(TARGET.read_text(encoding="utf-8"))
    for row in result["products"]+result["dependencies"]:
        if identity(ROOT/row["path"])!=row:raise ValueError(row["path"])
    print(json.dumps({"status":"verified","products":len(result["products"]),"dependencies":len(result["dependencies"]),
                      "freeze":identity(TARGET)},ensure_ascii=False))

if __name__=="__main__":main()

