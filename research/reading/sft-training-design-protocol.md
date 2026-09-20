# Lab54：从第 60 步权重开始做小规模 SFT——待审定设计

2026-09-20，`/root/olmo_lab_review`。**只完成设计、原文件阅读、可信本地检查点元数据读取和数据计数；没有实例化模型、前向、反向、优化器或 SFT。** 本文件供 root 审定后再授权实施，不是正式实验报告。

## 1. 这个实验回答哪一个问题

同一批问答、同一份起始权重、同样的数据顺序和更新次数，如果一支练习整段对话的接续，另一支只给助手回答与回答结束符计分，训练过程和评估会怎样变化？

比较的是两种**计分目标**在固定设置下的结果。输入曝光和更新数一致，监督 token 数不同；训练 loss 的分母与对象不同，不能把两支 batch loss 的高低直接当优劣。统一以助手区域的验证 NLL 选择各自快照。它不是对所有数据、学习率、训练预算都成立的目标优劣证明。

底座是 Lab30 已保存的微型字符模型；我们只做分钟级规模的 CPU 教学实验，不预言输出能读懂问题或掌握未见知识。固定预算走完，输出差也保留。不另塞一条继续预训练分支：第八编已有对应实验，本篇聚焦 SFT 的数据、目标和完整训练合同。

## 2. 继承哪一份模型，哪些状态不继承

固定读取 `labs/30-first-lm-training/outputs/formal-20260920/best-for-generation.pt`，SHA256：

`9cfc1e6f51795a71918c2497872f1869aacd9c8bf11d04907860c315b2b7429b`

本次以 `weights_only=True` 实际读取了键、配置、身份、全部 tensor 形状/numel。其 schema 是 `lab30-inference-v1`，选中 step60，原词表 283，参数 44,608，CPU float64；**没有 optimizer 或 sampler**。所以这是从已有权重开始一个新训练阶段，新建 AdamW、从 SFT step0 开始计数；不是恢复 Lab30 第 60 步继续走第 61 步。

只读复用 Lab28 `decoder.py`，固定 SHA `446c6f866c3ca20fd4d690a1d5c24c73248e7bb90e9beac49ddb19dc589510b1`。模型仍为 2 层、宽度 32、4 heads、FFN 128、可见输入上限 32，学习式绝对位置表保持原 32 行。没有 Dropout、KV cache、独立 padding 注意力或位置扩展。Lab30 的 `BatchStream`、CPU 配置、状态比较等可只读导入其固定接口；新对话协议与 SFT Trainer 另写，不改原 `Trainer`。

不会加载 Lab30 的 `last.pt` 当底座，也不会根据 SFT 表现改选原 200 步权重。完整来源身份和实际阅读范围在 `sft-training-design-protocol-audit.json`；不是把已有检查报告转称本次全套复验。

## 3. 词表怎样增加，而不移动旧编号

原 283 行完全保留：PAD0、UNK1、BOS2、旧 EOS3 及原训练字符。先按固定顺序追加三枚协议 token：USER283、ASSISTANT284、EOT285，再追加**只从新 train 消息正文收集**、原词表未有的字符，按 Unicode 码点排序。候选数据得到 39 个新字符，最终 V=325。

`sft-training-design-vocabulary.json` 是具体 ID 表；train-only 原则不因验证/测试存在未知字而改变。未见字符继续映射成旧 UNK1，同时保存原文字、位置、角色、是否计分。普通正文中的尖括号协议串与控制字符直接拒绝，协议 token 由结构化 role 生成，不在内容字符串里搜索 `assistant`。

初始化合同：

1. 创建结构相同、V325 的模型；在独立 RNG 范围内创建，不能扰乱随后训练 RNG。
2. 原所有非词表 tensor 原样复制，包括位置表；输入 embedding 和输出 head 的前 283 行原样复制。
3. 新 42 行使用独立 CPU generator seed54017，依次抽输入 embedding 新行、输出 head 新行；float32 正态均值0/std0.1，再转 float64，保持与 Lab28 原初始化精度约定衔接。输入/输出行各自抽样，不绑定。
4. 保存共享 expanded-step0 权重身份，再深复制给两支；任何一支训练都不能修改另一支起点。

