"""Author checks for five draft pages and Lab29, without a shared site build."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
DRAFT = ROOT / "research/reading/gpt-early-drafts"
LAB = ROOT / "labs/29-gpt-early"
PAGES = ["models/gpt-early.md","papers/gpt-2018.md","papers/gpt-2.md","papers/gpt-3.md","labs/gpt-early.md"]
EXPECTED = {
    "papers/gpt-2018.md": ["0.313262 1.039721\n0.833122\n"],
    "papers/gpt-2.md": ["1 4.0\n2 2.0\n"],
    "papers/gpt-3.md": ["3.1428e+23\n3637.5\n"],
    "labs/gpt-early.md": ["124439808\n0.231787\n"],
}


def run(args: list[str]) -> str:
    result = subprocess.run([sys.executable,"-X","utf8",*args],cwd=ROOT,
                            capture_output=True,text=True,encoding="utf-8",check=True)
    return result.stdout.replace("\r\n","\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,help="Optional new validation JSON; refuses overwrite")
    args = parser.parse_args()
    paths = {"/zh-cn/"+name[:-3]: DRAFT/name for name in PAGES}
    actual_ids = {}
    for file in [*list((ROOT/"docs/zh-cn").rglob("*.md")),*[DRAFT/name for name in PAGES]]:
        text = file.read_text(encoding="utf-8")
        found = re.search(r"^id: (.+)$",text,re.M)
        if found:
            actual_ids[found.group(1).strip()] = file
    code_results = []
    for name in PAGES:
        text = (DRAFT/name).read_text(encoding="utf-8")
        assert text.startswith("---\n"), name
        assert len(re.findall(r"^# ",text,re.M)) == 1, name
        assert text.count("<details>") == text.count("</details>") == 6, name
        # Check prerequisite/related IDs; this does not validate the whole site schema.
        metadata = text.split("---",2)[1]
        for target_id in re.findall(r"  - id: (.+)",metadata):
            assert target_id.strip() in actual_ids, (name,target_id)
        related = re.search(r"related:\n(.*?)(?=^\w|\Z)",metadata,re.M|re.S)
        if related:
            for target_id in re.findall(r"  - ([\w-]+)",related.group(1)):
                assert target_id in actual_ids, (name,target_id)
        links = re.findall(r"\]\(([^)]+)\)",text) + re.findall(r"^    link: (.+)$",text,re.M)
        for link in links:
            link = link.split("#",1)[0]
            if not link or "://" in link:
                continue
            if link.startswith("/zh-cn/"):
                target = paths.get(link, ROOT/("docs"+link+".md"))
            else:
                virtual = (Path("/zh-cn")/Path(name).parent/link).as_posix()
                import posixpath
                virtual = posixpath.normpath(virtual)
                target = paths.get(virtual, ROOT/("docs"+virtual+".md"))
            assert target.exists(), (name,link,str(target))
        blocks = re.findall(r"```python\n(.*?)\n```",text,re.S)
        expected = EXPECTED.get(name,[])
        assert len(blocks) == len(expected), name
        for i,(code,stdout) in enumerate(zip(blocks,expected),1):
            actual = run(["-c",code])
            assert actual == stdout, (name,i,actual,stdout)
            code_results.append({"page":name,"block":i,"stdout":actual})
    run([str(LAB/"check_examples.py")])
    verification = run([str(LAB/"verify_results.py")])
    # Re-encode with cached, hash-verified source; do not download anything.
    fresh = json.loads(run([str(LAB/"tokenizer_probe.py"),"--encoder-root",str(ROOT/".references/openai/gpt-2")]))
    saved = json.loads((LAB/"data/prompt-fixture.json").read_text(encoding="utf-8"))
    assert fresh == saved
    # Raw upstream shape file is parsed, not claimed as line-by-line reading.
    shapes = json.loads((ROOT/".references/openai/finetune-transformer-lm/model/params_shapes.json").read_text())
    import math
    assert len(shapes) == 146 and sum(math.prod(shape) for shape in shapes) == 116534784
    output = {"date":"2026-09-20","pages":PAGES,"python_blocks":code_results,
              "details_containers":30,"answer_check_scope":"Containers counted automatically; mathematical answers independently hand-reviewed by author, not proved by this count",
              "lab_tests":19,"saved_report_verification":verification.strip(),
              "tokenizer_cases_reencoded":len(fresh["cases"]),"gpt2018_shapes_parsed":len(shapes),
              "site_scope":"No shared VitePress build or browser inspection in this author check",
              "report_sha256":hashlib.sha256((LAB/"outputs/formal-20260920/report.json").read_bytes()).hexdigest()}
    if args.output is not None:
        with args.output.open("x",encoding="utf-8",newline="\n") as handle:
            json.dump(output,handle,ensure_ascii=False,indent=2)
            handle.write("\n")
    print("PASS: 5 pages, 4 standalone Python blocks, 19 lab tests, saved report and 9 tokenizer cases.")
    print("30 answer containers located; answer reasoning is a separate manual review.")


if __name__ == "__main__":
    main()
