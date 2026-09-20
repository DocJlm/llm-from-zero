"""Independent prose execution and structural checks, not a proof of exercise answers."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
draft=ROOT/"research/reading/linear-state-drafts/linear-attention-and-state.md"
destination=ROOT/"docs/zh-cn/course/09-modern-architectures"
content=draft.read_text(encoding="utf-8")
assert len(re.findall(r"^# ",content,re.M))==1
assert len(re.findall(r"^### [1-6]\. ",content,re.M))==6
assert content.count("<details>")==content.count("</details>")==7
ids=set()
for p in list((ROOT/"docs/zh-cn").rglob("*.md"))+[draft]:
    match=re.search(r"^id: (.+)$",p.read_text(encoding="utf-8"),re.M)
    if match: ids.add(match.group(1).strip())
fm=content.split("---",2)[1]
for identifier in re.findall(r"^  - id: (.+)$",fm,re.M): assert identifier in ids,identifier
related=re.search(r"related:\n(.*?)(?=^\S)",fm,re.M|re.S)
for identifier in re.findall(r"^  - (.+)$",related.group(1),re.M): assert identifier in ids,identifier
links=re.findall(r"^    link: (.+)$",fm,re.M)
links += [u for u in re.findall(r"\]\(([^)]+)\)",content) if u.startswith(("/zh-cn/","./","../"))]
for link in links:
    target=(ROOT/"docs"/link.lstrip("/")) if link.startswith("/") else destination/link
    assert target.with_suffix(".md").exists(),target
blocks=re.findall(r"```python\n(.*?)\n```",content,re.S)
assert len(blocks)==3
expected=["0.8571", "0.504", "0.36787944117144233"]
results=[]
with tempfile.TemporaryDirectory(prefix="linear-state-prose-") as temporary:
    for i,(block,wanted) in enumerate(zip(blocks,expected),1):
        path=Path(temporary)/f"example-{i}.py";path.write_text(block,encoding="utf-8")
        result=subprocess.run([sys.executable,"-X","utf8",str(path)],cwd=temporary,capture_output=True,text=True,encoding="utf-8",check=True)
        assert not result.stderr,result.stderr
        assert wanted in result.stdout,result.stdout
        results.append({"index":i,"stdout":result.stdout.strip()})
print(json.dumps({"status":"passed","blocks":results,"local_links":len(links),"exercise_headings":6,
    "details_containers":7,"limits":"Container/heading counts do not prove six answers correct; author separately checked all reasoning. No site build or browser check."},ensure_ascii=False,indent=2))
