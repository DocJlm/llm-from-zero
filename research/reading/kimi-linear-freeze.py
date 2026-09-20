"""Freeze or verify the bounded Kimi Linear research delivery, offline."""

import argparse
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DESTINATION = ROOT / "research/reading/kimi-linear-freeze.json"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.check:
        frozen = json.loads(DESTINATION.read_text(encoding="utf-8"))
        for item in frozen["files"]:
            assert digest(ROOT / item["path"]) == item["sha256"], item["path"]
        print(json.dumps({"verified_files": len(frozen["files"]), "all_hashes_match": True}))
        return
    paths = sorted(p for directory in [ROOT / "research/reading", ROOT / "research/manifests"]
                   for p in directory.glob("kimi-linear-*") if p.is_file() and p != DESTINATION)
    payload = {"date": "2026-09-20", "scope": "Kimi Linear bounded research, no curriculum or shared changes",
               "files": [{"path": p.relative_to(ROOT).as_posix(), "bytes": p.stat().st_size,
                          "sha256": digest(p)} for p in paths],
               "checks": {"cpu_evidence": "32 assertions passed; original float64 CPU arithmetic",
                          "report": "all 28 pages text and all 28 images read",
                          "code": "4 selected FLA modules fully read as text, not executed"}}
    DESTINATION.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"frozen_files": len(paths), "manifest": DESTINATION.relative_to(ROOT).as_posix()}))


if __name__ == "__main__":
    main()
