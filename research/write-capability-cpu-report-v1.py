from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "labs/122-capability-project"
CPU = LAB / "results/cpu-stage-v1"
GEN = LAB / "results/generation-stage-v1"
OUT = ROOT / "research/capability-project-cpu-intake-v1"
OUT.mkdir(exist_ok=True)
destination = LAB / "CPU-README-v1.md"
assert not destination.exists()
training = json.loads((CPU / "report.json").read_bytes())
audit = json.loads((CPU / "audit-v1/audit.json").read_bytes())
scoring = json.loads((GEN / "scored/report.json").read_bytes())
generation_audit = json.loads((GEN / "audit-v1.json").read_bytes())
assert all(x["passed"] for x in [training, audit, scoring, generation_audit])
names = ["base"] + [f"{m}-{s}" for m in ["full", "lora"] for s in [17081, 17082, 17083]]
runs = {name: json.loads((CPU / name / "run.json").read_bytes()) for name in names}
table = []
for name in names:
    values = scoring["results"][name]
    new, old = values["cpu-new-validation"]["teacher_forced"], values["cpu-old-validation"]["teacher_forced"]
    counts = [values[role]["generation"]["counts"]["correct"] for role in
              ["cpu-new-confirmation", "cpu-old-confirmation", "cpu-old-train"]]
    table.append(f"| {name} | {new['mean_nll']:.6f} | {old['mean_nll']:.6f} | {counts[0]}/40 | {counts[1]}/16 | {counts[2]}/48 |")
all_development_confirmation_zero = all(
    scoring["results"][n][r]["generation"]["counts"]["correct"] == 0
    for n in names for r in ["cpu-new-validation", "cpu-old-validation", "cpu-new-confirmation", "cpu-old-confirmation"])
