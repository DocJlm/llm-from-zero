---
{
  "id": "lab-mode-boundaries",
  "title": "Lab146：同一道题，两种输出，边界要由谁决定",
  "description": "用原创整数世界检查模式输入、严格解析、无丢弃路由、恢复与独立评分。",
  "kind": "lab",
  "part": "开放模型与研究实验",
  "order": 160,
  "sourceChecked": "2026-10-24",
  "prerequisites": [
    {
      "id": "course-mixture-of-experts",
      "title": "MoE路由、容量与参数账",
      "link": "/zh-cn/course/09-modern-architectures/mixture-of-experts"
    },
    {
      "id": "course-causal-attention",
      "title": "因果注意力与历史缓存",
      "link": "/zh-cn/course/06-transformer/causal-attention"
    }
  ],
  "related": [
    "model-hunyuan-dense",
    "model-hunyuan-a13b",
    "paper-hunyuan-a13b",
    "model-hunyuan-large"
  ],
  "sources": [
    {
      "title": "0124固定发布仓库",
      "url": "https://github.com/Tencent-Hunyuan/Tencent-Hunyuan-7B-0124/tree/e79ba85e925e2d6ee7c8ffe4ca3228979af37645",
      "version": "一月发布与后续修改分开；未下载原模型权重"
    },
    {
      "title": "七月Dense固定发布仓库",
      "url": "https://github.com/Tencent-Hunyuan/Hunyuan-7B/tree/49c25a00ec7e9cd57b9914408eecad9754c77462",
      "version": "采用README、模板、分词与语言代码；14个当前/历史配置独立固定"
    },
    {
      "title": "A13B固定技术报告与源码",
      "url": "https://github.com/Tencent-Hunyuan/Hunyuan-A13B/tree/2798f3c8b6a69e0ce93950b0d2417203cf950fa0",
      "version": "GitHub报告14页全文/6原页；采用源码通读与已读基底差异映射"
    },
    {
      "title": "A13B arXiv v1",
      "url": "https://arxiv.org/abs/2609.27284v1",
      "version": "14页与GitHub版对齐，实际读全部10差异块及2原页；不重复计全文"
    },
    {
      "title": "Transformers 4.57.3原生混元实现",
      "url": "https://github.com/huggingface/transformers/tree/v4.57.3/src/transformers/models",
      "version": "采用hunyuan_v1_dense/hunyuan_v1_moe代码与相关位置/分词接口；非完整框架通读"
    }
  ],
  "code": "labs/146-mode-boundaries/README.md",
  "hardware": "标准库CPU；可选PyTorch单CPU/CUDA；2/4/8GPU完整扩展设计",
  "goals": [
    "把模式指令、用户文字、可信预填和新输出分开",
    "核显式头维、逐层缓存、因果路由与辅助损失",
    "对真实失败输出独立计分，验证训练和生成中途恢复"
  ]
}
---

# Lab146：同一道题，两种输出，边界要由谁决定

先读[MoE主线](/zh-cn/course/09-modern-architectures/mixture-of-experts)与[因果注意力](/zh-cn/course/06-transformer/causal-attention)。本组互链：[Dense版本](/zh-cn/models/hunyuan-dense)、[A13B专题](/zh-cn/models/hunyuan-a13b)、[原文带读](/zh-cn/papers/hunyuan-a13b)、[Lab146](/zh-cn/labs/mode-boundaries)。



## 1. 先看一道有明确答案的题 {#download-and-start}

给定a=2、b=3、c=2、d=1。先令x=a，再加b、乘c、减d，最后x=9。直接回答模式只交最终值；演算模式还交一份程序可以逐步核对的记录：`x=2;x=5;x=10;x=9`。这份记录由外部规则定义，不把更长的文字自动当作正确推理。

本实验使用原创整数世界、267词元的小模型和独立解释器。它接续混元Dense/A13B原文与源码核查中的三个问题：模式标记是否改变实际输入；用户引用的标签会不会混进训练/答案；专家分配与位置编码会不会使相同前缀因后来的内容而改变。方法和源码来源见[来源与原创改动](/labs/146-mode-boundaries/SOURCES.md.txt)。

