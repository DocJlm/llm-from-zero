"""Prepare the bounded 1511 acceptance checker, no checks run here."""
from pathlib import Path

root = Path(__file__).resolve().parent
text = (root / "accept-application-rag-eval-browser.py").read_text(encoding="utf-8")
text = (text.replace("application-rag-eval", "application-agent-control")
        .replace("rageval1510", "agentcontrol1511")
        .replace("1509", "PREVIOUS_NUMBER").replace("1510", "1511").replace("PREVIOUS_NUMBER", "1510")
        .replace("retrieval-grounded-answers", "PREVIOUS_CHAPTER")
        .replace("retrieval-answer-evaluation", "agent-control-loop")
        .replace("PREVIOUS_CHAPTER", "retrieval-answer-evaluation")
        .replace("这次错误发生在检索，还是发生在回答", "多走几步以后，怎样让过程停得下来")
        .replace('static["formulas"] == static["displayFormulas"] == 18',
                 'static["formulas"] == 58 and static["displayFormulas"] == 13')
        .replace("Catalog: 221 articles", "Catalog: 222 articles")
        .replace("len(catalog) == 228", "len(catalog) == 229")
        .replace('inv["mathCount"] == inv["displayMath"] == 18',
                 'inv["mathCount"] == 58 and inv["displayMath"] == 13')
        .replace('"formulas": 18', '"formulas": 58, "display_formulas": 13')
        .replace('assert \'report["case_results"]\' in pasted and \'row["recall"]["fraction"]\' in pasted',
                 'assert \'record["counters"]\' in pasted and \'counts["decisions_started"]\' in pasted')
        .replace('"mobile-intro", "mobile-formula", "mobile-solution"',
                 '"mobile-intro", "mobile-formula", "mobile-solution", "desktop-diagram", "mobile-diagram", "mobile-source", "desktop-diagram-right"')
        .replace("All five PNGs viewed.", "All nine PNGs viewed.")
        .replace("all 18 math nodes", "all 58 math nodes"))
anchor = '    viewports.append({"viewport": dimensions'
extra = r'''    diagram = value(phase + "_diagram_source_focus")
    assert diagram["svg"] and diagram["svgWidth"] > 0 and diagram["svgHeight"] > 0
    assert not diagram["svgError"] and not diagram["diagramError"] and diagram["focused"]
    diagram_source = re.search(r"```mermaid\\n([\\s\\S]*?)\\n```", (ROOT / formal["path"]).read_text(encoding="utf-8")).group(1)
    assert diagram["source"].strip() == diagram_source.strip()
    command(phase + "_diagram_source_open", ["press", "Space"])
    source_after = value(phase + "_diagram_source_after")
    assert source_after["open"] and source_after["width"] > 0 and source_after["height"] > 0
'''
assert anchor in text
text = text.replace(anchor, extra + anchor)
text = text.replace('"title_search_clicked": True,',
                    '"title_search_clicked": True, "mermaid_svg_and_keyboard_source_passed": True,')
text = text.replace('formal=formal, formal_integration=True, build=True, browser=True,',
                    'formal=formal, formal_integration=True, build=True, browser=True,\n    browser_status="bounded_desktop_mobile_svg_source_and_reader_story_passed",')
with (root / "accept-application-agent-control-browser.py").open("xb") as stream:
    stream.write(text.encode("utf-8"))
print("Prepared 1511 browser acceptance checker.")
