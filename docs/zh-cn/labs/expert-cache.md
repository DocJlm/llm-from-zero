---
{
  "id": "lab-expert-cache",
  "title": "Lab145：专家排满之后，历史只存一份",
  "description": "从原创档案世界检查因果路由、共享缓存、辅助损失、训练恢复与独立评分。",
  "kind": "lab",
  "part": "开放模型与研究实验",
  "order": 159,
  "sourceChecked": "2026-10-23",
  "prerequisites": [
    {
      "id": "course-mixture-of-experts",
      "title": "MoE路由、容量与参数账",
      "link": "/zh-cn/course/09-modern-architectures/mixture-of-experts"
    },
    {
      "id": "course-causal-attention",
      "title": "因果注意力与不能偷看的位置",
      "link": "/zh-cn/course/06-transformer/causal-attention"
    }
  ],
  "related": [
    "model-hunyuan-large",
    "paper-hunyuan-large",
    "course-mixture-of-experts",
    "course-causal-attention"
  ],
  "sources": [
    {
      "title": "Hunyuan-Large技术报告v3",
      "url": "https://arxiv.org/abs/2411.02265v3",
      "version": "固定2024报告v3；18页文本/10原页已核，4图6表3原式；不代表后续型号"
    },
    {
      "title": "固定官方发布源码",
      "url": "https://github.com/Tencent-Hunyuan/Tencent-Hunyuan-Large/tree/cdc37358aa7ce74f4883ae639726804a63ea99f6",
      "version": "modeling1715行、train381行、tokenizer343行及采用配置；Flash仅静态阅读，非全部仓库"
    },
    {
      "title": "固定Hugging Face发布版本",
      "url": "https://huggingface.co/tencent/Tencent-Hunyuan-Large/tree/023bb217c7f4fdfabd7308a344994b0e9ac7359c",
      "version": "预训练/指令配置、四字典去重与六份HF代码AST映射；未下载权重"
    }
  ],
  "code": "labs/145-expert-cache/README.md",
  "hardware": "标准库CPU；可选PyTorch单进程CPU/CUDA；完整2/4/8GPU扩展设计",
  "goals": [
    "区分整批回收与自回归的因果容量",
    "验证来源共享是否对应物理存储共享",
    "核对真实梯度、断点恢复、数据隔离和评分分母"
  ]
}
---

# Lab145：专家排满之后，历史只存一份

## 1. 用一个档案问题看两种开销 {#download-and-start}

档案先写“A=3”，后来更正为“A=7”，问题是“A现在是多少”。模型需要保留前面的记录，还要通过可训练的网络选择答案。前者涉及注意力历史，后者可以交给共享专家和路由专家。

本实验分别检查两件事：专家满员时怎样处理后到的词元；相邻层共用历史时，程序是否真的少存了一份。两种节省发生在不同位置，不能相互代替。实验模型、整数档案和代码均为原创缩小实现，方法背景见 [来源与原创改动](/labs/145-expert-cache/SOURCES.md.txt)。

先读[混元Large专题](/zh-cn/models/hunyuan-large)和[原文带读](/zh-cn/papers/hunyuan-large)。[下载完整实验包](/labs/145-expert-cache/expert-cache-v1.zip)，解压进入`145-expert-cache`目录。也可先看[原始讲解](/labs/145-expert-cache/README.md.txt)、[逐文件SHA](/labs/145-expert-cache/SHA256SUMS.txt)、[代码](/labs/145-expert-cache/model.py.txt)与[冻结成绩](/labs/145-expert-cache/score-v2/results.json)。包内已有结果作为对照，示例命令统一写入新名称。

只有 Python 标准库也能生成数据、核对路由、重算资源与冻结输出的评分。训练和重新生成需要 PyTorch、NumPy。验收环境为 Python 3.13.7、PyTorch 2.9.1 CPU、NumPy 2.3.5；其他组合先运行检查入口。下面的命令都在解压后的 `145-expert-cache` 里执行。第一次运行前，确认这里还没有 `my-run`。第一条命令会创建它。以后带 `my-run/` 的路径放你这次的结果，旁边原有的文件留作对照。重做整套练习时，把所有命令里的 `my-run` 一起改成一个新名字。

```powershell
python -B build-data.py --out my-run/data-v2
python -B check-data.py --data my-run/data-v2 --out my-run/data-check
python -B check-routing.py --out my-run/routing
python -B check-reference.py --out my-run/reference
python -B estimate.py --out my-run/estimate
```

