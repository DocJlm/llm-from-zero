# Lab122公开模型：先把输入、目标和参数范围核清楚

本阶段已经使用固定Qwen tokenizer处理全部1680题，独立重建模板与标签，并核对完整架构的meta形状、原创LoRA和小型随机Qwen的梯度。这里还没有加载预训练权重，也没有执行公开研究的150步训练。后续已实现训练、保存恢复、开发选模与确认入口，见[公开研究说明](PUBLIC-RESEARCH-v1.md)；下文保留本前置阶段的实际检查范围。

这部分与CPU参考实验分开。CPU的字节词表、50144参数和148次真实更新仍保留原结果；不能把CPU的零正确率搬到Qwen，也不能把下面的tokenizer或随机模型检查称为Qwen能力成绩。

## 版本怎么对应

模型固定为`Qwen/Qwen3-0.6B`提交`c1899de289a04d12100db370d81485cdf75e47ca`。tokenizer.json实际取得11422654B，SHA：

```text
aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4
```

另外固定config、tokenizer_config和generation_config。预训练权重仍需读者在计划执行研究时自行准备并按source-lock核对，程序只接受本地文件，不自动下载或调用在线模型。

前一版依赖草案写的是Transformers4.57.1和PEFT0.17.1。本阶段明确改为已存在的Transformers4.57.3、tokenizers0.22.1、Torch2.9.1，并采用原创普通Linear LoRA。数据、模型提交、seed、学习率候选、rank/alpha、模块与训练预算保持；**软件实现条件发生变化**，不能将这两个环境视作相同实验。决定发生在任何公开预训练模型效果结果之前。

没有安装PEFT或修改已有依赖。PEFT固定源码只作为初始化方法参照；本项目的`lab122-direct-lora-v1`结构不是PEFT适配器包，不能直接交给PeftModel.from_pretrained。将来的完整状态保存必须明确包含基座身份、A/B及所需优化器状态。

## 答案从哪个token开始

同一条原始题先构造system与user消息，再调用固定模板的非思考生成前缀。完成消息则再加入assistant参考答案，关闭add_generation_prompt。程序检查：

1. 生成前缀的完整token序列必须是完成消息的精确前缀，不能按字符数猜边界。
2. 完成消息末尾必须是im_end151645与一个换行token198。仅去掉这个结束符后的换行，保留im_end作目标。
3. 标签只覆盖答案正文与im_end，system/user/assistant头和空think块全为-100。
4. 只shift一次；传入模型的是full_ids[:-1]，外部损失使用full_labels[1:]，不再给模型传labels触发第二次shift。

非思考前缀末尾仍包含`<think>`与`</think>`之间的空内容。这是输入格式，不是要训练模型生成的推理答案。模板已经包含控制符，后续不能再自动加一套BOS/EOS。包含协议token的原消息、空答案和超长整条都会拒绝，不悄悄删字或截断。

参考结果逐题保存了prompt_ids、input_ids、labels和目标数量。另一个程序不导入生产模板函数，手工拼出固定单轮非思考模板，再用原tokenizer后端编码；全部1680题的输入、标签和统计一致。它仍复用同一分词后端，不声称第二套独立BPE实现。

| 分区 | 题数 | 正文目标token | 结束符目标 | 合计 |
|---|---:|---:|---:|---:|
| 新训练 | 800 | 7976 | 800 | 8776 |
| 新开发 | 200 | 1994 | 200 | 2194 |
| 新确认 | 200 | 2000 | 200 | 2200 |
| 旧训练探针 | 320 | 3322 | 320 | 3642 |
| 旧开发探针 | 80 | 832 | 80 | 912 |
| 旧确认探针 | 80 | 834 | 80 | 914 |

最长预测输入137token，最长提示127token，均在冻结的1024上限内。8776是完整新训练集走一遍时的参考目标数；三遍为26328目标/每run。它不是已经执行的训练次数，也不能与CPU字节目标的NLL直接作数值高低比较。

## 为什么不能直接丢掉special tokens

固定基础BPE词表有151643项，附加协议token后为151669项，模型输出空间为151936。剩余267个输出ID没有tokenizer映射。若解码器把未映射位置或特殊标记丢掉，错误的原输出可能被修饰成看似正常的文本。

