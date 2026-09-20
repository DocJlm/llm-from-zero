"""Freeze original independent GAE review; identity checks only, no computation."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
FREEZE=ROOT/"research/reading/gae-independent-freeze-v1.json"
PRODUCTS=[
    "research/gae-independent-check.py",
    "research/gae-independent-freeze.py",
    "research/reading/gae-independent-design.md",
    "research/reading/gae-independent-results-v1.json",
    "research/reading/gae-independent-review.md",
    "research/reading/gae-independent-reading-ledger.md",
    "research/reading/gae-independent-handoff.md",
    "research/reading/gae-independent-author-verifier-v1.py",
]


def identity(path):
    data=(ROOT/path).read_bytes()
    return {"path":path,"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}


def verify(packet):
    for row in packet["products"]+packet["sources"]:
        actual=identity(row["path"])
        assert all(actual[k]==row[k] for k in actual),(actual,row)
    assert packet["budget"]=={"named_checks":18,"sgd":0,"critic_fit":0,"backward":0,"author_suite_runs":0}
    return {"status":"verified","products":len(packet["products"]),"sources":len(packet["sources"]),"freeze":identity(FREEZE.relative_to(ROOT).as_posix())}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--verify",action="store_true")
    args=parser.parse_args()
    if not args.verify:
        assert not FREEZE.exists(),"Refuse to overwrite historical review"
        author_path="research/reading/gae-course-freeze.json"
        author=json.loads((ROOT/author_path).read_text(encoding="utf-8"))
        sources=[]
        for original in author["products"]+author["dependencies"]:
            row=dict(original)
            if row["path"]=="labs/59-advantage-estimators/verify_saved.py":
                row["original_path"]=row["path"]
                row["path"]="research/reading/gae-independent-author-verifier-v1.py"
                row["reason"]="Root separately fixes current verifier after independent old-version audit; identical historical bytes archived."
            sources.append(row)
        sources.extend(identity(path) for path in [author_path,
            ".references/gae-primary/paper/page-012.txt",
            ".references/gae-primary/paper/page-013.txt"])
        packet={"schema":"gae-independent-freeze-v1","created_utc":datetime.now(timezone.utc).isoformat(),
            "products":[identity(path) for path in PRODUCTS],"sources":sources,
            "budget":{"named_checks":18,"sgd":0,"critic_fit":0,"backward":0,"author_suite_runs":0},
            "scope":"Historical original candidate/Lab review, source identities, scalar mechanisms and original verifier guard only.",
            "pending":"Root's fixed verifier requires a separately saved follow-up; not passed by this freeze."}
        with FREEZE.open("x",encoding="utf-8",newline="\n") as f:
            json.dump(packet,f,ensure_ascii=False,indent=2);f.write("\n")
    packet=json.loads(FREEZE.read_text(encoding="utf-8"))
    print(json.dumps(verify(packet),ensure_ascii=False))


if __name__=="__main__":main()
