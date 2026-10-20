"""Measure frozen whole-paragraph availability, never answer correctness."""
import argparse
from pathlib import Path
from common_v1 import (LAB, canonical, new_output, read, read_rows, require,
                       sha, verify_manifest, write, write_rows)


def measure(prepared, run, output):
    prepared, run = Path(prepared).resolve(), Path(run).resolve()
    verify_manifest(prepared)
    verify_manifest(run)
    output = new_output(output)
    for name in ("measure_evidence_v1.py", "common_v1.py"):
        (output / name).write_bytes((LAB / name).read_bytes())
    refs = {r["question_id"]: r for r in read_rows(prepared / "evaluation/references.jsonl")}
    record = read(run / "run.json")
    require(record["prepared_manifest_sha256"] == sha((prepared / "manifest.json").read_bytes()), "prepared mismatch")
    expected = {(qid, policy) for qid in refs for policy in ("atomic", "adjacent")}
    actual = [(r["question_id"], r["policy"]) for r in record["packets"]]
    require(len(actual) == len(set(actual)) and set(actual) == expected, "missing/duplicate/unexpected packet")
    rows = []
    for item in record["packets"]:
        ref = refs[item["question_id"]]
        packet = read(run / item["path"] / "packet.json")
        selection = read(run / item["path"] / "selection.json")
        require(packet["packet_sha256"] == item["packet_sha256"] == sha(canonical(
            {k: v for k, v in packet.items() if k != "packet_sha256"})), "packet digest")
        require(sha(canonical(packet["model_input"])) == item["model_input_sha256"], "model projection")
        require([c["text"] for c in selection["evidence"]]
                == [s["text"] for s in packet["model_input"]["content"]], "actual input differs")
        retained = [c["evidence_id"] for c in selection["evidence"]]
        require(len(retained) == len(set(retained)), "duplicate retained evidence")
        needed = ref["required_paragraph_ids"]
        covered = [key for key in needed if key in retained]
        rows.append({"question_id": item["question_id"], "policy": item["policy"],
                     "parent_id": ref["parent_id"], "split": ref["split"], "kind": ref["kind"],
                     "answerable": ref["answerable"], "required_ids": needed,
                     "covered_ids": covered, "missing_ids": [key for key in needed if key not in retained],
                     "coverage": len(covered) / len(needed) if needed else None,
                     "all_required": len(covered) == len(needed) if needed else None,
                     "limitation_present": ref["limitation_paragraph_id"] in retained if not ref["answerable"] else None,
                     "retained_ids": retained, "usage": packet["usage"],
                     "packet_sha256": item["packet_sha256"], "answer_correctness": None})
    summaries = []
    for split in ("development", "confirmation", "all"):
        for policy in ("atomic", "adjacent"):
            selected = [r for r in rows if r["policy"] == policy and (split == "all" or r["split"] == split)]
            answerable = [r for r in selected if r["answerable"]]
            unknown = [r for r in selected if not r["answerable"]]
            summaries.append(dict(split=split, policy=policy, questions=len(selected),
                                  answerable=len(answerable), unanswerable=len(unknown),
                                  all_required_count=sum(r["all_required"] for r in answerable),
                                  coverage_macro=sum(r["coverage"] for r in answerable) / len(answerable),
                                  required_paragraphs=sum(len(r["required_ids"]) for r in answerable),
                                  covered_paragraphs=sum(len(r["covered_ids"]) for r in answerable),
                                  unknown_limitation_present=sum(r["limitation_present"] for r in unknown),
                                  text_utf8_total=sum(r["usage"]["text_utf8"] for r in selected),
                                  text_utf8_min=min(r["usage"]["text_utf8"] for r in selected),
                                  text_utf8_max=max(r["usage"]["text_utf8"] for r in selected)))
    pairs = []
    for qid, ref in refs.items():
        a, b = [next(r for r in rows if r["question_id"] == qid and r["policy"] == p) for p in ("atomic", "adjacent")]
        label = ("both" if a["all_required"] and b["all_required"] else "atomic_only" if a["all_required"]
                 else "adjacent_only" if b["all_required"] else "neither") if ref["answerable"] else None
        pairs.append({"question_id": qid, "split": ref["split"], "all_required_pair": label,
                      "scope": "predeclared paragraph set, not answer success"})
    write_rows(output / "per-question.jsonl", rows)
    write(output / "summary.json", {
        "schema": "lab123-evidence-measurement-v1", "metrics": summaries, "paired": pairs,
        "prepared_manifest_sha256": sha((prepared / "manifest.json").read_bytes()),
        "retrieval_manifest_sha256": sha((run / "manifest.json").read_bytes()),
        "model_results": None, "semantic_review_results": None,
        "limitation": "Strict whole-paragraph criteria may reject alternative sufficient evidence; six authored parent groups are not a population benchmark.",
    })
    print(canonical({"passed": True, "rows": len(rows), "metrics": summaries}).decode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepared", required=True)
    parser.add_argument("--run", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    measure(args.prepared, args.run, args.output)
