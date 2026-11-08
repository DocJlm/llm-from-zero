# Leanstral 的证明究竟通过了哪一道检查

2026-11-08 通读 Mistral 在 LeanstralSafeVerify 仓库保存的 12 页《Leanstral》报告，按原页检查五幅图和三张表。第 11–12 页包含贡献者和书目，引文中的论文不随之计为已读。PDF 首页印的是 2026-07-02 的投稿标记；这里用固定 Git 提交和文件摘要标版本。两版模型卡只核基本架构、输入、上下文、许可和推荐设置。[固定报告](https://github.com/mistralai/LeanstralSafeVerify/blob/fb9c583eb0ea96426d94625f89b7842c9dc1c313/LeanstralReport.pdf) · [版本清单](../manifests/leanstral-20261108.json)

## 从声明和证明读训练方法

| 原页 | 阅读观察 |
| --- | --- |
| 1–2 | 模型在 Mistral Vibe 内编辑文件、调用 shell 和 Lean 语言服务。6.5B 是去重后用于中期训练的 Lean 专用 token 数，模型还有一般代码代理等数据；SFT 中 50% 指可训练 token 来自 Lean 代理轨迹。这两个量既不等于数据集条数，也不同于每 token 激活参数数。 |
| 2–3 | RL 配比为项目 PR 50%、单定理 LeanGym 20%、证明或反驳的多轮题 30%。每个样本用 SFT 模型跑八次，筛低但非零解出率的题。PR 任务从基础提交构建，移除变化的证明或定义体，先用完整原补丁检查任务能否完成。 |
| 3–4 | 多轮环境接受证明或反驳，格式合格可以给部分奖励。完整奖励还要核声明与所用公理。项目环境能加辅助引理、跨文件编辑和查看局部目标。原项目中允许保留的占位声明与本次必须补完的声明分开。长上下文压缩后还保留第一条任务要求。 |
| 4 | CISPO 的权重来自训练策略相对采样策略的概率比，在上限处截断，并停止通过这一权重反传梯度。最终结果给轨迹的模型生成 token 提供信号，提示与工具响应作为条件。一次证明涉及数千个成功动作时，末端奖励本身并不标出哪一步最关键。 |
| 5–6 | miniF2F 在 pass@4、每条轨迹上限 200 万 token 时，验证集 244/244、测试集 242/244。余下两题分别再尝试 1 次和 37 次才完成。PutnamBench 的 587/672 使用 pass@8、每条轨迹 400 万 token；每积累约 20 万上下文允许压缩。图 2 横轴是每次尝试的总预算，纵轴为解出比例，点上标题数。 |
| 6–7 | 图 2 在 20 万、100 万、200 万、400 万处的题数分别为 244、493、573、587。FATE-H/X 的 pass@2 为 78%/27%，pass@8 为 87%/34%。ArXivLean 是另一个 41 题基准，报告 7 题通过。FLTEval 报告 169 个项目任务；表 3 的 Vibe 与 Claude Code 没有共用一个工具环境。 |
| 8–9 | AVL 插入的证明前提含 IsAVL，tick 是形式化成本单位。先给再平衡步骤求上界，再证明插入成本至多 48h+48、树高至多 2 log₂(size+1)，合成的常数是 96 与 48。这个命题不直接给出机器的毫秒数。 |
| 9–10 | Rust 经 Aeneas 翻译为 Lean 后，先对自动写出的性质尝试证明；若失败，再尝试证明否定。57 个成功翻译的仓库中，47 条性质被证伪，11 条指向真实缺陷，再按根因归并为 5 个 bug。其余可能要求了公开接口达不到的状态。图 5 中“没证明出来”与“证出其否定”之间还隔着一次证明。 |
| 10–12 | Zigzag 解码的反例取 u64 最大值，原式先算 value+1 才除二。论文讨论调试与发布构建不同行为，并承认缺少与系统测试、模糊测试和直接询问模型的严谨对照；一次成功构造反例无法给所有方法排序。 |

三月发布文和报告表 3 都将旧版 FLTEval 的 31.0% 记作 pass@8，31.9% 记作 pass@16；七月发布文正文把 31.9% 写成 pass@8。新版表 3 的 pass@1/2/4/8 是 28.9%、34.6%、38.9%、43.2%。PutnamBench 还有另一个差异：图 1 标 Seed-Prover High 为 580 题，表 1 为 581 题。两个出处各自保留。发布文和表中的比较费用均为作者口径，未作本地成本或预算。[三月发布文](https://mistral.ai/news/leanstral/) · [七月发布文](https://mistral.ai/news/leanstral-1-5/) · [原报告图表](https://github.com/mistralai/LeanstralSafeVerify/blob/fb9c583eb0ea96426d94625f89b7842c9dc1c313/LeanstralReport.pdf)

## 复算开源仓库中的一份提交

固定仓库的 flt_sample 有 **162** 个唯一题号、132 个基础提交，预测文件也有同样的 162 个题号。归档报告的 49 个成功、111 个未成功和 2 个环境或执行错误三组题号互斥，其并集正好覆盖题集。保留错误题得到 49/162，约 30.25%；只看已完成判定的 160 题是 30.625%。提交的模型字段只写 sweagent_sample_0。文档把这些文件称为配套样例；162 的样例不能还原论文 169 题所用的轨迹、模型版本或 pass@8。[样例说明](https://github.com/mistralai/FLTEval/blob/dceeaa723cf4bb75adbb6bd890acfd15b6e630bc/docs/dataset_schema.md) · [原始报告](https://github.com/mistralai/FLTEval/blob/dceeaa723cf4bb75adbb6bd890acfd15b6e630bc/evaluation_results/sweagent_sample_0.leanstral_sweagent_sample_0.json) · [按题号复算](leanstral-flteval-20261108.json)

162 题使用 22 个 Lean 版本，按包内版本表均可找到对应检查器提交。必修复列表共 2791 项，其中四题含重复条目，按题内声明名去重为 2781 项；另有 76 题列出合计 267 个须保留的声明。任务数与声明数不能直接相除得到论文的项目修复率。评分器对两类清单分别计算成功比例，空清单取 1，只有两类都满分才把整题记为 resolved。[实际评分代码](https://github.com/mistralai/FLTEval/blob/dceeaa723cf4bb75adbb6bd890acfd15b6e630bc/flteval/harness/grading.py) · [复算程序](leanstral-flteval-check.py)

看第一题，题号中提交散列以 1611de00 开头。它使用 4.20.0-rc5，涉及 Ring.lean 中两个必修复声明，另有一组项目允许的既有依赖。归档补丁不仅有文本变化，还引入投影的 simps 标记；该题落在 resolved_ids 中。这里核到题目、补丁和聚合证据，未运行 FLT 容器。主干检查器的 4.29.1 与该题的历史版本要分别追踪。[题集与启动补丁](https://github.com/mistralai/FLTEval/blob/dceeaa723cf4bb75adbb6bd890acfd15b6e630bc/data/flt_sample/test.jsonl) · [版本对应表](https://github.com/mistralai/FLTEval/blob/dceeaa723cf4bb75adbb6bd890acfd15b6e630bc/flteval/resources/safeverify/manifest.json)

## 在配置中分别找到四种长度和大小

两张固定卡片写 119B 总参数与每 token 激活约 6.5B。报告用约 6B 的表述；配置里有 128 个路由专家、每 token 选 4 个，另配 1 个共享专家。4/128 只是路由专家的选用比例，不能直接乘以全部参数求权重内存。卡片给 256k 上下文能力和不超过 200k 的推荐，配置位置上限为 1048576；论文的 4M 是跨压缩窗口的一次轨迹总 token 预算。这些数字分别回答储存、计算、位置索引和推理预算的问题。[初版卡片](https://huggingface.co/mistralai/Leanstral-2603/blob/410f315f41cdb7e6ed1330dbb5cda88ede250064/README.md) · [1.5 卡片](https://huggingface.co/mistralai/Leanstral-1.5-119B-A6B/blob/81592da95d94ab0439bfce16df1d55b402e598b6/README.md) · [1.5 参数配置](https://huggingface.co/mistralai/Leanstral-1.5-119B-A6B/blob/81592da95d94ab0439bfce16df1d55b402e598b6/params.json)