这些命令不训练模型。`check-reference.py`只核字节编码、目标掩码和参数/缓存算式；世界答案与路由分别由前两种检查负责。

## 2. 先分世界，再分题目

每个世界含16个键、0到31的整数值、W/X/Y/Z地区、三条更正、两跳别名与无关记录。每世界有6题：最新值、两键求和、按地区计数、指定更正、两跳查询和无答案。无答案输出`NA`。程序保存生成证书，另一段文字解释器重新读取题面算答案，两者必须一致。

| 划分 | 世界数 | 题数 | 用途 |
| --- | ---: | ---: | --- |
| train | 320 | 1920 | 参数更新 |
| validation | 64 | 384 | 配置选择与损失观察 |
| test | 64 | 384 | 选择配置后评分 |
| unseen | 64 | 384 | 新措辞模板下评分 |

同一世界的6题始终在同一组。未见模板改变档案/提问表述，不改变整数规则。`train.jsonl`和`validation.jsonl`各自带该组标签；生成器只读`public-problems.jsonl`，评分器才读`answers.jsonl`。SHA清单用于发现误改，不能代替这种读取隔离。

固定词表含256个UTF-8字节和5个角色/结束标记，共261个ID。正文中的`<extra0>`或`eos`只是普通字节，不会改变角色边界。目标由结构化片段构建，只监督答案字节和EOS；答案“12”有3个目标。空答案、超长序列和零目标被拒绝，不静默截断。

默认3072题的答案均已独立核对，最长监督输入164词元。默认上下文为256，不能据此推断模型学会长上下文。

## 3. 回收必须先说清谁先到

假设3位专家各收2个词元，偏好序列为`0,0,0,1`。按顺序处理时，前两位进入0；第三位遇到满员。在`drop`模式它不走路由专家，在`recycle`模式它从当时尚空的槽位中选一个。第四位再看那时的容量。共享专家仍处理所有有效词元，丢掉一条路由不等于删掉这个词元。

`batch_route`保留“先收各自偏好，再把溢出词元随机分到剩余槽位”的整批练习。它适合静态分配，却会让前方词元的回收选择依赖后方偏好。因此自回归模型调用另一条明确规则`causal_route`：每条样本独立，按有效词元顺序处理，每32个有效位置重置各专家容量，默认每专家8个槽。padding不推进窗口也不占槽。`dropless`直接接受偏好，不施加容量上限。

回收随机数由种子、层号、请求键和有效位置确定；保存已见位置与当前负载即可延续调度。训练请求键含全局样本游标，生成请求键是固定题ID。它不是全批随机洗牌的等价加速实现，也不是对上游内部训练规则的猜测。

选中专家输出乘该专家原softmax概率，Top1不会自动归一成1；重派后用新专家的概率。实际只把分到该专家的行送入其网络，日志区分`shared_rows`、`specialist_rows`、`dropped`、`reassigned`。5367组批分配、1458组前缀/增量/padding合同及6类非法输入已通过有限检查。

下面用一个窗口内的8个词元观察顺序。空槽轮选只是交互算例，训练代码的随机键规则见包内`routing.py`。

<ExpertCapacityLab />

## 4. 共享历史需要共享哪些运算 {#cache-contract}

默认4层、每2层共用一个KV来源。每组首层计算键值，组内同时共享键归一化和位置变换；查询归一化逐层独立。这样才能把同一模型的两种存储方式作等价对照：`shared`只保存每组一份，`duplicate`故意给每层复制一份。

```powershell
python -B check-cache.py --out my-run/cache
python -B check-model.py --out my-run/model
```

缓存记录模型/配置/词表身份、请求键、mask、长度、各组K/V和每层路由状态。每个新位置只向一个来源追加一次。同组后续层复用本次结果，不能再次追加。

缩小到宽32的三种路由检查中，全序列与分步最大误差为`1.20e-7`以内；采用`2e-6`的FP32容差。改变未来输入时前方的最大差为`8.95e-8`以内，专家矩阵乘法的行分组会产生舍入差；另一项梯度检查确认前方输出对未来位置的嵌入梯度精确为0。不能要求所有数学等价的浮点计算逐位相同。

同模型共享/复制存储的输出精确一致，缓存落盘重载后下一步也精确一致。batch2、9位置、宽32、2KV头时，共享缓存4608字节/4块storage，复制缓存9216字节/8块。这里统计K/V的唯一storage，不是整个进程内存。身份校验会哈希权重，当前实现也使用Python调度，适合查合同，不据此宣传推理速度。

