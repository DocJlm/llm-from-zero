"""Author checks for assigned OLMo3 drafts/Lab48, without a website build.

Container counts/static delimiters are not semantic proof of exercise answers.
"""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import urllib.parse

ROOT = Path(__file__).resolve().parents[2]
DRAFTS = ROOT / "research/reading/olmo3-drafts"
PAGES = {
    "model.md": ("model-olmo-3", "models/olmo-3.md", "model", 120),
    "paper.md": ("paper-olmo-3", "papers/olmo-3.md", "paper", 130),
    "lab.md": ("lab-olmo-rl", "labs/olmo-rl.md", "lab", 125),
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(command, cwd=ROOT):
    p = subprocess.run(command, cwd=cwd, capture_output=True, text=True,
                       encoding="utf8", timeout=120)
    assert p.returncode == 0, (command, p.stdout, p.stderr)
    return {"command": command, "returncode": p.returncode,
            "stdout": p.stdout.strip(), "stderr": p.stderr.strip()}


def main():
    available = {}
    for path in (ROOT / "docs/zh-cn").rglob("*.md"):
        m = re.search(r"^id: (.+)$", path.read_text(encoding="utf8"), re.M)
        if m:
            available[m[1]] = path
    for name, (identifier, target, _, _) in PAGES.items():
        available[identifier] = DRAFTS / name
    planned_paths = {str((ROOT / "docs/zh-cn" / p[1]).resolve()) for p in PAGES.values()}
    pages, blocks = [], []
    expected_python_outputs = {"paper.md": ["6 0.5"], "lab.md": ["-0.06795"], "model.md": []}
    with tempfile.TemporaryDirectory(prefix="olmo3-blocks-") as temp:
        for name, (identifier, target, kind, order) in PAGES.items():
            path = DRAFTS / name
            text = path.read_text(encoding="utf8")
            assert text.startswith("---\n")
            front, body = text[4:].split("\n---\n", 1)
            assert f"id: {identifier}" in front and f"kind: {kind}" in front
            assert f"order: {order}" in front
            assert len(re.findall(r"^# ", body, re.M)) == 1
            assert body.count("<details>") == body.count("</details>") == 6
            assert body.count("<summary>") == body.count("</summary>") == 6
            for dep in re.findall(r"^  - id: (.+)$", front, re.M):
                assert dep in available, (name, "missing prerequisite", dep)
            related = re.search(r"^related:\n((?:  - .+\n)+)", front, re.M)
            if related:
                for dep in re.findall(r"^  - (.+)$", related[1], re.M):
                    assert dep in available, (name, "missing related", dep)
            without_code = re.sub(r"```.*?```", "", body, flags=re.S)
            assert without_code.count("$$") % 2 == 0, name
            without_display = re.sub(r"\$\$.*?\$\$", "", without_code, flags=re.S)
            assert len(re.findall(r"(?<!\\)\$", without_display)) % 2 == 0, name
            for env in ("aligned", "cases"):
                assert body.count("\\begin{"+env+"}") == body.count("\\end{"+env+"}"), name
            link_text = re.sub(r"(?<!\\)\$[^$]*?(?<!\\)\$", "", without_display)
            urls = re.findall(r"\]\(([^)]+)\)", link_text) + re.findall(r"^    link: (.+)$", front, re.M)
            for url in urls:
                if url.startswith(("https://", "http://", "#")):
                    continue
                url = urllib.parse.unquote(url.split("#")[0])
                if url.startswith("/zh-cn/"):
                    target_path = ROOT / "docs" / url.lstrip("/")
                else:
                    target_path = ROOT / "docs/zh-cn" / Path(target).parent / url
                if not target_path.suffix:
                    target_path = target_path.with_suffix(".md")
                assert target_path.exists() or str(target_path.resolve()) in planned_paths, (name, url)
            code_blocks = re.findall(r"```python\s*\n(.*?)\n```", text, flags=re.S)
            assert len(code_blocks) == len(expected_python_outputs[name]), name
            for i, code in enumerate(code_blocks):
                script = Path(temp) / f"{name}-{i}.py"
                script.write_text(code, encoding="utf8")
                observation = run([sys.executable, "-X", "utf8", str(script)], cwd=temp)
                assert observation["stdout"] == expected_python_outputs[name][i], observation
                blocks.append({"page": name, "index": i, "stdout": observation["stdout"],
                               "code_sha256": hashlib.sha256(code.encode()).hexdigest()})
            pages.append({"path": str(path.relative_to(ROOT)), "sha256": sha(path),
                          "id": identifier, "details_count": 6, "python_blocks": len(code_blocks)})
    checks = run([sys.executable, "-X", "utf8", "labs/48-olmo-rl/check_examples.py"])
    assert "Ran 22 tests" in checks["stderr"] and "OK" in checks["stderr"]
    saved = run([sys.executable, "-X", "utf8", "labs/48-olmo-rl/verify_saved.py"])
    assert json.loads(saved["stdout"])["passed"]
    source_rows = [json.loads(line) for line in (ROOT / "research/reading/olmo3-delivery-reading.jsonl").read_text(encoding="utf8").splitlines()]
    for row in source_rows:
        assert sha(ROOT / row["path"]) == row["sha256"], row["path"]
        assert all(row.get(k) for k in ("repository", "commit", "read_scope", "knowledge_points", "writing_observations", "technical_caveats", "course_mapping"))
    report = {"checked_on": "2026-09-20", "passed": True,
              "environment": {"python": sys.version.split()[0], "executable": sys.executable},
              "pages": pages, "executed_python_blocks": blocks,
              "exercise_scope": "18 details containers statically counted; author separately read and derived all answers; count is not correctness proof",
              "checks": checks, "saved_verifier": saved, "source_sha_count": len(source_rows),
              "limitations": ["No shared website build/browser/mobile checks", "No live upstream-link reachability check", "No LM training/weights/GPU/API", "Frozen original report record not rewritten"]}
    dest = ROOT / "research/reading/olmo3-delivery-verification.json"
    dest.write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
    print(json.dumps({"passed": True, "pages": len(pages), "blocks": len(blocks),
                      "test_groups": 22, "source_sha_count": len(source_rows), "output": str(dest)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
