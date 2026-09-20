# Lab54：让小模型练习回答

从 Lab30 的 step60 权重开始，给同一批对话设置两种标签，实际训练一个 47,296 参数的字符模型。`full_sequence` 学全部真实下一个 token；`assistant_only` 学各轮回答和各自的 EOT。两支输入、顺序、初始权重和更新次数相同，监督 token 数不同。

固定运行已经完成。两支都运行240步，共同助手验证 NLL 选中 full 的100步和 assistant 的40步。最终新测试集的原字符串完全匹配都是0/12。完整输出包括错误文本、协议标记和空回答，都在 `outputs/comparison-v2/report.json`，没有通过过滤或改采样隐藏。

## 环境与准备

在完整项目根目录操作；需要同仓库的 Lab28、Lab30 源码和 Lab30 已保存的小权重，不下载外部大模型。本次固定环境为Python3.12.10、PyTorch2.8.0+cpu；安装命令为：

```text
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r labs/54-small-sft/requirements.txt --index-url https://download.pytorch.org/whl/cpu
```

Linux/macOS 使用 `.venv/bin/python`。CPU 单线程、float64、确定性算法、无 dropout；精确恢复检查要求相同软件环境。其他硬件或库版本的速度和逐位数值不能由本次结果推出。

`config.json` 是运行前批准的固定设置。数据和词表逐字节复制已冻结设计，`data/dialogues.json` 内的 `design_only_not_trained` 是原始制定时间的历史元数据；实际执行状态见输出报告。保留该字段是为了验证数据没有看结果后被替换。

## 从新阶段开始，与恢复已有阶段分开

底座是 `labs/30-first-lm-training/outputs/formal-20260920/best-for-generation.pt`，SHA256：

```text
9cfc1e6f51795a71918c2497872f1869aacd9c8bf11d04907860c315b2b7429b
```

这个文件只有 Lab30 选中权重，不包含旧优化器和数据游标。Lab54 重新创建 AdamW；它是新的 SFT 阶段，不叫“恢复 Lab30 的第61步”。

旧283行词表完整保留，追加 USER283、ASSISTANT284、EOT285，以及仅从训练消息取得的39个新字符。总词表325，输入和输出表各追加42行，独立生成器 seed54017，先抽输入表再抽输出表，float32 正态标准差0.1后转float64。旧权重和位置表原样复制。旧ID输入的旧 logit 最大检查差6.66e-16；完整 softmax 还包括新增42类，所以原类概率会下降。

两支共享同一扩表起点：2层、宽32、4头、FFN128、context32、输入输出表不绑定。新增2,688参数。模型、梯度和两个 Adam 矩各按完整 float64 数组计算共1,513,472字节；这是四份数组的算术和，不是进程峰值内存，也不含激活、日志、检查点副本或运行库。

## 数据、标签与生成边界

40条原创对话按20个知识组划分，每组一条单轮和一条双轮，同组不跨划分。训练/验证/新测试分别24/8/8条，回答轮数36/12/12。它们只用于检查小模型训练流程，没有覆盖通用聊天能力。

```text
[BOS, USER, 用户内容, EOT, ASSISTANT, 回答内容, EOT, ...]
inputs = full_ids[:-1]
targets = full_labels[1:]
```

只 shift 一次。full 标签覆盖除BOS外全部真实目标；assistant 标签覆盖两轮所有助手正文和每段助手EOT。用户EOT和角色头不计入 assistant loss。模型仍能通过因果注意力看到前文。

一行一条对话，无 packing；只在右侧补输入PAD0、目标-100。完整序列最多33项，预测输入最多32项；超长整条拒绝，不自动裁剪、不扩位置表。空消息、空目标、非法角色、嵌入协议字符串、跨划分组和左PAD都拒绝。

被忽略的 **logit位置** 对 loss 的直接梯度为零；在本实验因果/右补齐条件下，尾部PAD **输入位置** 不影响真实目标。输出头的 **PAD类别行** 仍参加325类 softmax，梯度可以非零；不能把这三件事混在一起。

每轮用参考前文构造 prompt：第二轮含第一轮的参考答案，未评估自由滚动的两轮成功率。原始325类贪心，不过滤协议类；仅EOT停止，旧EOS作为错误输出保留。prompt长P时最多生成 `min(12,33-P)` 项，最后允许32项预测第33项，随后不能再前向。所有参考答案加EOT都在自己的长度预算内。

验证答案正文覆盖44/50个字符位置，新测试26/33。完整可表示的答案分别7/12和6/12，因此原字符串EM的词表上限是58.33%和50%。UNK映射后的token匹配另列，只是有损表示诊断，不当作回答正确。原文EM还要求正常EOT结束、无非法协议/UNK，并严格匹配原始字符串。

## 固定训练与一次测试阶段

两支各240步，batch4，24条训练对话每轮6步，共40轮。shuffle seed54101、全局seed20260954。AdamW学习率0.001、betas(0.9,0.95)、epsilon1e-8、weight_decay0.01、foreach=False；全部参数一组，梯度范数裁剪1，无调度或累积。

每遍输入及full目标526项，assistant目标165项。各支输入呈现21,040次；full计分21,040次，assistant计分6,600次。共同验证指标始终只在助手正文与EOT上计算，按目标总数加权，不能拿两种训练目标的日志直接比大小。

使用新目录运行，已存在即拒绝。以下命令不会覆盖随仓库保存的 `*-v1`：