`ByteVocabulary`从固定tokenizer.json的原BPE词条反解ByteLevel字节。仅当所有答案ID都属于基础词表时才拼原字节，再严格UTF-8解码；不拿替换字符当原答案。EOS只允许位于正常结束的最后一项；其他附加协议ID和未映射ID保留在记录中，判为格式问题。未正常结束优先归入未结束类。

检查实际构造了非法协议ID、未映射ID151900、单个非法UTF-8字节和正常参考答案。这些是边界输入，不是公开模型真的生成过的输出。

## 完整架构和小模型分别检查什么

完整config在meta设备上构造对象，只核形状和共享引用，未分配完整权重值或执行完整模型前向。唯一参数数596049920，共享词嵌入的两个属性指向同一参数；Q矩阵为2048×1024，K矩阵为1024×1024。这与先前形状算式相符，不证明发布权重中的两个存储张量已经逐字节核对。

LoRA覆盖28层的q/k/v/o与gate/up/down，共196个Linear。r8/alpha16、无bias、无dropout；meta上的可训练参数数5046272。真实实例化的22720参数随机Qwen只有2层、宽32、128类输出，用来核零B起点、冻结参数的梯度、目标分母和padding，不用于回答本项目题目。

小模型的14个LoRA模块有8192可训练参数。零B时输出与原模型相同，首步A梯度为0，B有非零梯度，冻结参数没有梯度。本阶段没有optimizer.step，没有产生新的已训练公开模型或效果分数。

## 多卡分母为什么不能各算各的平均

若某次全局更新包含36个有效答案目标，两rank分别承担20与16个，正确目标是把两边的损失总和除以36。DDP默认平均梯度，因此每rank在backward前使用：

```text
local_loss_sum * world_size / global_target_count
```

各自除以20和16、再平均两rank梯度，会给两rank相同权重，改变了每个目标的权重。额外的小型Qwen反例中，正确聚合与整批梯度最大差5.96e-8，错误的rank均值平均相差约0.02823。这个反例在单CPU进程模拟两套梯度，没有真实collective。

`public_steps_v1.py`已提供全局16题分片、有效目标分母、rank平均修正和最后microbatch才同步的计算部分；世界大小1/2/4/8对应每rank16/8/4/2题。实际多卡分支要求进程组已初始化，不能用模拟检查代替NCCL、故障处理或跨rank恢复。

## 运行已完成的部分

在完整仓库根目录，使用兼容版本环境。tokenizer目录须包含四个固定文件，模型权重不是这两条命令的前提。新输出必须不存在：

```powershell
python -B -X utf8 labs/122-capability-project/public_protocol_v1.py --tokenizer labs/data/downloads/qwen3-0.6b-fixed --source labs/122-capability-project/results/data-stage-v1/prepared --output labs/122-capability-project/results/my-public-tokens
python -B -X utf8 labs/122-capability-project/audit_public_tokens_v1.py --tokenizer labs/data/downloads/qwen3-0.6b-fixed --prepared labs/122-capability-project/results/my-public-tokens --output labs/122-capability-project/results/my-public-audit.json
```

九项检查与首轮准备保存在results/public-foundations-v1。之后把补充合同中过宽的“科学条件不变”字段改成明确的“数据/模型提交/超参数不变、软件实现环境改变”，原合同字节另存；results/public-foundations-v2实际重新准备并独立核对，八个有效载荷文件与v1逐字节相同，仅manifest中的补充合同SHA改变。当前使用v2清单；原始研究数据、CPU实验和最初contract没有覆盖，模型权重和上游快照不进入提交。

后续[公开研究入口](PUBLIC-RESEARCH-v1.md)已接入单/多GPU训练CLI、每rank RNG与共同状态保存、资源记录、开发集共同LR/步选择和确认集测前冻结，并完成另一批小型CPU流程检查。仍待综合报告和正式1708验收；真实预训练GPU研究没有执行。大型权重放在现有忽略路径labs/data/downloads，研究运行放labs/runs；小型可审查证据另行导出，不把数GB权重当普通Git附件。
