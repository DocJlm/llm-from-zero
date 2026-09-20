# DPO 官方实现：固定源码逐文件阅读

实际阅读者 `/root/read_foundations`，2026-09-20。固定仓库 `eric-mitchell/direct-preference-optimization`，commit **`f8b8c0f49dc92a430bae41585f9d467d3618fe2f`**，以 `git ls-remote ... HEAD` 解析。原文件位于 `.references/preference-primary/direct-preference-optimization/`；SHA 见 `research/manifests/preference-primary-code.json`。

本次完整读了选定 13 文件，不是全仓库通读；未下载模型、数据集或安装 requirements，也没有执行训练器。下面对执行结果的叙述是静态代码行为分析，只有独立研究算术脚本的输出属于本次运行。

## 实际读过的文件及范围

| 文件 | 已读行号 | 对后续教学最有用的内容 |
|---|---:|---|
| README.md | 1–136 | SFT→DPO 命令、批量定义、模型/数据/训练器扩展及当前新增变体 |
| LICENSE | 全文 201 行 | Apache-2.0 源码许可；不推导论文、数据或模型许可 |
| requirements.txt | 1–11 | 原环境 torch2.0.1、transformers4.29.2、datasets2.12、numpy1.24.3 等 |
| train.py | 1–118 | 构建 policy/reference，关 Dropout，载入同一 SFT 权重，再选择 trainer |
| trainers.py | 1–545 | 原损失、移位标签、序列 sum、pair mean、优化/评估/保存和三种 trainer |
| preference_datasets.py | 1–386 | 三个数据加载器、prompt 格式、EOS、截断、mask、迭代与剩余 batch |
| utils.py | 1–175 | 切 batch、关 Dropout、分布式和局部随机状态保护 |
| config/config.yaml | 1–97 | 学习率、有效 batch、长度、warmup、评估计数与默认组合 |
| config/loss/dpo.yaml | 1–14 | beta 必填、label smoothing=0、reference_free=false |
| config/loss/sft.yaml | 1 | SFT 名称 |
| config/model/blank_model.yaml | 1–22 | policy float32、reference float16、FSDP 混精默认空 |
| config/model/pythia28.yaml | 1–8 | EleutherAI/pythia-2.8b 与 GPTNeoXLayer |
| config/model/pythia69.yaml | 1–8 | EleutherAI/pythia-6.9b 与同类 block |

## 损失到底怎样取平均

`trainers.py:45–87` 的 `preference_loss` 接收四个 `(B,)` 张量：policy/reference 的 chosen/rejected 序列 log probability。`70–76` 先算策略 log odds 减参考 log odds；`82` 用稳定的 `logsigmoid`。label_smoothing=0 才回到原论文 DPO：`−logσ(βh)`，其中 `h=(logπ_w−logπ_l)−(logq_w−logq_l)`。函数返回 `(B,)` 逐对损失。

`90–115` 的 `_get_batch_logps` 输入 logits `(B,T,V)` 和 labels `(B,T)`，先 `labels[:,1:]`、`logits[:,:-1,:]`。-100 位置暂换成索引 0 供 gather，但结果乘 mask 后不计入。`112–115` 同时支持 sum 和 mean；**DPO 实际调用 `216–217` 明确 `average_log_prob=False`**。SFT 实际调用 `259–262` 也是先每序列 sum。`270` 最后对序列/偏好对做 mean。因此既不是所有 token 总和除所有 token 数，也不是 chosen/rejected 各按长度平均。

“把 sum 改成 mean 比较公平”会改变目标。完整回答的概率是条件 token 概率之积，对数是和；长度平均是另一个评分规则，不能沿用同一 BT/KL 重参数化证明而不解释修改。

`_get_batch_logps` 没有空有效标签检查：sum 模式会给 0、无该序列 token 梯度，mean 模式会 0/0。后续原创教学代码应明确拒绝空回答目标，而不是掩盖为正常完成。

`118–142` 把 chosen 与 rejected 沿 batch 轴拼为 `2B`，在一次前向中算完。它们的 prompt 内容重复，不代表对 prompt 本身进行监督；也不是把两回答沿时间轴连接。第二层补齐 input token 用 0，但对应 attention_mask=0、label=-100，不能误把填充 ID 0 当有效 token。

## reference 与隐式奖励

`train.py:83–92` 分别创建 policy/reference 并禁用 `nn.Dropout`；`96–103` 若有 archive，把同一 SFT state 装进两者。reference 并非通过 `requires_grad_(False)` 全局冻结，而是在 `trainers.py:231–232` 的 `torch.no_grad()` 中前向，且优化器 `276` 只接 policy 参数；`284` reference.eval。不能把 eval 与无梯度混成同一件事。

