"""Hash-only author handoff for 1109. No model or numerical experiment runs."""
from pathlib import Path
import argparse
import hashlib
import json

ROOT = Path(__file__).resolve().parents[2]
PREFIX = "research/reading/reasoning-pipeline-course-"


def identity(path):
    blob = (ROOT / path).read_bytes()
    return {"path": path, "bytes": len(blob), "sha256": hashlib.sha256(blob).hexdigest()}


def source_specs():
    specs = []
    def add(path, role, scope):
        specs.append({"path": path, "role": role, "read_scope": scope})
    for name in (
        "r1-primary-teaching-notes.md", "r1-primary-versions-and-release.md",
        "r1-primary-handoff.md", "r1-root-intake.md", "mimo-7b-primary.md",
        "mimo-7b-independent-review.md", "olmo3-delivery-sources.md",
        "olmo3-delivery-independent-review.md",
    ):
        add("research/reading/" + name, "local research inheritance", "full local note; not a new full-paper read")
    add("research/curriculum-reinforcement.md", "course plan", "full")
    for name in ("mimo-7b", "olmo-3"):
        add("docs/zh-cn/models/" + name + ".md", "local model chapter", "full")
    add("research/reading/olmo3-report-primary.md", "local research inheritance",
        "explicit lines 128-209; earlier combined output truncated; other visible parts used only for locating")
    for path, end in (
        ("11-reinforcement/learning-from-scores", 75),
        ("11-reinforcement/group-relative-objectives", 72),
        ("10-finetuning/learning-from-a-teacher", 60),
    ):
        add("docs/zh-cn/course/" + path + ".md", "local course alignment", f"lines 1-{end}")
    add("research/reading/testtime-course-1110.md", "previous author work",
        "previous batch full authorship/review reused; no new full-read credit in this batch")
    for path in (
        ".references/r1-primary/arxiv-v2.pdf",
        ".references/papers/mimo-7b-v2/source.pdf",
        ".references/olmo-family/olmo-3-v2/source.pdf",
    ):
        add(path, "fixed PDF identity", "identity only; actual selected pages listed separately")
    for folder, pages in (
        (".references/r1-primary/arxiv-v2", [3, 4, 6, 7, 8, 9, 13, 20, 26, 27, 35, 40, 60, 61]),
        (".references/papers/mimo-7b-v2", [17, 18, 19, 20]),
        (".references/olmo-family/olmo-3-v2", [25, 43, 45, 57, 63]),
    ):
        for page in pages:
            add(f"{folder}/page-{page:03}.txt", "original page text", "full page TXT")
    for page in (6, 9):
        add(f".references/r1-primary/arxiv-v2/page-{page:03}.png", "original page visual", "full page visually viewed")
    add("docs/.vitepress/math-output.mjs", "static execution dependency",
        "imported by static renderer; not credited as a new source-code read")
    return specs


def write_exclusive(path, data):
    with (ROOT / path).open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)
        handle.write("\n")


def create():
    source_path = PREFIX + "sources.json"
    freeze_path = PREFIX + "freeze.json"
    if (ROOT / source_path).exists() or (ROOT / freeze_path).exists():
        raise FileExistsError("Do not overwrite an existing source/freeze manifest")
    sources = [{**spec, **identity(spec["path"])} for spec in source_specs()]
    if len(sources) != 45:
        raise ValueError("Unexpected source count")
    expected_pdfs = {
        ".references/r1-primary/arxiv-v2.pdf": "b191b0a365a64b4ab2791d117069ed17a2933d03554a662ced58b37df52018f4",
        ".references/papers/mimo-7b-v2/source.pdf": "4ddc38635aac51d404aec9d03952850b7b575619663a827c5bc8ef7d3d4860b6",
        ".references/olmo-family/olmo-3-v2/source.pdf": "f75208766c58a7eec434be61c93b5f7d904f2d2de31c02fca98dc9db0980fcae",
    }
    for path, expected in expected_pdfs.items():
        if identity(path)["sha256"] != expected:
            raise ValueError(f"Fixed PDF identity mismatch: {path}")
    write_exclusive(source_path, {
        "status": "author reading and static-check intake",
        "scope": "23 full-page TXT, 2 whole-page PNG; full and partial local inheritance individually specified; no new model experiment",
        "sources": sources,
    })
    products = [PREFIX + suffix for suffix in (
        "outline.md", "reading.md", "1109.md", "check.mjs", "check.json",
        "sources.json", "handoff.md", "freeze.py",
    )]
    write_exclusive(freeze_path, {
        "status": "complete author candidate; independent and site review pending",
        "products": [identity(path) for path in products],
        "source_manifest": source_path,
        "scope": "Hash identities only. The freeze manifest deliberately does not hash itself.",
    })
    return verify(False)


def verify(with_sources):
    frozen = json.loads((ROOT / (PREFIX + "freeze.json")).read_text(encoding="utf-8"))
    records = list(frozen["products"])
    if with_sources:
        sources = json.loads((ROOT / frozen["source_manifest"]).read_text(encoding="utf-8"))
        records += sources["sources"]
    for record in records:
        actual = identity(record["path"])
        if actual["bytes"] != record["bytes"] or actual["sha256"] != record["sha256"]:
            raise ValueError("Identity mismatch: " + record["path"])
    return {"status": "passed", "products": len(frozen["products"]),
            "source_identities": len(records) - len(frozen["products"]),
            "models_or_experiments_executed": 0,
            "freeze": identity(PREFIX + "freeze.json")}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("create", "verify"))
    parser.add_argument("--with-sources", action="store_true")
    args = parser.parse_args()
    if args.mode == "create" and args.with_sources:
        parser.error("Use verify --with-sources after create")
    print(json.dumps(create() if args.mode == "create" else verify(args.with_sources), ensure_ascii=False))
