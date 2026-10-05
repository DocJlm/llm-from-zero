"""Adapt inspected acceptance code; no claims made until browser evidence exists."""
from pathlib import Path

root = Path(__file__).resolve().parents[1]
source = (root / "research/accept-application-rag-browser.py").read_text(encoding="utf-8")
source = (source.replace("application-rag", "application-rag-eval")
          .replace("rag1509", "rageval1510").replace("1509", "1510")
          .replace("1508", "1509").replace("retrieval-grounded-answers", "retrieval-answer-evaluation")
          .replace("fusion-and-reranking", "retrieval-grounded-answers")
          .replace("把检索和有依据的回答接起来", "这次错误发生在检索，还是发生在回答"))
source = source.replace("== 27", "== 18").replace('"formulas": 27', '"formulas": 18').replace("all 27 math", "all 18 math")
source = source.replace("220 articles", "221 articles").replace("len(catalog) == 227", "len(catalog) == 228")
source = source.replace('assert "build complete in 121.54s." in log',
                        'assert re.search(r"build complete in [0-9.]+s", log)')
source = source.replace('for phase, dimensions, count in [("desktop", [1440, 1000], 3), ("mobile", [390, 844], 22)]:',
                        'for phase, dimensions in [("desktop", [1440, 1000]), ("mobile", [390, 844])]:')
source = source.replace('assert len(scroll["containers"]) == count == len(inv["wide"])',
                        'count = len(inv["wide"])\n    assert len(scroll["containers"]) == count')
old = '''json_blocks = re.findall(r"```json\\n([\\s\\S]*?)\\n```", source)
expected = next(s for s in json_blocks if json.loads(s)["claims"] and
                json.loads(s)["claims"][0]["text"] == "甲组共调整8次。")'''
new = '''python_blocks = re.findall(r"```python\\n([\\s\\S]*?)\\n```", source)
assert len(python_blocks) == 1
expected = python_blocks[0]'''
assert old in source
source = source.replace(old, new)
old = '''fixtures = [json.loads(line) for line in (ROOT / "labs/91-grounded-answers/responses.jsonl").read_text(encoding="utf-8").splitlines()]
assert json.loads(pasted) == json.loads(next(f for f in fixtures if f["fixture_id"] == "F01")["raw_response"])'''
assert old in source
source = source.replace(old, 'assert \'report["case_results"]\' in pasted and \'row["recall"]["fraction"]\' in pasted')
source = source.replace('assert before["bookmark"]["progress"] == after["bookmark"]["progress"] == 4',
                        'assert before["bookmark"]["progress"] == after["bookmark"]["progress"]\nassert 0 < before["bookmark"]["progress"] < 100')
source = source.replace('"copy_dom_source_authored_fixture_equal": True', '"copy_dom_python_source_equal": True')
source = source.replace('"reading_progress_restored": [4, 4]',
                        '"reading_progress_restored": [before["bookmark"]["progress"], after["bookmark"]["progress"]]')
source = source.replace('full JSON', 'full Python report-reader code')
source = source.replace('immediate global list briefly showed rageval1510, later same-state poll returned No active sessions. No restart.',
                        'final session inventory returned No active sessions. No unverified timeout restart.')
source = source.replace('"wide_containers": [3, 22]',
                        '"wide_containers": [v["wide_containers_moved"] for v in viewports]')
destination = root / "research/accept-application-rag-eval-browser.py"
with destination.open("xb") as f:
    f.write(source.encode("utf-8"))
print("Prepared browser acceptance; requires actual saved interactions and viewed PNGs")