参数变为 `26496 + 64×325 = 47296`，增加 `42×32×2 = 2688`。权重、梯度、Adam 两份矩估计四份 float64 参数形状张量合计 `47296×8×4=1513472` 字节；不是进程峰值，没计激活、Python/PyTorch、模型副本和报告。

需要分别验证两件事。对只含旧 ID 的输入，旧 hidden 与旧类别 logits 在数学上保持一致；复制行要求 `torch.equal`，实际前向因不同 GEMM 输出宽度可能有浮点舍入，用 CPU float64 `atol=rtol=2e-12` 对旧 logits 核验。**旧概率不保持不变**：

\[
p'_i=\frac{e^{z_i}}{\sum_{j<283}e^{z_j}+\sum_{j\ge283}e^{z_j}},
\qquad
L'_i-L_i=\log(Z_{\rm old}+Z_{\rm new})-\log Z_{\rm old}.
\]

独立用 log-sum-exp 检查这个分母变化。新行尚未训练也会占概率质量，旧域 NLL 变化须拆成“扩词表造成的变化”和“后续 SFT 造成的变化”。不能把 step0 扩表代价叫灾难遗忘。

## 4. 数据已经具体写好，划分单位是知识组

具体数据为 `sft-training-design-data.json`，SHA `a0a26dace49b3e0eab9af2261f71fe9851326eb699169004607e63b1c201a79f`。20 个人工划定的基础知识组，每组各有一条单轮和一条两轮对话，两种表达全部留在同一 split：

|划分|知识组|对话|助手回答轮次|full目标/遍|assistant目标/遍|输入长度|
|---|---:|---:|---:|---:|---:|---:|
|train|12|24|36|526|165|13–32|
|validation|4|8|12|182|62|14–31|
|test|4|8|12|160|45|13–27|

训练组为整数、小数部分；字符串；布尔值；字典取值；元组元素绑定；集合去重；注释；列表追加；容器长度；range 结束边界；整数余数；正整数整除。验证组为变量赋值、代码缩进、零除数、逻辑与；测试组为字节位数、矩阵转置、十进制进位、绝对值。正整数整除只讨论非负示例，元组题讨论换元素绑定，不宣称元组里的可变对象内部也不可修改。

例如字典组的两轮是：

```json
{
  "id": "dictionary_lookup-two_turn",
  "split": "train",
  "knowledge_group": "dictionary_lookup",
  "messages": [
    {"role": "user", "content": "字典怎样取值？"},
    {"role": "assistant", "content": "按键。"},
    {"role": "user", "content": "键对应什么？"},
    {"role": "assistant", "content": "值。"}
  ]
}
```

这些文字为设计独立撰写，没有把 Lab30 原笔记逐句换成问题。概念仍属于编程和学习主题；某些词和概念可能已在底座旧数据出现，故新 test 的独立性只指**未用于这次 SFT 训练或选模**，不是“底座从未见过任何相关知识”。知识组由人定义，也不意味着各组在语义上完全无关或来自独立真实用户分布。

正式预注册前一次纯长度检查发现元组两轮有34项，超过 full 长度33，于是把表述改为更准确的“换元素绑定”；同时移除了与 train 的 range 右边界原则过近的原切片验证候选，改为缩进组。这些发生在任何 SFT/前向之前，且第一次失败没有产出正式数据文件。当前这份 JSON、划分、词表和预算冻结后，不看模型结果再改。

## 5. 两个目标共用同一串输入

每个完整对话：

```text
BOS USER 问题 EOT ASSISTANT 回答 EOT
```

两轮则接第二个 USER/ASSISTANT 轮次，BOS 仅开头一次；**不额外附旧 EOS**。每条消息都以 EOT 结束，但 assistant-only 只监督每段助手内容和该段 EOT，两个助手轮次都监督；用户 EOT 不计分，角色头不计分。full-sequence 从完整序列位置1起的全部真实 token 都计分，包括角色头、用户内容和全部 EOT。

先在完整序列上构造 label，再只移位一次：`inputs=full_ids[:-1]`、`targets=full_labels[1:]`。Lab28 `language_loss` 接受已移位 targets，不再内部 shift。回答首 token 由它前面的 ASSISTANT 位置预测，回答 EOT 由最后一个回答字符位置预测。最后的 EOT 作为目标而不必出现在 input 中。

