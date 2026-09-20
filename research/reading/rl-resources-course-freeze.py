"""Single final 1111 manifest; identity reads only, never execute sources."""
from pathlib import Path
import argparse
import hashlib
import json

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "research/reading"
PREFIX = "rl-resources-course-"
MANIFEST = BASE / (PREFIX + "freeze.json")
SOURCES = BASE / (PREFIX + "sources.json")


def identity(path):
    path = Path(path)
    blob = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(blob),
            "sha256": hashlib.sha256(blob).hexdigest()}


def dump_new(path, obj):
    with path.open("x", encoding="utf8", newline="\n") as handle:
        json.dump(obj, handle, ensure_ascii=False, indent=2)
        handle.write("\n")


def create():
    if MANIFEST.exists() or SOURCES.exists():
        raise FileExistsError("Do not overwrite source or final manifest")
    scopes = {
        "research/curriculum-reinforcement.md": "full local plan",
        "docs/zh-cn/resources/memory-ledger.md": "full local chapter; reread separately after initial combined truncation",
        "research/reading/rl-training-course-design.md": "full design; no experiment result adoption",
        "research/reading/rl-training-course-design-handoff.md": "full local handoff",
        "research/reading/rl-training-course-root-approval.md": "full local approval scope",
        "research/reading/reasoning-pipeline-course-check.mjs": "full local static check; adapted, not rerun",
        "research/reading/reasoning-pipeline-course-1109.md": "previous author work reused; not credited as a new primary paper read",
        "docs/.vitepress/math-output.mjs": "static execution dependency; not a new source-code reading credit",
    }
    acquisition = json.loads((BASE / (PREFIX + "acquisition.json")).read_text(encoding="utf8"))
    adopted = {
        "docs/workers/engine_workers.rst": "lines 1-249, full text",
        "docs/advance/fully_async.md": "lines 1-260; SVGs and later benchmark sections not viewed/adopted",
        "docs/algo/rollout_corr.md": "lines 1-121 only",
        "verl/workers/engine_workers.py": "lines 398-430,452-502,534-839; truncated tail reread separately",
    }
    records = [{**identity(ROOT / path), "read_scope": scope} for path, scope in scopes.items()]
    for row in acquisition["files"]:
        actual = identity(ROOT / row["path"])
        if actual["sha256"] != row["sha256"] or actual["bytes"] != row["bytes"]:
            raise ValueError("Upstream acquisition mismatch: " + row["path"])
        records.append({**actual, "url": row["url"], "read_scope": adopted[row["upstream_path"]]})
    dump_new(SOURCES, {"scope": "Source identity is distinct from reading scope", "sources": records})
    products = [p for p in sorted(BASE.glob(PREFIX + "*")) if p.is_file() and p != MANIFEST]
    dump_new(MANIFEST, {
        "status": "complete author candidate; final website integration pending",
        "scope": "One failed and one corrected author arithmetic run; one static rendering run; zero models, training, sampling or upstream execution",
        "products": [identity(p) for p in products],
        "source_manifest": SOURCES.relative_to(ROOT).as_posix(),
        "manifest_does_not_hash_itself": True,
    })
    return verify(False)


def verify(with_sources):
    data = json.loads(MANIFEST.read_text(encoding="utf8"))
    items = list(data["products"])
    if with_sources:
        items.extend(json.loads(SOURCES.read_text(encoding="utf8"))["sources"])
    for saved in items:
        actual = identity(ROOT / saved["path"])
        if (actual["bytes"],actual["sha256"]) != (saved["bytes"],saved["sha256"]):
            raise ValueError("Identity mismatch: " + saved["path"])
    return {"status":"passed", "products":len(data["products"]),
        "sources":len(items)-len(data["products"]), "experiments_reexecuted":0,
        "freeze":identity(MANIFEST)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("create","verify"))
    parser.add_argument("--with-sources", action="store_true")
    args = parser.parse_args()
    if args.mode == "create" and args.with_sources:
        parser.error("Run verify --with-sources after creating")
    print(json.dumps(create() if args.mode == "create" else verify(args.with_sources),ensure_ascii=False))
