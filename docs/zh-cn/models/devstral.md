---
id: model-devstral
title: Devstral 怎样在一个代码库里修错
description: 跟着一个合并数据失败的例子，读懂代码代理的工具、训练轨迹、两代模型配置和公开修复成绩。
kind: model
part: Mistral与小模型
family: Devstral
versions: ["Small 2505", "Small 2507", "Medium 2507", "Devstral 2", "Devstral Small 2"]
order: 289
code: labs/165-repair-submissions
sourceChecked: 2026-11-08
prerequisites:
  - id: course-agent-control-loop
    title: 多走几步以后，怎样让过程停得下来
    link: /zh-cn/course/15-applications/agent-control-loop
related: [model-codestral, paper-devstral-agents, lab-repair-submissions]
sources:
  - title: Devstral 技术报告
    url: https://arxiv.org/pdf/2509.25193v1
    version: v1，2025-08-08
  - title: Devstral Small 2507
    url: https://huggingface.co/mistralai/Devstral-Small-2507/blob/bd165ab26cebbcc2eea2c4ecbfc07f3ac42b3c39/README.md
    version: 固定模型卡
  - title: Devstral 2 与 Small 2
    url: https://mistral.ai/news/devstral-2-vibe-cli/
    version: 2025-12-09 发布说明
---

# Devstral 怎样在一个代码库里修错

把两份数据表沿时间轴接起来。第一份有第 1、2、3 天，第二份有第 4 到 7 天，两份的测量点都按 A、C、B 排列。你希望保留这三个测量点的顺序，得到一份七天的数据。程序却抱怨测量点没有排好序。给编辑器一个光标，它连该改哪个文件都还不知道。只给开发者这份报错，开发者却可以先复现，再沿着报错找到检查条件。