隐式奖励在 `84–85` detach，仅用于日志；偏好损失直接由 policy log probabilities 计算。`244` 的 reward accuracy 只是当前 margin 是否为正，平局按 false；不是人工满意度、回答事实正确率或外部奖励模型准确率。初始化 policy/reference 相同且同精度时 margin=0，不表示生成毫无能力。

两个需要在教程中纠正的注释边界：

- `60` 写 beta→0 “ignore reference”；固定 log probabilities 下 beta→0 实际让 loss→log2、policy 梯度→0，**不是**变成 reference-free 的有力训练。将参考 log odds 显式设 0 是 `73–74` 的另一开关；不能把这两个操作等同。最优分布公式中 β→0 的极限与固定 θ 训练梯度的极限也不是一回事。
- reference_free 只将 loss 的 `ref_logratios` 置 0；`84–85` 日志仍减传入 reference，因此该模式的记录 reward margin 未必与实际训练 margin 一致。所谓“所有回答等概率”的 reference 可以作为有限候选集合的形式解释；在无限长回答全集上不能无条件声称存在均匀概率分布。

## prompt、EOS 与切分边界

`preference_datasets.py:214–277` 将 prompt/chosen/rejected **分别** tokenize，`add_special_tokens=False`；先断言输入中没有 EOS，再为两个回答追加 EOS（233–237）。这和某些 tokenizer 对整段 `prompt+response` 一次编码不总相同，尤其空格/合并跨边界。当前阅读未下载真实 tokenizer，不能声称每种 tokenizer 均得到同样 ID。

若 prompt+较长回答超 max_length，先把 prompt 留到 max_prompt_length：HH 留尾（319），其他数据留头。仍超长则将回答截到 `max_length−max_prompt_length`（251–253），即使实际 prompt 更短也仍用这个固定上限；因此可能未用尽长度预算。EOS 先追加后截断，长回答的 EOS **可能被截掉**，不是每条训练序列一定监督 EOS。

`258–261` 把 prompt 标签设 -100，回答标签保留。移位后，prompt 最后一个位置的 logits 预测回答第一个 token，它应有损失；prompt 之前的预测位置忽略。失去被偏好理由的截断回答仍沿用原标签，代码没有验证原偏好在截断后仍成立。`265–269` 为日志保留原始字符串，未改成截断后文本，不能仅看显示字符串推断实际输入长度。

collate `180–211` 对生成用 prompt 左填充、对完整 chosen/rejected 右填充；labels=-100，attention mask=0，token ID 用 tokenizer.pad_token_id。如果 tokenizer 无 pad，trainer `161–162` 令它等于 EOS；padding 的语义仍由 mask 区分，不能把所有 EOS 都删掉。

## 数据加载不是一种无条件的“人类偏好真值”

所读文件没有 TL;DR/IMDb loader，只有 HH、SHP、SE（163–177）。源码包因而不是论文所有实验的一键复现。数据调用没有固定 revision，原数据的精确版本、去重与标签质量需另外核对；本任务没有拉取这些数据。

- HH `14–19,120–160` 找 chosen 最后一个 `\n\nAssistant:`，据同一长度切 rejected；未断言两个 prompt 字符串相同。多轮历史作为 prompt，最后回答作标签。相同 prompt 累积多个 pair，但 SFT target 被最后见到的 chosen 覆盖；它不是自动对所有 chosen 各训练一次。
- SHP `85–117` 仅保留 score ratio≥2，用 dataset.labels 定 chosen；相同 prompt 累积回答，SFT 取最高分。分数除法假设分母非零，未给通用零分保护；没有亲读数据卡不能宣称数据违反该假设。
- StackExchange `46–83` 对问题 shuffle(seed42)，1% 作 test，其余 train；每个问题的所有回答成对，较高 pm_score 胜。分数相等仍按 else 选后一个作为 preferred，没有 tie 分支。它是投票代理标签，不能和人工针对当前任务的逐对标注不加区别。
- HTML helper `22–43` 并不是通用“无损去标签”：p 只收直接 NavigableString 子节点，嵌套强调/链接可能丢字，未处理的标签也忽略。后续教材若做资料清洗应显示此边界，不复制为通用清洗器。
- `374–386` 的 spaces helper 未被本文件主流程调用，循环省略末尾两位置且变长中迭代，不构成严格忽略空格等价检查。

## batch、随机性和更新计数

iterator `280–371` 先按 prompt 打乱，再按每个 prompt 的 pairs 原顺序展开；pair 数多的 prompt 对总目标权重更大。seed 的局部状态保护只包含 Python/NumPy（utils156–175），不是完整训练 checkpoint。

