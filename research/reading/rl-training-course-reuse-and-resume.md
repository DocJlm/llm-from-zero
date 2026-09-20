# 1108：复用接口、必要新代码和恢复合同

这是设计说明，不是已经实现的API。暂不创建Lab目录。固定输入见fixture/data草稿，正文结构见outline；实施前由root批准具体路径和预算。

## 代码怎么复用

| 已有文件/范围 | 采用方式 | 需要改变的部分 |
|---|---|---|
| Lab28 `decoder.py` 的 Config、TinyDecoder、configure_cpu、language_loss；本轮全文读 | 直接加载现有可信源码，保存其大小/SHA；只传新配置 | 22词表、context16、全新初始化；不运行该文件的演示run/main，不修改它。CPU/float64合同原样保留。 |
| Lab30 `train.py` 176–211 BatchStream | 在新trainer中复用这段小类或等价移植，标明来源；不导入整套旧训练流程 | 两个实例分别用于54条SFT与48条RL提示；分别保存排列/游标/epoch/Generator state。必要参数检查在新入口完成。 |
| Lab54 `protocol.py` compile/collate/evaluate；本轮全文读 | 复用协议结构和分项NLL计算方式，不直接调用绑定旧token ID的函数 | 新PAD0/BOS1/EOS2/USER3/ASSISTANT4、固定22类，无UNK、单轮；新增response/action mask与终止元数据。 |
| Lab54 `train.py` model_hash、checkpoint/restore/save/load；本轮全文读 | 借用sorted tensor身份、deepcopy、weights_only、模型/Adam/RNG恢复次序 | 独立RL optimizer，reference、pending rollout、outer/inner、采样Generator与提示流；删除旧240步/双分支/325词表条件。 |
| Lab58 README 的连续/恢复对照 | 采用“下一次更新与最终状态同时比较”的教学结构 | 这里真实使用Adam和随机语言模型，必须新增其状态；不能把Lab58的3参数无动量/无RNG恢复当作已经覆盖。 |
| Lab63 checker/README | 沿用格式、内容、截断状态分开 | 本实验只需单符号+EOS；不复制分数/单位/正则总解析器，也不读其36个例子作为RL训练题。 |
| Lab64 README 的逐项完成记录 | 采用先保存已完成事件、失败保留当前位置的原则 | 不复用有限候选池、现成答案或打分表；采样实际由模型产生。 |

新实现建议仅三个Python入口：`task.py`（数据/编码/评分/packing）、`train.py`（模型加载、暖身、rollout、loss、更新、选择/保存/恢复）、`check_saved.py`（12组针对性检查与一次新进程恢复）。若一个文件明显过长再拆函数模块，不先造通用训练框架、插件系统或多代冻结工具。README/config/data属于同一个教学实验。

## 一个rollout批的结构

提示按固定训练索引排列，先按prompt索引、再按组内sample索引排成16行。每条真实prefix起初长度9；每次只处理尚未结束的行，稳定保留原行号。构建右补齐batch，对每行最后一个真实prefix位置取logits，而不是统一取补齐后的最后一列。用独立CPU torch.Generator做multinomial；temperature1，所以采样与记录old logprob使用同一22类分布。

每步采到的token先写入该行，再处理EOS或达到3token上限。保存格式建议为：

```text
rollout = {
  outer_index, prompt_ids, prompt_example_ids, group_ids, sample_indices,
  sampled_token_ids, response_lengths, response_mask, stop_reasons,
  old_logprobs, rewards, group_means, fixed_advantages,
  sampling_actor_tensor_identity, reference_identity,
  sampling_rng_before, sampling_rng_after
}
```

这里的 `response_mask` 由真实采样长度决定，包括所有真实EOS与非法PAD/角色输出；不由token类别推断。补齐只填保存数组，补齐old_logprob/advantage位置不参与计算。更新时拼回prompt与采样回答，一次shift后回答目标的位置为 `P-1 ... P+L-2`，P=9。teacher-forcing不让当前位置先看到自己的目标token。

保存与恢复均核 `mask[i,t] == (t < response_length[i])`，每行长度1–3；sampled token均在22类范围内。EOS若出现必须恰好位于最后一个真实动作，stop_reason为eos；没有EOS则长度必须3、stop_reason为length_limit。补齐槽token=PAD、old_logprob=0；真实采到PAD不受这条补齐规则影响。不能仅凭张量shape接受一份改变了位置含义的mask。

参考模型在相同已保存前缀上前向，不对其参数求导。KL先在最后词表维22类求和，再按response_mask取目标位置。优势广播到该条真实回答的所有动作，EOS也不例外。记录actor项、KL项和合计；报告中实际token数不冒充固定分母48。

## 简单状态机

```text
SFT新阶段 → 固定step90参考/基线 → need_rollout
need_rollout → 保存一批回答/old/A → inner0
inner0 → 更新/清梯度 → inner1
inner1 → 同一批再次更新/清梯度 → need_rollout
第12批完成 → 固定验证选择 → 恢复核对通过 → 一次测试 → 完成
```

各状态字段定义要避免off-by-one：`completed_outer`只数已完成两次更新的批；`pending_outer_1based = completed_outer+1`；`inner_completed`仅在pending存在时为0或1。设计中途点为completed_outer=4、pending_outer=5、inner_completed=1、completed_rl_updates=9。完成第24次后completed_outer=12、pending=None。

