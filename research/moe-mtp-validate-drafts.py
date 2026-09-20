"""Execute isolated prose examples; structural counts do not prove answer correctness."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
DRAFTS = ROOT / "research/reading/moe-mtp-drafts"
DESTINATION = ROOT / "docs/zh-cn/course/09-modern-architectures"
files = [DRAFTS / "mixture-of-experts.md", DRAFTS / "multi-token-prediction.md"]
expected = {
    "mixture-of-experts.md": ["[3.1633, 1.012808, 0.03202, -1.01601]", "[0, 1, 3, 4, 5]"],
    "multi-token-prediction.md": ["[7, 4, 1]\n[3, 4, 2]\n[-100, -100, -100]", "True"],
}
ids = set()
for p in list((ROOT / "docs/zh-cn").rglob("*.md")) + files:
    match = re.search(r"^id: (.+)$", p.read_text(encoding="utf8"), re.M)
    if match:
        ids.add(match.group(1).strip())
results = []
for p in files:
    content = p.read_text(encoding="utf8")
    without_code = re.sub(r"```[^\n]*\n.*?```", "", content, flags=re.S)
    assert without_code.count("\n# ") == 1
    answers = re.findall(r"^### [1-6]\. ", content, re.M)
    assert len(answers) == 6
    assert content.count("<details>") == content.count("</details>")
    fm = content.split("---", 2)[1]
    for identifier in re.findall(r"^  - id: (.+)$", fm, re.M):
        assert identifier.strip() in ids, identifier
    related = re.search(r"related:\n(.*?)(?=^\S)", fm, re.M | re.S)
    if related:
        for identifier in re.findall(r"^  - (.+)$", related.group(1), re.M):
            assert identifier.strip() in ids, identifier
    local_links = re.findall(r"^    link: (.+)$", fm, re.M)
    local_links += [u for u in re.findall(r"\]\(([^)]+)\)", content) if u.startswith("/zh-cn/") or u.startswith("./")]
    for link in local_links:
        link = link.split("#", 1)[0]
        target = (ROOT / "docs" / link.lstrip("/")) if link.startswith("/") else DESTINATION / link
        target = target.with_suffix(".md")
        assert target.exists() or (DRAFTS / target.name).exists(), str(target)
    blocks = re.findall(r"```python\n(.*?)\n```", content, re.S)
    assert len(blocks) == len(expected[p.name])
    outputs = []
    with tempfile.TemporaryDirectory(prefix="moe-mtp-prose-") as temporary:
        for index, (block, wanted) in enumerate(zip(blocks, expected[p.name]), 1):
            path = Path(temporary) / f"block{index}.py"
            path.write_text(block, encoding="utf8")
            result = subprocess.run([sys.executable, "-X", "utf8", str(path)], cwd=temporary,
                                    capture_output=True, text=True, encoding="utf8", check=True)
            assert wanted in result.stdout, (p, index, result.stdout, wanted)
            assert not result.stderr, result.stderr
            outputs.append({"block": index, "stdout": result.stdout.strip()})
    results.append({"file": p.relative_to(ROOT).as_posix(), "python_blocks": outputs,
                    "exercise_headings": 6, "details_containers": content.count("<details>"),
                    "local_links_checked": len(local_links)})
print(json.dumps({"status": "passed", "results": results,
                  "limits": "Heading/container/link/code checks are automatic; mathematical reasoning and all12 exercise answers need separate author/root reading; no shared site build or browser check."}, ensure_ascii=False, indent=2))
