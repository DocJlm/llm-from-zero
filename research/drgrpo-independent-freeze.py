"""Identity-only freeze for bounded Dr.GRPO independent review; no numerical runs."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PRIMARY_PATH = "research/reading/drgrpo-primary-freeze.json"
PRIMARY_SHA = "51d9a60a839dc06146b54ee60c6bc8f1004470e14e4fc1211be5a8a2bef2ee78"
DESIGN_PATH = "research/reading/drgrpo-independent-design.md"
DESIGN_SHA = "895abfe83623557f35b81ad9327eabcdd5eb11571c2b45941c9aeae453cee721"
OUT = ROOT / "research/reading/drgrpo-independent-freeze.json"
PRODUCTS = [
    "research/drgrpo-independent-freeze.py",
    DESIGN_PATH,
    "research/reading/drgrpo-independent-derivation.md",
    "research/reading/drgrpo-independent-review.md",
    "research/reading/drgrpo-independent-scope.md",
    "research/reading/drgrpo-independent-handoff.md",
]


def identity(relative: str) -> dict:
    p = (ROOT / relative).resolve()
    if not p.is_relative_to(ROOT):
        raise ValueError(f"outside repository: {relative}")
    data = p.read_bytes()
    return {"path": relative, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def require_identity(item: dict) -> None:
    if identity(item["path"]) != item:
        raise ValueError(f"identity mismatch: {item['path']}")


def primary_items() -> tuple[dict, list[dict]]:
    frozen = identity(PRIMARY_PATH)
    if frozen["sha256"] != PRIMARY_SHA:
        raise ValueError("primary freeze changed")
    if identity(DESIGN_PATH)["sha256"] != DESIGN_SHA:
        raise ValueError("limited identity design changed")
    manifest = json.loads((ROOT / PRIMARY_PATH).read_text(encoding="utf-8"))
    if len(manifest["products"]) != 15 or len(manifest["sources"]) != 56:
        raise ValueError("unexpected primary counts")
    items = manifest["products"] + manifest["sources"]
    if len({x["path"] for x in items}) != len(items):
        raise ValueError("duplicate primary paths")
    for item in items:
        require_identity(item)
    return frozen, items


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    frozen, originals = primary_items()
    if args.verify:
        manifest = json.loads(OUT.read_text(encoding="utf-8"))
        if manifest["schema"] != "drgrpo-independent-freeze-v1":
            raise ValueError("unknown schema")
        if manifest["primary_freeze"] != frozen or manifest["primary_items"] != originals:
            raise ValueError("primary identity list changed")
        if [item["path"] for item in manifest["products"]] != PRODUCTS:
            raise ValueError("independent product list changed")
        for item in manifest["products"]:
            require_identity(item)
    else:
        manifest = {
            "schema": "drgrpo-independent-freeze-v1",
            "date": "2026-09-20",
            "primary_freeze": frozen,
            "primary_items": originals,
            "products": [identity(p) for p in PRODUCTS],
            "counts": {"primary_products": 15, "primary_sources": 56, "primary_total": 71, "independent_products": 6},
            "scope": {
                "primary_identity_only_not_full_reading": True,
                "paper_full_pages": [2, 3, 4, 5, 6, 13, 14, 15, 19],
                "paper_partial_page_7_txt_lines": [40, 64],
                "full_code_text_files": 4,
                "partial_code_files": 3,
                "new_numerical_program_checks": 0,
                "original_17_checks_read_not_rerun": True,
                "independent_hand_derivation_ordered_pairs": 9,
                "training_or_sampling_or_upstream_import": False,
            },
        }
        # Exclusive creation prevents accidental replacement of a frozen record.
        with OUT.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({
        "status": "verified" if args.verify else "created",
        "primary_items_verified": len(originals),
        "independent_products_verified": len(manifest["products"]),
        "new_numerical_program_checks": 0,
        "freeze": identity(OUT.relative_to(ROOT).as_posix()),
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