中途的RL提示stream已取出5×4=20题，必须是size48、batch_size4、cursor20、epoch0。由固定seed110802在独立Generator中重建其排列与前5次取题状态，只核stream，不生成回答；pending题ID必须对应 `order[16:20]`。更新历史1–8按前4批各两条、历史9按第5批第一条排列，题ID、outer/inner和rollout摘要一致。一般恢复点按实际已取批数验证同一关系，不在恢复中再推进正式stream一次。

日志可记录24次更新，每次含样本身份、实际长度、奖励、组统计、loss分项、clip活跃/越界比例、精确词表KL、梯度范数、当前步、实际optimizer步。0更新不许伪写进度。每个完整更新后清梯度；检查点只在这些边界写入。半次backward失败丢弃该次未完成更新，不假设能够恢复局部图。

## 检查点字段

除了model，还要有以下状态：

- 完整实验config、22词表、数据/复用源码身份、model config、Python/PyTorch/device/dtype/线程与确定性设置。
- actor全部权重；RL Adam parameter groups、step、exp_avg/exp_avg_sq；reference权重和暖身身份。best与暖身基线是可用权重副本，不单独重训。
- completed_outer、inner_completed、completed_rl_updates、pending rollout全部有效mask/old logprob/固定reward/A、reference身份。resume不能调用新采样函数覆盖pending。
- SFT与RL BatchStream的Generator/排列/游标/epoch；rollout Generator；实际使用的全局torch和Python RNG。没有用NumPy就不虚列NumPy状态；CPU无CUDA状态。初始化构造结束之后再恢复全局RNG。
- 已完成更新日志、预定验证记录、best规则/身份、测试尚未评测状态、model训练标记。时间和路径写在运行记录，不成为数学逻辑相等条件。

checkpoint对象deepcopy；恢复不修改传入对象。先校验schema/完整字段、固定配置、数据/词表/reference身份、张量shape/dtype/有限性、step/outer/inner对应，再加载Adam与全部RNG。pending存在时其reward/A/old数值以保存内容为准，并检查身份与组结构一致；不能用当前actor重算old列。old-logprob采集正确性在当批首次更新前已核过，恢复核对的是原记录没有被重写，不假称能从更新后的actor重新推回旧策略。

具体核对不止shape：按4题×4回答的实际ID分组；每条保存token/停止状态用同一固定评分合同核reward∈{0,1}，再从这四个保存reward得到mean和A的expected值与保存项严格比较。本例均为二进制可精确表示的四分之一。核对通过后仍加载原pending数值，不根据当前actor重新评分/生成，不把expected结果当另一批新优势。历史每次更新记录rollout摘要和模型前后tensor身份；第9次的模型前身份与pending采样actor身份相符，第8次后身份接第9次前身份。无需保留旧actor全权重。

评测各自保留N/T/F/C：N为该任务尝试总数，T为EOS停止数，F为恰好两token且首token在任务允许输出集中的数量，C为格式合法且首token等于gold的数量。互斥状态为截断N−T、已终止格式非法T−F、合法但内容错F−C、严格正确C，各除N；另有终止率T/N和可选C/F，后者F=0为null。复制允许首token0–9，算式允许Y/N；不能用gold本身定义格式。`[EOS]`和`[错Y/N,EOS]`分别落入不同诊断，即使奖励同为0。

一次磁盘恢复启动新进程，只从保存状态做第10至24次更新。与连续运行比第10次状态、第6批新采样和最终状态；不复训SFT。额外15步和112份回答属于恢复审计成本。原有随机轨迹不是要恢复后再随机生成一份“差不多”的轨迹。

## 保存、失败与测试门槛

输出目录必须新建；预先固定runtime config/data/source identity一次即可。建议保留 `warmup.pt`、`mid-rollout.pt`、`last.pt`、`best-for-generation.pt`，以及history/evaluations/selection/report。source身份用于防止误把不同实验接起来，不声称哈希可以对抗同时改写所有文件的攻击。

正常断点保存到完成更新边界；故障记录尽可能写已完成日志、当前outer/inner和已形成rollout。磁盘不可写、强杀以及尚未保存的数据不保证存活。完成状态与失败状态明确区分，无需为每一小数组再做一套永久冻结清单。

测试函数入口检查训练预算完成、选择身份已经写出、恢复对照完成；只传固定暖身和选中模型。训练/验证路径不提供“先看看测试”开关。复核保存报告可以读取已测结果，不再自动重新训练/采样，若需实际重放必须明确新增预算。

## 可选单卡分支的条件

保持同一22类数据、context16、B4/G4/cap3、90+24步和相同选择规则；设备cuda:0，计算float32，不启用BF16/量化/LoRA、不加多卡或KV cache。须在新实验目录实现TinyDecoder的device/dtype可移植版本；原Lab28源码不变。保存实际GPU型号、PyTorch/CUDA/驱动和确定性设置；独立GPU generator与实际使用的CUDA RNG状态也入checkpoint。

CPU checkpoint改成GPU/dtype属于新实验初始化，不能承诺同一随机轨迹或逐位一致。GPU内部同软硬件连续/恢复按其确定性合同核对，若后端操作不支持该合同则停止并说明，不能把容差偷偷放宽。仅五份float32参数数组下限547840字节，运行库/激活/副本另算；这不等于峰值显存或购买设备建议。没有GPU调用、租用或速度预估。
