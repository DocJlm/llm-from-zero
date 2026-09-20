"""Integrate reviewed 1006 while preserving the frozen author package."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
freeze = ROOT / "research/reading/reward-intro-freeze.json"
assert hashlib.sha256(freeze.read_bytes()).hexdigest() == "1ea9f85eca3406bd03ddf184095d5889a00138625d4b7b6f17f48812316f798d"
frozen = json.loads(freeze.read_text(encoding="utf-8"))
for group in ["products", "sources", "dependencies"]:
    for row in frozen[group]:
        data = (ROOT / row["path"]).read_bytes()
        assert len(data) == row["bytes"] and hashlib.sha256(data).hexdigest() == row["sha256"], row["path"]
source = ROOT / "research/reading/preference-drafts/preferences-and-reward-models.md"
target = ROOT / "docs/zh-cn/course/10-finetuning/preferences-and-reward-models.md"
with target.open("xb") as handle:
    handle.write(source.read_bytes())
print(json.dumps({"target": target.relative_to(ROOT).as_posix(), "original_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                  "products_verified": len(frozen["products"]), "sources_verified": len(frozen["sources"]),
                  "dependencies_verified": len(frozen["dependencies"]), "status": "awaiting_site_acceptance"}))

# Keep historical QA scripts immutable; derive checks for this one new page.
checks = (ROOT / "research/check-adaptation-first.mjs").read_text(encoding="utf-8")
checks = checks.replace("['choosing-adaptation','chat-templates-and-labels','lora-low-rank-updates','qlora-quantized-base']", "['preferences-and-reward-models']")
checks = checks.replace("Integrated first adaptation articles:", "Integrated reward-model chapter:")
with (ROOT / "research/check-reward-intro.mjs").open("x", encoding="utf-8", newline="\n") as handle:
    handle.write(checks)
browser = (ROOT / "research/check-adaptation-first-browser.py").read_text(encoding="utf-8")
browser = browser.replace("default=4227", "default=4230")
browser = browser.replace("('choosing-adaptation','chat-templates-and-labels','lora-low-rank-updates','qlora-quantized-base')", "('preferences-and-reward-models',)")
browser = browser.replace("adaptation-first-browser-", "reward-intro-browser-")
with (ROOT / "research/check-reward-intro-browser.py").open("x", encoding="utf-8", newline="\n") as handle:
    handle.write(browser)