assert all_development_confirmation_zero, "Report narrative must be re-authored for different actual results"
base_checkpoint = runs["base"]["checkpoints"][-1]
text = f"""# Lab122 CPU：同一起点的全量更新与低秩更新

本次实际执行了一个50144参数的原创字节decoder。先在48条旧任务示范上做64次更新，冻结共同起点；全量与LoRA各用三个预定seed做12次适配，再用第一个全量分支完成5+7步的新进程恢复。合计148次实际优化、1184次样例呈现、35312次回答目标呈现。

**所有七份模型的新任务与旧任务验证/确认题严格正确数均为0。** 训练和恢复成功，没有证明它们已经学会记录求和。旧训练题另有少量正确回答，必须与未参与这次训练的旧任务探针分开看。

## 从哪份模型开始

CPU架构复用固定Lab121原创decoder源码，2层、宽32、4头、位置上限512、259类字节/BOS/EOS/PAD；没有复用Lab121训练权重，没有下载外部模型。输入输出词表共享。公共基座采用旧任务48条，batch8、64步，共512次样例呈现；它仍是一个很弱的工程起点。

公共基座最终权重容器`results/cpu-stage-v1/base/{base_checkpoint['path']}`，SHA：

```text
{base_checkpoint['sha256']}
```

适配时新建优化器，不携带基座阶段的Adam矩。全量允许50144参数更新；LoRA冻结原参数，只在每层qkv、attention_output、expand、contract上增加r4/alpha8的A/B，共4096参数。A按独立发生器初始化，B全零；初始函数检查相同，所有LoRA实际更新后基座张量仍逐字节相同，B各有2304个非零元素。

冻结基座不代表整个函数不变。低秩分支改变了前向结果，也要经由冻结权重传播输入梯度；不能把整个基座包在no_grad内。

## 一次更新到底学了多少

CPU新训练池120条，每支12步、每步8条，实际仅呈现乱序前96条，尚未完整走过一遍。相同seed的全量/LoRA使用完全相同的行序列和目标数；三个seed实际目标数分别3043、3054、3018。不同答案长度使目标数略有差异，不把每条题都当等长。

每个样例保留完整提示，仅答案UTF-8字节和EOS参与损失；一次shift、右PAD258、忽略标签-100，无packing/截断。每次更新先求所有有效回答目标的交叉熵总和，再除以该更新的目标总数。验证分开保存正文与EOS，不能用更会结束掩盖内容预测。

环境为Python3.13.7、PyTorch2.9.1+cpu、FP32、单线程和确定性算法。AdamW采用(0.9,0.95)、eps1e-8、weight_decay0.01，所有可训练参数一组，梯度范数裁剪1。公共基座LR0.003，全量0.001，LoRA0.003，固定常数；本CPU阶段没有学习率或最佳seed搜索。完整执行设置在cpu-contract-v1.json。

## 实际结果

下表NLL是每个回答目标（正文加EOS）的平均负对数概率，越低表示参考目标更容易预测；右边是模型自己生成完整JSON后的严格正确数。

| 模型 | 新验证NLL | 旧验证NLL | 新确认严格正确 | 旧确认严格正确 | 旧训练探针正确 |
|---|---:|---:|---:|---:|---:|
{chr(10).join(table)}

与公共起点相比，各分支新验证NLL下降、旧验证NLL上升，且全量在这份新验证NLL上下降更多。这只是这份固定数据、短预算的参考概率结果。它没有伴随验证或确认题严格正确数改善，不支持“全量已经更会求和”或“LoRA已保护通用能力”。

旧验证与旧确认的基座正确数都为0，因此条件保持率为null，原因为base_correct_is_zero；不能写成保持率0%，也不能说原来不会的题被遗忘了。旧训练探针的逐题保持/丢失/获得四格保存在report.json，只说明那48条已训练材料的变化。

在24条旧训练复制题上，基座原来答对2条。三个全量分支都丢掉这2条；三个LoRA分支各保留1条、丢掉1条，17081与17083另答对1条原来错误的题，17082没有新获得。因此“适配后仍答对2条”不等于“原来的2条全部保留”。这些是训练材料上的少量观察，不是通用能力保持结论。

新任务的输出全部落在未结束或格式错误中，错误拒答率与无依据作答率虽为0，也不能解释成已经学会正确拒答：模型还没有给出可按这两类判定的合法新任务答案。必须连同严格正确数、格式与停止失败一起看。

每份模型五组题共160次生成，七份共1120次。生成选定全部最终检查点，并在读取确认题评分前保存selection-before-scoring.json；没有按分数挑模型或选seed。最多64个新token，原始259类argmax，仅EOS257停止，无过滤、修复或重采。BOS/PAD出现在输出中要保留并判格式问题；没结束即使字面看起来正确仍算未正常结束。

所有sampled_ids、原提示ID、每步输入长度/所选ID/原概率、严格UTF-8结果、raw_hex和逐题评分均保存在`results/generation-stage-v1/scored/模型名/题集.jsonl`。1120次生成共{scoring['greedy_generated_steps']}个实际输出步骤、{scoring['greedy_forward_batches']}次批前向；另有1120例teacher-forced评分、{scoring['teacher_forced_forward_batches']}次批前向。单独的检查和恢复成本也保留，不把这些操作混成训练吞吐。

## 怎样核查恢复与结果

连续第5步与另进程前5步完整状态相同；恢复第6步与连续第6步相同；恢复第12步与连续第12步相同，下一批索引和发生器状态也相同。比较包括模型、Adam矩/步、历史、验证记录、样例/目标计数、排列/游标/epoch和Torch RNG。只保证保存完成的更新边界，同环境复现不等于任意硬件逐位相同。

六项训练前检查没有optimizer.step，另做4次构造输入backward。正式九进程64+12×6+5+7共148更新。审计检查九种错误状态拒绝，并以独立float64算式重算14个验证样例；最大logit差{max(r['max_logit_error'] for r in audit['independent_numeric']):.8g}。不是重跑旧Lab121矩阵。

四项生成前检查使用明确的假模型，覆盖EOS、非法协议编号、UTF-8、预算/上下文边界和不同提示长度取最后真实位置；假模型输出不计入上表。独立审计从1120份原ID重建字节、严格评分、计数与保持率；另外用已有独立decoder算式核{len(generation_audit['selected_steps_with_independent_decoder'])}个选定贪心步骤，最大所选log概率差{generation_audit['max_log_probability_error']:.8g}。没有重新生成整套1120份回答。

## 在新目录重做自己的运行

读已有结果不需要重训。若要实际复现，请使用兼容环境与完整仓库，从根目录运行，输出必须不存在。data-stage-v1由上一阶段生成，若需重新准备可按主README做；必须保持原数据与源码身份。

```powershell
python -B -X utf8 labs/122-capability-project/cpu_train_v1.py --prepared labs/122-capability-project/results/data-stage-v1/prepared --output labs/122-capability-project/results/my-base --method base --seed 1708001
```

随后从my-base/run.json读取实际SHA，传入适配命令：

```powershell
$baseRun = Get-Content -LiteralPath 'labs/122-capability-project/results/my-base/run.json' -Raw | ConvertFrom-Json
$baseDigest = $baseRun.checkpoints[-1].sha256
python -B -X utf8 labs/122-capability-project/cpu_train_v1.py --prepared labs/122-capability-project/results/data-stage-v1/prepared --output labs/122-capability-project/results/my-full-17081 --method full --seed 17081 --base labs/122-capability-project/results/my-base/step-064.pt --base-sha $baseDigest
```

LoRA将method改成lora，其他seed使用17082/17083并更换目录。精确恢复另建前5步目录（--until 5），再传--resume与--resume-sha到新目录；until指累计更新上限，默认12，不是额外12步。已有目录、源/数据/环境不符或权重文件冒充完整状态都应拒绝，不能删检查继续。

制作端完整矩阵入口是research/run-capability-cpu-v1.py，其固定参考目录已存在，不能直接重跑覆盖。自己的研究应复制方案到新版本、明确输出路径并保留变更，再完整核查。参考包将来还要按最终章节组织，不能把本阶段文件当作独立读者包已验收。

## 结论范围

这里完成的是CPU工程证据：真实更新、低秩冻结、完整恢复、三seed和严格逐题报告。没有得到能力改善，也没有测试有害请求安全性。公开Qwen基座仍只是固定来源与完整研究方案的起点，尚未下载/加载；其tokenizer、单/多GPU入口、选择/确认协议与资源记录仍须制作。软件计时包含启动、验证、保存和生成，不是GPU速度或费用估计。
"""
destination.write_bytes(text.encode())
old_readme = (LAB / "README.md").read_bytes()
(OUT / "README-before-cpu.md").write_bytes(old_readme)
readme = old_readme.decode()
readme = readme.replace(
    "本版处于**数据与判分阶段**，没有模型成绩。研究设计在",
    "本版已完成数据与**CPU工程实验阶段**，148次真实更新、恢复与1120次固定生成详见[CPU结果说明](CPU-README-v1.md)。研究设计在")