每条对话独占一个 batch 行，当前没有对话 packing，不存在跨样本注意力。每批最多4条，只右 PAD：补齐 input=0，补齐 target=-100。有效位置通过因果注意力不能看右侧 PAD；左 PAD 明确不支持，不能把新协议默默套到左 PAD。模型 softmax 始终包含325类，忽略位置不等于删掉输出类别。

非空内容、严格 user/assistant 交替、消息数2或4、结束为assistant、没有重复 id、每组只在一个 split 等都在数据准备时检查。**full长>33整条报错**，不截断、不补伪EOT、不扩位置。全忽略或无回答样本在预处理时拒绝，不通过跳过样本改变固定曝光；一个batch无有效目标则禁止更新并报错。每条样本及每批都保存有效输入、full目标、assistant目标和padding数量。

每次 optimizer 更新用当前批计分 token 的总NLL除以其目标数。完整评估先累计总NLL/总有效目标，最后除一次；不平均batch mean，不平均PPL。用户目标被忽略时，其logit没有对应直接loss梯度，但其输入 embedding 仍可经上下文影响回答。

## 6. 固定训练预算与什么才算相同

具体配置在 `sft-training-design-config.json`。每支240步，batch4，24训练对话，每轮6步、共40轮；每轮独立重排但两支使用相同 `shuffle_seed=54101` 与排列流。全局seed20260954；没有按表现择种子。

两支都采用 fresh AdamW：恒定 LR `.001`，betas `(.9,.95)`，epsilon `1e-8`，weight_decay `.01`，foreach=False，所有参数一个组；全局梯度二范数裁剪1，非有限loss/梯度直接失败。无 scheduler、无梯度累积、无 dropout；全部参数都训练，这与1004的LoRA问题分开。

|相同项|具体值|
|---|---|
|底座与新行|同一 shared expanded-step0 深拷贝|
|输入、顺序与padding|相同24对话、相同每步样本ID与批形状|
|更新与非PAD输入曝光|240步；每支21,040次输入token呈现|
|优化器设置与剪裁|相同固定设置|

不同项是目标mask：full-scored总呈现 `526×40=21040`，assistant-scored `165×40=6600`。这不是监督token预算相同，更不是相同梯度方向或有效步长；同一LR不代表同等最优。角色头/用户问题的loss也是full目标一部分，不能仅称“回答加权程度的区别”。

分钟级为这个规模的预算目标，不是已测时间承诺。实施阶段先做2步机械冒烟和协议检查，只查有限值、写入、恢复，不打印或查看新heldout NLL/生成；仅修真实工程错误，不改seed/语料/正式步数/学习率来追求结果。修改代码后的固定源码SHA要重新冻结，旧试跑如有输出保持历史状态。正式两支不自动重试换种子；失败保留并按具体工程问题说明。

## 7. 选模、测试、保留探针与生成怎样隔开

第0、20……240步分别评完整 train 和 validation。每支都用**相同assistant区域目标**的验证NLL选最早严格最低值，包括step0；只选各自检查点，不提前停止240步。full分支的优化目标仍是full loss，与统一验证指标不同，日志名称不得混用。

两支完成240步后，先落盘候选选模记录与两份 selected 权重SHA，**再开启一次新heldout阶段**。预先比较三份固定模型：shared expanded-step0、selected full、selected assistant；不在test上再选哪一支，也不评价全轨迹test再挑点。审校软件以后可以重算同一冻结结果，但那是软件验证，不是额外调参。

共同基线是V325均匀概率，以及仅由165个训练assistant目标估计的加一unigram：分母 `165+325=490`，EOT在训练assistant目标出现36次，概率为`37/490`。基线不读验证/test频率。都在同一助手目标集合计分，不能用full训练词频却叫assistant目标基线而不解释。

旧任务只做**原训练域留存探针**：Lab30原24篇及原16/4/4标签名分别列出，但都不是新test。重新读取其原283词表、原UNK映射、原32窗口分段、原EOS目标；即使某个旧未知字恰好被SFT新增，也继续按旧合同映射UNK，避免比较过程中换标签。

