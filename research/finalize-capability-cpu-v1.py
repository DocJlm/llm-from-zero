from pathlib import Path
import hashlib
import json
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PARENT = "26f7c360bcdf7f68e0781bc26abbf9f673c80fff"
LAB = "labs/122-capability-project/"
CPU = LAB + "results/cpu-stage-v1/"
GEN = LAB + "results/generation-stage-v1/"
INTAKE = "research/capability-project-cpu-intake-v1/"
DEST = "research/capability-project-cpu-acceptance-v1.json"
NOTE = "research/reading/capability-project-cpu-intake-v1.md"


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


def write_json(p, value):
    with (ROOT / p).open("xb") as f:
        f.write((json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode())


assert git("rev-parse", "HEAD").decode().strip() == PARENT
assert not (ROOT / DEST).exists() and not (ROOT / NOTE).exists()
train, audit = obj(CPU+"report.json"), obj(CPU+"audit-v1/audit.json")
generation, generation_audit = obj(GEN+"scored/report.json"), obj(GEN+"audit-v1.json")
assert all(x["passed"] for x in [train, audit, generation, generation_audit])
assert train["actual_optimizer_updates"] == audit["actual_optimizer_updates"] == 148
assert train["sample_presentations"] == audit["actual_sample_presentations"] == 1184
assert train["target_presentations"] == audit["actual_target_presentations"] == 35312
assert len(train["commands"]) == 10 and all(r["exit_code"] == 0 for r in train["commands"])
assert b"Ran 6 tests" in raw(CPU+"preflight.stderr") and b"\nOK" in raw(CPU+"preflight.stderr")
assert b"Ran 4 tests" in raw(GEN+"preflight.stderr") and b"\nOK" in raw(GEN+"preflight.stderr")
for p in [CPU+"audit-v1.stderr", GEN+"scoring.stderr", GEN+"audit.stderr"]:
    assert raw(p) == b"", p
assert b"scoring output already exists" in raw(GEN+"existing-refusal.stderr")
for command in train["commands"][1:]:
    assert raw(CPU+command["name"]+".stderr") == b""
for p in [CPU+"before-execution-sources.json", GEN+"before-execution-sources.json"]:
    for row in obj(p):
        assert sha(raw(row["path"])) == row["sha256"], row["path"]
for p in [CPU+"audit-source-v1.json", GEN+"audit-source-v1.json"]:
    row = obj(p)
    path = row["path"].replace("\\", "/")
    if path.startswith("D:/"):
        path = Path(path).relative_to(ROOT).as_posix()
    assert sha(raw(path)) == row["sha256"]
assert all(audit["resume"].values()) and len(audit["state_refusals"]) == 9
assert len(audit["independent_numeric"]) == 14
assert generation["attempts"] == generation_audit["attempts_independently_rescored"] == 1120
assert generation["greedy_generated_steps"] == generation_audit["steps_structurally_reconstructed"] == 50565
assert generation["greedy_forward_batches"] == generation_audit["greedy_forward_batches"] == 8787
assert len(generation_audit["selected_steps_with_independent_decoder"]) == 42
assert generation_audit["source_checkpoints_unchanged"] and generation["optimizer_updates"] == 0
assert generation["teacher_forced_forward_batches"] == 140
assert [c["exit_code"] for c in obj(GEN+"execution.json")["commands"]] == [0, 0]
assert [c["exit_code"] for c in obj(GEN+"audit-execution-v1.json")["commands"]] == [0, 1]
selection = obj(GEN+"scored/selection-before-scoring.json")
names = [e["name"] for e in selection["checkpoints"]]
assert len(names) == 7
checkpoint_manifest = []
for name in names+["prefix", "resumed"]:
    run = obj(CPU+name+"/run.json")
    for checkpoint in run["checkpoints"]:
        path = CPU+name+"/"+checkpoint["path"]
        assert sha(raw(path)) == checkpoint["sha256"] and len(raw(path)) == checkpoint["bytes"]
        checkpoint_manifest.append(identity(path))
assert len(checkpoint_manifest) == 13
for seed in [17081, 17082, 17083]:
    full, low = obj(CPU+f"full-{seed}/run.json"), obj(CPU+f"lora-{seed}/run.json")
    assert [r["row_ids"] for r in full["history"]] == [r["row_ids"] for r in low["history"]]
    assert full["actual_target_presentations"] == low["actual_target_presentations"]
    assert full["base_weights_changed"] and not low["base_weights_changed"] and low["nonzero_B_entries"] == 2304
for name in names:
    for role in ["cpu-new-validation", "cpu-old-validation", "cpu-new-confirmation", "cpu-old-confirmation"]:
        assert generation["results"][name][role]["generation"]["counts"]["correct"] == 0
for name in names[1:]:
    for role in ["cpu-old-validation", "cpu-old-confirmation"]:
        assert all(v["retained_among_base_correct"] is None
                   for v in generation["old_task_retention"][name][role].values())
assert identity(LAB+"CPU-README-v1.md") == obj(INTAKE+"report-writing.json")["cpu_readme"]
# Keep the prior data-stage package and its source identity intact.
for row in obj("research/capability-project-data-acceptance-v1.json")["files"]:
    path = row["path"]
    if path in ["HANDOFF.md", "research/curriculum-independent-research.md", "research/implementation-log.md"]:
        continue
    if path == LAB+"README.md":
        assert sha(raw(INTAKE+"README-before-cpu.md")) == row["sha256"]
    else:
        assert sha(raw(path)) == row["sha256"], path
assert git("diff", "--name-only", PARENT, "--", "docs", "labs/121-small-lm-project") == b""
write_json(INTAKE+"checkpoint-manifest.json", checkpoint_manifest)
write_json(INTAKE+"closure.json", {
    "passed": True, "scope": "CPU training/recovery and fixed generation complete; whole1708 and public-model implementation still pending",
    "training_report_pending_fields_are_historical": True,
    "training": CPU+"report.json", "recovery_audit": CPU+"audit-v1/audit.json",
    "generation": GEN+"scored/report.json", "generation_audit": GEN+"audit-v1.json",
    "actual_optimizer_updates": 148, "all_processes_terminal": True,
    "terminal_evidence": ["e35e75 environment", "ef05bc training matrix", "c185a1 training audit",
                          "2fefbc fixed scoring", "2abaef generation audit and existing-output refusal"],
    "author_readbacks": ["279f06 training first200", "4ce6ae remaining training and complete adapter",
                        "e08a89 complete generator", "ec13a4 all result/retention summaries and raw examples",
                        "f8efbc complete CPU-README and final audit stdout"],
    "primary_source_scope": "locked Lab121 original decoder reused; prior fixed PEFT initialization scope retained. Context7 API lookup included main-branch snippets and was only a locator, not a new fixed-source/full-paper reading claim.",
})
marker = "下方保留历史迁移记录。".encode()
tail = raw("HANDOFF.md").split(marker, 1)[1]
assert len(tail) == 12558 and sha(tail) == "1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2"
note = f"""# Lab122 CPU训练、恢复与固定生成

2026-10-21，父{PARENT}，Goal active。上一轮progress：1708设计/数据/scorer已私有同步；bf264c核干净树与断点，e35e75核Python3.13.7/Torch2.9.1+cpu。原数据/合同/生产数据代码保持。CPU补充合同在模型执行前固定，完善基座LR、采样器、padding、更新分母、轨迹/保存/生成与恢复边界。

## 实际执行

49992d启动唯一参考矩阵，2e6229显示前置/基座/首分支完成，ef05bc确认全矩阵终止。六项前置检查通过，无optimizer.step，四次构造输入backward另记。九训练进程：base64、full/lora各三seed12、prefix5、resumed7，合计148实际优化、1184样例呈现、35312回答目标呈现，13个检查点。首轮成功，没有追加步数、改seed或挑分支重训。

实际50144基础参数，LoRA4096可训练参数，8个矩阵位置、r4/alpha8。三LoRA初始zero-B输出检查相同；训练后基座张量不变，B2304非零。全量基座改变。相同seed的两方法行序列与目标完全配对，三个目标数3043/3054/3018；CPU每支只呈现120条池中的96条，不称完整epoch。

右PAD只补输入，标签-100忽略；内容字节与EOS各计，完整更新有效目标作分母。前置以FP64梯度比较合并batch与按全局目标分母累加的microbatch，不冒称验证了真实DDP通信或CUDA等价。优化器仅有可训练参数，完整源/数据/环境身份与模型、Adam、sampler、RNG、历史和计数一并保存。

## 恢复与独立数值

c185a1实际审计通过，49279c读完整stdout与空stderr。连续5=prefix5、连续6=resumed6、连续12=resumed12，完整逻辑状态及下一批相同。九错误状态拒绝：外部SHA、seed身份、缺优化器、计数、游标、空moment、非有限权重、验证时间线、仅权重对象；临时目录核绝对边界后删除。

独立float64算式从保存权重重算14个验证样例，包含LoRA增量且不用生产decoder.forward计算参考。最大logit差2.066145078e-6、内容NLL和差2.227313878e-6、EOS差1.670402951e-7，均小于事先保存2e-5阈值。使用同一Torch张量库，独立性是模型算式/协议/聚合，不声称独立数值后端。

## 固定生成与真实失败

9c1e2b启动生成前四假模型检查和唯一1120次参考生成，2fefbc确认终止；外部命令351.24789秒，程序内部346.73152秒含NLL/写盘，不是纯解码吞吐。先冻结base64与六final12身份、scorer/数据/预算，然后解析确认题评分。五组每模型160条，共1120；50565真实生成步、8787批greedy forward，另1120例/140批teacher-forced评分。

原259类argmax，无过滤/修复/重采，EOS停止，最大64新token；完整ID/提示ID/trace/原字节/严格UTF-8/分数保留。四项假模型检查不计为真实模型输出。新旧验证与确认所有七份模型严格正确均为0。新任务全是未结束或格式错误，错误拒答/无依据作答率0不能当作正确拒答证据。

各分支新验证NLL从基座2.392867降到full1.889577—1.917438或LoRA2.141830—2.146354，旧验证从0.912240升到0.962243—1.008585。只说明这些参考目标概率变化，不支持求和能力提升。旧验证/确认基座正确为0，条件保持率均null。

旧训练复制24题基座对2，三个full均丢2；三个LoRA都保持1、丢1，seed17081/17083各新获得1，17082无新获得。适配后总正确2与“保留原2”不同。其余旧训练查找24题始终0。仅是已训练材料探针，不作通用保持或安全结论。

73c24d/2abaef独立生成审计与已有目录拒绝退出0/1。所有1120原ID独立重建字节/严格JSON/七类评分/分母/保持四格，完整50565步结构复核；另42个选定步骤由已有独立float64算式重算argmax及概率，最大log概率差4.966288714e-7。没有重跑整个生成矩阵。ec13a4读所有结果和四格及原错误字符串；f8efbc读审计stdout、空stderr和拒绝错误。

## 说明与范围

CPU-README-v1.md实际8786B/SHA a755da9e7650f6f42a631e4ada594f9387807b47eaa63a6b849ce3f688112570，f8efbc完整作者读回，表格由真实结果生成。main README更新CPU阶段，旧版保存在README-before-cpu.md。279f06/4ce6ae完整作者复读训练源/adapter，e08a89完整生成源；不是新的独立代理审阅。训练初报中的audit/generation pending为当时状态，保留不改，closure.json指向实际后续检查。

本轮只复用既有原始decoder及固定PEFT初始化范围，Context7请求2.9.1返回含main混合片段，只作入口确认；不新增论文或Datawhale全文信用。没有公开Qwen权重/tokenizer下载、依赖安装、新代理、真实GPU/DDP/云费用、build/browser或公开站。所有命令已终止无待poll；正式仍260+7。

## 直接下一步

为固定公开Qwen模型制作完整可运行单/多GPU适配入口：先核tokenizer/非思考模板的答案边界、模块形状/共享参数与LoRA训练列表；以全局有效目标归一化、完整配置/恢复/资源日志和开发共同LR/step选择，确认集测前冻结。默认不下载权重/不进行付费GPU，完整设计与小检查按事实标记。不要以重跑CPU148步或1120生成代替这部分。

随后综合项目报告、1708完整正文与推导/练习/答案、证据互动、原创读者包和正式站验收。1709—1710、家族、原文/Datawhale与全书最终公开仍保留。B完整听核沿用用户确认，短窗/词时间/TTS及Inter/大chunk另核；首LF/历史12558B、课程前缀/日志追加及旧1607保持，持续私有同步。
"""
with (ROOT / NOTE).open("xb") as f:
    f.write(note.encode())


def prepend(path, text):
    b = raw(path); index = b.index(b"\n")+1
    (ROOT / path).write_bytes(b[:index]+b"\n"+text.encode()+b[index:])


prepend("HANDOFF.md", """> **最新续作定位（Lab122 CPU训练/恢复/固定生成）**：2026-10-21，Goal active，父26f7c360。50144参数公共基座64步、full/LoRA三seed各12、5+7恢复共148真实更新/1184样例/35312目标；六前置检查、完整恢复/下一批相同、九拒绝与14独立权重算式检查通过。见research/reading/capability-project-cpu-intake-v1.md、cpu-acceptance-v1.json及cpu-intake-v1/closure.json。正式仍260+7。
>
> **真实结果**：七固定模型五组共1120生成、50565步，完整原ID/字节/错误保留。新旧验证与确认正确全0，NLL新降旧升不等于能力改善。旧训练复制base对2，full均丢2；LoRA各保持1/丢1，17081/83另得1。旧未训练探针保持率null。四生成检查、全1120独立评分/42步骤概率及已有目录拒绝通过，原训练/数据不改。
>
> **直接下一步**：固定公开Qwen模型的tokenizer/非思考标签边界、共享参数/模块/LoRA计数，小检查与完整单/多GPU入口、全局目标分母、恢复/资源日志、开发共同LR/step选择及确认冻结；默认不下权重/不花云费。之后1708完整综合报告/正文/练习/交互/包/站点验收。不要重跑已完成CPU148步、1120生成或Lab121旧矩阵。
>
> **边界**：无新全文阅读信用/代理/依赖/公开模型权重/tokenizer/真实GPU或DDP/云费/公开站，无build/browser，所有命令终止无待poll。训练初报pending是历史状态，closure给实际后续证据。1709—1710/家族/原文/Datawhale/全书完整公开保持；B听核沿用，短窗/词时间/TTS/Inter/大chunk另核。持续私有同步，首LF/历史12558B/课程前缀/日志追加/旧1607保持。
>

""")
prepend("research/curriculum-independent-research.md", """> **1708 CPU进展**：2026-10-21，父26f7c360。Lab122固定基座/full/LoRA三seed与5+7恢复完成148更新，六前置/九拒绝/完整状态与14独立算式通过。七模型1120生成全部保留，全量评分复核/42步骤通过；验证确认正确全0，原旧探针零分保持率null，不声称能力改善。见reading/capability-project-cpu-intake-v1.md。直接公开模型完整入口/模板/选模/资源设计，再1708正文及正式验收；仍260+7，其余范围保持。

""")
with (ROOT / "research/implementation-log.md").open("ab") as f:
    f.write("""
## 2026-10-21 — Lab122固定CPU基座、全量/LoRA三seed及恢复/生成

父26f7c360，上一轮/本轮progress。bf264c干净断点、e35e75核Python3.13.7/Torch2.9.1+cpu；补充CPU合同先固定，原数据/contract不改。49992d启动，ef05bc矩阵终止：六前置检查（零optimizer、四构造backward），base64+full/lora三seed各12+prefix5+resume7共148实际更新/1184样例/35312目标，13checkpoint。LoRA4096训练参数、基座50144冻结、各B2304非零；paired种子行序列/目标相同。c185a1审计、49279c读stdout/空stderr：完整5/6/12状态/下一批相同，九拒绝；14独立FP64权重算式最大logit2.066e-6/NLL和2.227e-6，小于先冻2e-5。

9c1e2b四假模型检查/唯一七模型固定生成，2fefbc终止；1120回答50565步/8787批greedyforward，另1120例140批NLL，无过滤/修复/重采。七份新旧验证与确认严格正确全0，NLL新降旧升不作能力改善；新任务全未结束/格式错，拒答分项零不等于会拒答。旧训练复制base2，full均丢2，LoRA各保1丢1，其中17081/83另得1；旧验证确认基座0所以保持率null。ec13a4全摘要/四格及原错误字符串实读。73c24d/2abaef全1120原ID独立评分/计数与42步骤独立argmax/概率通过，最大logp4.966e-7，已有目录拒绝退出1，原权重不变。

279f06/4ce6ae完整训练与adapter作者读回，e08a89完整生成源；f8efbc CPU-README8786B/SHAa755da9e7650f6f42a631e4ada594f9387807b47eaa63a6b849ce3f688112570全读。main README更新并留旧版；训练初报pending不改，closure汇集实际审计/生成。无新论文/Datawhale全文、代理/依赖/公开权重或tokenizer下载/GPU/DDP/费用/公开站、无build/browser，命令均终止。直接固定Qwen完整单多GPU/模板/共享参数/分母/恢复/选模确认/资源设计，再完整1708正文/互动/读者包/站点验收；不要重跑CPU或Lab121矩阵。正式260+7，其他全目标与B分项听核/Inter/大chunk/历史前缀追加及旧1607保持，持续私有push，Goal active。
""".encode())
assert raw("HANDOFF.md").split(marker, 1)[1] == tail
for p in ["HANDOFF.md", "research/curriculum-independent-research.md"]:
    old = git("show", PARENT+":"+p)
    assert raw(p).endswith(old[old.index(b"\n")+1:])
assert raw("research/implementation-log.md").startswith(git("show", PARENT+":research/implementation-log.md"))
paths = set()
for args in [("diff", "--name-only", "-z"), ("ls-files", "--others", "--exclude-standard", "-z")]:
    paths.update(p for p in git(*args).decode().split("\0") if p)
assert all(p == "HANDOFF.md" or p.startswith(("research/", LAB)) for p in paths)
assert all("1607" not in p and "__pycache__" not in p and ".references" not in p for p in paths)
write_json(DEST, {
    "parent": PARENT, "scope": "Lab122 bounded CPU evidence; not whole1708 or whole-book acceptance",
    "goal_status": "active", "formal_content": 260, "navigation": 7,
    "actual_optimizer_updates": 148, "sample_presentations": 1184, "target_presentations": 35312,
    "training_preflight_tests": 6, "generation_preflight_tests": 4,
    "checkpoint_files": 13, "complete_resume_equal": True, "state_refusals": 9,
    "independent_validation_examples": 14, "generation_attempts": 1120,
    "generated_steps": 50565, "independently_rescored_attempts": 1120, "independent_greedy_steps": 42,
    "all_seven_models_validation_and_confirmation_strict_correct": 0,
    "old_validation_confirmation_conditional_retention": None,
    "public_model_execution": False, "new_paper_or_datawhale_full_reads": 0,
    "history_suffix_bytes": len(tail), "history_suffix_sha256": sha(tail),
    "files": [identity(p) for p in sorted(paths)],
})
print(json.dumps({"files_before_receipt": len(paths), "optimizer_updates": 148,
                  "generation_attempts": 1120, "goal": "active"}))