readme = readme.replace(
    "CPU工程检查计划使用原创小decoder，先在旧任务上训练一次，再冻结公共起点；",
    "CPU工程检查使用原创小decoder，已在旧任务上训练一次并冻结公共起点；")
readme = readme.replace("正式1708仍待模型实现、实验报告、完整正文和网站验收",
                        "正式1708仍待公开模型实验入口、综合报告、完整正文和网站验收")
readme = readme.replace(
    "后续要实现固定基座、LoRA冻结检查、回答标签、完整恢复、每seed逐题推理、开发选模与确认集锁定、资源实计和单/多GPU入口。届时在新版本结果目录执行，不修改本版合同和原始数据来改善分数。正文将解释各项公式、错误输出、停止条件与资源边界。",
    "CPU固定基座、LoRA冻结、回答标签、完整恢复与三seed逐题推理已完成有限检查，未观察到验证/确认正确率改善。后续仍需公开模型的tokenizer/单多GPU入口、开发选模与确认锁定、资源实计设计、综合报告，以及完整1708正文、互动和正式站验收。新工作使用新版本结果目录，不修改原合同和数据来改善分数。")
(LAB / "README.md").write_bytes(readme.encode())
record = {"scope": "CPU documentation generated from actual saved reports; author readback still required",
          "cpu_readme": {"path": destination.relative_to(ROOT).as_posix(), "bytes": destination.stat().st_size,
                         "sha256": hashlib.sha256(destination.read_bytes()).hexdigest()},
          "all_validation_confirmation_strict_correct_zero": True,
          "reports_used": [str(p.relative_to(ROOT)) for p in [CPU/"report.json", CPU/"audit-v1/audit.json",
                           GEN/"scored/report.json", GEN/"audit-v1.json"]]}
(OUT / "report-writing.json").write_text(json.dumps(record, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
print(json.dumps(record, ensure_ascii=False))
