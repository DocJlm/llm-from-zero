# On-Policy Distillation：2025 博客与 2026 配方的工程核查

研究日期：2026-09-20。用途：1008 的现代工程补充。本记录不是课程正文、模型复现或训练验收。

## 实际范围与固定身份

已先全文读 `distillation-primary-engineering-entries.md` 和 `distillation-primary-handoff.md`，继承其未读入口状态；没有把其中三篇基础论文再次计入本轮全文阅读。

- [Kevin Lu / Thinking Machines 博客](https://thinkingmachines.ai/blog/on-policy-distillation/)：全文、46 条边注、4 个表、14 幅正文图和封面实际阅读。网页署名日期为 2025-10-27；DOI 尾部的 20251026 不是页面署名日期。当前 HTML SHA256 `97b626270d3bc99b9b0068830d9b39e90a4da351c875803bb12ce8717b5c58a1`，与继承 HTML 逐字节相同。原冻结包没有改动。
- [官方 Model Distillation recipe](https://tinker-docs.thinkingmachines.ai/cookbook/recipes/distillation/)：全文、全部命令和 6 行检查点表阅读；HTML SHA256 `1a3a129f3e94bd8b641b80f7f43e9e2e6f9aa086f24d776d4faab76850674c00`。没有访问表内 Tinker 检查点。
- 官方 cookbook 固定 [commit 1e53aa3d1cdd6389b3290c2574641eccc0503242](https://github.com/thinking-machines-lab/tinker-cookbook/tree/1e53aa3d1cdd6389b3290c2574641eccc0503242)，提交时间 2026-09-18T18:26:46-07:00。10 个文件全文、3 个文件精确片段，共 2,569 行实际阅读。另一个已获取脚本未读，不能计入全文。逐文件范围见 reading-ledger.json。
- [Loss Functions](https://tinker-docs.thinkingmachines.ai/tinker/losses/) 和 [Importance Sampling](https://tinker-docs.thinkingmachines.ai/tinker/losses/importance-sampling/)：两页正文全文阅读。源码旧链接 `/losses` 返回 404，检索找到现路径后固定快照；没有依赖搜索摘要来认定具体损失实现。

图像在原 SVG / PNG 上核查；SVG 用现有 sharp 转为预览，原文件不变。封面、部分示意图的预览字体回退导致文字裁切，已用原 SVG 的 text 标签补核，前几幅也在浏览器查看。科学曲线图的轴、图例和说明实际查看；没有从像素反推成精确实验数据。详见 figure-ledger.md。

## 先分清两个年代

博客 June 2026 更新边注说原教师 Qwen3-32B、学生 Qwen3-8B-Base 已退出 Tinker 产品列表，配方换成 Qwen3.5-9B-Base / Qwen3.5-9B。**原图标题、表格与 2025 实验仍是 Qwen3，替换模型不等于复现了原实验数值。** 本轮没有历史 2025 cookbook commit，也没有检查线上 checkpoint 的模型元数据。

还要保留更细的脚注：博客 reasoning 的 on-policy 实验实际用了效果稍好的 **Qwen3-8B 教师**，但成本对照仍按 **32B 教师 FLOPs** 计算。不要让文章顶部的 32B 叙述覆盖这个限定。

当前配方 README 的 3000 步 SFT 约 65%、200 步 OPD 约 76.7%、以及检查点链接，是当前文档的陈述。文档没有给这些旧链接随模型替换重跑的完整来源身份，本轮也没查询服务。因此不能宣布这些分数已经被本项目核实为 Qwen3.5 的新结果。适合教程的写法是分别介绍“作者 2025 年报告什么”和“当前入口怎样配置”，不把二者拼成同一次实验。

## 学生先写，教师只评它已经写出的 token

本文统一用 q 表示学生、p 表示教师；上游 Python 与官方 API 文档的字母用法不完全相同。令 h_t 是学生已经生成的前缀，a_t 是当次采样的 token：

`k_t = log q_old(a_t | h_t) - log p_teacher(a_t | h_t)`。

这是单样本 log-ratio，可能为负；对固定前缀下 a_t~q_old 求期望才是非负的条件 reverse KL。颜色示意图里的教师概率不等于 k_t，因为后者还需要学生概率。全文实验明确**没有使用 top-k / 全词表 logits 蒸馏**；教师 compute_logprobs 只给已有轨迹中的 token 打分。

固定源码路径：

1. `completers.py` 88–157：向当前学生 sampler 请求生成，保留采样 logprobs、token 和停止原因。
2. `rl/data_processing.py` 95–198：观察 token 记 mask=0，生成 token 记 mask=1；保持追加式多轮轨迹，遇到非前缀上下文改写会拆 datum。输入去末 token，标签去首 token，logprobs / mask 同步去首项。
3. `distillation/train_on_policy.py` 54–130：input 追加最后一个 target 重建完整序列，教师 logprobs `[1:]` 与 shifted targets 对齐。采样 logprobs 和教师值均是已有数值，不连着当前模型自动求导图。
4. 默认 `kl_discount_factor=0`，advantage 为 `-coefficient * k_t`，仅生成位置生效；零环境奖励经组内中心化仍为零，实际信号来自教师。
5. `rl/train.py` 270–367：发送前删掉内部 mask 字段，真正的屏蔽由 advantage=0 表示；官方 IS 损失为 `-sum(exp(log q_theta - log q_old) * advantage)`。它对 token 求和，不是自动按有效 token 或序列均值归一化。
6. 同步训练更新后重建学生 sampling client。`num_substeps` 把同一批数据拆成数个依次优化的子批；不是把每个子批每次更新都重新采样。默认值为 1。

不能泛化为跨 tokenizer 可直接用：教师吃的是学生已编码的 token ID / ModelInput；源码只提示不同 renderer 可修改输入，没有实现通用跨词表对齐、重新分词后的概率映射或兼容性验证。

## stop-gradient、当前反馈和未来反馈不是一回事

在固定前缀下，期望 `E_q[k_t * grad log q_t]` 等于条件 KL 的梯度；对 log q 求导出现的额外常数项在精确条件期望下为零。但有限样本不能把 advantage 当作任意活跃计算图来反传：本配方的 k_t 使用旧采样概率和固定教师值，由 IS 的当前 logprob 提供梯度。独立单样本坐标检查显示，误把 k_t 也连进图会多出一个导数项；没有把该检查误说成“精确期望总会多一倍梯度”。

完整自回归轨迹的 reverse KL 还依赖学生怎样进入后续前缀。在适当可微、固定教师、有限轨迹条件下：

`grad KL(q(sequence)||p(sequence)) = E_q[sum_t grad log q(a_t|h_t) * sum_(u>=t) k_u]`。

博客默认只保留 u=t 项，属于丢掉未来前缀分布贡献的局部估计。作者边注说正折扣未改善其实验表现而选零，这不能改写为“完整轨迹 KL 的精确梯度”。我们的独立两步枚举里，当前项梯度 `+0.0242818741`，未来项 `-0.1584064728`，完整梯度 `-0.1341245987`，与中心差分相符，甚至方向相反。该算例是方法辨析，不是语言模型训练质量实验。

理论上纯生成轨迹的 gamma=1 可保留后续 KL 信用分配；但固定 cookbook 的可选实现还存在下面的 mask 问题。混入工具观察时，折扣按整个 datum 的位置计数，跨 datum 被切断，不应直接讲成按“学生决策步”的完整 return。

## 两个有证据的实现限制

### 非默认 future-KL 分支泄漏到被忽略位置

调用链：`train_on_policy.incorporate_kl_penalty` 103–107 → `rl.metrics.discounted_future_sum_vectorized` 192–211 → `rl.train._remove_mask` 270–274 → `train_step` 338–350 → 官方 IS loss。

设 action mask 为 `[0,1,0,1]`，已 mask 的奖励 `[0,-1,0,-2]`。gamma=0 时优势相同，忽略位置仍为零。gamma=0.5 时 future sum 为 `[-0.75,-1.5,-1,-2]`；原实现没有再乘 mask。服务端只接受 targets/logprobs/advantages，内部 mask 已移除，因而位置 0、2 会产生非零训练项。这既可影响 prompt，也可影响多轮工具观察。

检查是标准库复算和 AST 定位，没有调用真实 Tinker。若以后采用正折扣，应至少在折扣后重新 mask，并明确时间步和拆段策略；本项目没有修改上游。**默认 gamma=0、博客报告的默认配方不因本反例被判失效。** 不推断历史 2025 源码也有同一问题。

### 两个 CLI 的 temperature 配置没有传下去

`recipes/distillation/on_policy_distillation.py` 的 CLI 声明 temperature，154 行开始的 Config 构造未传；`on_policy_multi_teacher.py` 165 行同样遗漏。底层 Config 默认 1.0，所以改这两个 CLI 的 temperature 不会改变实际底层采样温度。Harbor 入口 160 行构造则明确传了 temperature。

这是固定 commit 的静态可证配置问题；默认 1.0 恰好一致。教程可讲清默认协议，不提供一个已知被忽略的改温度命令。不扩张成与本章无关的上游全面审计。

另一个边界：`teacher_kl` 总平均分母是有效 mask 数，没有全零的总分母防护；数据集分项有 `mask_sum>0` 判断。没有证明当前正常采样必然会生成全零 datum，故只列为输入边界，不声称已有线上失败。

## 把 9—30 倍的分母写完整

博客对同一个 400K SFT 起点比较后续方法：OPD 的教师/学生 FLOPs 是 `8.4e19 / 8.2e19`，相加 `1.66e20`。离线 SFT 对照写 `3.4e21 / 1.5e21`；**2M 时约 70% 是外推值**，不是作者实跑到 2M 后的观察。

- 离线数据已给定或可多次摊销：`1.5e21 / 1.66e20 = 9.036`，离线分子不计教师生成，OPD 分母仍计教师评分。
- 连离线教师生成也计：`(3.4e21+1.5e21) / 1.66e20 = 29.518`。
- 博客约 18 倍 GPU 小时另依赖教师并行评分的系统效率；单凭 FLOPs 表不能推出这项实测时间。

表格把 400K 初始化单列，图横轴写 additional compute；2M 行学生成本约为初始化的 4 倍，对应由 400K 再加约 1.6M 的解释。但行标题没有独立写“增量”，引用时要交代这是结合上下文的口径解释。共同起点不在上述节省比率里。本研究另算“把起点也收费”的敏感性：只计共同学生 SFT 是约 3.443 倍，共同教师生成与学生 SFT 都计是约 4.391 倍；这些是我们的预算算术，不是作者新增报告数字。

实际 teacher=8B、cost 假想按32B、短训练 context、不同 batch、数据摊销都会改变成本口径。FLOPs 不是售价，也不是显存。文档当前 LoRA 配方只创建 LoRA training client；博客全参数/不同 rank 的图不能当作此 CLI 同时实现了全参数分支。

150×512=76,800 个 prompt，4 个 rollout/prompt 是 307,200 条序列，不是 77K 条回答。当前 CLI 的默认 groups_per_batch=1024，与 README 命令的 512 又不同。当前 SFT 128×3000=384,000 个最大训练样本，不能因为历史故事写 400K 就强行改成完全同一预算。

## 小模型、遗忘与 LoRA 的证据边界

reasoning 图里 rank32 与 full 的 AIME 差距由 SFT 后约 13 **个百分点**缩至 OPD 后约 6 个百分点；不是模型大小少了多少、相对误差缩了多少，也不是 LoRA 总能达到全参数。

personalization 使用私有公司文档和私有内部 QA。旧 Qwen3-8B 的 QA/IF 是18/85，70%文档混合后36/79，追加蒸馏后41/83；两项在该对照中改善，但 IF 仍低2个百分点。不能写“所有旧能力都保持”或“新知识没有任何损失”。当前开源配方没有私有文档数据/完整 QA，不能声称可独立复现全部遗忘结果。

原文把 RL 辨识成 sparse feedback 是它所比较的结果奖励设置；过程奖励 RL 并不都稀疏。把“策略支持集”讲给新手时，也要区分有限 softmax 的严格非零概率与在实际采样预算内几乎遇不到。关于 RL 只教行为、语义策略搜索、每条轨迹信息量的讨论，是作者解释框架，不是普遍限制或证明。

自蒸馏加速 50—100 倍的起点是已花钱得到 RL 教师，再回到相同 Qwen3-8B-Base 初始化学习该教师；教师 RL rank128 约70步，蒸馏低于10步达到其约29%的AIME表现。50—100 倍还依赖更短 context 和更小 batch，**不包含造出教师的 RL 费用**，不是仅用70/10相除。

单 prompt 实验 20×256=5120 条 rollout，图的低 KL 是训练 KL；不能推断只需一个数学题就能从零学会完整数学。自采样 SFT 的有限批次导致漂移是作者提出的解释：静态样本最初来自旧模型，参数更新后即变成 off-policy。其图不证明 on-policy 在任意优化器、容量、温度和学习率下保证收敛或无遗忘。

## 当前可公开配方的范围

- SFT 从 OpenThoughts3 的 conversation 构造 assistant-only 监督；没有固定 HF dataset revision，当前流式 recipe 没有验证集/自动 AIME evaluator。监督训练框架其余实现未全文审计。
- OPD 用 DeepMath 的 question 或 Tulu3 第一条 user prompt；PromptOnlyEnv 的格式/正确性奖励为零，不依赖标准答案。prompt 超过1024学生token会取前段并 decode；不是自动保留原题完整语义。
- multi-teacher 是不同 dataset batch 各配一个教师再拼接，不是同一 token 的多个教师分布平均。CompositeDataset 取最短数据集长度；没有无限循环较短集的策略。
- Harbor 已读其 distillation 包装两个文件：零环境奖励、多轮任务、当前教师/学生 Kimi-K2.6 命令。未阅读完整 sandbox/Harbor 后端，没有创建沙盒，没有下载任务。默认 gamma=0 时生成位置 mask 链条成立；不把可选分支误说成已通过工具环境验收。
- 教师 logprob 不是外部真实性验证器；教师也可能相信错误内容。reverse KL 的约束不等于证明无 reward hacking。

## 下一步入口及未做事项

[SDFT recipe](https://tinker-docs.thinkingmachines.ai/cookbook/recipes/sdft/) 保留为下一批入口，本轮没有通读 SDFT 论文、下载其代码或把它的结论加入已核材料。该入口身份来自先前 engineering-entries，不伪称当前新读全文。

本轮只运行标准库算术/AST检查16项，获取静态网页/代码与转换图像；没有执行 Tinker/API/付费、远程训练、模型下载、tokenizer下载、上游训练脚本、真实生成、GPU/显存测量。原博客数字全部是引用结果，不是本项目测量。