<KVStorageLab />

## 5. 真正接入损失，再检查恢复 {#training-recovery}

默认小模型550880参数：4层、隐藏64、4查询头、2KV头，每层1共享+4路由专家，中间宽128。输入输出嵌入共享参数。回答交叉熵按答案目标数平均；均衡损失按有效输入词元统计偏好频率和softmax概率，再跨层平均：

$$
L=L_{\mathrm{answer}}+\lambda\frac{1}{L_{\mathrm{layers}}}\sum_\ell E\sum_e f_{\ell e}\bar p_{\ell e}.
$$

频率项不求导，概率项求导。`check-model.py`比较λ=0和0.03，确认回答CE相同、路由器梯度改变；控制输入另使四个路由专家都得到非零梯度。两参数组为157664个其他/共享参数、393216个路由专家参数。默认专家学习率乘0.31，属于本实验设置，不能用它解决原报告比值方向的疑点。

设想训练在第 2 步后中断。怎样知道接下来走的还是同一条路？跑两遍同样的 6 步计划。第一遍一口气走完。第二遍先用 `--stop-after 2` 暂停，再从保存的状态走完余下 4 步。三条命令都写 `--updates 6`，学习率才会按同一条余弦曲线变化。

```powershell
python -B train.py --data my-run/data-v2 --updates 6 --batch 2 --save-every 3 --out my-run/train-full-v2
python -B train.py --data my-run/data-v2 --updates 6 --batch 2 --save-every 3 --stop-after 2 --out my-run/train-paused-v2
python -B train.py --data my-run/data-v2 --updates 6 --batch 2 --save-every 3 --resume my-run/train-paused-v2/checkpoint.pt --out my-run/train-resumed-v2
```

打开 `my-run/train-resumed-v2/summary.json`。其中 `step` 表示走到了第几步，`optimizer_updates_this_invocation` 表示这次启动又走了几步。先猜三个目录里这两个数各是多少，再对照文件。

<details class="check-question compact-numbers"><summary>为什么恢复记录里同时出现 6 和 4？</summary>

按命令顺序看三次运行。“到达”读 `step`，“新增”读本次更新次数。

| 运行 | 到达 | 新增 |
| --- | ---: | ---: |
| 连续 | 6 | 6 |
| 暂停 | 2 | 2 |
| 恢复 | 6 | 4 |

三次启动总计做了 12 次更新。两条训练路线各到第 6 步。把左列的 6、2、6 相加会把暂停前的两步再算一遍。把右列的 12 当成一个模型连续训练的步数，又会把对照组也算进去。

[运行摘要](/labs/145-expert-cache/execution-summary-v1.json)里的 `totals_including_failures.updates` 还要大，等于 17。除了上面的 12 次，早期一次运行在写检查点时出错，此前已更新 3 次。读取隔离检查和单独解包检查又各做了 1 次。这个合计用于核算工作量。

</details>

