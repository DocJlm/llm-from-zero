"""Reconstruct the dataset without importing the producer or task/scoring code."""
from pathlib import Path
import argparse
import collections
import hashlib
import json
import math

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def check(ok, message):
    if not ok:
        raise ValueError(message)


def unique_pairs(items):
    keys = [key for key, _ in items]
    check(len(keys) == len(set(keys)), "duplicate key")
    return dict(items)


def reject(_):
    raise ValueError("non-finite number")


def strict_float(text):
    value = float(text)
    check(math.isfinite(value), "non-finite number")
    return value


def parse(raw):
    return json.loads(raw, object_pairs_hook=unique_pairs, parse_constant=reject, parse_float=strict_float)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def audit(prepared):
    prepared = Path(prepared)
    manifest = parse((prepared / "manifest.json").read_bytes())
    expected_files = {r["path"] for r in manifest["files"]} | {"manifest.json"}
    check({p.name for p in prepared.iterdir()} == expected_files, "file inventory")
    for row in manifest["files"]:
        path = Path(row["path"])
        check(path.name == row["path"] and not (prepared / path).is_symlink(), "manifest path")
        raw = (prepared / path).read_bytes()
        check(len(raw) == row["bytes"] and sha(raw) == row["sha256"], "prepared file identity")
    for row in manifest["sources"]:
        path = (ROOT / row["path"]).resolve()
        check(path.is_relative_to(HERE.resolve()), "source path")
        check(sha(path.read_bytes()) == row["sha256"], "source identity")
    original = parse((HERE / "data/parents-v1.json").read_bytes())["parents"]
    parents = {p["id"]: p for p in original}
    check(len(parents) == 120, "unique parents")
    order = sorted(parents, key=lambda name: (sha(("lab122-parent-split-v1:" + name).encode()), name))
    assignment = {name: ("train" if i < 80 else "validation" if i < 100 else "confirmation")
                  for i, name in enumerate(order)}
    groups = parse((prepared / "groups.json").read_bytes())
    check(groups["all"] == assignment, "group assignment")
    cpu_groups = {s: sorted(k for k, v in assignment.items() if v == s)[:n]
                  for s, n in [("train", 12), ("validation", 4), ("confirmation", 4)]}
    check(groups["cpu"] == cpu_groups, "CPU groups")
    # Independent literal protocol: catches accidental producer prompt changes.
    system = (
        "Use only the records. SUM adds the two requested values; LOOKUP returns one value; COPY returns the given integer. "
        "A missing or conflicting requested value means insufficient. Equal duplicates count once. Ignore unrequested keys. "
        'Return only {"status":"ok","value":integer} or {"status":"insufficient","value":null}.'
    )
    check((prepared / "system.txt").read_bytes() == (system + "\n").encode(), "system protocol")
    all_rows, seen_prompts, count_map, cpu_count_map = [], {}, {}, {}
    for split, group_count in [("train", 80), ("validation", 20), ("confirmation", 20)]:
        count_map[split], cpu_count_map[split] = {}, {}
        for family, per_group in [("new", 10), ("old", 4)]:
            raw_lines = (prepared / f"{family}-{split}.jsonl").read_bytes().splitlines(keepends=True)
            rows = [parse(b) for b in raw_lines]
            check(len(rows) == group_count * per_group, "row count")
            expected_ids = set()
            for group, assigned in assignment.items():
                if assigned != split:
                    continue
                cases = [("sum", c) for c in ["complete", "missing", "conflict", "same_duplicate", "irrelevant_conflict"]] if family == "new" else [("lookup", "complete"), ("copy", "complete")]
                for task, case in cases:
                    for template in ["a", "b"]:
                        expected_ids.add(f"{group}-{task}-{case}-{template}")
            check({r["id"] for r in rows} == expected_ids, "expected case identities")
            for row in rows:
                check(row["id"] == f"{row['parent_id']}-{row['task']}-{row['case']}-{row['template']}",
                      "row identity does not match fields")
                parent = parents[row["parent_id"]]
                check(row["split"] == split == assignment[row["parent_id"]], "group crosses split")
                keys, values = parent["keys"], parent["values"]
                data = row["input"]
                op, case = row["task"], row["case"]
                evidence = [[keys[j], values[j]] for j in range(3)] if op != "copy" else []
                if case == "missing":
                    evidence = [r for r in evidence if r[0] != keys[1]]
                if case in ("conflict", "same_duplicate", "irrelevant_conflict"):
                    j = 2 if case == "irrelevant_conflict" else 1
                    evidence += [[keys[j], values[j] + (0 if case == "same_duplicate" else 1)]]
                queries = [] if op == "copy" else keys[:2 if op == "sum" else 1]
                expected_input = {"operation": op.upper(), "records": evidence, "query": queries,
                                  "copy_value": parent["copy_value"] if op == "copy" else None}
                check(json.dumps(data, sort_keys=True, separators=(",", ":")) ==
                      json.dumps(expected_input, sort_keys=True, separators=(",", ":")), "original typed input mapping")
                # Expected result from the raw parent and case, independent of production reference().
                answerable = case not in ("missing", "conflict")
                answer = {"status": "ok" if answerable else "insufficient",
                          "value": (parent["copy_value"] if op == "copy" else values[0] if op == "lookup" else values[0] + values[1]) if answerable else None}
                check(row["answer"] == json.dumps(answer, ensure_ascii=False, separators=(",", ":"))
                      and row["answerable"] is answerable, "canonical typed answer from original")
                if op == "copy":
                    text = (f"Task: COPY\nNumber: {parent['copy_value']}" if row["template"] == "a"
                            else f"Return this integer unchanged (COPY): {parent['copy_value']}")
                elif row["template"] == "a":
                    text = "Records: " + ", ".join(k + "=" + str(v) for k, v in evidence) + "\nTask: " + op.upper() + " " + "+".join(queries)
                else:
                    instruction = ("add the counts for " if op == "sum" else "find the count for ")
                    text = ("Task: " + instruction + " and ".join(queries) + " (" + op.upper() + ").\nRecords:\n"
                            + "\n".join("- " + k + ": " + str(v) for k, v in evidence[::-1]))
                check(text == row["user"], "rendered problem")
                check(text not in seen_prompts, "exact repeated prompt")
                seen_prompts[text] = row["id"]
            cpu_lines = [line for line, row in zip(raw_lines, rows) if row["parent_id"] in cpu_groups[split]]
            check((prepared / f"cpu-{family}-{split}.jsonl").read_bytes() == b"".join(cpu_lines), "CPU exact subset")
            cpu_rows = [parse(b) for b in cpu_lines]
            lengths = [len((system + "\n\n" + r["user"] + "\nAnswer:").encode()) + len(r["answer"].encode()) + 1 for r in cpu_rows]
            check(max(lengths) <= 512, "CPU context")
            cpu_count_map[split][family] = {
                "rows": len(cpu_rows), "supervised_targets": sum(len(r["answer"].encode()) + 1 for r in cpu_rows),
                "answer_bytes": sum(len(r["answer"].encode()) for r in cpu_rows),
                "eos_targets": len(cpu_rows), "max_input_tokens": max(lengths),
            }
            count_map[split][family] = len(rows)
            all_rows.extend(rows)
    report = parse((prepared / "report.json").read_bytes())
    check(report["counts"] == count_map and report["cpu_counts"] == cpu_count_map, "reported counts")
    check(report["rows"] == len(all_rows) == 1680, "total rows")
    return {"passed": True, "scope": "independent raw-parent, split, input, prompt, answer and CPU-count reconstruction; no model execution",
            "parents": 120, "rows": 1680, "exact_prompts": len(seen_prompts),
            "counts": count_map, "cpu_counts": cpu_count_map,
            "manifest_sha256": sha((prepared / "manifest.json").read_bytes()),
            "production_task_or_prepare_imported": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepared", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    output = Path(args.output)
    check(not output.exists(), "audit output already exists")
    result = audit(args.prepared)
    with output.open("xb") as f:
        f.write((json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode())
    print(json.dumps(result, ensure_ascii=False, indent=2))
