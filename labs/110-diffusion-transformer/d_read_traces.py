"""Inspect the original checkpoint comparison and the first divergences, without importing PyTorch."""
import argparse
from pathlib import Path
import json

from d_cpu_resume import check_attempt, read, sha

ROOT = Path(__file__).resolve().parents[2]
REVIEW = ROOT/"research/first-edition-review"
CASES = REVIEW/"part16-lab110/d03-v2"
LESSON = REVIEW/"part16-lab110-resume-lesson.json"


def compare(step):
    if not __debug__:
        raise RuntimeError("Run without -O")
    data = read(LESSON)
    folder = CASES/data["job"]
    for relative,entry in read(folder/"manifest.json").items():
        path=folder/relative
        if not path.resolve().is_relative_to(folder.resolve()) or sha(path)!=entry["sha256"]:
            raise ValueError(f"Evidence mismatch: {relative}")
    original=check_attempt(folder)
    assert sha(folder/"prefix/checkpoint/COMMITTED.json")==data["source_commit"]
    assert data["exact_replay_steps"]==list(range(8,21))
    continuous=[json.loads(line) for line in (folder/"continuous/rank0.jsonl").read_bytes().splitlines()]
    baseline=data["records"]["restore"]
    for ref,row in zip(continuous[7:],baseline,strict=True):
        assert ref["step"]==row["step"] and ref["loss_hex"]==row["loss_hex"]
        for key,field in (("gradient","gradient_sha256"),("weights","model_sha256"),("adam","adam_sha256"),("ema","ema_sha256")):
            assert row[key]==ref[field]
    transitions={}
    for mode,records in data["records"].items():
        changed=[]
        for field,first in data["divergence"][mode].items():
            actual=[r["step"] for b,r in zip(baseline,records,strict=True) if b[field]!=r[field]]
            assert first==(actual[0] if actual else None)
            if step in actual:
                changed.append(field)
        record=records[step-8]
        assert record["step"]==step and record["loss"].hex()==record["loss_hex"]
        transitions[mode]=dict(loss=record["loss"],different=changed,weights=record["weights"],ema=record["ema"])
    return dict(mode="read_saved_evidence",matched_steps=original["matched_steps"],new_updates=0,
                selected=step,comparisons=transitions,first_changes=data["divergence"])


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--step",choices=range(8,21),type=int,default=8)
    print(json.dumps(compare(parser.parse_args().step),indent=2))
