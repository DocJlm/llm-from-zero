from pathlib import Path
import hashlib
import json
import subprocess

ROOT = Path(__file__).resolve().parents[1]
LAB = "labs/122-capability-project/"
STAGE = LAB + "results/data-stage-v1/"
INTAKE = "research/capability-project-data-intake-v1/"
DEST = "research/capability-project-data-acceptance-v1.json"
NOTE = "research/reading/capability-project-data-intake-v1.md"
PARENT = "a3b001e69269332ed43439b942e0c2fc8b148d27"


def raw(p):
    return (ROOT / p).read_bytes()


def sha(b):
    return hashlib.sha256(b).hexdigest()


def obj(p):
    return json.loads(raw(p).decode("utf-8-sig"))


def identity(p):
    return {"path": p, "bytes": len(raw(p)), "sha256": sha(raw(p))}


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def new_json(p, value):
    with (ROOT / p).open("xb") as f:
        f.write((json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode())


assert git("rev-parse", "HEAD").decode().strip() == PARENT
assert not (ROOT / DEST).exists() and not (ROOT / NOTE).exists()
execution = obj(STAGE + "report.json")
assert execution["passed"] and execution["sources_unchanged"] and not execution["model_executed"]
assert [r["exit_code"] for r in execution["commands"]] == [0, 0, 0, 1]
assert b"Ran 10 tests" in raw(STAGE + "checks.stderr") and b"\nOK" in raw(STAGE + "checks.stderr")
assert raw(STAGE + "prepare.stderr") == raw(STAGE + "independent.stderr") == b""
assert b"output already exists" in raw(STAGE + "existing-refusal.stderr")
for row in obj(STAGE + "before-execution-sources.json"):
    path = row["path"]
    archived = INTAKE + "auditor-before-typed-check.py" if path == LAB + "audit_data_v1.py" else path
    assert sha(raw(archived)) == row["sha256"], path
before_probe, after_probe = obj(INTAKE + "audit-types-before.json"), obj(INTAKE + "audit-types-after.json")
assert [r["accepted"] for r in before_probe["cases"]] == [True, True]
assert [r["accepted"] for r in after_probe["cases"]] == [False, False]
assert sha(raw(LAB + "audit_data_v1.py")) == after_probe["auditor_sha256"]
assert before_probe["cleanup_verified"] and after_probe["cleanup_verified"]
hostile = obj(INTAKE + "hostile-copy-checks.json")
assert hostile["passed"] and len(hostile["cases"]) == 6 and hostile["cleanup_verified"]
assert hostile["original_prepared_bytes_unchanged"]
assert all(r["rejected"] for r in hostile["cases"])
audit = obj(INTAKE + "independent-v2.json")
assert audit["passed"] and audit["rows"] == 1680 and audit["parents"] == 120
assert audit["manifest_sha256"] == sha(raw(STAGE + "prepared/manifest.json"))
assert audit == obj(STAGE + "independent.json")
manifest = obj(STAGE + "prepared/manifest.json")
for row in manifest["files"]:
    data = raw(STAGE + "prepared/" + row["path"])
    assert len(data) == row["bytes"] and sha(data) == row["sha256"]
for row in manifest["sources"]:
    assert sha(raw(row["path"])) == row["sha256"]
source_manifest = obj("research/manifests/capability-project-sources-v1.json")
assert len(source_manifest["files"]) == 10 and not source_manifest["model"]["weight_downloaded"]
for row in source_manifest["files"]:
    assert sha(raw(row["path"])) == row["sha256"] and len(raw(row["path"])) == row["bytes"]
    subprocess.run(["git", "check-ignore", "-q", row["path"]], cwd=ROOT, check=True)
math = obj(INTAKE + "resource-arithmetic.json")
assert math["passed"] and math["optimizer_updates_executed"] == 0
assert math["expected_unique_parameters"] == 596049920 and math["expected_lora_parameters"] == 5046272
assert git("diff", "--name-only", PARENT, "--", "docs", "labs/121-small-lm-project") == b""
new_json(INTAKE + "final-sources.json", [
    identity(LAB + p) for p in ["contract-v1.json", "data/parents-v1.json", "source-lock-v1.json",
                                "task_v1.py", "prepare_v1.py", "audit_data_v1.py", "test_task_v1.py"]
])
new_json(INTAKE + "reading-scope.json", {
    "primary_note": "research/reading/capability-project-primary-v1.md",
    "paper_html": identity(".references/capability-project-v1/learns-forgets-v2.html"),
    "paper_derived_text": identity(".references/capability-project-v1/learns-forgets-v2.txt"),
    "paper_text_lines_actually_read": [[160, 197], [218, 227], [246, 255]],
    "paper_figures_actually_viewed": [], "paper_full_read": False,
    "new_datawhale_full_reads": 0,
    "local_author_readbacks": ["4e2ed1 task and producer; design tail", "c7bd81 independent auditor, README and 14 example rows"],
})
marker = "下方保留历史迁移记录。".encode()
tail = raw("HANDOFF.md").split(marker, 1)[1]
assert len(tail) == 12558 and sha(tail) == "1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2"
note = f"""# 1708设计与Lab122数据阶段接收

2026-10-20，父{PARENT}，Goal active。上一轮progress：1707正式接入、215测试和私有同步。本轮befb8c核干净树和第17编1708范围，继续固定基座能力改进项目；这不是1708完成验收。

## 选择与冻结

任务是短记录求和，包含完整、缺项、指定冲突、相同重复、无关冲突五种情形；同时保留单项查找/整数复制探针。固定起点、全量SFT与LoRA比较，不额外加入工具、检索、提示搜索或奖励训练。错误拒答、无依据作答只指证据任务，不是有害请求安全评测。

公开起点固定Qwen3-0.6B提交c1899de289a04d12100db370d81485cdf75e47ca。CPU使用原创小decoder，计划先64更新产生一次公共基座，再两方法三seed各12更新，加一条5+7恢复，共148计划更新；公开两方法各两LR×三seed，共1800计划更新。以上均未执行。FP32数组下限、完整标签、长度、开发选择与CPU至多GPU方案详见design-v1，不能把有限数据检查当完整项目或把纸面预算当实测。

4196bb先写contract、120原始父组及source-lock，随后才执行数据程序。公开新任务800/200/200、旧探针320/80/80；CPU固定12/4/4父组、新任务120/40/40、旧任务48/16/16。同组五情形/两模板/旧探针不跨分区；作者已设计材料，不称盲测或排除预训练污染。原始输入全部原创，无上游语料。

## 实际运行与修正

0dd2ce执行十项针对性检查、准备、独立审计、已有目录拒绝，退出0/0/0/1。0222e5读完整10 tests/OK与两空stderr，全部1680唯一提示、组划分与CPU子集核对通过，最大CPU输入469小于512。CPU新训练参考目标3810=3690正文+120 EOS；它是数据目标数，不是已经训练的目标呈现。

808b40另外构造六份错误副本，其中五份重算文件哈希、第六份修改清单路径：答案、提示、分区、CPU子集、计数和路径逃逸全部被拒绝，临时目录验证后删除，原准备文件不变。之后作者回读发现Python值相等可能掩盖类型，ID集合也未逐行绑定元数据；a33b79实际证明旧审计器接受整数改小数、两ID交换两种副本。旧审计源码SHA aa6a6601359e7f19e0f433ab2fddaea8d7db3b5f142fd1a8c8c509b75f170fa8完整保存，未把首轮通过扩大成所有边界通过。

修复仅在独立审计器：逐行ID重建、输入按类型规范序列化比较、参考答案必须是严格规范字符串。生产task/prepare、合同、原件与已生成16文件均未改。c0f25e实际证明两个错误副本均拒绝，2fafe5以最终审计器重建原数据通过，结果与首轮独立报告完全相同。最终审计器SHA `{after_probe['auditor_sha256']}`。此前六项错误副本检查属于旧审计器，新增两项及正向重建属于修后版本，不捏造成重新跑了所有组合。

数据manifest SHA `{audit['manifest_sha256']}`。最终七个源身份在final-sources.json；首轮before-execution-sources中旧审计器身份由保存的原源码兑现。所有检查没有模型前向或优化器更新。

## 来源与作者回读

460811取得10份固定小来源570388B，仅元数据/源码/论文HTML。370d9f/0222e5/c7bd81实际读固定config、模型卡相关段、空think前缀/EOS、Qwen QKV/MLP/共享头、PEFT默认初始化及论文第3/4.3/4.4/4.7文字段；具体范围见primary-v1与reading-scope.json。未看该论文原图/附录，无新论文全文/Datawhale信用；未下载模型权重、完整tokenizer或安装依赖。官网模型卡与config的长度差、API库存与共享参数数差均明确保留，后续加载仍须核。

808b40独立形状算式核Qwen预计596049920唯一参数、LoRA5046272参数；全量四FP32数组9536798720B，LoRA冻结基座+四adapter数组2464940032B，不包括激活/logits/通信/框架或副本，不是显存实测。CPU预计50144/4096参数也只做算术。4e2ed1完整作者回读task/prepare及设计后半，c7bd81完整读审计器、README和首组14题，看到重复/冲突参考及模板顺序。未声称人工逐条阅读全部1680题。

## 直接下一步

实现Lab122固定CPU基座、全量/LoRA训练、严格回答标签与全局有效token分母、不可变基座/梯度/参数计数检查，按已冻结148步总预算进行实际运行、5+7新进程恢复、三seed逐题生成与旧任务四格。评分前冻结实现与源身份，保留全部失败；若基座旧题全错，条件保持率为null，不能造遗忘成绩。

公开模型部分仍需完整可运行单/多GPU入口、tokenizer/模板与参数共享检查、开发选模/确认锁定/资源实计和报告设计；默认不下载权重或产生云GPU费用。随后完整1708八节候选、推导练习与答案、两证据互动、读者包与正式站验收。不要反复重跑本轮已通过数据链路或Lab121旧矩阵。

正式站仍260内容+7导航，无1708占位页；本轮无build/browser、新代理、模型加载/训练、依赖安装、预训练权重、GPU/费用或公开站，所有命令已终止无待poll。1709—1710/家族/原文/Datawhale/全书最终公开保持。B完整音频听核沿用用户确认，短窗/词时间/TTS及历史Inter/大chunk另核。首LF前缀、历史12558B、课程前缀/日志追加和旧1607保持；持续私有commit/push。
"""
with (ROOT / NOTE).open("xb") as f:
    f.write(note.encode())


def prepend(path, text):
    b = raw(path)
    i = b.index(b"\n") + 1
    (ROOT / path).write_bytes(b[:i] + b"\n" + text.encode() + b[i:])


prepend("HANDOFF.md", """> **最新续作定位（1708设计与Lab122数据阶段）**：2026-10-20，Goal active，父a3b001e6。短记录求和五情形+查找/复制旧探针，固定起点/full SFT/LoRA方案已写；120父组1680题，公开新800/200/200、旧320/80/80，CPU12/4/4组。正式仍260+7。见research/reading/capability-project-data-intake-v1.md及data-acceptance-v1.json。
>
> **实际证据**：0dd2ce十检查/准备/独立/已有目录拒绝0/0/0/1；六错误副本拒绝。a33b79证明旧独立审计漏小数参考/交换ID，旧源码和前后探针保留；c0f25e修后两拒绝、2fafe5全数据独立重建通过，原数据/合同/task/prepare不变。manifest d6590eafbeb5a11cd8033ec93cd7d3c6b3e60d897e7043ebff11260261e24163，最大CPU输入469，尚无模型成绩。
>
> **直接下一步**：Lab122 CPU基座64更新、两方法三seed各12、首full seed5+7恢复，合计148计划更新尚未执行；实现冻结/梯度/计数/回答标签/完整恢复后冻结源再跑，旧任务基线零分时保持率null。公开Qwen固定c1899de元数据，完整tokenizer/单多GPU入口/选择/资源设计与报告仍需制作，默认不下权重/不花云费。随后1708完整正文/练习/交互/包/站点验收，别重做Lab121或本轮数据矩阵。
>
> **边界**：10小来源570388B，只读固定选段，无新论文/Datawhale全文；参数与内存只是形状算术，无模型加载/训练/GPU。无新代理/依赖/权重/公开站、无build/browser，无待poll。1709—1710/家族/原文/Datawhale/全书完整公开保持；B听核沿用，短窗/词时间/TTS/Inter/大chunk另核。持续私有同步，首LF/历史12558B/课程前缀/日志追加/旧1607保持。
>

""")
prepend("research/curriculum-independent-research.md", """> **1708设计与数据进展**：2026-10-20，父a3b001e6。Lab122求和/不足/冲突与两旧探针，120父组1680原创题、严格评分与独立重建已落盘。十检查、六错误副本通过；旧审计漏小数/交换ID已实际复现并修正，修后两拒绝及原数据重建通过。见reading/capability-project-data-intake-v1.md。直接CPU固定基座与full/LoRA三seed、恢复和公开单多GPU完整入口，再1708正文/正式验收；仍260+7，其余范围保持。

""")
with (ROOT / "research/implementation-log.md").open("ab") as f:
    f.write("""
## 2026-10-20 — 1708固定基座能力改进设计与Lab122数据

父a3b001e6，上一轮/本轮progress。befb8c干净断点与1708范围核对，选择原创短记录求和五情形和查找/复制旧探针，full SFT/LoRA固定起点/曝光与各自LR搜索、三seed、旧能力/证据不足/资源分项。4196bb先冻contract/120父组/source-lock；CPU148更新与公开1800更新只预算，尚无训练。460811取固定Qwen元数据/PEFT/Transformers源/论文HTML共10份570388B；370d9f/0222e5/c7bd81读采用选段，无新全文或Datawhale信用，无权重/完整tokenizer下载。

0dd2ce十方法+prepare/independent/已有目录拒绝0/0/0/1，0222e5读10 tests/OK、两空stderr、1680唯一提示、80/20/20父组及CPU12/4/4、最大输入469；manifest d6590eafbeb5a11cd8033ec93cd7d3c6b3e60d897e7043ebff11260261e24163。808b40六错误副本拒绝（五份重算文件哈希）、临时目录安全清理、原件不变；参数/数组下限核算不是模型加载或显存实测。a33b79旧独立审计实际漏小数参考/交换ID，旧源码aa6a6601保存。仅修audit逐行身份/类型规范比较，c0f25e两探针均拒绝，2fafe5原数据v2重建结果同旧；合同/生产源/数据未改，不伪称六旧探针已在新版本重跑。

4e2ed1完整task/prepare与设计后半、c7bd81完整audit/README/首组14题作者回读；未人工通读全部1680题。直接实现CPU基座64+两方法三seed72+5/7恢复12共148计划更新，源冻结后真实执行，再公开tokenizer/单多GPU/选模确认/资源入口与完整1708候选、互动、读者包、正式验收。不重跑本轮已通过数据或Lab121旧矩阵。正式260+7，无占位；本轮无build/browser/代理/依赖/模型加载训练/预训练权重/GPU/费用/公开站，所有命令终止。全目标active，其他项目/家族/原文/Datawhale/完整公开保持，B听核分项和Inter/大chunk另核，历史/前缀/追加/旧1607不变，持续私有push。
""".encode())
assert raw("HANDOFF.md").split(marker, 1)[1] == tail
for p in ["HANDOFF.md", "research/curriculum-independent-research.md"]:
    old = git("show", PARENT + ":" + p)
    assert raw(p).endswith(old[old.index(b"\n") + 1:])
assert raw("research/implementation-log.md").startswith(git("show", PARENT + ":research/implementation-log.md"))
paths = set()
for args in [("diff", "--name-only", "-z"), ("ls-files", "--others", "--exclude-standard", "-z")]:
    paths.update(p for p in git(*args).decode().split("\0") if p)
assert all(p == "HANDOFF.md" or p.startswith(("research/", LAB)) for p in paths)
assert all("1607" not in p and "__pycache__" not in p and ".references" not in p for p in paths)
new_json(DEST, {
    "parent": PARENT, "scope": "1708 design and Lab122 original data/scorer, not complete project or model results",
    "goal_status": "active", "formal_content": 260, "navigation": 7,
    "data": audit, "first_run_tests": 10, "first_run_exit_codes": [0, 0, 0, 1],
    "initial_auditor_hostile_copies_rejected": 6,
    "new_auditor_regressions": after_probe, "before_regressions": before_probe,
    "production_data_and_contract_changed_for_auditor_fix": False,
    "resource_arithmetic": math, "source_files": len(source_manifest["files"]),
    "new_optimizer_updates": 0, "model_executed": False,
    "new_full_paper_or_datawhale_reads": 0,
    "history_suffix_bytes": len(tail), "history_suffix_sha256": sha(tail),
    "files": [identity(p) for p in sorted(paths)],
})
print(json.dumps({"files_before_receipt": len(paths), "parents": 120, "rows": 1680,
                  "model_executed": False, "goal": "active"}))
