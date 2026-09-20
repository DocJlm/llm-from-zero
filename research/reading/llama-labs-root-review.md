# Llama 实验与论文稿的主代理复核

日期：2026-09-20。本次记录正文、代码与已有检查证据的复核范围，不把这些阅读写成重新训练模型或重新运行全部测试。

## 实际读到哪里

全文阅读以下四篇稿件，包括练习解答：

- `research/reading/llama-drafts/papers/llama-2.md`
- `research/reading/llama-drafts/papers/code-llama.md`
- `research/reading/llama-drafts/llama-supervision.md`
- `research/reading/llama-drafts/llama-routing.md`

全文阅读 Lab 45、46 的 `README.md`、`mechanisms.py`、`oracles.py`、`checks.py`、`run_lab.py`，以及 `llama-resume-parameter-review.md`、`llama-resume-drafts-validation-v3/validation.json`、`llama-resume-repair-validation/validation.json`。固定来源清单在上一批已核对文件 SHA；本轮没有把所有上游论文再次通读一遍。

## 监督与偏好：代码和文字是否在说同一个目标

Lab 45 的对话原位置 4、5、9、10 对应移位后的 3、4、8、9；第二段贡献两个助手目标，共六个有效位置。`masked_nll` 用有效 token 的平均，不把 padding 带进分母。前缀均值网络用共享 Embedding，因此被遮去的用户位置没有直接 logits 梯度，用户词仍能沿后续回答的计算图收到梯度。此处与逐位置独立参数表有实质差别。

`ghost_attention_example()` 已分别存储合成生成、训练和推理三个阶段。训练第二轮不再重复指令，原目标位置 10、11 是最后回答及结束词；文中没有把手写符号序列当成已学会长对话指令的证据。

奖励损失为 `softplus(margin - gap)`，导数方向和论文稿一致。偏好实验固定 reference，额外 NLL 明确只覆盖本例的一个正文词。三项共享标量 logits 的反例同时检查绝对概率与相对偏好，正文没有把一个目标改善写成所有指标改善。

原检查已有标准库前向 oracle、有限差分、未来扰动、有效分母、一次真实更新、格式扰动和 reference 梯度检查。修补交接报告 21 项通过，算法未改；本轮代码阅读未发现需要重复运行同组测试的问题。

## 路由与缓存：计数口径和实现范围

Lab 46 将 sigmoid 门乘到专家输入，两条投影随后相乘，因此一般不能把门移到输出。无 bias 时未选专家零输入贡献为零；加输出 bias 的反例正确说明等价性依赖条件。保留选中分数的可微路径，top-k 相等项使用明确的实验约定，不借参考推理实现推定完整训练方案。

同块、滑窗与全局 mask 均基于绝对位置。分段计算只用已出现的键；完整前缀、分段、逐 token 的一致性与独立标量 oracle 都有检查。`cached_attention` 没有做块缓存驱逐，所以理想保留量被写为条件上界。原参考全长预分配、单层展开暂存、float64 实际元素和 2-byte 条件预算也分别说明。

参数账统计独立具名矩阵的逻辑元素。共享 `.25*x` 没有可学习参数；router 的 `dE` 不遗漏。42/18 与 48/18 的反例表明，每 token 使用集合大小相同，驻留权重数仍可不同。它不是共享 storage 去重器、FLOPs 分析器或峰值测量器。独立审校补了 d≠h、非连续张量、批量复用和混合 dtype 的计数检查，这些检查与前向支持混合 dtype 是两件事。

修补报告的 25 项检查、跨目录完整输出一致、拒绝覆盖与旧结果不变均有保存记录。本轮未修改实验算法或参考结果。

## 论文正文与接入要求

Llama 2 稿将 SFT、奖励模型、拒绝采样、PPO 和 GAtt 分开；PPO 最大化目标与最小化损失符号、old/reference 分工、margin 消融和人工评测分母均有解释。Code Llama 稿区分基础训练账、代码继续训练、各尺寸 LCFT 例外、FIM 字符边界和评测采样协议；70B 正文与图中 token 标注的差异保留为资料疑点。

四稿当前内容可进入网站接入检查。正式论文页需要补齐 `originalTitle`、`originalUrl`；这是元数据补全，不改变原稿技术结论。PPO、SFT、参数账等长公式仍须在手机宽度下实际检查，再决定是否换行。跨页引用与全站构建尚未包含在本记录的结论里。
