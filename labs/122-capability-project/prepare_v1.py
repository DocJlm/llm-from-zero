"""Prepare original grouped tasks. Correct references are not model outputs."""
from pathlib import Path
import argparse
import hashlib
import json
from task_v1 import SYSTEM, canonical, cpu_example, load_json, reference, require, user_text

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SPLITS = ("train", "validation", "confirmation")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def dump(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()


def load_inputs():
    contract = load_json((HERE / "contract-v1.json").read_bytes())
    container = load_json((HERE / "data/parents-v1.json").read_bytes())
    parents = container["parents"]
    require(len(parents) == contract["parent_count"] == 120, "parent count")
    ids = set()
    for parent in parents:
        require(set(parent) == {"id", "keys", "values", "copy_value"}, "parent keys")
        require(type(parent["id"]) is str and parent["id"] not in ids, "parent identity")
        ids.add(parent["id"])
        require(len(parent["keys"]) == len(set(parent["keys"])) == 3, "three distinct keys")
        require(len(parent["values"]) == 3, "three values")
        reference({"operation": "SUM", "records": [list(p) for p in zip(parent["keys"], parent["values"])],
                   "query": parent["keys"][:2], "copy_value": None})
        reference({"operation": "COPY", "records": [], "query": [], "copy_value": parent["copy_value"]})
    salt = contract["parent_split"]["salt"]
    ordered = sorted(parents, key=lambda p: (sha((salt + ":" + p["id"]).encode()), p["id"]))
    mapping, start = {}, 0
    for split in SPLITS:
        stop = start + contract["parent_split"][split]
        mapping.update({p["id"]: split for p in ordered[start:stop]})
        start = stop
    require(start == len(parents), "complete group assignment")
    return contract, parents, mapping


def records_for(parent, case):
    records = [list(pair) for pair in zip(parent["keys"], parent["values"])]
    if case == "missing":
        records.pop(1)
    elif case == "conflict":
        records.append([parent["keys"][1], parent["values"][1] + 1])
    elif case == "same_duplicate":
        records.append(records[1].copy())
    elif case == "irrelevant_conflict":
        records.append([parent["keys"][2], parent["values"][2] + 1])
    else:
        require(case == "complete", "case")
    return records


def rows_for(parent, split, contract):
    rows = []
    specs = [("sum", case) for case in contract["sum_cases"]] + [("lookup", "complete"), ("copy", "complete")]
    for task, case in specs:
        data = {"operation": task.upper(),
                "records": records_for(parent, case) if task != "copy" else [],
                "query": parent["keys"][:2 if task == "sum" else 1] if task != "copy" else [],
                "copy_value": parent["copy_value"] if task == "copy" else None}
        answer = reference(data)
        for template in contract["templates"]:
            rows.append({
                "id": f"{parent['id']}-{task}-{case}-{template}",
                "parent_id": parent["id"], "split": split, "task": task, "case": case, "template": template,
                "input": data, "user": user_text(data, template), "answer": canonical(answer),
                "answerable": answer["status"] == "ok",
                "origin": "author-rule reference, not model output",
            })
    return rows


def prepare(output):
    output = Path(output)
    require(not output.exists(), "output already exists")
    contract, parents, mapping = load_inputs()
    rows = [r for parent in sorted(parents, key=lambda p: p["id"])
            for r in rows_for(parent, mapping[parent["id"]], contract)]
    require(len(rows) == 1680 and len({r["id"] for r in rows}) == len(rows), "row identities")
    prompts = {}
    for row in rows:
        digest = sha((SYSTEM + "\n" + row["user"]).encode())
        require(digest not in prompts, "duplicate exact prompt")
        prompts[digest] = row["id"]
    cpu_groups = {
        split: sorted(p for p, s in mapping.items() if s == split)[:contract["cpu_parent_counts"][split]]
        for split in SPLITS
    }
    payload, counts, cpu_counts = {}, {}, {}
    for split in SPLITS:
        counts[split], cpu_counts[split] = {}, {}
        for family in ("new", "old"):
            subset = [r for r in rows if r["split"] == split and (r["task"] == "sum") == (family == "new")]
            cpu = [r for r in subset if r["parent_id"] in cpu_groups[split]]
            for name, selected in [(f"{family}-{split}.jsonl", subset), (f"cpu-{family}-{split}.jsonl", cpu)]:
                payload[name] = b"".join((canonical(r) + "\n").encode() for r in selected)
            encoded = [cpu_example(r, contract["cpu"]["model"]["context"]) for r in cpu]
            counts[split][family] = len(subset)
            cpu_counts[split][family] = {
                "rows": len(cpu), "supervised_targets": sum(e["supervised_targets"] for e in encoded),
                "answer_bytes": sum(e["answer_bytes"] for e in encoded), "eos_targets": len(cpu),
                "max_input_tokens": max(len(e["input_ids"]) for e in encoded),
            }
    payload["groups.json"] = dump({"all": mapping, "cpu": cpu_groups})
    payload["system.txt"] = SYSTEM.encode() + b"\n"
    report = {
        "schema": "capability-project-data-v1", "parents": len(parents), "rows": len(rows),
        "counts": counts, "cpu_counts": cpu_counts, "prompt_uniqueness": True,
        "group_split_integrity": True, "model_executed": False,
        "reference_answers_are_model_predictions": False,
        "confirmation_seen_by_author": True,
    }
    payload["report.json"] = dump(report)
    sources = ["contract-v1.json", "data/parents-v1.json", "task_v1.py", "prepare_v1.py"]
    manifest = {
        "schema": "capability-project-data-manifest-v1",
        "sources": [{"path": (HERE / p).relative_to(ROOT).as_posix(), "sha256": sha((HERE / p).read_bytes())} for p in sources],
        "files": [{"path": name, "bytes": len(data), "sha256": sha(data)} for name, data in sorted(payload.items())],
    }
    payload["manifest.json"] = dump(manifest)
    output.mkdir(parents=True)
    for name, data in payload.items():
        (output / name).write_bytes(data)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    print(json.dumps(prepare(args.output), ensure_ascii=False, indent=2))
