"""Freeze/verify this bounded GAE research packet without rerunning mechanisms."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import zipfile


ROOT = Path(__file__).resolve().parents[1]
FREEZE = "research/reading/gae-primary-freeze.json"
PRODUCTS = [
    "research/gae-primary-acquire.py",
    "research/gae-primary-record-reading.py",
    "research/gae-primary-code-manifest.py",
    "research/gae-primary-check.py",
    "research/gae-primary-freeze.py",
    "research/manifests/gae-primary-acquisition.json",
    "research/manifests/gae-primary-code-snapshot-2026-09-20.json",
    "research/reading/gae-primary-reading-ledger.json",
    "research/reading/gae-primary-paper-notes.md",
    "research/reading/gae-primary-figures.md",
    "research/reading/gae-primary-code-modular-rl-2016.md",
    "research/reading/gae-primary-check-design.md",
    "research/reading/gae-primary-check-results.json",
    "research/reading/gae-primary-math-review.md",
    "research/reading/gae-primary-paper-notes-math-read-v1.md",
    "research/reading/gae-primary-handoff.md",
]


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def record(path: str) -> dict:
    absolute = (ROOT / path).resolve()
    if not absolute.is_relative_to(ROOT):
        raise ValueError("Outside workspace")
    data = absolute.read_bytes()
    return {"path": path, "bytes": len(data), "sha256": digest(data)}


def read_json(path: str) -> dict:
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def require(value: bool, message: str) -> None:
    if not value:
        raise ValueError(message)


def gather_sources(*objects) -> list[dict]:
    found = {}

    def visit(obj):
        if isinstance(obj, dict):
            path = obj.get("path", obj.get("local_path"))
            if isinstance(path, str) and path.startswith(".references/gae-primary/") and "sha256" in obj:
                observed = record(path)
                require(observed["sha256"] == obj["sha256"].lower(), f"Source SHA mismatch: {path}")
                if "bytes" in obj:
                    require(observed["bytes"] == obj["bytes"], f"Source size mismatch: {path}")
                if path in found:
                    require(found[path] == observed, f"Inconsistent repeated source: {path}")
                found[path] = observed
            for value in obj.values():
                visit(value)
        elif isinstance(obj, list):
            for value in obj:
                visit(value)

    for obj in objects:
        visit(obj)
    return [found[path] for path in sorted(found)]


def source_and_record_checks() -> tuple[list[dict], dict]:
    acquisition = read_json("research/manifests/gae-primary-acquisition.json")
    ledger = read_json("research/reading/gae-primary-reading-ledger.json")
    code = read_json("research/manifests/gae-primary-code-snapshot-2026-09-20.json")
    results = read_json("research/reading/gae-primary-check-results.json")
    require(acquisition["selected_version"] == "v6", "Paper version changed")
    require([p["physical_page"] for p in ledger["pages"]] == list(range(1, 15)), "Incomplete page ledger")
    require(all(p["status"] == "full_page_text_and_visual_read" and p["observation"] for p in ledger["pages"]), "Incomplete reading statement")
    require(results["status"] == "passed" and results["check_count"] == 55, "Mechanism outcome differs")
    require(len(results["checks"]) == len(set(results["checks"])) == 55, "Wrong check inventory")
    require(record("research/reading/gae-primary-check-design.md")["sha256"] == "222cba4e31f3f3a63ee09719af3edfd856f1b93b7b8ec674bf9aaf6f276524ae", "Fixed design changed")
    require(record("research/reading/gae-primary-check-results.json")["sha256"] == "9feb98ae76075dfdaf883f43a5e32c18d370d184162fa2b051dd8d361b3e5483", "Saved arithmetic changed")
    require(record("research/reading/gae-primary-paper-notes-math-read-v1.md")["sha256"] == "263025b7fefd2560e68c64452537a79cdb7305fae80e8f366c86e1b908de6029", "Reviewed archive identity changed")
    require(record("research/reading/gae-primary-paper-notes.md")["sha256"] == "18c3ce77304ffd09d684f87b10bf08ca3ecfe3b17220dcbc431bf27a0c9a8d41", "Final notes identity changed")

    # Verify all archive entries for provenance, without importing or reading
    # them as tutorial content. This does not expand the source-reading claim.
    archives = [r for r in code["records"] if r["local_path"].endswith(".zip")]
    require(len(archives) == 1, "Unexpected code archive count")
    archive = ROOT / archives[0]["local_path"]
    inventory = {r["path"]: r for r in code["archive_inventory"]}
    seen = set()
    with zipfile.ZipFile(archive) as z:
        for info in z.infolist():
            if info.is_dir():
                continue
            name = info.filename.split("/", 1)[1]
            require(name in inventory and name not in seen, "Archive member mismatch")
            data = z.read(info)
            require(digest(data) == inventory[name]["sha256"] and len(data) == inventory[name]["bytes"], f"Archive bytes mismatch: {name}")
            seen.add(name)
    require(seen == set(inventory) and len(seen) == 28, "Archive inventory incomplete")
    sources = gather_sources(acquisition, ledger, code)
    require(len(sources) == 45, f"Unexpected source file count: {len(sources)}")
    summary = {
        "paper_pages_personally_fully_read": 14,
        "paper_pages_personally_visually_inspected": 14,
        "extra_high_resolution_pages": 2,
        "code_files_full_read_by_collaborator": 3,
        "code_files_selected_ranges_by_collaborator": 4,
        "archive_members_identity_checked_not_full_read": 28,
        "original_mechanism_checks_previously_run_passed": 55,
        "original_paths_previously_enumerated": 108,
        "independent_math_scope": "notes sections 2–5 and fixed input design; hand calculations, no suite rerun",
        "upstream_execution": False,
        "rl_training": False,
    }
    return sources, summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    sources, checks = source_and_record_checks()
    products = [record(path) for path in PRODUCTS]
    if args.verify:
        packet = read_json(FREEZE)
        require(packet["schema"] == "gae-primary-freeze-v1", "Unknown freeze schema")
        require(packet["products"] == products, "Frozen product bytes differ")
        require(packet["sources"] == sources, "Frozen source bytes differ")
        require(packet["scope_and_checks"] == checks, "Frozen scope differs")
        require(packet["counts"] == {"products": len(products), "source_files": len(sources)}, "Frozen count differs")
        mode = "verified"
    else:
        packet = {
            "schema": "gae-primary-freeze-v1",
            "created_utc": datetime.now(timezone.utc).isoformat(),
            "scope_and_checks": checks,
            "counts": {"products": len(products), "source_files": len(sources)},
            "products": products,
            "sources": sources,
            "limits": [
                "Freeze verifies identities and saved outcomes; does not rerun mathematical checks or upstream code.",
                "Source identity inventory is not a reading claim. Full/range reading is in the attributed ledgers.",
                "Author later implementation is not confirmed as original paper experiment source.",
                "No docs/labs/Git changes; source snapshots are not for commit.",
            ],
        }
        with (ROOT / FREEZE).open("x", encoding="utf-8", newline="\n") as f:
            json.dump(packet, f, ensure_ascii=False, indent=2)
            f.write("\n")
        mode = "created"
    print(json.dumps({"mode": mode, "products": len(products), "source_files": len(sources), "archive_members": 28, "freeze_sha256": record(FREEZE)["sha256"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
