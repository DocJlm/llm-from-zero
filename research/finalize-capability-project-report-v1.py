"""Finalize this report/candidate batch without rewriting prior experiment artifacts."""
from pathlib import Path
import hashlib
import json
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PARENT = "82809ba7c08fc1731b0c09f06b55ad3386f8d88b"
INTAKE = ROOT/"research/capability-project-report-intake-v1"
receipt = ROOT/"research/capability-project-report-acceptance-v1.json"
assert not receipt.exists()


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def write(path, value):
    with path.open("xb") as stream:
        stream.write((json.dumps(value, ensure_ascii=False, indent=2)+"\n").encode())


assert git("rev-parse", "HEAD").decode().strip() == PARENT
maintenance = ["HANDOFF.md", "research/curriculum-independent-research.md", "research/implementation-log.md"]
before = {n: (ROOT/n).read_bytes() for n in maintenance}
assert all(raw == git("show", PARENT+":"+n) for n, raw in before.items())
marker = "下方保留历史迁移记录。".encode()
tail = before["HANDOFF.md"].split(marker, 1)[1]
assert len(tail) == 12558 and sha(tail) == "1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2"
for n, saved in [("README.md", "README-before-report.md"), ("CPU-README-v1.md", "CPU-README-before-report.md")]:
    assert (INTAKE/saved).read_bytes() == git("show", PARENT+":labs/122-capability-project/"+n)
old_receipt = json.loads((ROOT/"research/capability-project-public-pipeline-acceptance-v1.json").read_bytes())
skip = set(maintenance) | {"labs/122-capability-project/README.md", "labs/122-capability-project/CPU-README-v1.md"}
checked = 0
for row in old_receipt["files"]:
    if row["path"] in skip:
        continue
    raw = (ROOT/row["path"]).read_bytes()
    assert len(raw) == row["bytes"] and sha(raw) == row["sha256"], row["path"]
    checked += 1
v2 = json.loads((ROOT/"research/capability-project-candidate-static-v2.json").read_bytes())
candidate = ROOT/v2["file"]
assert v2["passed"] and sha(candidate.read_bytes()) == v2["sha256"]
v1 = json.loads((ROOT/"research/capability-project-candidate-static-v1.json").read_bytes())
assert sha((INTAKE/"candidate-before-editorial.md").read_bytes()) == v1["sha256"]
for n in ["README.md", "CPU-README-v1.md", "PROJECT-REPORT-v1.md"]:
    path = ROOT/"labs/122-capability-project"/n
    for target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
        if "://" not in target:
            assert (path.parent/target.split("#")[0]).exists(), target
report = ROOT/"labs/122-capability-project/PROJECT-REPORT-v1.md"
write(INTAKE/"editorial-review.json", {
    "scope": "author reread of entire candidate and report; not independent review",
    "read_tools": ["d3e8ca", "86ad88", "2f8634"], "candidate": v2,
    "report_bytes": report.stat().st_size, "report_sha256": sha(report.read_bytes()),
    "changes_after_v1": ["removed unmeasured JSON-prefix improvement", "named old probes explicitly",
        "defined NLL symbols", "specified actual A initializer", "limited confirmation restart claim"],
    "no_experimental_source_or_result_change": True})
