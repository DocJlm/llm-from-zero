"""Adapt inspected 1509 checks to 1510. This script performs no UI actions."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
names = ["build-application-rag.py", "start-application-rag-browser.py",
         "browser-rag-driver.py", "browser-rag-inventory.js", "browser-rag-capture.py",
         "browser-rag-open-solutions.py", "browser-rag-scroll-check.py",
         "browser-rag-reader-story.py", "browser-rag-state-probe.js",
         "browser-rag-paste-probe.js", "browser-rag-detail-captures.py"]
prepared = {}
for name in names:
    text = (ROOT / "research" / name).read_text(encoding="utf-8")
    text = (text.replace("application-rag", "application-rag-eval")
            .replace("browser-rag", "browser-rag-eval").replace("rag1509", "rageval1510")
            .replace("1509", "1510").replace("retrieval-grounded-answers", "retrieval-answer-evaluation")
            .replace("把检索和有依据的回答接起来", "这次错误发生在检索，还是发生在回答")
            .replace("fusion-and-reranking", "retrieval-grounded-answers"))
    if "inventory" in name:
        text = text.replace("jsonBlocks:", "pythonBlocks:").replace("div.language-json", "div.language-python")
    if "capture" in name or "open-solutions" in name:
        text = text.replace("==27", "==18").replace("== 27", "== 18")
    if "detail-captures" in name:
        text = text.replace("div.language-json", "div.language-python")
    if "reader-story" in name:
        text = text.replace("div.language-json", "div.language-python")
        old = """const v=JSON.parse(el.querySelector('code').textContent);
   return v.status==='answered' && v.claims?.[0]?.text==='甲组共调整8次。';"""
        new = """const v=el.querySelector('code').textContent;
   return v.includes('report["case_results"]') && v.includes('row["recall"]["fraction"]');"""
        assert old in text
        text = text.replace(old, new).replace("Expected complete F01 authored response is absent", "Expected Python report reader is absent")
        old = '''fixtures = [json.loads(line) for line in Path("labs/91-grounded-answers/responses.jsonl").read_text(encoding="utf-8").splitlines()]
expected = json.loads(next(f for f in fixtures if f["fixture_id"] == "F01")["raw_response"])
assert json.loads(pasted) == expected'''
        new = '''source = Path("docs/zh-cn/course/15-applications/retrieval-answer-evaluation.md").read_text(encoding="utf-8")
expected = re.search(r"''' + "```python" + r'''\n([\s\S]*?)\n''' + "```" + '''", source).group(1)
assert pasted == expected'''
        assert old in text
        text = text.replace(old, new)
    path = ROOT / "research" / name.replace("application-rag", "application-rag-eval").replace("browser-rag", "browser-rag-eval")
    assert not path.exists()
    prepared[path] = text.encode("utf-8")
for path, raw in prepared.items():
    with path.open("xb") as stream:
        stream.write(raw)
print("Prepared eleven build/browser helpers; no UI actions performed")
