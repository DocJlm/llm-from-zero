"""Run every complete Python block and check draft links/answer containers.

This is local content verification, not a whole-site build or browser acceptance.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
DRAFT=ROOT/"research/reading/dpo-drafts/direct-preference-optimization.md"
READING=ROOT/"research/reading"


def run():
    source=DRAFT.read_text(encoding="utf-8")
    assert source.count("<details>")==source.count("</details>")==6
    assert len(re.findall(r"^# ",source,re.M))==1
    blocks=[]
    with tempfile.TemporaryDirectory(prefix="dpo-lab-content-",dir=READING) as directory:
        work=Path(directory).resolve()
        assert work.is_relative_to(READING.resolve())
        for index,code in enumerate(re.findall(r"```python\s*\n(.*?)\n```",source,re.S),1):
            path=work/f"block-{index}.py";path.write_text(code,encoding="utf-8")
            result=subprocess.run([sys.executable,"-X","utf8",str(path)],cwd=work,capture_output=True,text=True,encoding="utf-8",check=True)
            blocks.append({"block":index,"sha256":hashlib.sha256(code.encode()).hexdigest(),"stdout":result.stdout.strip()})
    assert len(blocks)==3
    assert "[0.25, 0.25, 0.5]" in blocks[0]["stdout"]
    assert "[6, 3]" in blocks[1]["stdout"] and "0.69314718" in blocks[1]["stdout"]
    assert "-0.04521342 0.7160094" in blocks[2]["stdout"]
    target=ROOT/"docs/zh-cn/course/10-finetuning/direct-preference-optimization.md"
    links=[]
    # Markdown links and frontmatter prerequisite paths are resolved at the final page location.
    destinations=re.findall(r"\]\(([^)]+)\)",source)+re.findall(r"^\s+link:\s*(\S+)",source,re.M)
    for link in destinations:
        if link.startswith(("https://","http://","#")):continue
        clean=link.split("#")[0]
        candidate=(ROOT/"docs"/clean.lstrip("/")) if clean.startswith("/") else target.parent/clean
        if candidate.suffix=="":candidate=candidate.with_suffix(".md")
        assert candidate.is_file(),(link,str(candidate))
        links.append({"link":link,"resolved":candidate.resolve().relative_to(ROOT).as_posix()})
    return {"status":"passed","draft_sha256":hashlib.sha256(DRAFT.read_bytes()).hexdigest(),"python_blocks":blocks,
            "internal_links":links,"details_containers":6,
            "answer_correctness":"Container structure checked here; all six answers separately author-read and mathematically recalculated.",
            "scope":"No shared build, navigation modification, browser or mobile-width claim."}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--output",type=Path);args=parser.parse_args()
    result=run();payload=json.dumps(result,ensure_ascii=False,indent=2)+"\n"
    if args.output:
        with args.output.open("x",encoding="utf-8",newline="\n") as handle:handle.write(payload)
    print(payload,end="")