旧探针对照四份模型：原step60、expanded-step0、两个selected SFT。对于expanded模型仍用完整325类softmax计旧目标；先比较原→扩表，再比较扩表→SFT。探针不参与选模，不等同全部能力遗忘测验。缺推理、事实、工具等任务证据时不写通用能力结论。

## 8. UNK、完全匹配与窗口预算已预先数清

所有参考答案都包含自己的EOT目标。验证62个助手目标包含6个UNK；test45个包含7个UNK。若只数答案正文，不把12个结束符充作已知字符，覆盖情况为：

|划分|正文可表示字符位置|可完整表示的答案|原字符串EM的词表上限|
|---|---:|---:|---:|
|train|129/129|36/36|100%|
|validation|44/50=88%|7/12|58.33%|
|test|26/33≈78.79%|6/12|50%|

这只是固定字符词表的**表示上限**，不是模型预测结果。即使全部可表示，仍可能全部答错。报告必须分别保留：

- 原字符串EM：输出内容逐码点与参考原文相同，且按EOT正常结束；出现UNK或其他协议token即不算正常正确，不能把UNK代替未知汉字算对。
- UNK规范化token EM：生成内容ID及EOT与映射后的参考ID完全相同。它可能合并不同原文，只是有损表示诊断，不可称知识正确率。
- 所有assistant目标的总NLL/数量、UNK数量，以及内容和EOT分项；主指标仍保留全部目标。
- 答案字符覆盖度、完整可表示答案比例、EOT停止率、生成协议token异常率。语义等价但措辞不同的答案会被严格EM判错，EM不是全面语义评测。

生成只用原始全词表贪心，不过滤PAD/BOS/旧EOS/USER/ASSISTANT来隐藏错误。遇EOT285停止；其他特殊token保留在原始ID与可读输出中并标记格式异常，旧EOS3不作为新的停机条件。所有输出保存，不搜温度/seed、不挑好句。

每个被评assistant轮次的prompt是该轮ASSISTANT头之前的完整历史加该头；前一轮assistant用**参考真值**，须明确这是gold-history条件生成，不是模型自说两轮的交互能力。第二轮的EM不能掩盖第一轮错误：本次不报告两轮自由滚动会话成功率。

给定prompt长P（1≤P≤32），新增上限为 `min(12,33-P)`。每次前向输入最多32项，最后允许从32项预测第33项，随后不可再前向；不裁历史、不重置位置。所有参考内容+EOT已在纯长度审核中确认能放进各自上限。train最小cap5、validation最小7、test最小8；最大参考回答含EOT分别10/8/6。不要对所有问题统一写“生成12项”，长prompt可用余量更少。

最终对三份固定模型生成所有train/validation/test答案轮次，test只在上述最终阶段运行。可读页面展示固定次序的完整表或固定前几个ID，完整原始生成始终保留。若另加“第一轮用模型输出”的双轮演示，必须另立字段与停止/截断合同，不能混入本次gold-history主指标；当前设计不要求这个额外实验。

## 9. 新检查点：相同权重不是完整恢复

新schema `lab54-sft-training-v1`，只在一次更新完成且梯度清零后保存。必要字段：

|状态|具体内容|
|---|---|
|身份与协议|底座权重SHA、Lab28/Lab30复用源码SHA、新trainer/protocol/data/config词表SHA、扩表规则与shared起点tensor身份、branch、schema|
|当前计算|model、AdamW完整状态/步计数、训练配置/模型配置、step、训练模式、dtype/设备/线程/软件版本|
|数据进度|本轮order、cursor、epoch、独立shuffle generator state、固定样本id顺序、24/4规模|
|随机状态|Python/Torch全局状态；初始化独立seed和生成greedy规则在配置中|
|历史与选择|每步样本索引/三种目标计数/loss/grad范数/LR、固定train/validation评估、best step/value及权重快照、尚未执行新test的状态|

完整恢复先校验schema/branch/配置/源身份/词表行序/数据结构，再深复制传入状态，构造对象并装模型、优化器、stream，最后还原RNG。不要让第二次加载同一个Python字典时，第一次恢复后的optimizer tensor原地改动该字典。step0优化器没有矩是合法初始状态；step>0必须有与参数相符的状态。

