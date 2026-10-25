# Lab158小模型：先核对它怎样学、怎样停、怎样恢复

数据层用算术脚本保证参考答案可核验，这一层换成真实的小型神经网络。它读题目token，预测下一枚输出token；输出仍交给同一个独立评分器。外部控制器可以切换阶段，但不能替它写正确数字。

## 模型与训练配对

原创decoder共25,312参数：38-token词表，残差32、2层、查询8头、键值2头、每头8维，MLP64，RoPE基数10000、最大联合上下文512。查询投影32→64，键和值各32→16，输出投影64→32；输入嵌入与输出头独立。残差dropout0.1只在训练时使用。它不加载Seed-OSS权重，也不代表其能力。

每个训练任务建立四条配对：U-trace、S64-trace、U-direct、S0-direct。前两条输出完整轨迹，后两条直接给终态，样本数量各半。U下两种形式都合法，不把其中一种视为唯一答案。预算16/32未在训练提示中出现；后续这些条件属于预算提示外推。训练也未加入反思数字监督，不声称模型已学会准确自报。

S-0的THINK/ENDTHINK属于提示预填。损失只计算新目标，包括结束EOS；提示、预填和padding不参与。长短样本各半不等于目标token各半：诊断训练的两种轨迹各648个目标token，两种直接回答各80。每次更新按整个全局batch的有效目标token数归约，各微批共享分母。

诊断16任务得到64配对；验证8任务得到32配对。训练/验证最大提示28、目标55、联合82。数据阶段的测试/OOD合同仍保留输入最长40、参考目标103，输入/输出各256的拒绝上限需要联合上下文512。

## 实际短程训练

`configs/diagnostic-sft.json`固定seed17、12更新、global batch4、microbatch1、AdamW学习率0.0003、权重衰减0.01、warmup2、梯度裁剪1。样本池各条件均衡，随机抽出的48条配对不强制每种恰好各半。

在0/4/8/12步验证。选点先看验证U条件的完整答案成功数，再以四种配对的有效token平均loss破平局，最后选更早步；不使用测试/OOD选择模型。此次验证始终0/8，loss从3.6765降至3.5403，选中第12步。只能说明短程优化已执行，不能解释成任务已经学会。

从项目根目录运行，输出目录必须不存在：

```powershell
python -B labs/158-two-counter/neural_train_cli.py --config labs/158-two-counter/configs/diagnostic-sft.json --data labs/158-two-counter/data-v1 --out labs/158-two-counter/neural-runs/new-continuous --until 12
python -B labs/158-two-counter/neural_train_cli.py --config labs/158-two-counter/configs/diagnostic-sft.json --data labs/158-two-counter/data-v1 --out labs/158-two-counter/neural-runs/new-split --until 5
python -B labs/158-two-counter/neural_train_cli.py --config labs/158-two-counter/configs/diagnostic-sft.json --data labs/158-two-counter/data-v1 --out labs/158-two-counter/neural-runs/new-split --until 12 --resume
```

已有结果在`neural-runs/core-v1`。连续12与新进程5+7的完整状态逐项相同，含137个张量叶、961个普通值叶、优化器动量、RNG、采样顺序/游标、调度、累计工作与验证最优状态；四个验证文件逐字相同。第5步仍使用总预算12，游标为20。两次已完成任务复开均0新前向/反向/更新，checkpoint与导出字节不变。

检查点使用完整状态摘要和原子替换，Windows临时重命名冲突采用有界重试；进程文件锁防止同时写同一运行目录。16种坏状态检查被拒绝，包括来源/数据/config、采样位置、优化器学习率/权重衰减/动量、调度和最优权重变化。输出队列的实际进程终止与恢复另见[运行层](RUN_GUIDE.md)，不把训练更新边界的检查扩称任意中断证明。

## 真实生成与控制事件

`neural_infer.py`只接收模型、输入和调用方policy，不导入真值、生成器或训练器。贪心选择遍历完整38-token词表，没有用参考答案或合法动作掩码代选。生成事件带该前缀下实际logprob；强制和预填事件不带logprob。

缓存保存每层两组K/V。F插入ENDTHINK/ANSWER之后，两枚ID也要进入模型前缀和计算；不能因为它们没计生成，就把它们的开销写成0。S-0预填只进前缀一次。短输入的完整前缀/缓存、因果遮罩、padding与微批梯度已做机制核对。

本轮对测试8、长度OOD4、组合OOD4共16题运行13个条件，原始响应在`neural-outputs/core-v1`。**所有条件均为0/16，完整格式通过也均为0。** 部分输出反复写STATE和5，即使强制进入ANSWER也没有形成合法三数字答案。不能把F控制器正确切换阶段当成模型理解了回答阶段。

这些208条响应实际生成19,559 token，含H-0的0生成分支。全部生成token的logprob已用完整因果前缀重新计算，最大绝对误差2.3842×10^-7；重算另有192次前向，属于核查，不是新增生成。详情在[实际概率核查](../../research/two-counter-core-v1/probability-replay.json)。

## 不带训练数据的包

[12成员推理与评分包](portable/two-counter-neural-v1.zip)包含原创新训练权重、推理/评分代码、说明、许可和SHA清单。没有训练数据、隐藏真值、优化器、生成器、训练器或脚本oracle。

项目外原ID/改ID各运行13条件共416条输入，输出ID与logprob逐项一致；另走公开CLI的F-0分支16条，推理和评分仍一致。调用方policy篡改的16条响应全部失败。包外复核是真实重新推理，其工作单独记录，不重复当作新的测试题覆盖。

从包目录运行：

```powershell
python -B neural_infer_cli.py --model inference.pt --inputs inputs.jsonl --out inference-new --mode F --thinking-budget 0 --max-new-tokens 128
python -B score_cli.py --inputs inputs.jsonl --responses inference-new/responses.jsonl --out score-new.json --mode F --thinking-budget 0 --max-new-tokens 128
```

## 完整设计与未执行范围

三份配置`configs/full-sft-seed17.json`、`configs/full-sft-seed29.json`、`configs/full-sft-seed43.json`已锁2000更新、global32/micro2、warmup100、每100步验证，完整数据的每个seed有8192训练配对。**完整CPU三seed未运行。** 完整运行计划、报告与可恢复输出队列已另行实现，GPU/DDP保留设计；不能从这次短诊断推断吞吐与硬件成本。

运行计划、按条件/长度/配对汇总与可恢复输出队列见[RUN_GUIDE](RUN_GUIDE.md)，下一步将实验与Seed-OSS模型/原始资料带读正式整合。源码为项目原创；状态保存辅助函数沿用本项目Lab157并作适配，PyTorch API采用范围见研究台账。