[下载完整Lab146 v2实验包](/labs/146-mode-boundaries/mode-boundaries-v2.zip)，解压到新建的`146-mode-boundaries`目录，再进入该目录。也可直接看[原始说明](/labs/146-mode-boundaries/README.md.txt)、[源码](/labs/146-mode-boundaries/model.py.txt)、[逐文件SHA](/labs/146-mode-boundaries/SHA256SUMS.txt)与[真实冻结评分](/labs/146-mode-boundaries/score-v2/results.json)。

只需Python标准库就能生成数据、检查协议、估算资源、复算冻结输出。神经检查需要PyTorch和NumPy；本批使用Python3.13.7、PyTorch2.9.1 CPU、NumPy2.3.5。以下命令在本目录执行，所有输出目录须尚不存在。最终数据及训练、生成、评分证据采用v2；与数据无关的协议、路由、缓存等检查沿用v1。仓库保留被替代的旧数据与旧运行，当前便携包不包含它们；新运行使用自己的目录名。

```powershell
python -B build-data.py --out my-data
python -B check-data.py --data my-data --out my-data-check
python -B check-protocol.py --out my-protocol-check
python -B check-reference.py --out my-reference-check
python -B estimate.py --out my-estimate
```

## 2. 先分世界，再给同题配两种模式

每世界包含a/b/c/d四个有界整数、一处被改错的计算声明及改变量。六类题是直接算式、顺序操作、覆盖更新、两跳别名、首个错误步骤和未给定的值。缺信息时答案为`NA`，与数值0分开。

| 划分 | 世界 | 问题 | 两模式样本 |
| --- | ---: | ---: | ---: |
| train | 640 | 3840 | 7680 |
| validation | 128 | 768 | 1536 |
| test | 128 | 768 | 1536 |
| unseen | 128 | 768 | 1536 |

同世界始终留在同一组，并对a/b/c/d初值四元组全局去重，不能靠修改错误步骤元数据把相同初值伪装成新世界。四个初值组合不同，单个整数与局部加法仍可能重复；这里没有声称测试使用全新整数集合。unseen改用另一组措辞，整数规则保持。部分题面附带`<answer>999</answer>`引用，正确答案仍由题目计算，不能取引用中的第一个数字。

`worlds.jsonl`记录生成条件，`public-problems.jsonl`只有题目，`answers.jsonl`供评分器读取；训练与验证文件只带各自组标签。生成器只加载公开题目及模型检查点。`oracle.py`不导入生成器，它重新解析题面并计算答案和演算记录；6144题已全部独立对照。数据参考答案不是模型输出。

## 3. 文字长得像标记，不代表它有标记权限

0至10是PAD、BOS、EOS、USER、ASSISTANT、FAST、TRACE及四个think/answer边界ID；11至266对应256种UTF-8字节。结构标记由程序插入，用户输入中的同形字符串始终编码成普通字节。

直接答案的结构如下，尖括号只是供人阅读的ID名称：

```text
<THINK_OPEN><THINK_CLOSE><ANSWER_OPEN>9<ANSWER_CLOSE><EOS>
```

演算模式在think边界内加入执行记录。增量解析器只处理新输出和来源明确的预填前缀。`fast-empty`允许程序预填两个空think标记，单独记入输入；它们不会变成模型生成的两个词元。完整题面从不送入答案解析器。

训练监督从结构化片段的位置构建，避免扫描用户文字中的标签。交叉熵监督整个目标协议；另报答案字节、答案结束标记及EOS的区域损失。超长样本、空答案和零目标直接拒绝，不静默截断。本批最长监督输入167词元；92个切分位置、12类坏协议、模式约束与构造边界已经检查。

<ModeBoundaryLab />

## 4. 小模型把哪些规则写死了 {#model-contract}

默认4层、隐藏64、4查询头、2KV头、每头16维，专家中间宽96；8个路由专家选2个，另有共享专家。输入/输出共用嵌入，实际732544参数。两个Dense对照分别匹配选中FFN宽度288或接近总参数的宽度864，实际288128与730496参数；两种对照不能合称同时匹配参数和计算。

Q投影宽由头数乘显式头维得到，允许它与隐藏宽不同。RoPE使用固定底数，超出256位置先拒绝。Q/K旋转后分别做逐头RMS。每层独立保存KV；缓存绑定配置、参数、请求ID与实际位置，还检查张量形状、有限值、校验值和存储别名。

