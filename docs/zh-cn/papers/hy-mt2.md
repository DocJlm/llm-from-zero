---
{
  "id": "paper-hy-mt2",
  "title": "Hy-MT2带读：先分组教，再汇成一个学生",
  "description": "区分两次蒸馏的KL方向、翻译质量与约束评分，拆解1.25bit受限编码。",
  "kind": "paper",
  "part": "翻译与专用模型",
  "order": 169,
  "sourceChecked": "2026-10-26",
  "prerequisites": [
    {
      "id": "model-hunyuan-dense",
      "title": "混元稠密基座",
      "link": "/zh-cn/models/hunyuan-dense"
    },
    {
      "id": "course-small-sft-training",
      "title": "完成一次可恢复SFT",
      "link": "/zh-cn/course/10-finetuning/small-sft-training"
    }
  ],
  "related": [
    "model-hunyuan-mt",
    "paper-hunyuan-mt1",
    "paper-hy-mt15",
    "lab-reservation-translation",
    "model-hunyuan-dense",
    "course-small-sft-training",
    "course-inference-quantization-methods",
    "course-designing-task-evaluation",
    "resource-memory-ledger"
  ],
  "sources": [
    {
      "title": "Hy-MT2 v2",
      "url": "https://arxiv.org/abs/2605.22064v2",
      "version": "固定报告版本，语言组教师、两方向KL与量化"
    },
    {
      "title": "Hy-MT2固定源码",
      "url": "https://github.com/Tencent-Hunyuan/Hy-MT2/tree/ff1903ecaa724e10951a23c16817a2413c752b35",
      "version": "实际采用范围：评分、SFT目标mask、模板及配置；不称完整FCPT实现"
    }
  ],
  "originalTitle": "Hy-MT2: A Family of Fast, Efficient and Powerful Multilingual Translation Models in the Wild",
  "originalUrl": "https://arxiv.org/abs/2605.22064v2"
}
---

# Hy-MT2带读：先分组教，再汇成一个学生

## 1. 礼貌改写不能改变承诺

“The pass will be ready within 6 days.”可以译得简洁，也可以礼貌一些。但加入“6个工作日”，就改变了时间条件。若用户又要求保留`{pass_id}`、按指定术语翻译pass并输出JSON，系统必须同时维护源意、词表和结构。

