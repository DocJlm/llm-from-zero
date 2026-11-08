---
id: model-leanstral
title: Leanstral 怎样交出一份可以核验的证明
description: 从票夹的反例出发，分清证明模型、Lean 编译器、题目核验器和长轨迹计算的分工。
kind: model
part: Mistral与小模型
family: Mistral / Leanstral
versions: ["Leanstral-2603", "Leanstral 1.5"]
order: 292
code: labs/166-proof-contract
sourceChecked: 2026-11-08
prerequisites:
  - id: course-test-time-compute
    title: 同一个模型，多想一会儿能换来什么
    link: /zh-cn/course/11-reinforcement/test-time-compute
related: [model-mathstral, model-devstral, paper-leanstral, lab-proof-contract]
sources:
  - title: 初版模型卡
    url: https://huggingface.co/mistralai/Leanstral-2603/blob/410f315f41cdb7e6ed1330dbb5cda88ede250064/README.md
    version: 固定 Leanstral-2603
  - title: Leanstral 1.5 模型卡
    url: https://huggingface.co/mistralai/Leanstral-1.5-119B-A6B/blob/81592da95d94ab0439bfce16df1d55b402e598b6/README.md
    version: 固定 119B-A6B
  - title: Leanstral 技术报告
    url: https://github.com/mistralai/LeanstralSafeVerify/blob/fb9c583eb0ea96426d94625f89b7842c9dc1c313/LeanstralReport.pdf
    version: 作者仓库 2026-07 固定 PDF
---

# Leanstral 怎样交出一份可以核验的证明

票夹原有 $n$ 张票，又放进去两张。有人要求你证明“对所有自然数 $n$，现在有 $n+1$ 张”。只试 $n=0$ 就能发现问题：票夹里明明有两张。若出题人允许反驳，你已经找到了关键的一步。若系统要求必须证明原句，换一句正确的话交上去，依旧没有完成要求。