每支连续240步作为参考。另从同一共享起点训练83步，实际写磁盘新目录，再由另一个进程读取`last.pt`走157步到240。83是本轮第5批之后，cursor20；第84步完成本轮，85跨到新排列，因此既核下一次更新84，也核下一次洗牌85。最终比较所有model/optimizer/stream/RNG/log/history/eval/best逻辑状态逐tensor相等；路径和wall-clock不属于数学状态，单独记录不作相等要求。

`best-for-generation.pt` 另用 `lab54-sft-inference-v1`，只保存选中权重及推理必需协议，禁止当完整恢复输入。旧Lab30 `.pt` 也不能直接交新restore；唯一允许入口是声明的新阶段初始化。partial83或工程2步输出不得触发新test、test基线或test生成。

## 10. 针对新协议的检查，不再逐个参数穷举差分

以下是**待实施的验收设计**，现在没有执行这些训练/梯度检查：

1. **来源/扩表**：读固定SHA，核原参数44,608、新47,296；原行/其他tensor逐位不变，新行不绑定；修改一个新增行、挪旧ID或换底座时应识别。
2. **旧logits与分母**：至少两种旧ID输入、不同长度，比较旧logits，并独立用log-sum-exp核扩表NLL增加量。不能只比较最可能字。
3. **数据分组**：组与split一一对应，重复知识组跨split报错；只从train收集新字。加一枚仅存在于验证副本的字符，词表身份不变且OOV记录增加。
4. **单/双轮手表**：使用与正式问题无关的短符号夹具，逐格独立列期望输入/target；核两段assistant EOT都计分、USER EOT不计，full则全部非BOS真实token计分。独立列表核每条样本的边界与目标数。
5. **shift与因果**：首回答由ASSISTANT位置预测；故意双shift反例应与期望表不符。改未来回答字符不影响更早logits；先前用户输入改变可影响回答。
6. **mask与梯度**：随机小logits独立核`m/M*(p-onehot)`，ignored输出位置直接梯度为0；在真实decoder的一条短样本核用户输入表示对回答loss的梯度路径仍存在。
7. **少量方向差分**：只在新增USER embedding行和新增EOT head行的两个固定方向做float64中央差分，epsilon1e-5，误差准则abs2e-7+rel2e-5；避免数千参数坐标检查。失败先查协议/数值，不选另一个方向掩盖失败。
8. **右PAD与分母**：与未补齐逐样本前向比较真实位置，ignored PAD梯度为0；长短答案按总token计平均。造PAD/EOT同号的纯标签夹具，以真实位置/role标记保留EOT，正式ID仍分开。
9. **非法输入**：空消息/空助手/全ignore、乱序role、重复ID、控制串、full长度34、左PAD都明确拒绝。正式data零超长/零空目标；不偷偷过滤改变预算。
10. **实际更新**：同样第一批下两支都从同一模型开始，有真实参数改变，目标数不同；每步清空梯度，初始optimizer空而非旧Adam状态。保存每步样本ID、有效input/full/assistant/PAD数，核完整40遍及21,040/6,600呈现数。
11. **公共评价**：不调用训练loss函数的标准库log-sum-exp聚合核selected两支少量位置与完整assistant总NLL；unigram用独立Counter。完整模型独立前向可参考已读Lab30 `manual_forward` 合同另写或固定引用，但若引用必须说明独立性只在协议/目标聚合，不能冒称又独立重写全部模型。
12. **选模/测试闸门**：合成验证轨迹含并列和step0最好，确认最早严格最低；partial无新test字段或为明确未执行。两支selected hash先固定，再计算三模型一次heldout；修改test不得影响选模快照。
13. **覆盖/EM**：两个不同原字都映射UNK的例子，token EM可相等、raw EM不得算对；可表示但措辞不同也不等于raw EM正确。核EOT/非法标记/上下文停止原因和每prompt cap。
14. **磁盘恢复**：两支都做83→84/85→240、重复恢复同一个解码字典、新进程/不同cwd恢复。模型、Adam、stream、RNG、逐步日志/公共评估/best状态逐位相等。
15. **拒绝不完整/错身份**：best-only、旧Lab30状态、缺optimizer/stream、错branch/mask/vocab/source/data/context/dtype、错step/history/eval顺序/选模、非法permutation/cursor逐项反例。不要只核shape后接受另一目标的状态。
16. **磁盘保护与校验边界**：旧目录存在即拒绝、源变化即拒绝；输出保存sha清单。单字段篡改副本应拒绝，验证器拒绝的是固定包/合同违规，不宣称对能重写全部hash的恶意伪造提供签名级认证。

