---
{
  "id": "lab-sparse-blocks",
  "title": "Lab140：历史选成几块，答案会丢在哪里",
  "description": "用修订档案、严格CSR和小模型梯度恢复检查，核对块预算与证据完整性。",
  "kind": "lab",
  "part": "开放模型与研究实验",
  "order": 154,
  "sourceChecked": "2026-12-11",
  "prerequisites": [
    {
      "id": "model-minimax-m3",
      "title": "MiniMax M3到M3.1",
      "link": "/zh-cn/models/minimax-m3"
    },
    {
      "id": "paper-minimax-msa",
      "title": "MSA选块与合并",
      "link": "/zh-cn/papers/minimax-msa"
    }
  ],
  "related": [
    "model-minimax-m3",
    "paper-minimax-msa"
  ],
  "sources": [
    {
      "title": "MSA原论文v2",
      "url": "https://arxiv.org/abs/2606.13392v2",
      "version": "30页文字与14图6表19式；109B/3T实验、128K质量与1M效率分开"
    },
    {
      "title": "M3固定模型卡与配置",
      "url": "https://huggingface.co/MiniMaxAI/MiniMax-M3/tree/f0e1c1e04d40177e4673a22097036854f536e9c0",
      "version": "60层配置与处理器/模板；与发布图分数差异保留"
    },
    {
      "title": "M3.1固定模型卡与配置",
      "url": "https://huggingface.co/MiniMaxAI/MiniMax-M3.1-Flash/tree/ce7f4df87d2e05262f5775f373dac4772f134041",
      "version": "2026-12-11 对回混合量化、DSpark、effort 模板和许可；多芯片指南更名，正文相同"
    },
    {
      "title": "MSA固定代码",
      "url": "https://github.com/MiniMax-AI/MSA/tree/80434d7f67877c6570ca19cac444b84bc9855dac",
      "version": "采用README/adapter/index utils与接口范围；实际paged合同与旧README不同"
    },
    {
      "title": "M3发布稿",
      "url": "https://www.minimax.io/blog/minimax-m3",
      "version": "独立正文/评测说明与静态图；OSWorld概览75.2对详细表70.06差异保留"
    },
    {
      "title": "M3.1发布稿",
      "url": "https://www.minimax.io/blog/minimax-m31f",
      "version": "2026-10-19发布文；成本图按日期/每题或整套分母区分"
    }
  ],
  "code": "labs/140-sparse-blocks/README.md",
  "hardware": "标准库练习，可选 PyTorch 和 NumPy 做 CPU 诊断，另含 CPU 到 8 卡设计",
  "goals": [
    "分开命中相关块与完整证据",
    "核对因果预算和CSR往返",
    "检查KL梯度路由与跨阶段恢复"
  ]
}
---

# Lab140：历史选成几块，答案会丢在哪里

先读[M3/M3.1专题](/zh-cn/models/minimax-m3)和[MSA带读](/zh-cn/papers/minimax-msa)，再用下面的档案任务亲手检查。

## 1. 先做一次档案查询

档案先记录“键3的值是12”，中间改成27，末尾又堆了许多别的键。问题要求最后有效值及其记录编号。只看最后几个token容易漏掉修订；选中了含键名的块，也可能把下一块中的值漏掉。

本实验把问题拆成两层。程序对照用公开的键匹配和时间顺序规则选块，观察预算与边界如何影响证据。微型decoder则检查索引器的梯度、因果遮罩和恢复状态。前者的答题分数不是语言模型分数，后者的三步诊断也不是训练完成后的能力评测。

## 2. 数据里有什么

512个原创世界各有24–96条按时间排列的键值修订，键有16种、值有64种。每条记录保存ID、修订号和前一个版本ID；答案是目标键的最后可见修订值及证据索引。按世界哈希划分320训练、96开发、96测试，两个视图跟随同一个世界。

compact视图直接编码，offset视图在开头多放3个FILL token，保持记录顺序和答案，只移动块边界。它们共享任务模板，不是两份独立世界，也不称为格式分布外泛化。固定128项教学词表，每记录两个token，最长完整输入加目标203token；这不是MiniMax tokenizer。

数据文件中worlds保存记录，answers单独保存金标准；训练请求输出4个目标token：值、EVIDENCE标记、证据序号、EOS。测试答案用于固定控制的计分，不用于索引器训练或挑选参数。

## 3. 不装第三方包也能运行

