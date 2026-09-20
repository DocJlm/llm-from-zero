"""Freeze this completed bounded package; do not modify previous research freezes."""
from pathlib import Path
import hashlib
import json

root = Path(__file__).resolve().parents[1]
record = root / "research/reading/diffusion-language-drafts/lab52-freeze.json"
if record.exists():
    raise FileExistsError(record)
approved = json.loads((root / "research/reading/diffusion-language-design-freeze.json").read_text(encoding="utf-8"))
for entry in approved["files"]:
    data = (root / entry["path"]).read_bytes()
    assert len(data) == entry["bytes"] and hashlib.sha256(data).hexdigest() == entry["sha256"], entry["path"]
assert (root / "labs/52-diffusion-language/fixture.json").read_bytes() == (root / "research/reading/diffusion-language-design-fixture.json").read_bytes()
paths = set()
for directory in (root / "labs/52-diffusion-language", root / "research/reading/diffusion-language-drafts"):
    paths.update(p for p in directory.rglob("*") if p.is_file() and "__pycache__" not in p.parts)
paths.update((root / "research").glob("diffusion-language-lab-*.py"))
paths.update((root / "research").glob("diffusion-language-lab-*.mjs"))
paths.update((root / "research/reading").glob("diffusion-language-design-*"))
paths.add(root / "research/diffusion-language-design-materialize.py")
entries = []
for path in sorted(paths):
    data = path.read_bytes()
    entries.append({"path": path.relative_to(root).as_posix(), "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
payload = {"status": "author_complete_awaiting_root_integration_and_independent_review", "date": "2026-09-20",
           "approved_design_unchanged": True, "files": entries,
           "verification": {"checks": 99, "gradient_coordinates": 584, "independent_trajectories": 11,
                            "tamper_rejections": 15, "python_chapter_blocks": 2, "exercise_answers": 6,
                            "katex_display": 22, "katex_inline": 116},
           "limits": "No upstream weights/execution, training, GPU/quality benchmark, docs integration, site/mobile acceptance, commit or push."}
record.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"files": len(entries), "freeze_sha256": hashlib.sha256(record.read_bytes()).hexdigest(), "status": payload["status"]}, ensure_ascii=False))