路由按softmax值排序，相等时先选较小专家ID，再对选中概率归一化。只对有效词元派发行，共享专家也跳过padding。没有组容量截断，改变后缀或批内其他样本不能改变前缀输出，数值检查允许明确的FP32舍入容差。

```powershell
python -B check-model.py --data my-data --out my-model-check
python -B check-routing.py --out my-routing-check
python -B check-cache.py --out my-cache-check
```

检查包含实际参数、头维48→64投影、9组逐行参考、辅助项梯度、padding与物理缓存。长度6时默认缓存恰为6144字节、8个独立存储；保存/恢复后logit与缓存内容精确一致。辅助均衡项明确加到损失，默认系数0.01，可用0作对照；它是本实验选择的训练规则。

<HeadGeometryLab />

## 5. 用短训练验证恢复，不替完整训练报成绩 {#training-recovery}

每道训练题的fast/trace成对进入同一批。先对每个样本的有效目标取平均，再对样本平均，避免演算更长就自动拥有更大权重：

$$
L_{\mathrm{CE}}=\frac1B\sum_{i=1}^{B}\frac1{n_i}\sum_{t\in T_i}\ell_{it}.
$$

### 同一题写两遍，哪一遍占的分数多 {#paired-targets}

打开 `my-data/train.jsonl`，看第一道题的两种写法。用 `codec.py` 里的 `supervised` 数一数，fast 有 7 个受监督的位置，trace 有 11 个，其中答案区域各占 4 个。两者相差的 4 个位置来自演算内容。

假设短答每个位置的损失都是 1，演算版每个位置都是 3。把 18 个位置放在一起平均，结果是 $(7×1+11×3)/18=40/18$。用本节的公式，先各得 1 和 3，再平均得到 2。前一种算法给了演算版 11/18 的权重，后一种给它 1/2。这里的 1 和 3 只是手算用的假设值。