[Hy-MT2报告v2](https://arxiv.org/abs/2605.22064v2)把专业领域、实际业务文本和翻译指令作为重点。它提供1.8B、7B与30B-A3B三个规模，并描述按语言组组织后训练的方法。这里以原创通行证例句解释流程，不把有限例子当作模型成绩。

## 2. 先建立共同基础，再训练语言组教师

报告在通用基座上继续训练约1T token的翻译相关材料，既有单语和平行文本，也覆盖领域、业务与指令场景。随后把训练组织成多个语言组分支，先做参考指导蒸馏，再对各组强化，得到多个教师。

这些分支让训练阶段能在相对一致的数据分布上调整。作者举出的西欧、东亚、从右到左书写等组别是工程划分，不是严格语言谱系分类。分组减少干扰是设计动机；没有完整控制实验时，不能把所有提升归因于分组本身。

最后还要再训一个统一学生，使使用者不用为每次翻译调度全部教师。这个学生从翻译mid-training模型初始化，并非把教师参数做平均。30B-A3B的MoE结构是另一个层次的设计，不要与语言组教师混为一谈。

## 3. 两次蒸馏为什么不能写成一个公式

第一阶段RG-OPD中，学生先生成；基于Hy3-preview的Chimera教师结合多来源候选与原标签，给出更丰富的目标分布。这里的Chimera不是2025年Chimera-7B权重的同义词，原标签也不全部来自人工。

报告式1使用正向KL。记源句为x，参考集合为R(x)，教师分布为T，学生为S：

$$
\mathcal L_{\mathrm{RG}}=D_{\mathrm{KL}}\bigl(T(\cdot\mid x,R(x))\Vert S(\cdot\mid x)\bigr).
$$

最后跨组蒸馏按样本选择教师。翻译样本用相应语言组教师，通用指令样本用指令教师，采用反向KL：

$$
\mathcal L_{\mathrm{cross}}=D_{\mathrm{KL}}\bigl(S(\cdot\mid x)\Vert T_{\tau(x)}(\cdot\mid x)\bigr).
$$

τ(x)在这里表示教师选择，不是温度。第一式更重视教师给出概率而学生漏掉的输出，第二式更重视学生常生成却教师不认可的输出。具体效果仍取决于数据和优化；不能仅靠KL方向推导模型一定覆盖所有译法。关于访问前缀和KL求和的两层区别，见[1.5带读](/zh-cn/papers/hy-mt15)。

两次蒸馏的差别可以先用三候选算例观察，再回到各自的教师输入与训练前缀。算例不复现论文的完整RG-OPD。

<TranslationKlLab />

## 4. 扣分规则和长度罚分别堵什么漏洞

各组强化学习先拦截严重重复或混语，再由LLM裁判按术语、准确、语言规范、风格和指令错误扣分。致命错误归零，重大与轻微错误按不同范围扣分。报告未给出每一子类的确定权重，不应把范围随意取中点后称为原始实现。

记裁判得分S在0–100之间，参考长度Lgt、生成长度Ly，则报告长度罚与最终奖励可整理为：

$$
P_{\mathrm{len}}=\min\left(0.5\frac{|L_{gt}-L_y|}{L_{gt}},0.5\right),\qquad
r=\max\left(\frac{S}{100}-P_{\mathrm{len}},0\right).
$$

构造一个S=80、参考20单位长的例子：输出10单位，罚0.25，奖励0.55；输出40单位，罚封顶0.5，奖励0.3。输出长度刚好20但否定相反，长度罚为零仍不代表正确，必须由质量检查发现。

还要处理两个边界：参考长度为零时公式无定义；长度单位必须一致。源文和目标语不应随意用不同计数方式。若空输出被一个错误裁判打80分，仅长度罚会残留0.3奖励，说明致命错误门不能省略。

## 5. IFMTBench测的是怎样的遵从

报告给出7344条翻译指令样本，4506条单约束、2838条多约束，指令语言有七种。七种指令语言不等于全部源/目标翻译语言。公开评测文档将术语、风格、背景、布局、结构化数据和代码标签列为六类。

有些项目由规则给0/1门，有些由裁判给连续分。多约束文档写作“门分×连续分均值”。因此这不必是“整条译文完全正确率”；所有门通过，也可能在事实忠实性上犯错。

沿公开代码读下去，还能看到分母和失败状态的重要性。在固定commit的实现中，缺失输出不会进入overall均分；多约束合成会略过没有得分的维度，全部裁判失败时甚至可能得到1。这些行为已用离线夹具复现，不能据此推断论文历史成绩一定受了影响。完整结果应同时保存原始测试数、实际作答数、有效裁判数和未知项。

`--skip-llm`也不能直接当离线保证：入口重新赋值配置集合，但评分模块保留了先前导入的集合，术语失败还会另走裁判回退。离线检查应使用明确的隔离和替身；这次夹具没有调用真实服务，也不形成模型成绩。[固定版本评测说明](https://github.com/Tencent-Hunyuan/Hy-MT2/blob/ff1903ecaa724e10951a23c16817a2413c752b35/IFMTBench/README.md)

表4的7B单约束89.73、多约束72.67、总分83.14，可由两组样本量加权近似还原；直接两列平均会得到81.20。 数据文件的7344行对应1081个不同md5，多数内容有多种指令语言版本；对齐要使用复合身份，估计不确定性也须保留同源分组，不能把所有行都假定为独立源句。多约束明显更难，而多轮通用指令又是另一项能力，不能拿翻译遵从分替代后者。

### 同一批题，换一种指令语言能差几分 {#matched-instructions}

把[单约束文件](https://github.com/Tencent-Hunyuan/Hy-MT2/blob/ff1903ecaa724e10951a23c16817a2413c752b35/IFMTBench/data/test_single_constraint.jsonl)与[多约束文件](https://github.com/Tencent-Hunyuan/Hy-MT2/blob/ff1903ecaa724e10951a23c16817a2413c752b35/IFMTBench/data/test_multi_constraint.jsonl)放在一起。先按文件已有的 `md5` 分组，再数每组有多少种 `instruction_lang`。后者指下达要求时用的语言。例如用中文要求把一段英文译成日文，这三个语言位置各有各的作用。

| 一组中有几种指令语言 | 组数 |
|---|---:|
| 7 种都在 | 1028 |
| 2 至 6 种 | 32 |
| 只有 1 种 | 21 |

每组最多一条中文指令，共有 1081 条。西班牙语指令共有 1037 条，全部能找到同组中文指令。假设系统把这 1037 对都做对了，剩下 44 条仅在中文一侧出现的题全错。只看两边各自的正确率，西班牙语是 100%，中文约 95.93%。可把同组两行一一配对，会发现这 1037 对里没有一对因指令语言发生对错变化。前面的 4.07 个百分点，完全可以由题目集合不同造成。

这是人为设定的对错，和论文分数无关。正式比较时既要把 44 条未配对记录单列，又要报告两种语言各自的全部结果。若要问有多少个不同原文，按原文、源语言和目标语言三个字段精确比对，得到 1072 组。文件里的分组编号不等于互不重复的原文数量。

下载这两个文件后，可在它们所在的目录运行以下代码。若要复算[表 4](https://arxiv.org/pdf/2605.22064v2#page=10)的总体分数，还要另取真实的逐条评分。

~~~python
from collections import defaultdict
import json

langs = defaultdict(set)
sources = set()
for name in ("test_single_constraint.jsonl", "test_multi_constraint.jsonl"):
    with open(name, encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            group = langs[row["md5"]]
            assert row["instruction_lang"] not in group
            group.add(row["instruction_lang"])
            sources.add((row["origin_text"], row["origin_language"], row["target_language"]))

paired = sum({"中文", "西班牙语"} <= group for group in langs.values())
print(len(langs), len(sources), paired)  # 1081 1072 1037
~~~

## 6. 1.25bit来自一个受限的编码空间

普通四个三元权重各可取−1、0、+1，共3⁴=81种组合，定长编码至少需要7bit。Sherry方案限制每四个权重恰好一个为零，剩余三个只取正负号：

$$
4\times2^3=32=2^5,\qquad 5/4=1.25\ \text{bit/weight}.
$$

可用两位表示零的位置，三位表示非零权重的符号。压缩之所以成立，是因为允许的状态从81种缩到32种；它没有把任意四个三元值无损压进5bit。比例尺、未量化层与容器信息还需另外保存。

报告把2bit与1.25bit放在QAT路线，并以高精度教师提供蒸馏信号；动态混合正反KL的具体权重公式未完整披露。表5没有1.25bit质量行，因此“约440MB”的部署陈述不能自动获得“质量无损”的结论。[量化主线](/zh-cn/course/13-inference-deployment/quantization-methods)补充训练后量化与QAT的区别。

再把存储开销单独算清。[Lab156](/zh-cn/labs/reservation-translation)使用明确的int4/int8教学PTQ，并独立回读；它不是Sherry的1.25bit编码或QAT内核。下面是假想矩阵的预算。

<TranslationPackedLab />

## 7. 先读表下注释，再判断是否进步

表2的XX↔XX明确是全部评测方向平均，包含中外与英外，三列并非互斥集合。WMT子集写12方向，1.5原报告写13；没有完整映射时不跨表拼接走势。带T的行启用thinking，比较时还要交代模式与预算。

同表也有取舍：1.8B在WMT的XCOMET从1.5的53.08降到50.30，Kiwi却从61.95升到64.59；不能照搬“所有指标一致提升”。7B与30B-A3B分别在不同指标上更好。DomainMTBench和WildMTBench又来自作者构造的不同数据分布，不能拿高分概括所有现实场景。

固定commit中核对的训练入口是SFT/LoRA演示及相应模板、分布式配置，并未由这些文件证明论文整套FCPT循环已开放。三规模的HF配置都写262144位置容量，主页翻译建议则为8192上下文；配置数字不等于长文本质量已获验证。Transformers5.6的聊天模板默认返回字典，阅读示例时也应使用匹配版本。

量化表的BF16数值与主表不同，表注没有完整说明翻译列指标身份，当前只能在同表内谨慎比较。7B的IFMT从83.14到Q4的75.11，下降8.03分；结构和约束退化值得单列。[实验协议](/zh-cn/labs/reservation-translation)据此分别测语义、约束、联合通过与生成成本。

## 8. 阅读检查

<details class="check-question"><summary>1. 新版Chimera教师就是旧Chimera-7B吗？</summary>不能这样等同。新报告脚注基于Hy3-preview构造多参考教师信号，旧版是另一个公开融合模型。</details>

<details class="check-question"><summary>2. 语言组教师最后怎样组合？</summary>按训练样本选择教师给统一学生监督，学生从mid-training初始化；不是把教师权重平均。</details>

<details class="check-question"><summary>3. 长度罚可以代替忠实性检查吗？</summary>不能。等长文本也可能把否定或主体改掉，空输出若裁判误给高分还可能残留奖励。</details>

<details class="check-question"><summary>4. 为什么单/多约束两列不能简单平均？</summary>样本量4506与2838不同，总体分应按定义使用相应权重；而且分数可能含连续裁判值。</details>

<details class="check-question"><summary>5. 四个任意三元数都能用5bit吗？</summary>不能。81种状态需要至少7bit定长；恰一个零的限制把状态数压到32才允许5bit。</details>

<details class="check-question"><summary>6. 量化表和主表数字不同，该选哪个覆盖另一个？</summary>都不应覆盖。保留各自表与指标范围，未知配置不猜测，待源码和数据清单核定后再做跨表结论。</details>

继续阅读：[混元翻译专题](/zh-cn/models/hunyuan-mt)、[Hunyuan-MT带读](/zh-cn/papers/hunyuan-mt1)、[HY-MT1.5带读](/zh-cn/papers/hy-mt15)、[Hy-MT2带读](/zh-cn/papers/hy-mt2)与[预约通知实验](/zh-cn/labs/reservation-translation)。还可对照[可恢复SFT](/zh-cn/course/10-finetuning/small-sft-training)、[量化方法](/zh-cn/course/13-inference-deployment/quantization-methods)和[内存账本](/zh-cn/resources/memory-ledger)。
