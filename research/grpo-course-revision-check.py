"""Identity and exact prose-only revision check; no code block or Lab execution."""
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
old=ROOT/"research/reading/grpo-course-author-snapshots/pre-maintenance-v1.md"
current=ROOT/"research/reading/grpo-course-1106.md"
target=ROOT/"research/reading/grpo-course-revision-check.json"
def identity(path):
    b=path.read_bytes();return {"path":path.relative_to(ROOT).as_posix(),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
old_id=identity(old);current_id=identity(current)
if old_id["sha256"]!="81e29cda0533d761e8e0433ccd228a486615cf1e7161db8aefa9e69a42dda201":raise ValueError("Exact old snapshot")
if current_id["sha256"]!="9ea7378a57633d2b0cf63533676f8cbe05778dcfd0891a8d981039ffc10dcf99":raise ValueError("Exact revised candidate")
text=current.read_text(encoding="utf-8")
pairs=[
 ("实验使用Python 3.12，只需要标准库。在仓库根目录运行，不加 `-O` 或 `-OO`（优化模式会省略本实验需要执行的断言）：",
  "实验只需要Python标准库。在仓库根目录运行："),
 ("旧参考结果仍绑定生成时的源码；当前核验入口会检查受审的归档映射，不能随意替换来源。","")]
for new,prior in pairs:
    if text.count(new)!=1:raise ValueError("Exactly one intended prose change")
    text=text.replace(new,prior)
if text.encode("utf-8")!=old.read_bytes():raise ValueError("Unexpected chapter change")
checks=[]
for name in ["grpo-course-chapter-check.json","grpo-course-math-check.json"]:
    path=ROOT/"research/reading"/name;record=json.loads(path.read_text(encoding="utf-8"))
    if record["status"]!="passed" or record["chapter_sha256"]!=old_id["sha256"]:raise ValueError("Historical author check identity")
    checks.append(identity(path))
result={"status":"passed","created_utc":datetime.now(timezone.utc).isoformat(),"old_snapshot":old_id,
        "current_chapter":current_id,"exact_prose_replacements":len(pairs),"prior_checks":checks,
        "mathematical_text_code_blocks_six_answers_unchanged":True,
        "new_formula_render_runs":0,"new_snippet_executions":0,"new_fd_coordinates":0,
        "autograd_calls":0,"optimizer_steps":0,"scope":"Exact reverse prose mapping only, not a new browser or mathematical proof check."}
with target.open("x",encoding="utf-8",newline="\n") as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write("\n")
print(json.dumps({"status":"passed","result":identity(target)}))