`337–367` 只 yield 恰好 batch_size 的整批，每个 epoch 最后不足批丢弃。`n_examples` 在 yield 后检查，因此可向上跑到一个整批；若只有 n_examples、每个 epoch 样本总数小于 batch_size，则没有 yield，也达不到退出检查，这不是面向任意小数据的稳健 iterator。train/eval 的 seed 未从 config 显式传入，保留 iterator 默认 0；trainer 在优化前设 config.seed 不等于把数据局部种子也变了。

`utils:64–71` 用整数下取整切 batch；若长度不能整除累计份数或设备数，尾部静默丢掉。`trainers:360–364` 对每份 pair mean 除 gradient_accumulation_steps，只有相同有效 pair 数、没有丢样本等条件下才对应全局 pair mean。该公式不能直接用于 3+1 的不等微批而仍平均两批均值。教学应按 pair 数加权，和语言模型 token 数分母区分。

`example_counter` 每个更新加 config.batch_size；`eval_every` 判断的是**已计训练 examples**（292、380），不是 optimizer steps。`train.py:59–62` 会向下取 batch 的倍数，但未防 eval_every<batch 导致变成 0；不要照抄为通用配置验证。

warmup `277` 是 `min(1,(step+1)/(warmup_steps+1))`，optimizer.step 后 scheduler.step；它有初始非零 LR，不是第 150 次之前都不更新。没有衰减、选择最佳或 nonfinite 回滚保证。

评估生成（182–208、311–329）会调用 policy/reference 的随机采样，影响全局 Torch RNG，没有独立生成器或状态恢复。DPO 训练 loss 不需要 rollout 与“这个程序完全不生成任何样本”不是同一陈述。

## 精度、保存与配置差异

policy/model 运算精度由加载配置决定，但 `216`、`259` 将 logits 转 float32 后算 log_softmax。这是对累积稳定性的选择，不能称整个模型都以 float32 运行。原 requirements 是 2023 依赖组合；没有在当前环境安装或声称可即插即用。BasicTrainer 仍用 GPU rank 移动批量，train.py 导入 Unix `resource`、FSDP 用 NCCL/CUDA，因此不是直接面向 Windows CPU 的教学习题入口。

Basic/FSDP 保存 policy、optimizer、scheduler，step_idx 实际是 example_counter（401–427、497–520）；不含 RNG、iterator 排列/游标。入口 archive 只恢复模型权重，两模型同装，不恢复 optimizer/scheduler/count。TensorParallelTrainer.save（538–544）只存 policy。不能把 README 的“all model/optimizer/etc state”当成三种 trainer 都实现了精确断点续训。

仓库默认 config/config.yaml 的 LR=5e−7、batch4，论文附录默认 LR=1e−6、batch64；两者属于不同层的陈述。README L50 说有效 batch64，L52 命令 batch32/accum2；按源码它是有效32，accum2不使原 batch 再翻倍。README L44 用 `model.block` 而实际配置/FSDP 需要 `model.block_name`。

本次追查两处固定源码缺口：

- README 提及 `loss=ipo`，固定 SHA 的 `config/loss/ipo.yaml` HTTP404。源码中有 IPO loss 分支，不能因此声称原命令无需补配置可直接运行。
- config/config.yaml 默认 `model: blank_model_fp32`，固定 SHA 对应 `config/model/blank_model_fp32.yaml` HTTP404；仓库提供并已读的是 `blank_model.yaml`。追查结果另存 `preference-primary-extra-config.json`，未改原文件。

README 新增的 conservative DPO/IPO 不属于原 DPO v3 证明。本次只读实现分支：IPO 在 beta=0 有 `1/(2β)`，不能套 README “non-negative” 不检查零值；没有阅读全文 IPO/CDPO 论文，不能声称验证其全部目标定义。

## 许可与后续制作建议

LICENSE 是完整 Apache-2.0 含再分发条件/附录模板；此身份仅用于所获仓库代码，不能由此推断论文或 HH/SHP/SE 的许可。本批原创算术不复制 trainer 代码，不发布上游快照；若后续 Lab 摘取源码需随摘取内容保留许可和修改说明。

后续一章应把 `x、y_w、y_l、π、q、β` 与张量形状连起来，展示 chosen 第一个 token 的移位位置、EOS 与 padding 区别，然后由 3 个候选回答手算隐式奖励差。实验最少覆盖原梯度差分、sum/mean 反例、绝对 chosen 下降、冻结 reference、不等 pair 微批权重、空标签拒绝；不需要大模型或把此研究扩成真实 PPO/DPO 性能竞赛。
