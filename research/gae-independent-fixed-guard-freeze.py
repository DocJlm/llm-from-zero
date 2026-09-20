"""Identity-only freeze for the four-check post-fix review."""
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
TARGET=ROOT/"research/reading/gae-independent-fixed-guard-freeze.json"
PRODUCTS=["research/gae-independent-fixed-guard.py",
          "research/gae-independent-fixed-guard-freeze.py",
          "research/reading/gae-independent-fixed-guard-design.md",
          "research/reading/gae-independent-fixed-guard-results.json",
          "research/reading/gae-independent-fixed-guard-handoff.md"]
SOURCES=["labs/59-advantage-estimators/verify_saved.py",
         "labs/59-advantage-estimators/outputs/cpu-formal-v2/report.json",
         "research/reading/gae-independent-author-verifier-v1.py",
         "research/reading/gae-independent-freeze-v1.json"]


def identity(path):
    b=(ROOT/path).read_bytes()
    return {"path":path,"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}


def main():
    p=argparse.ArgumentParser();p.add_argument("--verify",action="store_true");args=p.parse_args()
    if not args.verify:
        assert not TARGET.exists(),"Refuse to overwrite frozen follow-up"
        packet={"schema":"gae-independent-fixed-guard-freeze-v1",
                "created_utc":datetime.now(timezone.utc).isoformat(),
                "products":[identity(path) for path in PRODUCTS],
                "sources":[identity(path) for path in SOURCES],
                "scope":{"checks":4,"sgd":0,"critic_fit":0,"backward":0,"author_suite_runs":0},
                "result":"Original report accepted; same three original identity variants rejected."}
        with TARGET.open("x",encoding="utf-8",newline="\n") as f:
            json.dump(packet,f,ensure_ascii=False,indent=2);f.write("\n")
    packet=json.loads(TARGET.read_text(encoding="utf-8"))
    for row in packet["products"]+packet["sources"]:
        assert identity(row["path"])==row,row
    print(json.dumps({"status":"verified","products":len(packet["products"]),
        "sources":len(packet["sources"]),"freeze":identity(TARGET.relative_to(ROOT).as_posix())},ensure_ascii=False))


if __name__=="__main__":main()
