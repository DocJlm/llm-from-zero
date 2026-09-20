"""Read-only identity/coverage checks; hashes do not prove that a paper was read."""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf8"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true", help="Create the validation report once; refuse overwrite")
    args = parser.parse_args()
    expected = {}

    def check(path, digest):
        p = ROOT / path
        assert sha(p) == digest, str(p)
        expected[p.resolve()] = digest

    switch = read("research/manifests/moe-mtp-switch-v3.json")
    assert switch["page_count"] == 40
    check(switch["pdf"], switch["pdf_sha256"])
    assert [p["page"] for p in switch["pages"]] == list(range(1, 41))
    for p in switch["pages"]:
        check(p["text"], p["text_sha256"])
        check(p["image"], p["image_sha256"])
    mtp = read("research/manifests/moe-mtp-mtp-v1.json")
    assert mtp["page_count"] == 29 and mtp["read_pages"] == list(range(1, 30))
    for item in mtp["files"] + mtp["research_notes"]:
        check(item["path"], item["sha256"])
    code = read("research/manifests/moe-mtp-switch-code.json")
    assert code["commit"] == "e6798a2610a2c2f4c4cd236d8214422cb1ecc00a"
    for item in code["sources"]:
        check(item["path"], item["sha256"])
    required = {"repository", "commit", "path", "status", "reader", "read_scope", "knowledge_points", "writing_observations", "technical_caveats", "course_mapping"}
    summaries = []
    for name, count, visuals, partial in [
        ("moe-mtp-switch-reading.jsonl", 40, 22, 2),
        ("moe-mtp-mtp-v1-reading.jsonl", 29, 29, 2),
    ]:
        records = [json.loads(line) for line in (ROOT / "research/reading" / name).read_text(encoding="utf8").splitlines()]
        assert all(required <= row.keys() for row in records)
        assert sum(r["status"] == "full_text_read" for r in records) == count
        assert sum(r["status"] == "partial" for r in records) == partial
        assert sum(bool(r.get("visual_path")) for r in records) == visuals
        for row in records:
            digest = row.get("text_sha256") or row.get("sha256")
            if digest:
                check(row["path"], digest)
            if row.get("visual_path"):
                check(row["visual_path"], row["visual_sha256"])
        summaries.append({"ledger": name, "full_text_pages": count, "viewed_page_images": visuals, "partial_records": partial, "readers": sorted({r["reader"] for r in records})})
    probe = read("research/reading/moe-mtp-source-probe.json")
    p = probe["auxiliary_counterexample"]
    probs = [[Fraction(x) for x in row] for row in p["probabilities"]]
    assert all(sum(row) == 1 for row in probs)
    win = [max(range(4), key=lambda i: row[i]) for row in probs]
    assert win == [0, 1]
    f = [Fraction(win.count(i), len(win)) for i in range(4)]
    means = [sum(row[i] for row in probs) / len(probs) for i in range(4)]
    value = 4 * sum(x * y for x, y in zip(f, means))
    assert value == Fraction(p["loss_divided_by_alpha"]) == Fraction(241, 250) < 1
    cap = probe["capacity"]
    assert cap["exclusive_positions"] == [0, 1, 2, 0, 1, 0]
    assert cap["inclusive_positions"] == [1, 2, 3, 1, 2, 1]
    assert sum(x < 2 for x in cap["exclusive_positions"]) == cap["correct_accepted"] == 5
    assert sum(x < 2 for x in cap["inclusive_positions"]) == cap["naive_pseudocode_accepted"] == 3
    result = {"date": "2026-09-20", "status": "passed", "checked_distinct_files": len(expected), "ledgers": summaries,
              "note": "Machine identity/schema/count checks only; reading completion is the attributed human-readable agent record, not inferred by this script.",
              "author_additional_review": "MTP pages2,3,25,28 text+images; duplicate review, not additional unique paper pages",
              "exact_auxiliary_counterexample": str(value), "capacity_accepted_correct_and_inclusive_error": [5, 3],
              "unread_scope": ["MTP gated implementation and exact code revision", "whole Mesh files outside selected ranges", "cited external papers not separately read"],
              "lab_status": "design approved by root; mechanism implementation and formal run not part of this research validation"}
    if args.write:
        target = ROOT / "research/reading/moe-mtp-research-validation.json"
        with target.open("x", encoding="utf8") as handle:
            json.dump(result, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
