# 小模型怎样训练、选择和恢复

后续已补分块验证、完整CPU预算设计、可恢复推理与分项报告，见[运行层说明](RUN_GUIDE.md)。以下保留神经核心阶段的12步运行事实；完整训练、融合、量化和GPU仍待完成。

数据规则能给出正确参考句，并不意味着神经网络已经学会翻译。本阶段实际训练了教师和三种学生，每次最长12次更新。四组在8条诊断验证输入上的严格联合率都是0，教师没有达到预先设定的90%门槛。下面的证据证明训练与恢复机制可运行，不证明翻译能力、蒸馏收益或收敛。

## 模型与三个学生

教师为256维、4层编码器与4层解码器、8个头、FF1024；学生为128维、2+2层、4个头、FF512。当前诊断词表下，教师7,540,736参数，学生1,009,664参数。源文和目标共享词嵌入，使用分别学习的位置嵌入、前置归一化、GELU和0.1 dropout。编码器双向读源文，解码器只能看已出现的前缀。

| 运行模式 | 前缀从哪里来 | 更新学生时比较什么 |
| --- | --- | --- |
| `sft` | 原创参考译文 | 对下一个参考token的交叉熵 |
| `doff` | 冻结教师贪心生成 | 同一前缀下KL(学生‖教师) |
| `don` | 学生按自己的分布采样 | 同一前缀下KL(学生‖教师) |

三种学生从同一份初始化出发。Doff和Don中的教师不会更新，也不会参与反向传播。生成时去除PAD和BOS，两种蒸馏在这同一个剩余词表上重新归一化后计算KL；EOS参与监督。采样阶段无梯度，学生处理采样前缀并计算KL时才保留梯度。Doff的前缀在本地由教师生成，不表示存在一份已完成的上游离线蒸馏数据集。

本次诊断蒸馏最多生成16个新token作为前缀，真实验证生成上限仍为127。诊断词表对验证集有未知片段，且教师不够好，因此不能从这些loss比较“哪种蒸馏更强”。完整预算需要另行锁定，不能把16的诊断长度直接作为完整研究结论。

## 为什么分母必须跨小批计算

假设一个小批有10个有效目标，另一个有30个。如果先各自求平均再平均，两批权重相同，10个目标会被过度放大。当前代码分别求loss之和，再统一除以整个批次的40个有效目标；padding不计数。零目标、全padding、全`-100`和非有限loss都拒绝进入更新。

运行使用CPU FP32、AdamW、学习率峰值0.0003、weight decay0.01、梯度裁剪1。诊断前2步warmup，后续余弦调度以计划总步数12为基准。全局批次2条、每小批1条，每次更新有两次反向。不同模式实际有效token数不同，日志逐步保存，不把更新次数相同说成有效token预算完全相同。

## 运行与恢复

以下在本Lab目录执行，使用已安装的PyTorch环境。数据和词表采用v2。新运行目录必须不存在。

```powershell
python -B -X utf8 train_cli.py --mode teacher --data data-v2/diagnostic --vocabulary prepared-v2/diagnostic/vocabulary.json --out runs/new-teacher --steps 12 --until 12
python -B -X utf8 train_cli.py --mode sft --data data-v2/diagnostic --vocabulary prepared-v2/diagnostic/vocabulary.json --out runs/new-sft --steps 12 --until 5
python -B -X utf8 train_cli.py --mode sft --data data-v2/diagnostic --vocabulary prepared-v2/diagnostic/vocabulary.json --out runs/new-sft --steps 12 --until 12 --resume
```

停止在第5步时，计划总步数仍是12；恢复到12就是继续7步，不能把第一次运行的总预算改成5。`checkpoint.pt`保存当前模型、Adam矩、调度位置、Python/Torch与独立采样RNG、数据排列和游标、验证记录、最优权重以及配置、数据、词表和源码校验值。

每次先原子写检查点，再写可读日志。恢复时日志只能等于检查点记录或是它的前缀；若上次中断在日志同步期间，会重放已提交的后缀。日志分叉或领先检查点会拒绝。修改源码、数据、词表、运行时、线程数或计划预算后不能假装是同一运行的恢复。

本次教师与三个学生都比较了连续12步和另一个目录里的5步加新进程7步。教师643个张量项、各学生343个张量项以及全部非张量状态逐项一致；第6–12步的采样索引、loss、蒸馏前缀也一致。另有11种坏检查点被拒绝。这个结论限定于本次同一CPU/PyTorch运行时，不承诺跨设备或版本逐位一致。

检查点包含优化器的大文件只保留本地并被Git忽略；私有备份保留已选`model.pt`、配置、真实日志、检查点校验值和重建命令。推理不需要优化器检查点。`runs/core-v1`是接口修正前的失败记录；当前采用`runs/core-v2`。

## 验证选点和弱教师门槛

选点只看验证集：先比较严格联合率，再以较低验证loss打破平局。当前四组均选第12步，联合率均为0。测试集不参与选择。真实蒸馏入口要求教师验证联合率至少90%；不足时会在创建运行目录之前报错。

为了检查代码和恢复，短诊断可以明确传`--diagnostic-teacher`，但最多12步：

```powershell
python -B -X utf8 train_cli.py --mode don --data data-v2/diagnostic --vocabulary prepared-v2/diagnostic/vocabulary.json --out runs/new-don --steps 12 --teacher runs/new-teacher/model.pt --diagnostic-teacher
```

将`don`换成`doff`即可检查教师前缀分支。日志保留`teacher_gate_met: false`，不把显式诊断例外写成老师已达标。

## 推理与项目外包

`infer_cli.py`只读取输入文件和已选模型，不导入数据生成器、真值、训练器或语义评分器。源文编码一次，随后逐步重算整个解码前缀；当前没有解码KV cache。计数同时保留编码输入token、解码前缀token和新生成token，不能把重复前缀计算成本漏掉。

```powershell
python -B -X utf8 infer_cli.py --model runs/core-v2/sft-continuous/model.pt --inputs data-v2/diagnostic/test/inputs.jsonl --out runs/new-test
python -B -X utf8 score_cli.py --inputs data-v2/diagnostic/test/inputs.jsonl --truth data-v2/diagnostic/test/truth.jsonl --responses runs/new-test/responses.jsonl --out runs/new-test-score
```

若在预算内没有生成EOS，输出的`generation_status`是`budget_exhausted`，原始文本留在`raw_response`，提交给评分的`response`为空。它仍占失败分母，不能把恰好截出的合适字符串计为完整响应。

`inference-package-v1.zip`包含四个原创短训练模型和16条无真值输入。真值在原数据目录中另存。包外验证结果见研究目录`package-checks.json`，它的范围为诊断测试8条和仅新条件OOD8条，不能代表完整测试/OOD清单。

## 继续完成什么

当前29项机制检查与四组恢复通过，总计96次重复诊断更新、192次模型反向；每条训练轨迹最长仍是12步。失败首轮在step0退出，更新为0，其详细前向次数未记录，不补写成精确总数。

后续运行层已提供分块验证、完整CPU/三seed预算入口、可恢复队列、全分母及方向/合同/OOD/干预汇总；完整预算尚未执行。F四候选融合、量化载荷与开销实验仍待实现。单/多GPU执行仍为设计，当前训练入口只实现CPU。正式模型专题、报告带读、实验页和交互验收尚未完成。
