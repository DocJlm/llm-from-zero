"""Adapt the already inspected chapter reader harness to 1509; no UI actions here."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
names = [
    "start-application-rerank-browser.py", "browser-rerank-driver.py",
    "browser-rerank-inventory.js", "browser-rerank-capture.py",
    "browser-rerank-open-solutions.py", "browser-rerank-scroll-check.py",
    "browser-rerank-reader-story.py", "browser-rerank-state-probe.js", "browser-rerank-paste-probe.js",
]
for name in names:
    text = (ROOT / "research" / name).read_text(encoding="utf-8")
    text = (text.replace("application-rerank", "application-rag")
            .replace("browser-rerank", "browser-rag").replace("rerank1508", "rag1509")
            .replace("1508", "1509").replace("fusion-and-reranking", "retrieval-grounded-answers")
            .replace("course-fusion-and-reranking", "course-retrieval-grounded-answers")
            .replace("找到候选以后，再检查谁真的相关", "把检索和有依据的回答接起来")
            .replace("retrieval-vectors", "fusion-and-reranking"))
    if "inventory" in name:
        text = text.replace("badMath:math.map((e,i)=>({index:i,...rect(e)})).filter(r=>r.width<=0||r.height<=0),",
                            "hiddenMathCount:math.filter(e=>e.closest('details:not([open])')).length,\n"
                            "    badMath:math.filter(e=>!e.closest('details:not([open])')).map((e,i)=>({index:i,...rect(e)})).filter(r=>r.width<=0||r.height<=0),")
    if "capture" in name or "open-solutions" in name:
        text = text.replace('==28', '==27').replace('== 28', '== 27')
    if "reader-story" in name:
        text = text.replace("return v.query==='甲组的权重一共调了几轮？' && v.status==='ok' && Array.isArray(v.final);",
                            "return v.status==='answered' && v.claims?.[0]?.text==='甲组共调整8次。';")
        text = text.replace("Expected complete saved main projection is absent", "Expected complete F01 authored response is absent")
        old = '''evidence = json.loads(Path("research/reading/application-rag-chapter-evidence.json").read_text(encoding="utf-8"))
assert json.loads(pasted) == evidence["main_projection"]'''
        new = '''fixtures = [json.loads(line) for line in Path("labs/91-grounded-answers/responses.jsonl").read_text(encoding="utf-8").splitlines()]
expected = json.loads(next(f for f in fixtures if f["fixture_id"] == "F01")["raw_response"])
assert json.loads(pasted) == expected'''
        assert old in text
        text = text.replace(old, new)
    target = ROOT / "research" / name.replace("application-rerank", "application-rag").replace("browser-rerank", "browser-rag")
    with target.open("xb") as stream:
        stream.write(text.encode("utf-8"))
print("Prepared nine bounded reader-check helper files for rag1509")
