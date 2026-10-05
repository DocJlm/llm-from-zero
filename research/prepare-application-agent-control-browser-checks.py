"""Adapt inspected 1510 helpers to 1511; preparation alone makes no UI claims."""
from pathlib import Path

root = Path(__file__).resolve().parent
names = ["start-application-rag-eval-browser.py", "browser-rag-eval-driver.py",
         "browser-rag-eval-inventory.js", "browser-rag-eval-capture.py",
         "browser-rag-eval-open-solutions.py", "browser-rag-eval-scroll-check.py",
         "browser-rag-eval-reader-story.py", "browser-rag-eval-detail-captures.py",
         "browser-rag-eval-state-probe.js", "browser-rag-eval-paste-probe.js"]
for name in names:
    text = (root / name).read_text(encoding="utf-8")
    text = (text.replace("application-rag-eval", "application-agent-control")
            .replace("browser-rag-eval", "browser-agent-control")
            .replace("rageval1510", "agentcontrol1511").replace("1510", "1511")
            .replace("retrieval-grounded-answers", "PREVIOUS_CHAPTER")
            .replace("retrieval-answer-evaluation", "agent-control-loop")
            .replace("PREVIOUS_CHAPTER", "retrieval-answer-evaluation")
            .replace("这次错误发生在检索，还是发生在回答", "多走几步以后，怎样让过程停得下来")
            .replace("table, pre, .katex-display", "table, pre, .katex-display, .diagram-scroll")
            .replace(".vp-doc table, .vp-doc pre, .vp-doc .katex-display",
                     ".vp-doc table, .vp-doc pre, .vp-doc .katex-display, .vp-doc .diagram-scroll")
            .replace("querySelectorAll('details')", "querySelectorAll('details:not(.diagram-source)')")
            .replace(".vp-doc details", ".vp-doc details:not(.diagram-source)")
            .replace('inventory["mathCount"]==18', 'inventory["mathCount"]==58')
            .replace('inventory["mathCount"] == 18', 'inventory["mathCount"] == 58')
            .replace('inventory["displayMath"] == 18', 'inventory["displayMath"] == 13'))
    if "reader-story" in name:
        text = text.replace("""v.includes('report["case_results"]') && v.includes('row["recall"]["fraction"]')""",
                            """v.includes('record["counters"]') && v.includes('counts["decisions_started"]')""")
    if "detail-captures" in name:
        text = text.replace('targets = [("response", ".vp-doc div.language-python", 0)]',
                            'targets = [("response", ".vp-doc div.language-python", 0), ("diagram", ".vp-doc .teaching-diagram", 0)]')
        text = text.replace('("formula", ".vp-doc .katex-display", 0),',
                            '("diagram", ".vp-doc .teaching-diagram", 0), ("formula", ".vp-doc .katex-display", 0),')
    target = root / name.replace("application-rag-eval", "application-agent-control").replace("browser-rag-eval", "browser-agent-control")
    with target.open("xb") as stream:
        stream.write(text.encode("utf-8"))
print("Prepared ten 1511 browser helpers, no UI actions.")
