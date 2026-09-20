# 蒸馏公共实现：TRL v0.24.0 的有界全文阅读

固定仓库 `huggingface/trl`，tag `v0.24.0`，提交 `9000c02b494388d9028bfcc94f1aa7962803a104`，用 `git ls-remote` 核定。选择这个公开的、能逐行追踪的历史版本作为机制对照，**不声称是GKD原论文训练源码，也不声称是当前API**。固定提交raw URL返回404，本轮从Git树定位blob并通过GitHub blob API获取；另用Git blob SHA-1（含blob头）及SHA256复核身份。没有执行上游代码。

## 全读与部分读范围

| 文件 | 范围 | 核查内容 |
|---|---|---|
| `trl/trainer/gkd_trainer.py` | 439行全文 | 初始化、普通JSD/KL、融合分支的调用、shift与mask、学生/教师生成路径、训练入口。 |
| `trl/trainer/gkd_config.py` | 112行全文 | temperature=.9、lambda=.5、beta=.5、max_new_tokens128、dropout、seq_kd等默认值与beta/lambda范围检查。 |
| `docs/source/gkd_trainer.md` | 102行全文 | 社区贡献归属、消息数据说明、dummy实例、lambda/beta/seq_kd约定。代码片段仅阅读，不执行其中模型下载或train。 |
| `examples/scripts/gkd.py` | 152行全文 | 配置从CLI传递、teacher/student/tokenizer加载、数据入口、LoRA/quantization及save/push分支。没有运行这些命令。 |
| `trl/trainer/utils.py` | 仅78—174行 | dataclass修饰与完整`DataCollatorForChatML`。原文件1992行，其余部分未读；本轮不计整个utils全文。 |

四个完整文件共805行，加97行collator范围，共902行。父类SFTTrainer、padding helper实现、Transformers generate实现、Deepspeed及Liger内核没有全文审计，不声称完整继承栈已验证。后面的例子验证所见调用/切片规则，不是运行这些上游训练器。

## 从消息到散度的具体路径

`DataCollatorForChatML`把最后一条消息当completion，其余消息加generation prompt构造输入提示。先分别分词完整消息和prompt，用prompt token数量划分最后completion标签，再对完整序列和prompt各自做左补齐。它不是逐个assistant-turn的通用损失标签器；单独分词的prompt是否严格为完整序列的token前缀，也取决于template/tokenizer合同。不能自动套到任何聊天模板。

普通`compute_loss`（294—386行）分别对同一`input_ids/attention_mask`计算student与teacher；teacher在eval及no_grad中。teacher logits不是通过一个打分API只返回总分，而是每位置全词表分布；student损失还依赖这些分布里的非真实token质量。只支持同事件空间的直接比较：师生token ID意义、词表顺序、位置与输入前缀须一致，不能只验证最后一维大小相同。若词表不同，要设计映射/文本重分词/对齐方法；所选代码没有替你完成这个工作。

普通分支把logits切到 `[:, P-1:-1, :]`，labels切到 `[:, P:]`，其中P是批内`prompts.shape[1]`。这让位于completion前一位置的logit预测第一个completion token，然后调用`generalized_jsd_loss`。helper中的labels只决定哪些位置不是−100；它们的具体整数值不被当成hard CE类别。

helper（224—292行）对token logits做log-softmax：beta=0用KL(teacher||student)，beta=1用KL(student||teacher)，中间beta用原始广义JSD，不是把两种KL直接按beta相加。PyTorch `kl_div(input_log, target_log, log_target=True)`的数学方向是target到input，参数顺序不能读反。mixture里的student分布仍在图中。

有labels时`batchmean`除有效token数；没有labels时除batch第一维。`mean`则把剩余token×vocab元素平均，不能当成相同分母。所有labels都−100时该函数会出现0/0，普通接口没有自行拒绝空目标；正式实验应先规定空样本/空批处理。论文式2是每序列先除各自长度再对样本平均，普通helper是全有效token均值，两者在变长批上可能给不同权重。例如长度1/3且token散度分别1/3，两目标是2与2.5。

## temperature、seq_kd与计算成本

- 普通`compute_loss`调用helper时**未传temperature**，helper默认T=1。GKDConfig的temperature被用于生成配置，默认.9。
- Liger初始化把同一args.temperature传给融合JSD loss。这是看到的调用条件，不是本轮已验证内核内部语义；两路径不能直接声称温度等价。
- 普通helper自身支持temperature参数，但无T²乘子；若研究手动调用T≠1，应自己明确其目标，不能默认等同Hinton的T²软CE。
- `seq_kd=True`先调用teacher的随机生成（do_sample=True、top_k=0），然后仍算全词表散度，不是Kim/Rush beam众数上的hard NLL。
- 接着还有独立的`if random.random() <= lmbda`；两者同时启用时，某批教师生成结果可能被学生生成替换。不能按“二选一”估算teacher生成调用次数。
- 示例脚本的量化条件第二次仍修改`model_kwargs`而不是`teacher_model_kwargs`，所以该处不能作为“教师也按相同精度量化”的证据。读者资源预算要分别写教师/学生的实际加载精度，不能从一个量化开关推定双方。

## 不能跳过的mask条件

所选源码的三个边界有自己的列表算术例，不运行上游模型：

1. **离线变长batch的整体crop可能丢掉回答。** 完整序列都长8，第一行prompt4+answer4，第二行prompt7+answer1；collator的prompt宽度为7。已有正确labels有效数[4,1]，普通分支从位置7取标签后只剩[1,1]。这说明“全局prompt宽”与分别左补齐的“每行completion起点”不是同一量。不能把这个历史实现的默认切片直接抄入可变长度原创实验。
2. **生成分支的labels没有显式遮prompt。** `generate_on_policy_outputs`复制完整generated token IDs，仅把PAD设−100。普通分支通过prompt crop排除prompt；融合分支用整体`labels!=−100`后shift1，因此可把prompt也计入监督。例子prompt=[10,11,12]、answer=[20,21]、PAD0：普通分支有2目标，融合调用提供4个非−100目标（多了11/12）。本轮只验证调用者mask，不测试Liger内核。
3. **PAD和EOS是同一ID时不能按ID粗略遮罩。** 该生成helper会把所有等于PAD的ID设−100并关attention，包括作为真实结束符的EOS；示例脚本恰有无PAD则用EOS的后备设置。正式实验需保留真实结束位置与补齐位置的区别。

这些是为蒸馏教材的输入/标签合同筛出的具体问题，不是对TRL全库或最新版本的评价；本任务不修上游或扩展测试其他trainer。

## 已执行的研究检查

`distillation-primary-source-probe.py/json`：13检查通过，包括5个所选source的Git blob与SHA256身份、AST确认普通/融合温度参数不同、无T²、生成两个独立if，以及原创列表的mask/分母反例。没有导入TRL/Torch或执行上游任何类。该记录不代表真实配置、分布式、混合精度或fused分支通过训练验收。

`distillation-primary-arithmetic.py/json`：另有21项预声明纯数学检查，温度补偿12坐标差分、KL/JSD15坐标差分、真实期望与固定采样测度的2项梯度差分；详见交接。这是原理验证，不拿源码异常充当教学算法本身。