## 11. 文件与运行接口建议

待 root 授权后才创建 `labs/54-small-sft/`：`data/dialogues.json`、`config.json`、`protocol.py`、`train.py`、`checks.py`、`verify_saved.py`、README、requirements 和独立输出目录。原Lab28/30文件按路径固定SHA只读导入。`protocol.py` 负责角色/词表/目标/计数；`train.py` 负责新初始化、两目标、公共评估、完整恢复和最终报告；`verify_saved.py` 独立重建协议/部分函数式前向并检查恢复。

建议CLI合同（尚不存在，不应现在执行）：

```text
train.py --branch full_sequence --until-step 240 --output outputs/full
train.py --branch assistant_only --until-step 240 --output outputs/assistant
train.py --branch assistant_only --until-step 83 --output outputs/assistant-step83
train.py --resume outputs/assistant-step83/last.pt --until-step 240 --output outputs/assistant-resumed
train.py --finalize --full-run outputs/full --assistant-run outputs/assistant --output outputs/comparison
verify_saved.py --comparison outputs/comparison --output outputs/verification.json
```

恢复时branch从checkpoint读，禁止另传冲突branch。`--until-step`是SFT总步数上限，不是额外步数。数据/源路径由脚本自身定位，用户相对输出/恢复路径相对调用cwd；完整报告中分开`new_task`和`old_domain_probe`。冻结权重SHA、指标分母、全部坏输出和设备/软件/实际wall-clock必须保留。

## 12. 1003 详细纲要与六题

建议标题“让小模型练习回答：完成一次可恢复的 SFT”。不是本轮已写正文。

1. 从第七编保存的step60文件打开，先看到它没有optimizer，说明新阶段与恢复两回事。
2. 用数据JSON中一条单轮、一条两轮展开，连接1002的角色/同一输入/两个目标；表中打印实际ID、full mask、assistant mask和单次shift。
3. 读者会遇到新USER/EOT编号，逐行解释283→325、44,608→47,296、旧logits保留而概率分母改变。
4. 固定数据组、UNK和context32；展示覆盖度上限，交代为什么不能看到test新字就补词表。
5. 跟着一批走完fresh AdamW更新：先算目标数，再算loss、反向、剪裁、保存。两支同曝光不同监督量，把学习曲线标签写清。
6. 在固定240步结果落地后，根据共同验证指标读best；并排看三模型同一heldout与旧域留存探针，不把旧文本改称新test。
7. 把坏输出、EOT失败、raw/token EM差别、gold-history第二轮限制讲清；不由几十问答得出聊天能力。
8. 真写83步检查点、另进程继续至240，从下一步84和跨轮85看恢复是否接得上。

六题的预定计算目标：

- **题1 扩表参数**：42新行、两个32宽表，求2688新参数与四份float64增加86,016字节；说明不是峰值内存。
- **题2 保留logit仍变loss**：指定旧归一化和Zold=4、新和Znew=1、旧目标exp(logit)=2；概率1/2→2/5，loss增加ln(5/4)，权重没训练也能变。
- **题3 两轮标签**：给完整两轮短符号序列，列full/assistant目标位置并含两枚assistant EOT；再仅监督最后轮，说明分母/目标变了。
- **题4 同步数不同预算**：每遍526/165目标、40遍，求21040/6600及比例；解释为什么不能说监督token预算匹配。
- **题5 UNK与EM**：12个test回答只有6个可完整编码，求原文EM最高50%；构造两不同汉字→同UNK使token EM假阳性，区分表示限制与实际准确率。
- **题6 恢复与生成边界**：83步之后cursor20、6步/轮，说明84本轮末批/85新排列；P=29时生成cap4，即使max_new_tokens12也不能继续到41项。另指出只有权重不能重建Adam下一步。

正文中的真实数值/曲线/选中步/EM/生成，必须等正式实施与独立核验后填写。以上只有设计计数与理论算例，不能先填一个看似合理的训练成绩。
