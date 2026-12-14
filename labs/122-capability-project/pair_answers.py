"""Read either checked Lab 122 V2 archive as data. Keep the actual input digest in the result."""
import argparse
from collections import defaultdict
from hashlib import sha256
from io import BytesIO
import json
from zipfile import ZipFile
from pathlib import Path

ARCHIVE = "c3c4fe4d2b9b3e8e73afae5af3d9fc18ea268b7006e0e0c48fbb6cc3a0afb7ba"
LEGACY_ARCHIVE = "4eb6e72f5b5588b44a5985e7f7fafc698d3d2fd3ebc05441e7dc342923e7aacc"
ROOT = "labs/122-capability-project/results/"
MODELS = [f"{kind}-{seed}" for kind in ("full","lora") for seed in (17081,17082,17083)]
SPLITS = ["train", "validation", "confirmation"]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def by_id(items):
    result = {}
    for item in items:
        key = item["id"]
        require(key not in result, "duplicate question ID")
        result[key] = item
    return result


def pairs(before, after):
    require(before and before.keys() == after.keys(), "different questions")
    require(all(type(v) is bool for r in (before,after) for v in r.values()), "boolean scores required")
    old = {k for k in before if before[k]}
    new = {k for k in after if after[k]}
    return dict(n=len(before), before=len(old), after=len(new), kept=sorted(old & new),
                lost=sorted(old-new), gained=sorted(new-old), neither=sorted(before.keys()-(new|old)),
                retention=len(old & new)/len(old) if old else None)


def analyze(questions, original, adapted, task):
    items, a, b = map(by_id, (questions, original, adapted))
    require(items.keys() == a.keys() == b.keys(), "different questions")
    groups = defaultdict(dict)
    base, now = {}, {}
    for key, q in items.items():
        if q["task"] != task:
            continue
        for table in (a,b):
            require(all(q[k] == table[key][k] for k in ("task","parent_id","case","split")), "row mismatch")
            score = table[key]["score"]
            require(score["correct"] is (score["outcome"] == "correct"), "inconsistent score")
        require(a[key]["prompt_ids"] == b[key]["prompt_ids"], "prompt changed")
        base[key], now[key] = a[key]["score"]["correct"], b[key]["score"]["correct"]
        group = groups[q["parent_id"]]
        require(q["template"] not in group, "repeated template")
        group[q["template"]] = key
    require(all(set(g) == {"a","b"} for g in groups.values()), "both phrasings required")
    require(all(items[g["a"]]["input"] == items[g["b"]]["input"] for g in groups.values()),
            "different facts in one group")

    def aggregate(table, rule):
        return {parent:rule(table[k] for k in ids.values()) for parent, ids in groups.items()}

    def outputs(table, template):
        # Equal display strings need not have the same end token or the same raw bytes.
        seen = {}
        for group in groups.values():
            row = table[group[template]]
            key = tuple(row["sampled_ids"])
            bucket = seen.setdefault(key, dict(text=row["text"], stop=row["stop_reason"], count=0))
            bucket["count"] += 1
        return sorted(seen.values(), key=lambda r: (-r["count"], str(r["text"]), r["stop"]))

    return dict(question=pairs(base, now),
                by_template={t:dict(before=outputs(a,t), after=outputs(b,t)) for t in ("a","b")},
                at_least_one=pairs(aggregate(base,any), aggregate(now,any)),
                both=pairs(aggregate(base,all), aggregate(now,all)))


def compare(archive, model, split, task):
    raw = Path(archive).read_bytes()
    actual = sha256(raw).hexdigest()
    require(actual in (ARCHIVE, LEGACY_ARCHIVE),
            "Lab 122 V2 主包校验失败。请选择第二版的原始 ZIP 或路径修订版 ZIP，"
            "不要传入配对补充包或重新压缩的文件。")
    role = f"cpu-old-{split}.jsonl"
    with ZipFile(BytesIO(raw)) as z:
        def rows(relative):
            return [json.loads(line) for line in z.read(ROOT+relative).splitlines()]
        q = rows("data-stage-v1/prepared/"+role)
        a = rows("generation-stage-v1/scored/base/"+role)
        b = rows("generation-stage-v1/scored/"+model+"/"+role)
    return dict(archive=actual, split=split, task=task, model=model,
                **analyze(q,a,b,task))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("--model", choices=MODELS, default="lora-17081")
    p.add_argument("--split", choices=SPLITS, default="train")
    p.add_argument("--task", choices=["copy","lookup"], default="copy")
    args = p.parse_args()
    print(json.dumps(compare(args.archive,args.model,args.split,args.task),indent=2))
