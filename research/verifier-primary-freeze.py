"""Freeze actual verifier paper/code reading, separate from data acquisition."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "research/reading/verifier-primary-freeze.json"
BASE = ".references/testtime-primary/"
VIEWED = [2, 5, 6, 7, 8, 9, 10, 11, 16, 17, 18, 19, 20, 21]
PRODUCTS = ["research/verifier-primary-code-acquire.py",
            "research/manifests/verifier-primary-code-acquisition.json",
            "research/reading/verifier-primary-pages.md",
            "research/reading/verifier-primary-teaching-notes.md",
            "research/verifier-primary-freeze.py"]


def identity(relative):
    data = (ROOT / relative).read_bytes()
    return {"path": relative, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def sources():
    paths = [BASE + "training-verifiers-v2.pdf", BASE + "training-verifiers-v2.html"]
    paths += [BASE + f"training-verifiers-v2/page-{i:03d}.txt" for i in range(1, 23)]
    paths += [BASE + f"training-verifiers-v2/page-{i:03d}.png" for i in VIEWED]
    paths += [BASE + f"training-verifiers-v2/hi-{i}.png" for i in (18, 19)]
    acquisition = json.loads((ROOT / PRODUCTS[1]).read_text(encoding="utf-8"))
    for row in acquisition["records"]:
        item = identity(row["path"])
        assert all(item[k] == row[k] for k in ("path", "bytes", "sha256"))
        paths.append(row["path"])
    return [identity(path) for path in paths]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    manifest = {"schema": "training-verifiers-primary-reading-v1",
                "products": [identity(path) for path in PRODUCTS], "sources": sources(),
                "reading_scope": {"paper_pages_complete": 22, "viewed_png_pages": VIEWED,
                                  "extra_high_resolution_pages": [18, 19],
                                  "repository_text_files_fully_read": 8,
                                  "jsonl_files_structurally_counted_not_fully_read": 2,
                                  "dataset_counts": {"train": 7473, "test": 1319},
                                  "upstream_code_executed": False,
                                  "model_experiment_run": False,
                                  "hf_documentation": "web-only attention_mask/labels excerpts, 2026-09-20; not complete"}}
    if args.verify:
        assert json.loads(OUT.read_text(encoding="utf-8")) == manifest
    else:
        with OUT.open("x", encoding="utf-8", newline="\n") as handle:
            json.dump(manifest, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
    print(json.dumps({"status": "verified" if args.verify else "created",
                      "products": len(PRODUCTS), "sources": len(manifest["sources"]),
                      "freeze": identity(OUT.relative_to(ROOT).as_posix())}))


if __name__ == "__main__":
    main()