下载[Lab140完整练习包](/labs/140-sparse-blocks/sparse-blocks-v2.zip)，按[SHA256清单](/labs/140-sparse-blocks/SHA256SUMS.txt)核对。解压后在目录打开终端，使用Python 3.10或以上。可先读[独立说明](/labs/140-sparse-blocks/README-v1.txt)和[来源与许可](/labs/140-sparse-blocks/SOURCES-v1.txt)。输出目录已存在时程序拒绝覆盖；重做请换目录名。

```bash
python -B build-data.py --output my-data
python -B check-data.py --data my-data --output my-data-check
python -B run-reference.py --output my-reference
python -B run-retrieval.py --data my-data --output my-controls
python -B resource-budget.py --output my-budget
```

前两步生成并检查世界、修订链、答案证据、划分与校验值。第三步做严格CSR往返、因果选块和LSE合并。第四步运行全部预登记几何组合，输出逐请求controls.jsonl和分组summary.json。最后一步只有公式估算，没有硬件实测。

参考结果保存在data-v1、data-check-v2、reference-v2、control-v1、budget-v1。便携包带有当前脚本及这些参考结果，可逐项比较新输出。

## 4. 先选块，再反向找query {#strict-csr}

每个GQA组独立打分，但同组query头复用选择。先遮未来token，再取每块max，最后选TopK；当前块占一个名额。k=1时只剩当前块，不能再偷偷追加一个远程块。

reference.py把query→block选择转换为block→query的CSR。row_keys明确记录所属batch与块号，按块号优先、batch其次排列；各行存该batch局部query编号并严格升序。不同batch都可以有query0，不能把它们当成同一条query。

JSON快照既检查SHA，也检查内部类型、索引范围、重复、因果性和预算。改完坏数据再重新算SHA，仍应被结构验证拒绝；哈希只能证明字节身份，不能证明内容正确。

局部注意力输出按LSE加权合并。两个单token块logit为0、ln9，value为0、10时，局部均值得5，正确结果是9。参考脚本对不等长批次、不同offset、块大小和预算做27组场景、1152次数值对照。

<SparseBlocksLab />

[严格CSR参考结果](/labs/140-sparse-blocks/reference-v2--results.json)、[JSON快照](/labs/140-sparse-blocks/reference-v2--csr-example.json)和[独立源码](/labs/140-sparse-blocks/reference.py.txt)保留全部边界。

