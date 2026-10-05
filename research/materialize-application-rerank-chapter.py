"""Insert saved projections and the stdout of a read-only inspection into the draft."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
file = ROOT / "research/reading/application-rerank-course-candidate.md"
raw = file.read_bytes()
text = raw.decode("utf-8").replace("\r\n", "\n")
evidence = json.loads((ROOT/"research/reading/application-rerank-chapter-evidence.json").read_text(encoding="utf-8"))
hand = json.loads((ROOT/"research/results/application-rerank-hand-v1.json").read_text(encoding="utf-8"))
def insert(marker, value):
    global text
    assert text.count(marker) == 1, marker
    text = text.replace(marker, value)
for key in ("truncation_projection", "main_request", "main_projection"):
    insert(f"<!-- insert-evidence:{key} -->", "```json\n"+json.dumps(evidence[key], ensure_ascii=False, indent=2)+"\n```")
table = ["| z | y | sigmoid(z) | 稳定BCE | 对z的梯度 |",
         "|---:|---:|---:|---:|---:|"]
for row in hand["bce"]:
    table.append(f'| {row["logit"]} | {row["label"]} | {row["sigmoid"]:.6f} | {row["stable_loss"]:.6f} | {row["gradient"]:.6f} |')
insert("<!-- insert-table:bce -->", "\n".join(table))
script = ROOT/"research/inspect-application-rerank-saved-pair.py"
run = subprocess.run([sys.executable, "-X", "utf8", "-B", str(script)], cwd=ROOT,
                     capture_output=True, text=True, encoding="utf-8", check=True)
assert not run.stderr
code = script.read_text(encoding="utf-8").split("\n", 1)[1].strip()
insert("<!-- insert-code:saved-inspection -->", "```python\n"+code+"\n```")
insert("<!-- insert-output:saved-inspection -->", "```text\n"+run.stdout.strip()+"\n```")
text = text.replace("结构符号<s>所在", "结构符号`<s>`所在")
text = text.replace("原文里写着<pad>", "原文里写着`<pad>`")
text = text.replace("原文字面<pad>", "原文字面`<pad>`")
old_comment = text[text.index("<!-- 维护状态："):text.index(" -->", text.index("<!-- 维护状态："))+4]
text = text.replace(old_comment, "<!-- 维护状态：2026-10-06，八节及六题已写齐，待全章作者审校、静态与证据检查。Lab90输入先提交cd1c656，七组测试和一次正式CPU重排已保存35请求/71pair/47异常；采用真实失败排名，不重跑旧模型。手算、分词探查、实际推理及未执行的训练设计分别记录。独立复核、正式接入、本章网站验收及全书验收尚未完成。 -->")
assert "<!-- insert-" not in text
file.write_bytes(text.encode("utf-8"))
record = {"date":"2026-10-06", "scope":"Insert saved actual evidence and run only the read-only saved-pair snippet.",
          "before_sha256":hashlib.sha256(raw).hexdigest(),
          "after_sha256":hashlib.sha256(file.read_bytes()).hexdigest(),
          "snippet_path":str(script.relative_to(ROOT)).replace("\\","/"),
          "snippet_sha256":hashlib.sha256(script.read_bytes()).hexdigest(),
          "returncode":run.returncode, "stdout":run.stdout, "stderr":run.stderr}
with (ROOT/"research/application-rerank-chapter-materialization.json").open("x",encoding="utf-8",newline="\n") as f:
    json.dump(record,f,ensure_ascii=False,indent=2); f.write("\n")
print(json.dumps(record, ensure_ascii=False, indent=2))
