"""One-time acceptance manifest and append-only maintenance for this implementation batch."""
from pathlib import Path
import ast
import hashlib
import json
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]
INTAKE = Path(__file__).resolve().parent
LAB = ROOT/"labs/122-capability-project"
PARENT = "2876f74873de7227e8d18f58244f2f0231885db1"
MARKER = "下方保留历史迁移记录。".encode()
HISTORY_SHA = "1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def write(path, value):
    with path.open("xb") as stream:
        stream.write((json.dumps(value, ensure_ascii=False, indent=2)+"\n").encode())


assert git("rev-parse", "HEAD").decode().strip() == PARENT
receipt = ROOT/"research/capability-project-public-pipeline-acceptance-v1.json"
assert not receipt.exists()
old_files = {name: (ROOT/name).read_bytes() for name in
             ["HANDOFF.md", "research/curriculum-independent-research.md", "research/implementation-log.md"]}
for name, raw in old_files.items():
    assert raw == git("show", PARENT+":"+name), name
for old_name, current in [("README-before-pipeline.md", "README.md"),
                          ("PUBLIC-FOUNDATIONS-before-pipeline.md", "PUBLIC-FOUNDATIONS-v1.md")]:
    assert (INTAKE/old_name).read_bytes() == git("show", PARENT+":labs/122-capability-project/"+current)
suffix = old_files["HANDOFF.md"].split(MARKER, 1)[1]
assert len(suffix) == 12558 and sha(suffix) == HISTORY_SHA
training = json.loads((LAB/"results/public-pipeline-checks-v1/audit.json").read_bytes())
confirmation = json.loads((LAB/"results/public-confirmation-checks-v1/audit.json").read_bytes())
assert training["actual_optimizer_updates"] == 12 and confirmation["actual_optimizer_updates"] == 0
assert confirmation["passed"] is True
snapshots = LAB/"results/public-pipeline-checks-v1/source-before-execution"
changed_after_matrix = [p.name for p in snapshots.iterdir() if p.read_bytes() != (LAB/p.name).read_bytes()]
assert changed_after_matrix == ["public_confirm_v1.py"], changed_after_matrix
final_snapshots = LAB/"results/public-confirmation-checks-v1/source-before-execution"
assert all(p.read_bytes() == (LAB/p.name).read_bytes() for p in final_snapshots.iterdir())
skip_old = set(old_files) | {"labs/122-capability-project/README.md",
                           "labs/122-capability-project/PUBLIC-FOUNDATIONS-v1.md"}
old_receipt = json.loads((ROOT/"research/capability-project-public-foundations-acceptance-v1.json").read_bytes())
old_checked = 0
for entry in old_receipt["files"]:
    if entry["path"] in skip_old:
        continue
    raw = (ROOT/entry["path"]).read_bytes()
    assert len(raw) == entry["bytes"] and sha(raw) == entry["sha256"], entry["path"]
    old_checked += 1
for p in LAB.glob("*public*v1.py"):
    ast.parse(p.read_text(encoding="utf-8"))
for name in ["README.md", "PUBLIC-FOUNDATIONS-v1.md", "PUBLIC-RESEARCH-v1.md"]:
    p = LAB/name
    for target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", p.read_text(encoding="utf-8")):
        if "://" not in target:
            assert (p.parent/target.split("#")[0]).exists(), target

