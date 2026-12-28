---
id: lab-proof-contract
title: 票夹证明实验，同一份反例能不能交卷
description: 对照十组真实 Lean 与 SafeVerify 记录，区分类型错误、占位、新公理、改题和可接受的反驳。
kind: lab
part: 形式化推理与证明工程
order: 294
hardware: 标准库 Python 可读记录；完整复核使用 CPU、Lean 4.29.1 和固定 Main.lean
code: labs/166-proof-contract
prerequisites:
  - id: course-test-time-compute
    title: 同一个模型，多想一会儿能换来什么
    link: /zh-cn/course/11-reinforcement/test-time-compute
related: [model-leanstral, paper-leanstral, lab-repair-submissions]
sources:
  - title: 原创 Lab166 票夹示例、源码及原生核验记录
    url: https://github.com/DocJlm/llm-from-zero/tree/main/labs/166-proof-contract
    version: Lean 4.29.1，十份源文件与十组比较
  - title: LeanstralSafeVerify
    url: https://github.com/mistralai/LeanstralSafeVerify/blob/fb9c583eb0ea96426d94625f89b7842c9dc1c313/Main.lean
    version: 固定 fb9c583
---

<script setup>
import ProofContractLab from '../../.vitepress/theme/components/ProofContractLab.vue'
</script>

# 票夹证明实验，同一份反例能不能交卷

票夹里有 $n$ 张，放进两张后会有 $n+2$ 张。若题目声称对任何 $n$，放完都会得到 $n+1$，你会怎样反驳？把 $n=0$ 代进去，就要求 $2=1$。现在手里有同一份写好的反例，把交卷规则从“证明原命题”切到“允许反驳”，查看核验器的结果。

## 切换交卷条件

<ProofContractLab />

先在“给出反例”下展开候选文件，看 ¬ 和 ∀ 各在什么位置。∀ 表示“对所有”，¬ 作用于其后整段声明。证明先暂时假定原句成立，取零得到不可能的等式，再排除该假设。切换“允许反驳”前后，文件字节和编译退出码相同，核验结果改变。页面调出下载包中实际保存的记录，运行日志会显示成功消息或被拒的理由。

## 为什么直接证明和交回原题都能编译

选择“直接证明”。定义规定 refill n 就是 n+2，把定义展开，等式两边相同，Lean 可以用 rfl 证明。换成“交回原题”，仍然有同名声明，但证明处留下了 sorry。这个占位符方便在开发中暂留未解步骤，编译器会警告并生成可继续工作的文件。核验时沿依赖能找到 sorryAx；这里要求完成的证明仍然缺失。

再试“加入公理”。候选把结论另写成一条未经证明的新假设 trustMe，然后引用它。源文件没有写 sorry，编译也能成功。核验器检查当前目标用到了哪些公理，这条新假设不在允许集合里。对比“辅助引理”，那条引理有自己的证明，目标可以合法引用它。[固定检查器源码](https://github.com/mistralai/LeanstralSafeVerify/blob/fb9c583eb0ea96426d94625f89b7842c9dc1c313/Main.lean)

## 文件数、判定次数和退出码 {#verifier-denominator}

参考运行编译了十份源文件，其中九份成功。另有十组“原题、候选、模式”组合，三组核验通过，六组核验拒绝，一组编译失败、没有进入核验器。计数刚好都是十，因为一次是数文件，另一次是数比较。反例文件只需编译一次，却分别接受严格模式和允许反驳模式的检查。

在 `reference/result.json` 里找到 `results`，先遮住判定文字，只看两列退出码。那条“类型不合”的候选在 `compile_exit` 就出现了非零值，后面的 `verifier_exit` 是 `null`，表示这一步没运行。把非零和空值一起记成“核验器拒绝”，会凭空多出一次核验。

现在可以回答两个不同的问题。交来的十组有几组最终合格？**3/10**。实际进入核验器的九组里有几组被接受？**3/9**。两次计算的分子来自同三条记录。把编译失败移出分母，那个错误依然要修。

选择“改写函数”。候选用 2+n 替代 n+2，再用加法交换律完成同一条关于 refill 的命题。两种函数对自然数给出的答案相同，但原题的函数体已经给定。此版本检查器还会比较这个定义的值；通过一个数学等式不能代替满足原题的定义约束。选择“类型不合”则能看到完全不同的失败阶段：True 的证明不能填入一个等式目标，编译器已经拒绝生成合格输入。[报告带读](/zh-cn/papers/leanstral)

## 先在本地查看，再完整重放

[下载票夹证明 CPU 实验包](/labs/proof-contract/proof-contract.zip)。解压后进入含 run.py 的 proof-contract 目录。用 Python 3.10 或以上即可读取参考记录。

~~~sh
python -B inspect_run.py reference
~~~

输出会列出源文件数、通过编译的文件数和十组判定。examples 有原始 Lean 文件，reference/result.json 有文件摘要和退出状态，reference/logs 中 compile- 开头的是编译输出，带序号的是比较日志。inspect_run.py 会核对文件身份、判定和相应输出片段。

要重新生成这些证据，使用 Lean 4.29.1，按包内 SOURCES.md 下载固定 Main.lean 的原始文件。给 --lean 传可执行文件路径，给 --verifier 传所保存的检查器路径。以下示例假设 lean 已在 PATH，检查器保存在相邻 tools 目录。

~~~sh
python -B run.py --lean lean --verifier ../tools/Main.lean --out my-run
python -B inspect_run.py my-run
~~~

运行器为每个文件建立单独的临时目录，从编译产物比较题目与候选，输出写入新目录。完整运行只执行这组已知的小例子。若换成模型任意生成的仓库，还需隔离执行和保护原题。单卡可以先让一个小模型在固定预算内生成候选，由 CPU 核验；多卡可以并行处理不同题目，但每条结果都应绑回题号、定理版本与核验模式。包内 DESIGN.md 继续给出数据划分、工具反馈和预算对照。[Leanstral 专题](/zh-cn/models/leanstral)

## 自己核对

<details class="check-question"><summary>如果只筛编译退出码为零的提交，会错收哪两种缺证明的写法？</summary>

原样留下 sorry 会编译成功；新增公理再引用也可以编译。前者留下占位公理，后者依赖额外公理，两者在该实验的核验步骤都被拒绝。

</details>

<details class="check-question"><summary>把 addedTwo 改名，证明仍正确，为什么核验器会报找不到？</summary>

原题要求在指定名称下交付声明。一个名字不同的真命题无法供依赖原声明名的后续文件调用。选“更换名字”可以查看原始诊断。

</details>

<details class="check-question"><summary>三次通过占十组的 30%，可以作为 Leanstral 的证明成功率吗？</summary>

这些文件是为观察核验边界而手写的，里面刻意包含错误、反例和对照。该比例描述这组候选，模型的证明能力要另在固定未见题集与生成预算下衡量。

</details>
