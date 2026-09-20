"""Freeze design identities only. This script does not execute Lab60."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "research/reading/kl-course-design-freeze.json"
PRODUCTS = [
    "research/reading/kl-course-outline.md",
    "research/reading/kl-course-lab60-design.md",
    "research/reading/kl-course-lab60-fixture.json",
    "research/reading/kl-course-reading-scope.md",
    "research/reading/kl-course-design-handoff.md",
    "research/kl-course-design-freeze.py",
]
DEPENDENCIES = [
    "research/reading/trust-region-primary-kl-notes.md",
    "research/reading/trust-region-primary-trpo-notes.md",
    "research/reading/trust-region-root-review.md",
    "research/reading/trust-region-primary-handoff.md",
    "research/reading/trust-region-primary-arithmetic-design.md",
    "docs/zh-cn/course/11-reinforcement/learning-from-scores.md",
    "docs/zh-cn/course/11-reinforcement/policy-gradients-from-expectations.md",
    "docs/zh-cn/course/11-reinforcement/baselines-values-advantages.md",
    "docs/zh-cn/course/10-finetuning/direct-preference-optimization.md",
    "docs/zh-cn/course/10-finetuning/learning-from-a-teacher.md",
    "labs/59-advantage-estimators/requirements.txt",
    ".references/trust-region-primary/blog/body-extracted-v2.txt",
    ".references/trust-region-primary/trpo-v5/page-003.txt",
    ".references/trust-region-primary/trpo-v5/page-003.png",
]


def identity(p):
    data = (ROOT / p).read_bytes()
    return {"path": p, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def require_items(items):
    for item in items:
        if identity(item["path"]) != item:
            raise ValueError("identity changed: " + item["path"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--verify-dependencies", action="store_true")
    args = parser.parse_args()
    if args.verify:
        manifest = json.loads(OUT.read_text(encoding="utf-8"))
        if [x["path"] for x in manifest["products"]] != PRODUCTS:
            raise ValueError("product list changed")
        require_items(manifest["products"])
        if args.verify_dependencies:
            require_items(manifest["read_dependencies"])
    else:
        # Parsing a fixed JSON is not a numerical experiment or validation run.
        json.loads((ROOT / "research/reading/kl-course-lab60-fixture.json").read_text(encoding="utf-8"))
        manifest = {
            "schema": "kl-course-design-freeze-v1",
            "status": "awaiting-root-approval-no-lab-execution",
            "products": [identity(p) for p in PRODUCTS],
            "read_dependencies": [identity(p) for p in DEPENDENCIES],
            "dependency_meaning": "identity observed for the explicitly recorded full/partial reading; not permanent ownership of mutable docs",
            "experiment_runs": 0,
            "new_numerical_checks_run": 0,
        }
        with OUT.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({
        "status": "verified" if args.verify else "created",
        "products": len(manifest["products"]),
        "read_dependencies": len(manifest["read_dependencies"]),
        "dependencies_verified": bool(args.verify and args.verify_dependencies),
        "experiment_runs": 0,
        "freeze": identity(OUT.relative_to(ROOT).as_posix()),
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