把这一问交给大模型，它可以用中文指出矛盾。要把回答接入一个数学软件项目，还需要更精确的交付物。Lean 4 是一种可以书写程序、命题与证明的语言。把“对所有”写为 ∀，把“不成立”写为 ¬，再给出每一步如何从前提推出结论。Leanstral 的工作是生成和修改这些文件；哪些声明必须完成、命题能否改动、可以依赖什么公理，则要由题目和核验器确定。[原始模型说明](https://huggingface.co/mistralai/Leanstral-2603/blob/410f315f41cdb7e6ed1330dbb5cda88ede250064/README.md) · [票夹证明实验](/zh-cn/labs/proof-contract)

## 模型如何从报错走到下一行

设想候选只写“已有两张，所以证毕”。Lean 只会看到无法用于当前目标的表达式。代理可以询问语言服务，取得正在证明的目标、已有假设和错误位置；接着修改文件，再尝试编译。如果证明很长，它也可以先写一个较小的辅助引理，证明后再引用。外层程序还要在结束时对照受保护的原题检查提交。仅让候选自己宣布“我证完了”，没有带回这些证据。[原报告第 2 节](https://github.com/mistralai/LeanstralSafeVerify/blob/fb9c583eb0ea96426d94625f89b7842c9dc1c313/LeanstralReport.pdf) · [核验源码](https://github.com/mistralai/LeanstralSafeVerify/blob/fb9c583eb0ea96426d94625f89b7842c9dc1c313/Main.lean)

[Devstral](/zh-cn/models/devstral) 的软件工程代理也会读文件、运行命令。修一个程序错误时，人们通常给出一组输入和期望输出，观察测试是否通过。证明任务可以要求一个对所有自然数成立的声明，允许使用的推理规则和依赖也成为评判的一部分。即便每一步形式推导都成立，仍要回头问：写出来的声明，真的表达了原来想保证的事吗？

## 119B 参数怎样只用到其中一部分

2026 年 3 月的初版与 7 月的 1.5 均提供 Apache 2.0 权重。固定卡片给出约 119B 总参数、每 token 约 6.5B 激活参数，报告用约 6B 的表述。其配置有 36 层、128 个可路由专家、每 token 选 4 个，另有共享专家。可以把一个专家看作有自己权重的一组前馈计算：输入不同，路由器选中的组也可以不同。[三月发布文](https://mistral.ai/news/leanstral/) · [七月发布文](https://mistral.ai/news/leanstral-1-5/) · [1.5 配置](https://huggingface.co/mistralai/Leanstral-1.5-119B-A6B/blob/81592da95d94ab0439bfce16df1d55b402e598b6/params.json)

按常见门控前馈的三块投影粗算，一个路由专家的输入宽 4096、中间宽 2048。下面只计这些矩阵，先算一层一个专家，再分别算全部层存下的路由专家权重和一个 token 在所有层选用的路由专家权重。

~~~python
per_expert = 3 * 4096 * 2048
all_routed = 36 * 128 * per_expert
selected_routed = 36 * 4 * per_expert
print(per_expert, all_routed, selected_routed)
~~~

得到 25,165,824、115,964,116,992 和 3,623,878,656。最后一个数还要加共享专家、注意力和其他实际参与的计算，才接近卡片给的激活口径。存放全部模型时，未选中的专家也要有地方保存。若每个参数一律占两字节，119B 权重这一项约 238 GB；不同精度、缓存、运行时和并发另算。[资源核算](/zh-cn/resources/memory-ledger)

## 为什么“思考了四百万 token”不等于一个窗口装了这么多

一次尝试可以反复追加目标、报错、改动和编译反馈。卡片标注 256k 上下文，推荐工作长度不超过 200k；配置文件中的最大位置数为 1048576。报告在 PutnamBench 上给一次尝试最多 400 万 token，约每积累 20 万上下文会压缩历史，保留任务要求再继续。譬如第一段写好辅助引理，压缩后要能找回引理与原题的关系，否则后面可能花很多 token 证明另一件事。位置上限、同时可见的内容和整段工作的累计预算各有量纲。[模型卡](https://huggingface.co/mistralai/Leanstral-1.5-119B-A6B/blob/81592da95d94ab0439bfce16df1d55b402e598b6/README.md) · [报告图 2](https://github.com/mistralai/LeanstralSafeVerify/blob/fb9c583eb0ea96426d94625f89b7842c9dc1c313/LeanstralReport.pdf)

## 分数背后交了几次卷

初版在 FLTEval 的单次成绩为 21.9%，1.5 为 28.9%。报告表 3 给 1.5 的八次候选覆盖 43.2%。把版本进步与增加采样分开，才能决定资源该投向更好的模型还是更多次搜索。与 [Mathstral 的多数票](/zh-cn/models/mathstral) 对照，若部署现场能运行同一份可信核验器，就有机会在第一份通过时交付；若只有事后评测者能见到完整检查，候选集合的覆盖还不能直接当作交付成绩。[报告带读](/zh-cn/papers/leanstral)

## 自己核对

<details class="check-question"><summary>只在 0、5、100 上试过，能证明对任意自然数都成立吗？</summary>

三次计算只覆盖三个值。全称命题需要适用于任意 n 的推导；反驳一个全称命题则可以给出一个确实不满足条件的值。

</details>

<details class="check-question"><summary>为何不能把 4/128 乘以总参数量，当成每步需要存放的权重？</summary>

4/128 只描述路由专家中的选择。共享专家等部件也会参与，而且后续 token 可能访问别的专家。总权重容量和每步激活量是两个预算。

</details>

<details class="check-question"><summary>一个文件编译成功，题目方还需要核哪几件事？</summary>

例如目标声明是否同名同型、原函数是否符合指定定义、依赖是否含占位或新增公理、本题是否允许反驳。[查看真实编译和核验结果](/zh-cn/labs/proof-contract)

</details>
