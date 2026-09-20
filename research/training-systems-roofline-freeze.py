"""Identity checks only; never imports or executes cached source material."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FREEZE = ROOT / "research/reading/training-systems-roofline-freeze.json"
PRODUCTS = [
    "research/reading/training-systems-roofline-reading.md",
    "research/reading/training-systems-roofline-notes.md",
    "research/reading/training-systems-roofline-teaching-design.md",
    "research/reading/training-systems-roofline-acquisition.json",
    "research/reading/training-systems-roofline-handoff.md",
    "research/training-systems-roofline-freeze.py",
]


def identity(path: str) -> dict:
    data = (ROOT / path).read_bytes()
    return {"path": path, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--products-only", action="store_true")
    args = parser.parse_args()
    if args.write:
        acquisition = json.loads((ROOT / PRODUCTS[3]).read_text(encoding="utf-8"))
        package = {
            "schema": "training-systems-roofline-freeze-v1",
            "date": "2026-09-20",
            "scope": "Identity only; no benchmark or numeric execution; 2009 online supplement unavailable, earlier author appendix separately identified",
            "products": [identity(p) for p in PRODUCTS],
            "sources": [{k: x[k] for k in ("path", "bytes", "sha256")} for x in acquisition["sources"]],
        }
        with FREEZE.open("x", encoding="utf-8", newline="\n") as handle:
            json.dump(package, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
    package = json.loads(FREEZE.read_text(encoding="utf-8"))
    records = package["products"] + ([] if args.products_only else package["sources"])
    for item in records:
        if identity(item["path"]) != item:
            raise ValueError("identity mismatch: " + item["path"])
    print(json.dumps({
        "status": "passed",
        "products": len(package["products"]),
        "sources_verified": 0 if args.products_only else len(package["sources"]),
        "mode": "products-only" if args.products_only else "products-and-local-sources",
        "freeze": identity(FREEZE.relative_to(ROOT).as_posix()),
        "performance_experiments": 0,
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