[Lab144 暂停后的请求数](./proof-population#pause-after-one-round)也有同样的区别。只看步数还不够。打开三个目录的 `metrics.jsonl`。把暂停的两行与恢复的四行依次接起来，比较它们与连续训练六行的题号、学习率和损失。还要核对模型、优化器、数据游标和随机数状态。不同的序列化文件名可能改变文件摘要，后面会直接比较状态树。只载入自己生成的检查点。

## 6. 保存真正生成的内容，让评分独立重算 {#generation-score}

```powershell
python -B generate.py --data my-run/data-v2 --checkpoint my-run/train-full-v2/checkpoint.pt --out my-run/generate-full-v2
python -B generate.py --data my-run/data-v2 --checkpoint my-run/train-full-v2/checkpoint.pt --stop-after 4 --out my-run/generate-paused-v2
python -B generate.py --data my-run/data-v2 --checkpoint my-run/train-full-v2/checkpoint.pt --resume my-run/generate-paused-v2/generation.pt --out my-run/generate-resumed-v2
python -B evaluate.py --data my-run/data-v2 --samples my-run/generate-full-v2/samples.json --out my-run/score
```

默认抽取测试集前6题、每题最多8个输出词元，以温度1和固定CPU采样器生成。其缓存保存已消费前缀；最后一个刚输出词元要在下一次前向才进入缓存，长度是“输入长度+输出数量−1”。恢复同时核请求、前缀、已输出token、采样器状态与计数。

已完成的短诊断共生成44词元，连续生成与“4词元后保存再恢复”的最终状态树及`samples.json`字节一致。6题正确0题、可解析0题，其中1道无答案题也未答对；每道失败都进入分母。这是第一次测试世界的6种题型，不是全部384道测试题，更不是混元Large成绩。评分重算不导入Torch，也不会生成新答案：

```powershell
python -B evaluate.py --data data-v2 --samples generate-full-v2/samples.json --out my-run/frozen-score
```

### 把两条训练路线和两条生成路线放在一起查 {#compare-runs}

只做了冻结评分的读者可以先跳过这一步。要运行它，先做完第 1 节的数据生成、第 5 节的三次训练和本节的三次生成。检查程序会去 `--root` 指定的目录下找 `data-v2`、三个 `train-*` 和三个 `generate-*` 目录。打开 `my-run/train-full-v2` 应该能看到自己生成的 `checkpoint.pt`。包内那份同名参考目录只提供了日志和摘要。

```powershell
python -B check-recovery.py --root my-run --out my-run/recovery
```

打开 `my-run/recovery/results.json`。训练状态树和逐步记录分别看 `training_full_payload_exact`、`training_metrics_exact`。生成状态树和逐字节的输出比较分别看 `generation_full_payload_exact`、`generation_samples_bytes_exact`。四项都应为 `true`。再看程序拒绝的 26 个错误样例，以及 `guarded_generation_reads` 中生成时读过的数据文件。检查本身还会单独做一步训练和一次短生成。模型可以两次生成同样的错误答案。要判断答对了几题，仍然要看 `my-run/score/results.json`。

## 7. 把完整实验和资源边界写清 {#full-design}

完整实验分别改变路由规则、专家学习率倍率和键值缓存架构，每种设置用三个随机种子。下面从 CPU 的单进程实验讲到 8 张 GPU 的设计。现有程序可直接运行单进程 CPU 和单卡 CUDA。数据并行与专家并行部分给出损失计算、通信和恢复的设计，尚无 `torchrun` 入口。

默认完整单进程命令为`python -B train.py --data my-run/data-v2 --out my-training`：1000更新、batch32、每100步验证/保存。单GPU在同一命令上显式加`--device cuda --precision bf16`，程序检查支持情况；不支持BF16时选FP32。先完成CPU诊断，再决定是否运行完整训练。

FP32参数、梯度、两份Adam动量共8814080字节；当前BF16自动混合精度仍保留FP32参数与优化器状态，没有另加一份FP32主权重。batch32×256位置时，共享/复制K/V分别4/8MiB，单层注意力分数矩阵32MiB。这些是公式项，未包括所有激活、自动求导保存值、临时空间和分配器，不能相加后承诺“总共只需这些内存”。

### 1. 假设与对照

A：容量约束改变接收数量和任务损失。对照`dropless/drop/recycle`，共享专家不变；默认每样本32有效词元一窗口、每专家8槽。补容量4、8、16；记录每层实际接收/重派/丢弃。总容量足够也不能把回收说成第二高分。批式参考与因果模型分别画负载，不能混为同一算法。

B：同模型的两种存储应输出等价。`shared/duplicate`是推理存储选项，组内KV投影、归一化和位置变换均相同；对照逐层独立KV需另用`--config`将`share`设为1并从头训练。独立KV参数量改变，不要求随机权重输出相等，也不能将其准确率差归因于存储指针。

C：专家倍率1、0.31、`3.225806451612903`如何影响损失和负载。除倍率外保持初始化、样本序列、全局token预算不变。0.31方向是原报告未解决项，三个值都标为实验设置。

### 2. 数据和评价协议

使用固定512世界、3072题，320/64/64/64世界划为训练/验证/测试/未见模板。保存世界、题面、答案证书与文件SHA。正文改写不跨组；不把有相同事实的题目随机分到训练和测试。代码和完整数据可公开分发，不含用户资料或第三方模型产物。

训练只读train标签；每100步在384道validation计算答案目标加权CE。选择超参后，`generate.py --limit 384 --split test`和`--split unseen`各运行一次完整集，再独立评分。严格整数或NA、UTF8合法性、EOS/长度终止均留痕。准确率分母固定为请求数；拒答正确率分母为无答案请求；不存在该题型时返回null而非0。另按六种任务列分数，保留失败样本。

### 3. 可运行的小模型与损失

默认配置550880参数，4层/宽64/4Q头/2KV头/FFN128/4路由+1共享/共享间隔2/上下文256/261词表；`model.py`的`DEFAULT`是完整配置来源。自定义配置必须包括全部字段且通过几何/大小检查。容量窗口只计有效输入，不依赖padding长度，路由器每层独立。

答案CE只按监督目标数平均；均衡项每层为专家数乘“偏好频率与平均概率的内积”，再按层数平均，系数0.03。偏好频率detach，不是已分配后的频率；重派/丢弃是非可微离散步骤，选中专家的softmax权重仍有梯度。保留λ=0消融以确认辅助项贡献，不把loss名称当接入证据。

字节词表由规则预先定义，角色标记不能从正文字符串匹配。答案包含EOS；序列太长整条拒绝。普通全前向不建立推理缓存，训练仍保存反向需要的激活。身份哈希和Python调度属于教学检查开销，应在另行测速实现中明确处理。

### 4. 完整训练计划

三个seed为145、146、147；每配置1000步、每步32序列、最长256词元。AdamW β=(0.9,0.95)、eps=1e-8、weight_decay=0.01、梯度范数裁剪1；基础lr=0.0003，余弦降至初值10%。训练位置与回答目标token都记录，按相同token预算比较更改长度的实验。

先固定倍率和架构比较三路由，再固定路由比较三倍率，再研究独立KV架构，避免一开始将所有变量同时改变。每100步验证并保存；最终训练状态单独保存。每seed输出原始JSONL、验证CE、梯度范数、各组lr、有效/专家行数。三seed报告均值、标准差和每seed原值。无改善、非有限值或失败停机照实保留，不补画未运行曲线。

单进程命令：`python -B train.py --data my-run/data-v2 --out full-seed145 --seed 145`。改变路由/容量用完整JSON配`--config`，改变倍率用`--expert-multiplier`。现有6步诊断只验证入口和恢复，不是上述完整计划成绩。固定设置下先跑2步暂停时，仍传`--updates 1000 --stop-after 2`；恢复保留1000步计划。

### 5. 保存、生成与包外复算

训练保存model/optimizer、步数、数据游标、全计划、分组学习率、Python/NumPy/Torch/CUDA随机状态、固定源码/数据/词表SHA和world_size。调度器由总步数和当前步重建，路由随机数由配置、层、样本键、位置重建。恢复拒绝设置、数据、配置、世界大小不一致；模型状态必须形状匹配且有限。检查点校验和不提供第三方身份认证，只使用自己生成的文件。

生成保存当前请求前缀、已输出token、已消费缓存、采样器随机状态、完成行与累计工作量；暂停按累计生成token边界。它与训练恢复的对象不同。全程与暂停恢复要比状态树和输出字节，原文件ZIP封装SHA可以不同。非法请求ID/前缀/缓存长度/模式/来源模型必须拒绝。

便携包附原创源码、数据、冻结结果、逐文件SHA、许可和说明，不附`.pt`或依赖。仓库外先运行标准库数据/路由/参考/估算/冻结评分，再用已有Torch短训练和采样。重建数据应同字节；相同CPU诊断环境下短训练的模型状态应相同。所有命令拒绝现有输出目录，重复运行必须选新名称。

### 6. CPU与单GPU预算

设参数P=550880，当前FP32训练参数相关常驻项为权重4P、梯度4P、Adam两动量8P，共16P=8814080字节；实际优化器临时张量另计。BF16自动混合精度保留FP32参数/梯度/动量，不能把所有项直接除2。单CUDA入口加`--device cuda --precision bf16`，检查支持；FP32可作对照。

缓存字节为`2×batch×tokens×ceil(layers/share)×kv_heads×head_dim×bytes`。默认batch32/256位置/FP32为4MiB，复制存储8MiB。单层注意力分数为batch×Qheads×T²×4=32MiB。激活、自动求导保存值、输出投影、通信和分配器另计。`estimate.py`仅默认架构算式，改配置时先重新推导并核实参数计数。

性能测量另记录硬件/软件/线程/精度、预热、同步、长度、全局batch及5次重复。CPU分别记进程峰值/RSS，GPU分别记allocated/reserved/peak；生成与更新分开计时。该教学实现为可检查性付出Python和身份哈希开销，不将公式节省率换算成吞吐加速。本批未进行硬件峰值或GPU测速。

### 7. 两卡、四卡、八卡的实施设计

当前没有DDP或专家并行入口，以下是扩展实施合同。第一阶段每rank复制同一模型，以NCCL在合适Linux/WSL CUDA环境运行；保持global batch32，2/4/8卡各16/8/4序列。按同一个全局shuffle/cursor取连续全局batch再分rank；路由键保留全局样本索引，因此容量策略仍逐样本，与CPU参考相同。

DDP默认平均各rank梯度；若本地答案目标数不同，直接平均本地CE会改变目标。设各rank未归一CE和为S_r、全局目标数N，rank损失取W×S_r/N，DDP平均后才等于全局目标。N必须all-reduce，不能只用本地padding后的长度。

均衡项也不能直接平均局部频率与概率的乘积。每层先all-reduce偏好计数和有效输入数T，得到全局频率f_e（detach）；rank用局部概率和q_re，损失取W×E×Σ_e(f_e q_re)/T，再跨层平均。DDP平均梯度得到全局均衡目标。要报告全局值则将各rank该损失的detach值求和除W。实现需让Experts暴露每层偏好计数/概率和/有效数；现有本地aux返回值不够，不能直接套上DDP声称合同成立。

保存每rank RNG、数据分片/全局游标及一致的模型/优化器身份；world_size改变先拒绝，另设计重分片恢复。检查无漏样本/重复、全局CE与均衡梯度对CPU参考一致、无token专家不死锁、暂停恢复同一批。初次只做一个全局步的梯度/参数对照，再测完整运行。

第二阶段才做专家并行：共享专家复制，路由专家按编号分rank；发送有效token及原位置、权重、逆置换索引，all-to-all后执行专家，再逆置换聚合，反向通信相应对应。E=4不足以均分到8卡，8卡实验须明确专家复制组或另设E=8并重新训练，不能虚称8份独立专家。原逐样本容量可以维持；若改为跨rank全局容量是另一实验。KV来源组与专家分区无直接等同关系。

### 8. 先确定两次运行在比较什么

如果两次输出不同，先对齐题号、输入词元、专家接收记录和暂停前的样本顺序，再比较缓存与模型状态。检查全序列与分步计算时要列出浮点容差。核对同一条确定性训练路线的恢复时，按[两条路线对照](#compare-runs)逐项比较，保留第一个不同的位置。

这里的测量来自本书小模型的 CPU 短运行。完整的三个随机种子、单卡 CUDA 和多卡训练仍是实验设计。回到[模型专题](/zh-cn/models/hunyuan-large)和[原文带读](/zh-cn/papers/hunyuan-large)时，请把本实验的倍率设置、缓存实现同原论文公开的信息分开。原模型在各推理后端怎样存放共享缓存、0.31 的比值方向，仍需各自的来源证据。

交互可用[独立参考](/labs/145-expert-cache/interactive-reference-v1.json)和[计算源码](/labs/145-expert-cache/interactive-calculation.mjs.txt)重算；实际检查范围见[运行摘要](/labs/145-expert-cache/execution-summary-v1.json)。

## 8. 六个自查问题

<details><summary>1. 回收后接收了更多词元，就一定答得更准吗？</summary>
不一定。新专家并非原第一选择，接收数和最终任务分数需要分别统计。总槽位不足时回收也不能消除全部丢弃。
</details>

<details><summary>2. 为什么模型不用“先看完一批再回收”的函数？</summary>
后方偏好会改变空位，前方词元的分配可能随未来内容改变。模型采用逐样本、逐有效位置的因果规则，整批函数只作为另一种分配练习。
</details>

<details><summary>3. 两层的原始K相同，能直接合并缓存吗？</summary>
还要核对键归一化、位置变换、数据类型和保存形式。本实验把组内这些变换也共享；逐层归一化参数可不同时，直接合并会改变结果。
</details>

<details><summary>4. 连续6步和先训练2步再训练4步为什么可能不一样？</summary>
学习率总计划、优化器动量、样本顺序、随机数和路由位置都可能改变。本实验保持6步计划，在第2步仅保存暂停，再恢复全部状态。
</details>

<details><summary>5. 只给可解析答案计算准确率有什么问题？</summary>
模型会因无法解析而逃离分母，分数被抬高。当前6题均不能解析，所以准确率和解析率都为0，不能删掉这些题。
</details>

<details><summary>6. 四层缩成两组，整个训练内存就减半了吗？</summary>
只在相同形状和精度下把这部分缓存减半。权重、梯度、优化器、激活及临时缓冲并不因此全部减半。
</details>