数完整个训练文件，3840 对样本中，fast 有 25,348 个目标位置，trace 有 73,794 个。若把整份训练材料的目标位置混起来抽，抽中演算版的概率约为 74.43%。按题配对再按样本平均时，每一对里两种写法各占一半。路由的辅助损失另算。[双计数器实验](/zh-cn/labs/two-counter#drawn-tokens)采用了按步内有效位置平均的另一种设计。

```powershell
python -B train.py --data my-data --out my-full --updates 6 --batch 12 --validate-every 3 --validation-limit 12
python -B train.py --data my-data --out my-paused --updates 6 --batch 12 --validate-every 3 --validation-limit 12 --stop-after 2
python -B train.py --data my-data --out my-resumed --updates 6 --batch 12 --validate-every 3 --validation-limit 12 --resume my-paused/checkpoint.pt
```

恢复仍使用总计划6步。检查点包含参数、AdamW状态、数据/模式游标、恒定学习率计划、Python/NumPy/Torch随机状态及源码/词表/数据身份。`validation-limit 12`只检查固定验证前12个模式样本；默认0才使用整组1536样本。完整1000步和三seed方案见[完整训练设计](#full-design)。

本批连续6步与2+4步的完整payload及每步指标一致；Torch容器的文件SHA可以不同，不能用容器差异代替张量与状态比较。短运行只验证训练和恢复合同。

打开三个输出目录的 `metrics.jsonl`。如果只比较 `my-full` 和 `my-resumed`，会发现后者少了两行。看看每行的 `step` 就知道少了什么。暂停前的目录记下第 1、2 步，恢复目录从第 3 步记到第 6 步。按这个顺序接起来，才有完整的六行可比。若恢复后又从第 1 步开始记录，就要查训练游标了。

## 6. 冻结参数后，把失败也写进输出 {#generation-score}

```powershell
python -B generate.py --data my-data --checkpoint my-full/checkpoint.pt --out my-generated --limit 6 --max-new 12 --prefill fast-empty
python -B generate.py --data my-data --checkpoint my-full/checkpoint.pt --out my-gen-paused --limit 6 --max-new 12 --prefill fast-empty --stop-after 13
python -B generate.py --data my-data --checkpoint my-full/checkpoint.pt --out my-gen-resumed --limit 6 --max-new 12 --prefill fast-empty --resume my-gen-paused/generation.pt
python -B evaluate.py --data my-data --samples my-generated/samples.json --out my-score
```

`limit 6`选6道题，再分别生成两种模式，共12请求；本批它们来自一个test世界，不是12个独立世界。解码只屏蔽输入角色等禁止输出ID，不强制答案语法。所有原始ID、预填前缀、替代字符显示文本、解析失败、EOS或长度结束均保存。评分读取ID重新解析，文本显示不参与判分。

本批6步模型共生成143词元，fast71、trace72；12请求均未形成完整协议，正确0、可解析0。11次长度结束、1次EOS。这既不能证明两模式能力相同，也不能据这点长度差判断效率。完整训练尚未执行。

```powershell
python -B check-scoring.py --data my-data --out my-scoring-check
python -B check-recovery.py --data my-data --train-full my-full --train-paused my-paused --train-resumed my-resumed --gen-full my-generated --gen-paused my-gen-paused --gen-resumed my-gen-resumed --out my-recovery-check
```

第二条检查还会执行额外的隔离训练/生成子进程，并用读取审计封锁不应使用的数据文件。保存的`scoring-check-v2`是明确标记的受控字符串夹具，不能拿其正确率当模型成绩；真实结果见`score-v2`。

## 7. 资源先拆项，再谈多卡 {#full-design}

参数相关FP32训练项为权重4P、梯度4P、Adam双动量8P，默认合11720704字节；不含激活、临时空间和分配器。混合精度若保留这些FP32状态，不把总数直接除2。

$$
M_{\mathrm{KV}}=2BTLh_{\mathrm{KV}}ds.
$$

默认B1/T256/FP32为262144字节。`estimate.py`同时列一个注意力分数张量、权重与假设BF16缓存形状；它不测峰值，也不证明任意长度能运行。生成CLI逐请求执行，批量缓存数是形状推算。

单CPU和单CUDA入口已实现，实际检查在CPU；CPU autocast仅作数据类型诊断。2/4/8卡DDP和专家并行仍是完整扩展设计，当前CLI拒绝多进程WORLD_SIZE。设计保留全局样本分母、辅助统计、每rank RNG、all-to-all逆置换和单步梯度对照，不默认租用GPU。

### 1. 问题与可识别的对照

问题A：同一小模型面对同一整数问题，直接给答案与先生成可逐步核对的演算记录，在准确率、格式失败和实际输出长度上有什么差别？模式标签改变输入，模型是否遵循另计，不能把模板预填的空块当作学会快思考。

问题B：从完整“输入+输出”寻找第一个答案，与按输入token边界分离新输出再解析，是否会得到不同答案？加入用户引用标记、历史答案、重复结束符、跨chunk标签及预算截断；这些是协议对照，不是prompt防注入的完整安全评测。

问题C：Dense与多路由专家模型在相同激活FFN工作量或相近总参数量下有什么差别？这两种匹配是不同实验，分别设置对照，不能同时宣称参数量和每词元计算完全相同。教学MoE采用8选2另加1共享，与A13B64选8的比例不同，明确不叫原模型缩放复现。

### 2. 原创世界、划分与标注

生成1024个整数世界，每世界提供随机初值、最多四步明确赋值/加减乘操作与更正记录，产生6类问题：直接算式、顺序计算、覆盖更新、两跳别名、给定候选的错误定位、信息不足。所有数值和结果限定在可精确检查的有界整数域，信息不足用专用结果NA，不依赖模型裁判。

每问题有两种目标：fast为最终整数/NA；trace为程序执行器产生的简短演算证书与同一最终结果。演算是外部可验证的工作记录，不模拟人的内心活动，也不把生成程序的答案冒充模型实测。独立解释器重新读取公开题面计算结果，另逐步核证书。

先按a/b/c/d初值四元组去重，不将错误声明元数据差异当作新初值；再按世界划640训练/128验证/128测试/128未见模板，共6144问题；每题fast与trace组成一对，共6144对、12288个模式样本。更换措辞或加引用攻击版本仍与原世界同组。训练文件只含训练标签；生成器只能读公开问题；私有答案与证书只由评估器读取。保存生成种子、版本、文件SHA、稳定问题ID及词表身份。

### 3. 词元协议、模型和损失

固定256字节加11个专用标记，共267个ID：PAD、BOS、EOS、USER、ASSISTANT、FAST、TRACE、THINK_OPEN、THINK_CLOSE、ANSWER_OPEN、ANSWER_CLOSE。结构化片段插入专用ID；用户文字中同形字符串编码成普通字节，不能改角色或答案边界。空目标、超上下文、非法ID和未完成监督样本直接拒绝。

默认4层、隐藏64、4Q头、2KV头、头维16、每专家中间宽96、8路由选2加1共享、上下文256、共享输入输出嵌入。模型允许Q投影宽度q×d与H不同，另设H48/q4/d16等形状诊断；不从H/q静默覆盖显式头维。每层独立KV，不继承Lab145的CLA或容量窗口。采用固定RoPE底数；显式头维不允许None，超过设计上下文256先拒绝。若扩展位置方案，另版本实现并核对整段/增量/恢复，禁止无记录地从alpha初始化切到factor更新。Q/K先旋转再做独立可学习的逐头RMS，加入非均匀权重的顺序对照。

路由采用softmax后Top2，明确定义相等分数的稳定排序与选中概率归一，实际gather选中行再scatter加权；共享专家处理全部有效词元。无容量丢弃作为第一版规则，与已核原生TopK派发相对应。另用纯规则夹具保留旧远程代码N3/N8容量反例，不把该反例悄悄当本实验主模型。记录每专家有效行数，不能把填充行记成稀疏节省。辅助均衡项单列系数，默认0.01，另设0控制，检查其是否真正影响router梯度；这是原创训练合同，不能声称已发布原生/远程损失都包含该项。Top1与Top2做独立梯度对照，归一化Top1的浮点残差不当作可靠学习信号。

按该设计，含两类RMS和逐头Q/K归一化，名义参数式为嵌入267×64，加4层注意力49152、9份专家663552、路由2048和归一化704，合732544，已与实际模型逐参数计数一致。计算匹配的Dense中间宽288，实际288128参数；参数匹配的Dense中间宽864，实际730496参数。

训练对每个模式样本先按其有效目标数平均，再对样本平均，使长演算不会仅因词元更多而压倒fast样本。明确监督演算和最终答案的范围，另报答案区域CE与总目标CE。跨样本均衡辅助项按所有有效输入词元统计，与回答目标分母分开。

### 4. CPU参考与完整训练

完整CPU命令示例（未执行）：

```powershell
foreach ($seed in 145,146,147) {
  python -B train.py --data my-data --config configs/moe.json --seed $seed --updates 1000 --batch 32 --out ("full-moe-" + $seed)
}
```

对两个Dense配置分别重复同样三seed，并把out改成独立目录。单CUDA训练可追加`--device cuda --precision bf16`，只在设备支持时使用；没有GPU时保留CPU方案。完成后以相同checkpoint分别运行`--modes fast`和`--modes trace`，相同输出上限与各自预注册上限分成两个实验，prefill=none与fast-empty也分别记录。整组test有768题/1536模式请求，按世界做配对汇总和不确定性重采样，不能把同一世界六题当六个独立世界。

标准库参考先覆盖世界解释器、字节协议、增量解析、边界与资源算术。完整SFT设计三个seed145/146/147，各1000更新、global batch32、固定最大256词元。每步问题/模式数量保持均衡；监督范围从角色及专用ID的构造位置生成，用户的同形字符串走字节路径，拒绝截断后零目标；同一世界配对不得分到不同数据集。基础AdamW lr=3e-4、β=(0.9,0.95)、eps=1e-8、weight_decay=.01、梯度裁剪1；当前恒定学习率计划和辅助系数写检查点设置；默认aux=0.01，另用0控制。三个配置分别为configs/moe.json、dense-compute.json、dense-parameter.json。完整每配置三seed各1000步，共九条训练曲线，尚未执行；只用验证集选择，不用test调参。

每100步在固定验证问题上计算两模式损失；默认validation-limit=0使用整个1536模式样本，只用验证集选配置。短诊断显式使用validate-every=3、validation-limit=12，不冒充全验证集。最终测试按相同问题配对，分别给fast/trace分配相同上限与各自预先约定上限两种预算比较。不能只用较大的慢模式预算得到更高分，再称同计算量优势。固定采样温度和随机种子，报告实际生成词元数、EOS/长度截断、格式与任务分数。

已做必要短诊断：连续6更新与2+4恢复完整payload/指标相同；冻结模型后两模式各覆盖6题型，保留全部12输出与0分。生成在第13个词元中断，当时首请求完成、第二请求输出2词元；恢复后全部143词元与完整输出相同。若短训练没有学会任务，验收只能写接口和训练合同通过，不能补造完整曲线或强行选择有利样本。

推理RL作为后续扩展设计：每prompt采8个候选，温度0.7、输出上限128；以完整格式且最终整数正确的二值结果奖励作基础，演算正确率单列。组内全同奖励时不虚构优势，明确跳过或零贡献规则；所有候选token仍计预算。先核GRPO组均值/标准差、旧策略概率冻结、padding和终止mask、有限梯度，再设计三seed各200更新。KL=0和非零控制属于原创对照，不将其称为原A13B复现。

### 5. 已实现入口、恢复与独立评分

已实现命令：`build-data.py`生成世界；`check-data.py`独立核标签与划分；`check-protocol.py`核分块/边界；`check-model.py`核头维、TopK与损失；`train.py`训练；`generate.py`按公开问题生成；`evaluate.py`离线评分；`estimate.py`列资源项。所有输出目录必须新建，拒绝覆盖旧证据。可复制短检查和恢复命令见README。check-data、check-protocol、check-reference、check-scoring与estimate均只用标准库；check-model、check-routing、check-cache、check-recovery及train/generate需要PyTorch/NumPy。

checkpoint包含模型/优化器/调度、步数、全局数据游标、模式配对顺序、Python/NumPy/Torch/设备随机状态、词表/配置/数据/源码SHA、world_size。恢复不得更改完整学习率计划。生成状态另含请求ID、输入长度、可信预填前缀、已生成token、KV和采样器RNG；原始用户字符串不得被当成解析器的可信前缀。

独立解析器只消费新生成ID或有明确来源的固定前缀，逐chunk保持状态。对重复答案、嵌套标记、尾随内容、未闭合、EOS提前结束与非法字符分别给出失败类型。`strip`不得替代精确后缀匹配。格式正确不自动得答案正确分，NA只在确实信息不足的题型得分。

评估分母固定为全部请求，报告每模式准确率、可解析率、无答案题的拒答正确率、trace模式的证书有效率、配对准确率差及实际token。未给演算的fast模式不填“演算错误0分”，该指标标为不适用。无模型回放必须能从冻结输出复算同一结果，不能在评分器中重新生成。

### 6. CPU与单GPU资源

参数相关FP32训练项按4P权重+4P梯度+8P双Adam动量计算；当前实现P=732544时为11720704字节，不包含激活、临时空间和分配器。BF16自动混合精度若仍保留FP32参数/梯度/优化器，不把全部项除2，也不无条件另加一份主权重。

逐层KV按2×batch×tokens×layers×KVheads×head_dim×bytes计算。默认batch1/256位置/4层/2KV头/16维/FP32为262144字节；batch32为8MiB。注意力分数一层为batch×Qheads×T²×4；生成缓存节省不代表训练全部激活消失。不同头维与模型宽度必须独立代入。

单CUDA在CPU合同通过后选择FP32或设备支持的BF16，先保持同数据/模式/全局batch。记录设备/运行库/精度/长度、预热、同步、5次重复与实际峰值allocated/reserved；CPU另记RSS/峰值。生成、预填充和训练更新分开计时，吞吐不替代单请求延迟。不要求购买云GPU，未执行的部分只保留设计。

### 7. 两卡、四卡、八卡的扩展

第一阶段DDP复制完整小模型。global batch32下，2/4/8卡分别16/8/4序列；全局shuffle后分片，记录每个样本的全局索引和模式，不能重复或漏掉配对。以合适Linux/WSL CUDA/NCCL环境为目标；Windows标准库与CPU路径不依赖它。

由于目标是样本平均CE，rank本地先得到每样本目标平均损失之和S_r，再以W×S_r/N_samples作为本地损失；DDP平均梯度后得到全局样本平均。若另实验使用全token平均，必须明确换成全局有效目标数分母，不能把两种目标混用。

均衡辅助项需all-reduce各层偏好计数和有效输入数，形成全局detach频率；各rank用本地概率和计算按W缩放的贡献。不同序列长度、空专家、TopK重复/稳定排序及非均匀token分片都要有CPU参考。每rank RNG和数据状态独立保存，world_size改变先拒绝，另设计重分片迁移。

第二阶段专家并行：8路由专家按编号分到2/4/8卡，共享专家复制，传递有效行/TopK权重/原位置与逆置换。一个词元可以送2处，返回要按原位置累加，不能覆盖第一份输出。明确空发送、反向all-to-all、重复索引、数据并行组及恢复协议；先用一个全局更新与单机参考比梯度/参数，再做完整性能比较。此阶段不暗中引入全局容量限制。

### 8. 验收、包与未知项

验收包含：独立世界答案/证书、无跨世界泄漏、专用ID与文本字节隔离、14份已核历史/当前身份映射的回归夹具、所有边界拒绝、头维投影形状、Top2权重与实际派发行数、同前缀换后缀/批伴侣不改变已有结果、RoPE边界、辅助梯度、训练/生成恢复、私有答案读取封锁、全部失败计入评分、包外运行和覆盖拒绝。

包只附原创源码、规则数据、配置、实际冻结输出、SHA、来源与许可；不打包原模型权重、第三方完整源码或环境。标准库入口可在无Torch环境复算；神经入口在既有Torch环境短检，新增依赖与GPU执行另行如实记录。

采用原生Dense/MoE及旧发布语言路径的具体加载、RoPE、TopK、损失、词表与停止配置已完成本批有限核查；保留缺tokenizer模块、旧缓存接口及缺logger等原始问题，不称完整原环境复现。本实验单设备CLI与原创建构已落实，可从本页互链阅读模型专题与原文带读。DDP/专家并行和GRPO仍按以上完整设计扩展，现有CLI会拒绝多进程WORLD_SIZE，不暗示它们已经运行。原报告数据、完整奖励服务、匹配硬件吞吐和真实全部训练成本仍有未公开部分。


[运行摘要](/labs/146-mode-boundaries/execution-summary.json)保留短检查与完整训练的区别；两个交互另附[逐状态参考](/labs/146-mode-boundaries/interactive-reference.json)和[计算源码](/labs/146-mode-boundaries/interactive-calculation.mjs.txt)。

[Lab147](/zh-cn/labs/state-budget)从两种强制模式继续到auto，并加入局部卷积、SSM矩阵与注意力混合缓存；两份账本的同名实体不能靠清空上下文区分。

## 8. 六个自查问题

<details><summary>1. 用户输入同样的答案标记，会变成结构ID吗？</summary>
不会。本实验把用户文字编码为UTF-8字节；结构ID由程序按角色插入。不能把这一性质推广给任意上游分词器。
</details>

<details><summary>2. trace目标更长，为什么不直接对所有目标词元一起平均？</summary>
这里想让每个模式样本具有相同基础权重，所以先按样本平均。全词元平均是另一项可定义的实验，不能不改说明就替换分母。
</details>

<details><summary>3. 为什么要测试换后缀和换批伴侣？</summary>
注意力的因果掩码只约束注意力。若专家容量依赖整个组，前缀仍可能因后面的词元而改变。本实验无容量丢弃，并实际核对输出。
</details>

<details><summary>4. fast预填的空块算模型生成了吗？</summary>
不算。它是有明确来源的输入前缀，单独保存。原始用户输入不具备这个权限。
</details>

<details><summary>5. 为什么0分输出仍能用来验收实验？</summary>
原始输出、边界拒绝、恢复一致和独立评分证明程序执行了声明的流程；模型任务能力要用另外的完整训练和留出评测来判断。
</details>

<details><summary>6. 两份checkpoint文件SHA不同，就表示恢复失败吗？</summary>
不一定。容器编码可能不同。还要逐项比较参数、优化器、随机状态、调度和数据游标；本批对完整payload做了这种身份核对。
</details>


主线互链：[MoE](/zh-cn/course/09-modern-architectures/mixture-of-experts)、[混元Large](/zh-cn/models/hunyuan-large)、[Lab145](/zh-cn/labs/expert-cache)。
