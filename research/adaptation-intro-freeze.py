"""Freeze or verify only this new candidate package; never alter source snapshots."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "research/reading/adaptation-intro-freeze.json"
PRODUCTS = [
    "research/reading/sft-drafts/choosing-adaptation.md",
    "research/reading/adaptation-intro-author-reading.md",
    "research/reading/adaptation-intro-handoff.md",
    "research/reading/adaptation-intro-checks.json",
    "research/reading/adaptation-intro-math.json",
    "research/adaptation-intro-check.py",
    "research/adaptation-intro-math.mjs",
    "research/adaptation-intro-freeze.py",
]
DEPENDENCIES = [
    "docs/zh-cn/course/07-first-training/from-documents-to-training.md",
    "docs/zh-cn/course/07-first-training/reading-training-results.md",
    "docs/zh-cn/course/07-first-training/designing-controlled-experiments.md",
    "docs/zh-cn/course/07-first-training/moving-training-to-gpu.md",
    "docs/zh-cn/course/08-data-pretraining/continued-pretraining.md",
    "research/reading/instruction-tuning-primary-instructgpt.md",
    "research/reading/instruction-tuning-primary-lima.md",
    "research/reading/instruction-tuning-primary-freeze.json",
    "research/reading/domain-adaptation-primary-notes.md",
    "research/reading/domain-adaptation-primary-handoff.md",
    "research/reading/domain-adaptation-primary-freeze.json",
    "research/reading/adaptation-primary-lora.md",
]
PAPERS = [
    (".references/instruction-tuning-primary/instructgpt-v1", "2203.02155v1.pdf", [3, 5, 6], [3]),
    (".references/instruction-tuning-primary/lima-v1", "2305.11206v1.pdf", [1, 2, 4], []),
    (".references/domain-adaptation-primary/dont-stop-acl2020", "2020.acl-main.740.pdf", [1, 2, 5], [5]),
    (".references/adaptation-primary/lora-v2", "source.pdf", [4], [4]),
]


def identity(relative):
    data = (ROOT / relative).read_bytes()
    return {"path": relative, "bytes": len(data), "sha256": sha256(data).hexdigest()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    if args.verify:
        saved = json.loads(OUT.read_text(encoding="utf-8"))
        for section in ("products", "dependencies", "fixed_sources"):
            for row in saved[section]:
                assert identity(row["path"]) == row, row["path"]
        print(json.dumps({"passed": True, "products": len(saved["products"]), "dependencies": len(saved["dependencies"]),
                          "fixed_sources": len(saved["fixed_sources"]), "freeze_sha256": sha256(OUT.read_bytes()).hexdigest()}))
        return
    assert not OUT.exists(), "Freeze exists; verify it, do not overwrite."
    sources = []
    for directory, pdf, text_pages, image_pages in PAPERS:
        sources.append(identity(f"{directory}/{pdf}"))
        sources.extend(identity(f"{directory}/page-{page:03}.txt") for page in text_pages)
        sources.extend(identity(f"{directory}/page-{page:03}.png") for page in image_pages)
    report = {"schema": "adaptation-intro-author-freeze-v1", "status": "complete_candidate_pending_independent_review_and_docs_integration",
              "products": [identity(path) for path in PRODUCTS], "dependencies": [identity(path) for path in DEPENDENCIES],
              "fixed_sources": sources,
              "actual_reading_scope": "10 selected complete TXT pages and 3 PNG pages, not four full papers; 5 existing course chapters read; collaborative notes consumed as documented. PDF hashing is identity verification only.",
              "verification_scope": "17 author arithmetic/structure/link checks, 2 executed standard-library blocks, 6 display/40 inline KaTeX formulas and 6 answers; no training/hardware/website validation."}
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"created": True, "freeze_sha256": sha256(OUT.read_bytes()).hexdigest()}))


if __name__ == "__main__":
    main()