这是数据处理库 xarray 一道真实修复题的简化表述。原题在 x 维上拼接，y 坐标相同且不单调。小版 Devstral 2 提交的补丁只改了一行，把“检查合并结果的所有维”改为“检查参与拼接的维”。对参与拼接的维，原来的次序检查仍然有效。[原题集](https://huggingface.co/datasets/princeton-nlp/SWE-bench_Verified/tree/c104f840cc67f8b6eec6f759ebc8b2693d585d4a) · [实际补丁](https://swe-bench-submissions.s3.amazonaws.com/bash-only/20251209_mini-v1.17.2_devstral-small-2512/logs/pydata__xarray-3151/patch.diff)

## 模型怎样获得下一条线索

第一次调用可以只返回“搜索这条错误消息”的工具请求。外层程序执行搜索，把文件名和匹配行送回来。下一次调用据此读取上下文，再提出修改。文件变化后，外层程序还可以运行测试，把成功、报错或超时写入历史。**代码代理**由做决定的模型、执行动作的工具以及决定何时再调用模型的程序共同构成。工具名、参数写法、能看到的输出和步数预算，都会改变下一步可用的信息。[代理控制循环](/zh-cn/course/15-applications/agent-control-loop)

回到 xarray。十二月 mini-SWE-agent 的这份小版记录显示 42 次 API 调用，以 Submitted 结束。新边界测试和 66 项原有检查都过了。大版在同一题的记录显示 250 次调用后触及限制，交付文件长零字节；66 项原有检查仍然通过，新边界检查失败。如果只查看“补丁应用成功”这一栏，两份报告都会显示真。要判断用户的报错有没有消失，还得看哪一条测试原先失败、这次是否通过。[小版逐测结果](https://swe-bench-submissions.s3.amazonaws.com/bash-only/20251209_mini-v1.17.2_devstral-small-2512/logs/pydata__xarray-3151/report.json) · [大版逐测结果](https://swe-bench-submissions.s3.amazonaws.com/bash-only/20251209_mini-v1.17.2_devstral-2512/logs/pydata__xarray-3151/report.json)

## 从文本模型到会调用工具的模型

2025 年 5 月的 Devstral Small 有约 240 亿参数。模型卡说明微调从 Mistral Small 3.1 出发，移除了视觉编码器。作者在软件工程环境中收集操作轨迹，让模型看到一串相连的决定、动作与观察；最终改动的测试结果参与训练数据筛选。七月的 Small 1.1 保留了 24B 架构，改变了轨迹的生成与筛选，还引入了使用不同提示和工具表示的模拟环境。这样，模型可以接触 XML 和原生函数调用等不同写法。七月同期还有 Medium，发布方给出 API 型号和 61.6% 的 SWE-bench Verified 成绩，未公布可据此复建的完整架构。[五月模型卡](https://huggingface.co/mistralai/Devstral-Small-2505/blob/c2a9d81a2989af566682b4cecc828c84556076c5/README.md) · [七月发布说明](https://mistral.ai/news/devstral-2507/) · [训练过程带读](/zh-cn/papers/devstral-agents)

十二月的 Devstral 2 为 123B 稠密模型，88 层，96 个查询头和 8 个键值头，采用修改版 MIT 许可。Small 2 为 24B，40 层文本主干，另有视觉编码器和投影层，可以接收图像，采用 Apache 2.0 许可。如果一个界面截图里包含文字，传入模型的图像特征、上下文预算和最终提交的代码仍是三件需要分别检查的事。[十二月发布说明](https://mistral.ai/news/devstral-2-vibe-cli/) · [大版配置](https://huggingface.co/mistralai/Devstral-2-123B-Instruct-2512/blob/1613bf01adb5e1c6fdc196b46e6b173eae75eb4a/config.json) · [小版配置](https://huggingface.co/mistralai/Devstral-Small-2-24B-Instruct-2512/blob/55c5b41e98c2dbd21b0c8afffc540dcfc9eb5128/config.json)

## 为什么能装下权重还要算上下文

软件工程代理会不断追加文件片段和工具结果。假定为一条序列分配 262144 个位置，键和值都以 2 字节元素保存，8 个键值头，每头宽 128。每层仅这一项就需 1 GiB。可以用下面四行重算。

~~~python
positions, kv_heads, head_width = 262144, 8, 128
per_layer = positions * 2 * kv_heads * head_width * 2
print(per_layer // 2**30)
print(40 * per_layer // 2**30, 88 * per_layer // 2**30)
~~~

输出为 1，以及 40 和 88。它们是给定条件下的 KV 缓存估算，单位为 GiB。实际占用还取决于当前长度、同时工作的序列数、分页、缓存精度及权重等。Small 2 模型卡给出 256k 上下文，其固定文本配置的位置上限却写 393216。后一个数值可以用于检查配置边界；要说明该长度下仍能找对文件和修好问题，需要相应长度的任务结果。[小版配置](https://huggingface.co/mistralai/Devstral-Small-2-24B-Instruct-2512/blob/55c5b41e98c2dbd21b0c8afffc540dcfc9eb5128/config.json) · [资源核算](/zh-cn/resources/memory-ledger)

## 同一个版本为什么会看到两个分数

七月 Small 的模型卡在 OpenHands 环境下报 53.6%。另一次公开 SWE-agent 提交给出 500 题中 190 题通过，即 38.0%。十二月发布方给大、小版报 72.2% 和 68.0%；固定的 mini-SWE-agent 1.17.2 提交则分别通过 269 和 282 题。每个数都应连同模型、工具环境、预算和题集一起读取。即使核到了同一批题，在没有固定其他条件的对照实验时，也无法从差值算出某种工具单独贡献了多少。[七月模型卡](https://huggingface.co/mistralai/Devstral-Small-2507/blob/bd165ab26cebbcc2eea2c4ecbfc07f3ac42b3c39/README.md) · [各份提交](https://github.com/SWE-bench/experiments/tree/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified) · [十二月发布说明](https://mistral.ai/news/devstral-2-vibe-cli/)

[Claude 的四份公开提交](./claude-repairs#denominator)也能做这种核对。试试把同一批 11 个题号分别按失败处理和从分母中删去，比一比哪种做法能重现公告数字。

## 动手核对

<details class="check-question"><summary>原有 66 个测试都通过，为什么还要保留那条新测试？</summary>

原有测试在错误程序上也能通过。新测试构造了不参与拼接、顺序不单调的坐标，能区分本题的原始行为与预期行为。

</details>

<details class="check-question"><summary>固定长度和缓存精度，只把层数从 40 换成 88，KV 缓存如何变化？</summary>

按 88/40 放大到 2.2 倍。上例从 40 GiB 增至 88 GiB。权重、视觉输入和其他运行时开销要另外算。

</details>

<details class="check-question"><summary>为什么把 Codestral 的光标补全成绩填进修复率这一栏会出错？</summary>

补全题给定缺口和上下文；软件工程题还要求定位文件、提出改动并通过题目测试。两种任务的输入、允许动作及计分单位都不同。[代码补全专题](/zh-cn/models/codestral)

</details>

在[补丁交付实验](/zh-cn/labs/repair-submissions)里，可以把已经通过测试的补丁留在历史记录中，看另一份补丁怎样被交出去。


把代码仓库换成 Lean 证明项目后，源文件能编译只是第一步。[Leanstral 怎样交出一份可以核验的证明](/zh-cn/models/leanstral)继续追踪题目的声明和提交时允许的公理。