把入选块展开成位置以后，先按[文档边界的限制](/zh-cn/course/09-modern-architectures/hybrid-attention#文档边界必须约束每一层)再过滤一次。若一块中有当前文档的开头和上一篇的结尾，整块读入内存不等于允许查询使用上一篇的答案。

## 5. 为什么同样的k=2会有79与96

下表来自固定测试集96个世界、块大小4。dynamic_program给已知匹配键及其值更高分，并按记录新旧排序；它是写明规则的程序，没有学习权重。

| 视图 | 预算k | 方法 | 答案和证据全对 |
| --- | ---: | --- | ---: |
| compact | 2 | 完整记录 | 96/96 |
| compact | 2 | 最近块 | 0/96 |
| compact | 2 | 键匹配程序 | 79/96 |
| offset | 2 | 键匹配程序 | 96/96 |
| compact | 4 | 最近块 | 25/96 |
| compact | 4 | 键匹配程序 | 96/96 |

compact中一部分键和值恰好跨块，当前块占一名额后，仅一个远程块不够同时包含两者。移动3个前缀token就改变了边界，但没有改变问题知识。这个结果说明要检查“证据是否完整”，不能只统计“相关块是否命中”。[分组汇总](/labs/140-sparse-blocks/control-v1--summary.json)和[逐请求控制记录](/labs/140-sparse-blocks/control-v1--controls.jsonl.txt)可查。所有3块大小×3预算×3方法×1024请求共27648项控制都保留；没有从测试集只挑成功案例报告。

## 6. 可选的PyTorch小模型检查

索引模型会用参数摘要核对恢复结果。这一步还需要 NumPy。请在独立环境安装包内的 CPU 依赖。安装时需要联网。先检查三个整数能否打印为 `[0 1 2]`，再做模型检查。

```bash
python -m pip install -r requirements-cpu.txt
python -c "import torch, numpy; print(torch.arange(3).numpy())"
python -B check-model.py --data my-data --output my-model-check
```

模型97280参数，2层、隐维64、4Q/2KV、head16、FFN128、词表128。每层索引有2个query头、1个共享key头。它用完整矩阵加mask实现数学参考，**不具备GPU稀疏kernel的计算节省**。这里按目标token平均LM、按有效query与组平均每层KL，再把层损失相加：

$$
\mathcal L=\frac{\sum_b\sum_{t\in\mathrm{target}_b}-\log p_\theta(y_{b,t}\mid x_{b,\le t})}{\sum_b T_b}+\lambda\sum_\ell\frac{\sum_b\sum_g\sum_{i=1}^{N_b}\operatorname{KL}(p_{\ell,b,g,i}\Vert q_{\ell,b,g,i})}{H_{kv}\sum_b N_b}.
$$

T_b是4个目标token的数量，N_b是有效输入query数量；两种分母不同，padding不参与。拆microbatch时应沿用各自的全局分母。

检查验证：LM不会穿过离散选择更新索引器；教师与索引输入detach后，KL只更新四个索引投影；故意移除输入detach会让骨干收到KL梯度。整batch与microbatch用各自全局LM/KL分母归一化，梯度应一致；全选时与dense logits一致，未来token改动不影响前缀，padding不改变目标。

诊断连续更新3步，第1步为完整注意力warmup，之后稀疏；在第1/2步各保存内存快照，恢复RNG、优化器、学习率调度、数据身份和阶段后重放。每次完整诊断实际20模型前向、14反向、6更新调用（含重放），最长连续3步；没有生成答案或完成200步训练。[实际诊断结果](/labs/140-sparse-blocks/model-check-v3--results.json)与[诊断程序](/labs/140-sparse-blocks/check-model.py.txt)可核对，权重快照不随包分发。

<ProbabilityMergeLab />

## 7. 完整训练与资源设计 {#full-design}

也可下载[独立八节设计](/labs/140-sparse-blocks/training-design-v1.txt)和[资源公式估算](/labs/140-sparse-blocks/budget-v1--estimates.json)。三步诊断不替代完整训练、生成评价或GPU测速。

### 1. 问题与预登记

分别检验因果/预算合同、选中支持上的数值与梯度、在固定任务质量下的速度和内存。开始前保存生成器、数据SHA、split、seed列表、注意力模式、KL权重、预算和停止标准。预设CPU训练seed140/141/142、200更新、有效batch16；禁止看测试后改变块数再称首次留出结果。

### 2. 数据、目标与泄漏边界

512世界、24–96记录、修订链；world哈希320/96/96，compact/offset两个视图整体归同一split。128项原创整数词表、最长203token；目标4token，包括值及证据序号。通用格式复用，不能称格式OOD。

CPU模型诊断只取训练集前4世界的8请求；程序控制对全部预登记组合报告全部划分，它不执行模型选择。若做完整训练，训练读取train请求，开发只用于预设早停/配置选择，测试在选定后一次评价。每世界两视图是配对数据，bootstrap以world为单位，不把1024视图当1024独立世界。

### 3. 四个对照与训练设置

上面程序控制的local仅保留最近块，下面训练对照的local保留首块加最近块，二者需要分别报告。共享初始化、数据顺序、目标token数，对照完整注意力、固定首块加局部块、从第0步稀疏、前20更新warmup再稀疏。模型为2层、宽64、4Q/2KV、head16、FFN128、dropout.1、Bk16/k4。普通FFN用来隔离注意力，不冒充MoE；训练完整矩阵mask参考不代表稀疏算力实现。

AdamW lr3e-4、betas(.9,.95)、weight_decay.1、clip1；正式200步训练预设固定学习率或另注册衰减，不能混用诊断StepLR每步.9曲线。LM按目标token总数归一化，KL按各层组/query项的共同有效分母归一化并求层和；采用0.1权重。小batch梯度累积时分别使用全局LM与KL分母，不把microbatch均值直接平均。

单独消融KL0/.1/1、输入detach与教师detach，不同时改变多个因素。非可微TopK只作路由；索引器靠KL更新。warmup对完整支持训练索引，之后在选中支持对教师逐头归一化再平均。明确局部自块占k名额、tie按块号稳定处理。

### 4. CPU诊断与结果标准

标准库做27场景CSR往返及1152合并对照，精度阈值1e-10；KL有限差分ε1e-6、误差1e-8。负例含重复/乱序/跨batch范围/布尔行号/损坏SHA/无当前块，重新算SHA也不能绕过结构检查。

PyTorch检查LM与KL梯度路由、故意不detach的反例、batch/microbatch等价、全选=dense、未来不影响前缀、padding不改变loss。3更新只用于跨阶段恢复，重放计入真实调用总数；不能根据三次下降宣称任务学会。完整训练后才报告自由生成的值正确、证据正确、格式合法及整任务全对，所有失败计入分母。

### 5. 单GPU：先正确再计时

普通CUDA GPU可运行教学参考，SM100才考虑固定上游kernel。锁MSA80434d7、CUTLASS子模块/依赖/驱动/CUDA/torch；不根据旧README安装成功就宣称forward可用。当前采用接口为D128，G1/2/4/8/16，k4/8/16/32，paged K/V[num_pages,Hkv,page_size,D]，page_size等于块大小，必传cu_q/cu_k与page_table。输入BF16/FP8，FP16只属于partial选项。

序列2K/8K/32K、batch1/4起步；估算峰值并留余量后再长上下文。FP4对照反量化参考，分别检查选择变化与同支持的attention误差。decode从Sq1开始，Sq8时按调度合同检查尾页整组和KV≥Q；原文随机长度示例不直接作为合法数据生成器。

JIT/加载/冷启动单列，warmup10、测量50次×5组，CUDA events同步，报告中位/p90与范围。index、TopK、CSR/schedule、attention、combine、端到端各列，端到端直接测，不相加各段分位数。固定cache复用、scale reorder与allocation计时范围。记录OOM和异常，改变输入规模必须新建run。

### 6. 2/4/8 GPU扩展

训练DDP从2→4→8卡，每卡batch×卡数×累积保持全局16；按world分片，最后不齐batch按实际token归一化，验证单卡相同全局batch与多卡更新误差。记录通信、同步和优化器状态。变化全局batch时另立对照，不混入固定batch速度表。

推理TP/EP与KV分片是另一个实验，仅采用对应框架明确支持的版本。分别列权重、KV、临时buffer、专家通信、跨卡收集与端到端延迟；总显存不能直接当可用单卡内存相加。DSpark须有兼容draft/target与采样验收逻辑；记录提议数、接受长度、验证开销和分布/质量，block7不能承诺7倍。

不默认运行428B权重或租GPU。公式估算只给输入假设和单位，硬件缺失时保留完整可执行方案与未测状态，不生成假日志。

### 7. 可复现记录与恢复

每run记录源SHA、数据SHA、split、seed、配置、软硬件、dtype、时间、前向/反向/更新次数、目标token数与指标单位。checkpoint含模型及索引器、优化器、scheduler、RNG、数据游标、warmup阶段、累计token和来源身份；只存权重不称完整训练恢复。

诊断在1/2步保存内存状态后重放至第3步，检查随机batch/dropout、LR、损失和参数SHA完全一致。生产GPU允许声明的数值容差并记录非确定性，不默默改容差。拒绝损坏摘要、缺索引器、空优化器、错误阶段/游标/数据集/调度器。持久化训练入口若后续实现，应原子写入临时文件、校验后更名，旧checkpoint保留。

### 8. 报告、便携包与验收

标准库命令与可选torch诊断须在包外中文空格路径运行；包中包含当前源码、数据/参考结果、SHA、README、设计、来源和许可，排除上游快照/依赖/模型权重。检查结果的计数涵盖重放，包外复跑另外计数。

质量报告同时列完整模型/稀疏模型的配对任务结果及三seed，按world做bootstrap；PPL、证据召回、相对TopK质量召回、绝对质量覆盖各用正确分母。报告全部预登记设置与失败，不从最好一条曲线推断普遍结论。从CPU正确性检查起步；完整训练和多GPU路线应在资源与记录条件具备后分别执行。

## 8. 六个自查问题

<details><summary>为什么两个视图必须按世界一起划分？</summary>它们共享同一组事实和答案，只移动前缀。拆到训练与测试会把同一世界泄漏到留出集。</details>

<details><summary>当前块加k个远程块，还是一共k块？</summary>一共k块。当前块占一个名额；k=1就没有远程名额。</details>

<details><summary>重新计算坏CSR的SHA，是否就能恢复？</summary>不能。还要满足行身份、指针、局部query范围、顺序、因果性和预算等结构合同。</details>

<details><summary>程序控制96/96能证明MSA模型会全对吗？</summary>不能。程序直接使用写明的键匹配和时间规则，没有学出索引器，也没有语言模型生成。</details>

<details><summary>KL教师应该先平均logit吗？</summary>不应该。先在选中支持上对各query头独立softmax，再平均概率；索引输入与教师都需要按设计detach。</details>

<details><summary>保存模型权重，为什么还不算完整恢复？</summary>优化器、调度、RNG、数据游标与warmup阶段也会影响后续更新；本实验检查恢复后的结果与连续执行一致。</details>
