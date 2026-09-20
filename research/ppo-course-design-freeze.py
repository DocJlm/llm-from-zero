"""Freeze approved PPO course design before implementation; hashes only."""
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
TARGET=ROOT/"research/reading/ppo-course-design-freeze.json"
PRODUCTS=["research/ppo-course-design-freeze.py",
 "research/reading/ppo-course-lab61-design.md","research/reading/ppo-course-lab61-fixture.json",
 "research/reading/ppo-course-lab61-approval.md","research/reading/ppo-course-source-reading.md",
 "research/reading/ppo-course-design-handoff.md"]
SOURCES=["research/reading/rl-foundations-primary-paper-notes.md",
 "research/reading/rl-foundations-primary-code-notes.md","research/reading/rl-foundations-primary-freeze.json",
 "research/reading/trust-region-primary-freeze.json","research/reading/trust-region-primary-kl-notes.md",
 "research/reading/trust-region-primary-trpo-notes.md","research/reading/gae-independent-freeze-v1.json",
 ".references/rl-foundations-primary/ppo-v2/source.pdf"]
SOURCES += [f".references/rl-foundations-primary/ppo-v2/plain-{n:03}.txt" for n in [1,2,3,4,5,6,9,10]]
SOURCES += [f".references/rl-foundations-primary/ppo-v2/page-{n:03}.png" for n in [3,5]]
SOURCES += [".references/rl-foundations-primary/spinningup/"+p for p in
 ["docs/algorithms/ppo.rst","spinup/algos/pytorch/ppo/ppo.py","spinup/algos/pytorch/ppo/core.py"]]


def identity(path):
    b=(ROOT/path).read_bytes()
    return {"path":path,"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}


def main():
    parser=argparse.ArgumentParser();parser.add_argument("--verify",action="store_true");args=parser.parse_args()
    if not args.verify:
        assert not TARGET.exists(),"Do not overwrite fixed design"
        assert identity(PRODUCTS[1])["sha256"]=="7c94b3791d3da9359138a4a013c5eb789076162aa8c3af9ce1822749eb67190b"
        assert identity(PRODUCTS[2])["sha256"]=="a3bd953f5b36fce844a7b282d5b2ecd18c72b7d0567a08af44bc434f81a00ef0"
        packet={"schema":"ppo-course-design-freeze-v1","created_utc":datetime.now(timezone.utc).isoformat(),
          "products":[identity(p) for p in PRODUCTS],"sources":[identity(p) for p in SOURCES],
          "status":"Approved design only; implementation and execution not yet completed.",
          "budget":{"named_checks":32,"max_named_checks":35,"max_autograd_calls":5,"finite_difference_coordinates":6,
          "optimizer_steps":0,"critic_fit_steps":0,"rollout_samples":0}}
        with TARGET.open("x",encoding="utf-8",newline="\n") as file:
            json.dump(packet,file,ensure_ascii=False,indent=2);file.write("\n")
    packet=json.loads(TARGET.read_text(encoding="utf-8"))
    for row in packet["products"]+packet["sources"]:assert identity(row["path"])==row,row
    print(json.dumps({"status":"verified","products":len(packet["products"]),"sources":len(packet["sources"]),
      "freeze":identity(TARGET.relative_to(ROOT).as_posix())},ensure_ascii=False))


if __name__=="__main__":main()