handoff = """
> **最新续作定位（1708完整候选与Lab122报告）**：2026-10-21，Goal active，父82809ba7。完整八节36小节、六练习完整答案、六来源；最终候选40192B/SHA b650e00c2d3ae5fedebb0a501c9fc73d93fc66e2161fdf39f6e236c4ce9197bc，62公式10显示，静态v2通过。PROJECT-REPORT已完成，正文NLL与原CPU含EOS均值明确区分。正式仍260+7。见reading/capability-project-report-intake-v1.md及report-acceptance-v1.json。
>
> **实际证据**：原七模型35角色从逐例贡献复核正文NLL，全部560旧题原回答、36配对四格派生成results/project-report-v1/reader-evidence.json（855187B），0模型调用/0新优化。作者完整复读后修五处措辞/符号/初始化/确认重启边界，初稿与静态v1保留；main/CPU说明更新并留旧。源数据/模型/训练/生成原件不变。
>
> **直接下一步**：把最终候选正式接入1708，6.1附近做“参考概率与严格结果”查看器、6.2附近做“旧题四格及同题原回答”查看器；原生控件/暗色/窄屏/无障碍、只回看保存结果。创建正式course capability-improvement-project与Lab122页、原创读者包及仓库外核查，再目录互链、构建、浏览器/手机下载验收。不要重复旧CPU148/1120、分词或公开入口12更新矩阵。
>
> **边界**：本轮无新训练/推理、权重/tokenizer下载、依赖、代理、GPU/NCCL、云费或公开站，无build/browser，无待poll。只复读既有一手阅读记录，不新增论文/Datawhale全文信用。1709—1710/家族/原文/Datawhale/全书公开范围保持；B分项听核/Inter大chunk另核。首LF/历史12558B/课程前缀/日志追加/旧1607保持，持续私有同步。
>

"""
course = """
> **1708完整候选与报告进展**：2026-10-21，父82809ba7。完整八节36小节六答案六来源，最终40192B、62公式10显示，静态v2通过；Lab122报告与七模型35角色/560旧题/36四格读者证据派生完成，0新训练推理。见reading/capability-project-report-intake-v1.md。直接概率/严格分与旧题四格互动、正式课程Lab/原创包/站点验收；仍260+7，不重跑既有矩阵，其余全目标保持。

"""
log = """

## 2026-10-21 — 1708完整候选、综合报告与读者证据

父82809ba7，Goal active。PROJECT-REPORT将CPU真实负结果、旧题保持/零分母、公开完整设计与随机Qwen机制检查分开；完整1708八节36小节六答案六来源，最后40192B。ee2ad2派生七模型35角色正文NLL、全部560旧题原回答与36四格，855187B reader-evidence；原1120生成不重跑。

56580a初稿静态57公式通过；d3e8ca/86ad88完整作者复读正文与报告，修未测JSON前缀改善、探针指代、NLL符号、A分布与确认无自动续跑五处，原稿/静态v1保留。2f8634核两实现初始化范围，d69d0c最终62公式10显示/结构/互链/真实表格与参数预算算式通过，零警告。仅预定Lab关联页尚待正式接入，不称站点验收。

main/CPU README留旧后改状态与报告链接，实验源/数据/权重/原结果不改。无新模型调用/训练、下载/依赖/代理、CUDA/NCCL/云费/公开站，无build/browser或新全文阅读信用。正式260+7，所有命令已终止；直接两保存证据互动、正式1708/Lab122、原创包、构建与浏览器验收，再1709—1710及家族/原文/Datawhale/全书公开。B听核分项/Inter/大chunk和历史维护约定保持，持续私有push。
"""
for n, addition in [("HANDOFF.md", handoff), ("research/curriculum-independent-research.md", course)]:
    raw = before[n]; split = raw.index(b"\n")+1
    (ROOT/n).write_bytes(raw[:split]+addition.encode()+raw[split:])
    assert (ROOT/n).read_bytes().endswith(raw[split:])
(ROOT/maintenance[2]).write_bytes(before[maintenance[2]]+log.encode())
assert (ROOT/"HANDOFF.md").read_bytes().split(marker, 1)[1] == tail
status = git("status", "--porcelain=v1", "-z", "--untracked-files=all").decode("utf-8").split("\0")
paths = sorted(x[3:] for x in status if x)
allowed = maintenance+["labs/122-capability-project/", "research/capability-project-report-intake-v1/",
    "research/capability-project-candidate-static-v1.json", "research/capability-project-candidate-static-v2.json",
    "research/reading/capability-project-course-candidate.md", "research/reading/capability-project-report-intake-v1.md",
    "research/prepare-capability-project-report-v1.py", "research/check-capability-project-candidate-v1.mjs",
    "research/finalize-capability-project-report-v1.py"]
assert all(any(p == a or a.endswith("/") and p.startswith(a) for a in allowed) for p in paths)
files = [{"path": p, "bytes": (ROOT/p).stat().st_size, "sha256": sha((ROOT/p).read_bytes())} for p in paths]
write(receipt, {"parent": PARENT, "goal_status": "active", "scope": "complete report and chapter candidate; formal integration still pending",
    "candidate_static": v2, "formal_content": 260, "navigation": 7,
    "derived_models": 7, "derived_role_summaries": 35, "old_original_rows": 560, "paired_tables": 36,
    "new_model_calls": 0, "new_optimizer_updates": 0, "new_paper_or_Datawhale_full_reads": 0,
    "site_build_or_browser": False, "old_pipeline_receipt_members_unchanged": checked,
    "history_suffix_bytes": len(tail), "history_suffix_sha256": sha(tail), "files": files, "receipt_self_excluded": True})
print(json.dumps({"files": len(files), "bytes": sum(r["bytes"] for r in files), "old_members_unchanged": checked,
                  "candidate_sha256": v2["sha256"], "history_preserved": True}))
