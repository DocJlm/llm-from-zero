"""Freeze the completed self-consistency reading, not a model experiment."""
import argparse
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "research/reading/testtime-primary-self-consistency-freeze.json"
PRODUCTS = [
    "research/testtime-primary-acquire.py",
    "research/manifests/testtime-primary-acquisition.json",
    "research/reading/testtime-primary-progress.md",
    "research/reading/testtime-primary-self-consistency-notes.md",
    "research/testtime-primary-self-consistency-freeze.py",
]
IMAGE_PAGES = [2, 3, 5, 6, 7, 8, 16, 17, 18, 19, 20, 21, 22, 23, 24]
PREFIX = ".references/testtime-primary/self-consistency-v4"
SOURCES = [PREFIX + ".pdf", PREFIX + ".html"]
SOURCES += [f"{PREFIX}/page-{n:03}.txt" for n in range(1, 25)]
SOURCES += [f"{PREFIX}/page-{n:03}.png" for n in IMAGE_PAGES]


def identity(path):
    data = (ROOT / path).read_bytes()
    return {"path": path, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    if not args.verify:
        if OUT.exists():
            raise FileExistsError(OUT)
        ledger = (ROOT / PRODUCTS[2]).read_text(encoding="utf-8")
        assert [int(n) for n in re.findall(r"^\|(\d+)\|", ledger, flags=re.M)] == list(range(1, 25))
        assert identity(SOURCES[0])["sha256"] == "1a49ce0373afc89d2d6e97fb1aa8230f6b818c70590d732a3187f753f4df6aba"
        packet = {
            "schema": "self-consistency-primary-reading-v1",
            "products": [identity(p) for p in PRODUCTS],
            "sources": [identity(p) for p in SOURCES],
            "read_text_pages": list(range(1, 25)),
            "viewed_image_pages": IMAGE_PAGES,
            "scope": "Full 24-page paper including references and appendix; all 8 figures and 21 tables viewed.",
            "other_three_papers": "Version entries/abstracts inspected, bodies unread at this checkpoint.",
            "model_or_numerical_experiment_runs": 0,
            "arithmetic": "Original finite examples analytically derived in notes; not executable experiment results.",
            "limits": "Identity and ledger coverage do not independently certify comprehension or scientific claims."
        }
        with OUT.open("x", encoding="utf-8", newline="\n") as handle:
            json.dump(packet, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
    packet = json.loads(OUT.read_text(encoding="utf-8"))
    assert [p["path"] for p in packet["products"]] == PRODUCTS
    assert [p["path"] for p in packet["sources"]] == SOURCES
    for row in packet["products"] + packet["sources"]:
        assert identity(row["path"]) == row, row["path"]
    print(json.dumps({"status": "verified", "products": len(packet["products"]),
                      "sources": len(packet["sources"]), "text_pages": 24,
                      "viewed_image_pages": len(IMAGE_PAGES),
                      "freeze": identity(OUT.relative_to(ROOT).as_posix())}, ensure_ascii=False))


if __name__ == "__main__":
    main()
