"""Summarize actual reading records without promoting downloads to readings."""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
READING = ROOT / "research" / "reading"


def main() -> None:
    records = defaultdict(list)
    invalid = []
    for log in sorted(READING.glob("*.jsonl")):
        for number, line in enumerate(log.read_text(encoding="utf-8-sig").splitlines(), 1):
            if not line.strip():
                continue
            try:
                item = json.loads(line)
            except json.JSONDecodeError as exc:
                invalid.append({"file": log.name, "line": number, "error": str(exc)})
                continue
            if item.get("status") != "full_text_read":
                continue
            fields = ("repository", "commit", "path", "read_scope", "knowledge_points", "writing_observations", "technical_caveats")
            missing = [field for field in fields if not item.get(field)]
            if missing:
                invalid.append({"file": log.name, "line": number, "missing": missing})
                continue
            key = (item["repository"], item["commit"], item["path"].replace("\\", "/"))
            records[key].append({"log": log.name, "line": number, "scope": item["read_scope"]})

    by_repo = Counter(key[0] for key in records)
    report = {
        "count_semantics": "Unique source paths carrying full_text_read records with required notes. These include exercises, code and introductions; this number is NOT independent tutorial count or complete corpus coverage. Embedded images, external links and execution depend on each record's stated scope.",
        "unique_recorded_source_paths": len(records),
        "by_repository": dict(sorted(by_repo.items())),
        "repeated_read_records": [
            {"repository": key[0], "commit": key[1], "path": key[2], "locations": entries}
            for key, entries in records.items() if len(entries) > 1
        ],
        "invalid_records": invalid,
        "whole_corpus_complete": False,
    }
    (READING / "progress-summary.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    easy_repo = "datawhalechina/easy-vibe"
    manifest = json.loads((ROOT / "research/manifests/datawhalechina--easy-vibe.json").read_text(encoding="utf-8"))
    # Queue is an inventory, not a claim to have reviewed or classified its contents.
    easy_root = ROOT / ".references" / easy_repo
    queue = []
    for path in sorted((easy_root / "docs/zh-cn").rglob("*.md")):
        relative = path.relative_to(easy_root).as_posix()
        hits = [entries for key, entries in records.items() if key[0] == easy_repo and key[2] == relative and key[1] == manifest["commit"]]
        queue.append({"repository": easy_repo, "commit": manifest["commit"], "path": relative, "bytes": path.stat().st_size, "state": "full_text_recorded" if hits else "unread", "reading_records": hits, "image_and_component_review_complete": False})
    (READING / "easy-vibe-queue.json").write_text(json.dumps(queue, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"unique_recorded_source_paths": len(records), "invalid_records": invalid, "easy_vibe_zh_pages": len(queue), "easy_vibe_full_text_recorded": sum(row["state"] == "full_text_recorded" for row in queue)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