handoff = """
> **最新续作定位（Lab122公开研究入口）**：2026-10-21，Goal active，父2876f748。public_io/evaluate/engine/train/select/confirm与完整单/多GPU、保存恢复、资源、开发共同LR/步和确认冻结已实现；PUBLIC-RESEARCH给完整命令与约129GB全量检查点数组预算。正式仍260+7。见reading/capability-project-public-pipeline-intake-v1.md与public-pipeline-acceptance-v1.json。
>
> **实际检查**：小型随机Qwen两方法连续3与新进程1+2，共12更新/192backward/192呈现/5128目标、16checkpoint、112验证/448生成前向；11类逻辑状态/四点验证/下一批相同、17拒绝通过。首轮后仅补确认内循环/资源失败记录，旧源保留；复用三个原状态21题/84生成前向/六组四格复算与故意失败留档通过，0新训练。原CPU148/1120与公开分词不重跑。
>
> **直接下一步**：完整项目报告、1708正文/推导/练习答案/互动/原创包/正式站验收，再1709—1710、模型家族、原文/Datawhale和全书完整公开。公开预训练GPU1800更新仍未执行，用户范围允许完整设计交付，不默认下权重或花云费。不要再以重复本轮矩阵替代主线制作。
>
> **边界**：无预训练权重加载/完整Qwen前向、真实CUDA/BF16/NCCL或多rank恢复，无新全文阅读信用/代理/依赖/费用/公开站，无build/browser。两轮各绑定自己的源，确认改动未冒充重跑矩阵。全部命令终止无待poll；B听核沿用，短窗/词时间/TTS/Inter/大chunk另核。首LF/历史12558B/课程前缀/日志追加/旧1607保持，持续私有同步。
>

"""
course = """
> **1708公开研究入口进展**：2026-10-21，父2876f748。单/多GPU训练、完整状态、开发共同LR/步、确认冻结与资源/失败日志已实现。随机Qwen两方法12更新的跨进程恢复/17拒绝/112验证通过；补确认内循环21题84前向、四格与故意失败通过，0新训练。见reading/capability-project-public-pipeline-intake-v1.md。直接完整报告/1708正文/互动/包/正式验收；GPU研究保持设计边界，别重复矩阵。正式仍260+7，其余范围保持。

"""
log = """

## 2026-10-21 — Lab122公开训练、选模与确认入口

父2876f748，Goal active。public_io/evaluate/engine/train/select/confirm接入固定输入、原LoRA与全局分母，补完整状态/每rank RNG/独占目录/资源失败日志，公开12run开发共同选择与测前确认冻结。全量去共享head重复，LoRA仅A/B；大检查点估算而非实测。未加载预训练权重或执行真实GPU研究。

c31d67至9301eb首轮退出0：随机小Qwen六训练进程12更新/192backward/192呈现/5128目标，16checkpoint、112逐题/448生成前向，两个方法11类状态/四点验证/下一批一致。17拒绝、三CLI help、已有目录及CPU公开门通过。原有CPU148更新/1120生成和分词结果不重跑。

复读发现确认内循环尚未实际评分且资源/准备失败记录不足；保留旧源，只改public_confirm并加零训练集成检查。e3d2a0退出0：原full0/full3/lora3三状态21题/84生成前向，四别名三模型、六组旧题四格独立复算、故意loader失败留档通过。两轮分别绑定源码，训练矩阵没有重跑。b5db4a完整说明与审计读回，ff91e7最终准备数据/源/runtime身份实核。

PUBLIC-RESEARCH完整命令/磁盘下界与验证边界，README/前置说明留旧后更新。无新论文/Datawhale通读、代理、依赖或权重下载、CUDA/NCCL/多rank恢复/研究1800更新/云费/公开站，无build/browser。正式260+7，全部命令终止。直接完整综合报告和1708正文/互动/包/正式验收，再其他全目标；B分项及Inter/大chunk仍另核，历史前缀追加及旧1607保持，持续私有push。
"""
for name, addition in [("HANDOFF.md", handoff), ("research/curriculum-independent-research.md", course)]:
    raw = old_files[name]; index = raw.index(b"\n")+1
    (ROOT/name).write_bytes(raw[:index]+addition.encode()+raw[index:])
    assert (ROOT/name).read_bytes().endswith(raw[index:])
(ROOT/"research/implementation-log.md").write_bytes(old_files["research/implementation-log.md"]+log.encode())
assert (ROOT/"HANDOFF.md").read_bytes().split(MARKER, 1)[1] == suffix
assert (ROOT/"research/implementation-log.md").read_bytes().startswith(old_files["research/implementation-log.md"])

status = git("status", "--porcelain=v1", "-z", "--untracked-files=all").decode("utf-8").split("\0")
paths = sorted(item[3:] for item in status if item)
allowed = list(old_files)+["labs/122-capability-project/", "research/reading/capability-project-public-pipeline-intake-v1.md",
    "research/capability-project-public-pipeline-intake-v1/"]
assert all(any(name == a or a.endswith("/") and name.startswith(a) for a in allowed) for name in paths)
entries = [{"path": n, "bytes": (ROOT/n).stat().st_size, "sha256": sha((ROOT/n).read_bytes())} for n in paths]
write(receipt, {
    "parent": PARENT, "goal_status": "active", "formal_content": 260, "navigation": 7,
    "scope": "complete public pipeline implementation with bounded random-Qwen CPU checks; no public GPU results",
    "actual_fixture_optimizer_updates": 12, "training_fixture": training, "confirmation_fixture": confirmation,
    "changed_source_after_training_matrix": changed_after_matrix,
    "earlier_foundation_receipt_files_unchanged": old_checked,
    "pretrained_weight_download_or_execution": False, "CUDA_BF16_collective_execution": False,
    "new_paper_or_Datawhale_full_reads": 0, "site_build_or_browser": False,
    "history_suffix_bytes": len(suffix), "history_suffix_sha256": HISTORY_SHA,
    "files": entries, "receipt_self_excluded": True})
print(json.dumps({"files": len(entries), "bytes": sum(e["bytes"] for e in entries),
    "old_receipt_members_unchanged": old_checked, "history_preserved": True}))