```text
.venv/Scripts/python.exe -B -X utf8 labs/54-small-sft/train.py --branch full_sequence --until-step 240 --output labs/54-small-sft/outputs/my-full
.venv/Scripts/python.exe -B -X utf8 labs/54-small-sft/train.py --branch assistant_only --until-step 240 --output labs/54-small-sft/outputs/my-assistant
.venv/Scripts/python.exe -B -X utf8 labs/54-small-sft/train.py --finalize --full-run labs/54-small-sft/outputs/my-full --assistant-run labs/54-small-sft/outputs/my-assistant --output labs/54-small-sft/outputs/my-comparison
```

第0、20……240步评训练和验证集，以最早严格最低的助手验证NLL选权重，不提前结束240步。`--finalize` 要求两支都完成，再把共享step0和两支选中权重及哈希写入 `selection-before-heldout.json`，随后才计算这三份固定模型的新测试指标和生成。没有在测试上挑分支或挑时刻。软件审校可以重算同一结果；重算不构成再调参。

| 模型 | 选中步 | 助手训练NLL | 助手验证NLL | 助手新测试NLL | 新测试原文EM |
|---|---:|---:|---:|---:|---:|
| 扩表起点 | 0 | 5.379994 | 5.621784 | 5.740968 | 0/12 |
| full | 100 | 1.453796 | 4.459259 | 3.364395 | 0/12 |
| assistant | 40 | 2.329251 | 4.528573 | 3.665302 | 0/12 |

均匀325类基线NLL为ln325≈5.783825；仅用165个训练助手目标估计的加一unigram，分母490，新测试NLL4.067157。两支选中模型的新测试内容/EOT NLL分项都保留：full内容147.925453/33、EOT3.472327/12；assistant内容145.846928/33、EOT19.091648/12。full总NLL较低，不能据此说内容理解较好。

`old_domain_probe` 保留原24篇Lab30笔记的原train/validation/test标签名；这些都是**原训练域留存探针**，不是新测试。使用原283编码、原UNK、原窗口/EOS，扩表模型仍用325类分母。原训练分区NLL从原底座2.725527、仅扩表2.840944，变成full4.737829和assistant3.856779。这里只证明这些旧文本的预测变差，没有测全部通用能力。

## 中断恢复与核查

`last.pt` 包含新阶段模型、Adam矩和步计数、shuffle生成器/排列/游标、全局随机状态、完整日志、验证和best权重、源/数据/词表/环境身份。`best-for-generation.pt` 不能恢复训练，旧Lab30权重也不能交给新阶段restore。

```text
.venv/Scripts/python.exe -B -X utf8 labs/54-small-sft/train.py --branch assistant_only --until-step 83 --output labs/54-small-sft/outputs/my-step83
.venv/Scripts/python.exe -B -X utf8 labs/54-small-sft/train.py --resume labs/54-small-sft/outputs/my-step83/last.pt --until-step 240 --output labs/54-small-sft/outputs/my-resumed
.venv/Scripts/python.exe -B -X utf8 labs/54-small-sft/checks.py --output labs/54-small-sft/outputs/my-checks.json
.venv/Scripts/python.exe -B -X utf8 labs/54-small-sft/verify_saved.py --comparison labs/54-small-sft/outputs/my-comparison --audit-root labs/54-small-sft/outputs/my-resume-audit --output labs/54-small-sft/outputs/my-verification.json
```

`--until-step 240` 指新阶段总共到240，不是额外240。相对用户路径相对当前工作目录，固定源码与数据由脚本位置定位。验证器首次会另外用新进程运行两支83+157步，保存其输出；已有审校目录则核现有文件，不覆盖。

本版完成13组新协议检查，包括两处新增行方向差分、右PAD和输出类别梯度、18种错误检查点、状态不被重复恢复改坏。另一个验证器从原始消息重建标签，使用标准库log-sum-exp/Counter重算816个新目标、4,696个旧探针目标和180条生成，最大聚合差4.55e-13。模型函数式前向明确复用固定Lab30 `manual_forward` 的28—53行；独立性在本次新协议、目标聚合和生成循环，不声称重新独立推导整个Transformer。

两支另进程83+157步，在不同cwd下与连续参考的83、84、85、240步完整状态逐tensor相等。重复加载同一个内存状态再走一步也相等，输入对象未被修改。哈希检查用于固定包身份和意外变动检测，不是防止他人同时重写全部文件和哈希的数字签名。

研究目录保留前置2步机械试跑、一处检查oracle浮点精度修补和一处验证器配置键路径修补。正式训练和测试设置没有因结果改变；上述修补没有重跑正式训练。没有重跑旧Lab28/30全套测试，也没有GPU实验。

`comparison-v1`首次测前选择身份和全部原报告保留。其assistant推理文件的`lineage.branch`曾误写为full，权重与报告各分支身份正确。`comparison-v2`修正该元数据，实际在已知v1结果之后重算同一固定模型；逐字段核对所有指标和180条输出完全不变。v2的`evaluation_history`明确指回v1最初测前记录，不把修复后的记录伪称首次盲测；旧`reports.py`保存在研究归档中。当前验证器同时检查这条历史与正确分支。若以后复算v1的旧元数据，应对应归档源码；当前默认核v2。

## 文件入口

- `protocol.py`：角色消息、train-only词表、shift、右PAD、公共评价。
- `train.py`：固定初始化、真实更新、选模、完整状态保存/恢复、CLI。
- `reports.py`：测试前固定身份、原样贪心、覆盖度、旧域探针。
- `checks.py`：新协议和短更新的针对性检查。
- `verify_saved.py`：独立协议重算、固定函数式前向、新进程恢复检查。
- `sources.json`：设计及复用源身份；`outputs/*/sha256.json`：保存结果文件身份。

遇到来源SHA不符先确认完整仓库版本；不要删校验继续。遇到已有输出目录请换新名字。想研究另一份数据、词表、预算或目标时，另立实验和新配置，不覆盖这一版结果。
