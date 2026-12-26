---
id: lab-qwen3
title: 算清 Qwen3 的参数、缓存与“多试几次”
description: 用固定配置和标准库核算八个首发型号，枚举候选组合，辨明平均正确率、pass@k和增量GPU小时；可选离线模板核查。
kind: lab
part: 参数资源与推理评测实验
order: 109
hardware: CPU；默认Python 3.12标准库；无模型权重或API
code: labs/24-qwen3/qwen3_evidence.py
sourceChecked: 2026-09-19
prerequisites:
  - id: model-qwen3
    title: Qwen3 首发系列：结构、训练与思考控制
    link: /zh-cn/models/qwen3
  - id: course-python-functions-dictionaries
    title: 函数与字典：把练习记录整理清楚
    link: /zh-cn/course/02-computer-python/functions-and-dictionaries
related:
  - course-inference-local-deployment
  - paper-qwen3
  - resource-memory-ledger
  - lab-mimo-evidence
sources:
  - title: Qwen4 两套分词示例
    version: c93e56b8，第 50–85、178–214 行。2026 年 12 月 27 日补核词表、编号及两种精度的分片，原有日期对应首发 Qwen3 实验。
    url: https://huggingface.co/Qwen/Qwen4-35B-A3B/blob/c93e56b88723044caa5fb44d752795e41f7a0cc8/README-tokenizer.md
  - title: Qwen3 Technical Report
    url: https://arxiv.org/pdf/2505.09388v1
    version: v1；第3页结构、第13页评分、第20–21页蒸馏对照
  - title: 固定0.6B模型文件
    url: https://huggingface.co/Qwen/Qwen3-0.6B/tree/c1899de289a04d12100db370d81485cdf75e47ca
    version: c1899de289a04d12100db370d81485cdf75e47ca
  - title: 固定30B-A3B配置
    url: https://huggingface.co/Qwen/Qwen3-30B-A3B/blob/ad44e777bcd18fa416d9da3bd8f70d33ebb85d39/config.json
    version: ad44e777bcd18fa416d9da3bd8f70d33ebb85d39
---

# 算清 Qwen3 的参数、缓存与“多试几次”

30B-A3B每次只用约30多亿参数，那是不是买一块能放30亿参数的显卡就行？0.6B权重很小，那长对话是不是也几乎不占内存？模型每题答64次，分数又该怎样算？

本实验不加载模型，而是把这些问题化成三组能手算的账：参数矩阵、K/V缓存、候选答案。最后单独提供本地模板检查，看看思考开关实际改变了什么文本。

下载[模型家族实验包](/labs/model-family-experiments/model-family-experiments.zip)并解压。在能看到 `START.txt` 和 `labs` 的文件夹打开终端，这就是下文运行命令的根目录。本节的程序在 `labs/24-qwen3`。

## 准备好代码与固定资料

默认部分只需要Python 3.12标准库。八份公开配置已经放在`labs/24-qwen3/configs/`，`sources.json`记录型号、来源URL、固定提交和SHA256。它们是2025首发命名型号在2025-07固定提交下的文件，不是当代所有Qwen模型配置。

在仓库根目录执行：

```text
python -X utf8 labs/24-qwen3/qwen3_evidence.py
python -X utf8 labs/24-qwen3/check_examples.py
```

Windows也可使用`py -3.12`；macOS/Linux可用已安装的`python3.12`。先用`python --version`确认解释器。默认命令只打印，不联网、不写报告。

要保留一次结果，选择不存在的目录：

```text
python -X utf8 labs/24-qwen3/qwen3_evidence.py --output labs/runs/qwen3-first
```

程序创建`report.json`，保存原配置来源、精确整数、估算条件、构造候选、分数和程序摘要。已有目录会报错，不覆盖旧记录。

## 第一笔：把0.6B逐项加出来

从固定配置读取：

$$
\begin{aligned}
L&=28,&d&=1024,\\
q&=16,&k_v&=8,\\
h&=128,&I&=3072,\\
V&=151936.
\end{aligned}
$$

$L$为层数，$d$为隐藏宽度，$q/k_v$为Q/KV头数，$h$为每头宽度，$I$为前馈中间宽度，$V$为权重行数。

每层四个注意力投影：

$$
\begin{aligned}
P_Q&=d(qh),&P_O&=(qh)d,\\
P_K&=d(k_vh),&P_V&=d(k_vh),\\
P_{\mathrm{attn}}&=2dh(q+k_v).
\end{aligned}
$$

代入得到6,291,456。这里没有偏置，不能再加一组bias。

SwiGLU的gate/up/down三张矩阵共$3dI=9,437,184$。两条主干Norm各$d$个参数，Q/K Norm各$h$个参数，合计$2d+2h=2304$。因此每层为：

$$
\begin{aligned}
P_{\mathrm{layer}}&=6291456+9437184+2304\\
&=15730944.
\end{aligned}
$$

输入输出表绑定，只算$Vd=155582464$；所有层之后还剩一个宽度$d$的最终Norm：

$$
\begin{aligned}
P&=Vd+L P_{\mathrm{layer}}+d\\
 &=155582464+28(15730944)\\
 &\quad+1024\\
 &=596049920.
\end{aligned}
$$

可以把下面代码单独保存运行：

```python
d, layers, q, kv, head, width, vocab = 1024, 28, 16, 8, 128, 3072, 151936
attention = 2 * d * head * (q + kv)
feed_forward = 3 * d * width
norms = 2 * d + 2 * head
total = vocab*d + layers*(attention + feed_forward + norms) + d
print(attention, feed_forward, norms)
print("总参数：", total)
print("BF16仅权重GiB：", total*2 / 2**30)
```

结果约1.110 GiB只是2字节乘独立参数数目，不包含运行模型的其他内存。模型规模名称0.6B本来就是近似值，计算结果没有要求恰好600,000,000。

## MoE账：只缩小选中专家项

30B-A3B隐藏宽度2048，共48层，每层128个专家，每个专家中间宽度768。单个专家有$3\times2048\times768$个参数；全部专家有128份，单token选中路径有8份。

路由器还需要$2048\times128$个参数。它不能因为只选8个专家，就只给8个专家打分；路由输出先覆盖全部128个候选。

要算全部模型：

$$
\begin{aligned}
P_{\mathrm{total}}
&=P_{\mathrm{tables}}+LP_{\mathrm{layer}}+P_{\mathrm{final}},\\
P_{\mathrm{layer}}
&=P_{\mathrm{attn}}+P_{\mathrm{norm}}\\
&\quad+P_{\mathrm{router}}+128P_{\mathrm{expert}}.
\end{aligned}
$$

这个公式较长时，按加项分别核对即可。只有构造“选中专家路径”的计数，才把128换成8。不能把整模型总数直接乘$8/128$，因为输入输出表、路由、注意力和Norm都没有按同比例消失。

固定配置算得总参数30,532,122,624，BF16全权重约56.871 GiB。把专家项换成8份、其他部分保留完整参数表的自定义路径口径为3,353,032,704。后者既不是常驻内存，也不是精确的矩阵乘法运算次数。

在仓库根目录运行以下独立代码，对比二者：

```python
import sys
from pathlib import Path
sys.path.insert(0, str(Path("labs/24-qwen3").resolve()))
from qwen3_evidence import load_configs, parameter_ledger

configs = {source["model"]: config for source, config in load_configs()}
count = parameter_ledger(configs["Qwen3-30B-A3B"])
print("总参数：", count["total"])
print("选中路径口径：", count["selected_path_with_full_tables"])
print("错误的整体乘8/128：", count["total"] * 8 / 128)
```

代码函数有明确适用范围：首发无注意力bias、全层相同结构，MoE每层都使用专家网络。它会拒绝混合Dense/MoE层等不符合当前账本的配置，而不是静默给一个貌似精确的错误结果。

## 第二笔：缓存算的是KV，不是Q

0.6B有8个KV头，每头128维，共28层。单序列32768位置，BF16缓存为：

$$
\begin{aligned}
M_{\mathrm{KV}}
&=2\times28\times1\times32768\\
&\quad\times8\times128\times2\\
&=3758096384\ \text{字节}\\
&=3.5\ \mathrm{GiB}.
\end{aligned}
$$

两个2分别来自K/V两份与BF16每元素两字节。这里没有把KV复制到16个Q头：GQA节省的正是这个缓存头数。

```python
def kv_gib(layers, batch, length, kv_heads, head_dim, element_bytes=2):
    return 2*layers*batch*length*kv_heads*head_dim*element_bytes / 2**30

print("一条32K：", kv_gib(28, 1, 32768, 8, 128))
print("两条32K：", kv_gib(28, 2, 32768, 8, 128))
print("一条64K：", kv_gib(28, 1, 65536, 8, 128))
```

输出3.5、7.0、7.0。最后一行是公式的长度缩放演示，**不声明0.6B在64K的回答质量或运行支持**。

KV与权重相加也不等于完整运行峰值。prefill阶段处理整段提示的激活、临时工作区、分页块、通信与框架管理仍要另算。实际服务还可能量化KV或采用不同缓存布局。完整条件账见[资源指南](../resources/memory-ledger)。

## 第三笔：平均正确率与pass@k

程序里有两组原创0/1记录。1只表示我们给这一条候选安排“正确”标签，没有让Qwen回答：

```text
原记录：A [0,0,0,0]   改后：A [0,0,0,0]
        B [1,0,0,0]         B [1,1,0,0]
        C [1,1,0,0]         C [1,1,1,0]
        D [1,1,1,1]         D [1,1,1,1]
```

原记录的平均正确率为$7/16$，改后为$9/16$；至少有一次正确的题仍然是B/C/D，所以两组pass@4都是$3/4$。

```python
from fractions import Fraction
from math import comb

rows = [[0,0,0,0], [1,0,0,0], [1,1,0,0], [1,1,1,1]]
average = sum(Fraction(sum(row), len(row)) for row in rows) / len(rows)
k = 2
coverage = sum(1 - Fraction(comb(len(row)-sum(row), k), comb(len(row), k))
               for row in rows) / len(rows)
print("每题等权平均：", average)
print("从每题4个记录任选2个的pass：", coverage)
```

输出分别为7/16与7/12。pass@2的分母不是“总共猜了几次”，而是对每题枚举两个候选的组合，再平均至少有一个正确的比例。

若每题候选数不同，程序仍先计算每题比例再平均，不偷偷改成按候选总数加权。例如一题1次全对、另一题3次全错，每题等权为1/2；把所有候选混在一起却是1/4。报告指标需要说清口径。

## 把论文数字与构造记录分开保存

报告分成两块：

- `constructed_candidates`：上述原创0/1数据及组合算术。
- `published_evidence`：注明来源的论文表21成本和表22选定指标。

表21的1800/17920可以精确约成45/448，但“共同起点已经离线蒸馏”“比较数学/代码后续分支”同样属于结果的一部分。程序同时保存这些条件，避免只剩一个脱离范围的10%。

这些公开成绩不是本实验复现结果。本实验验证的是引用数字的算术和条件记录；没有运行竞赛评测，也没有模拟一条所谓Qwen训练曲线。

## 可选：只用已有的小分词器查看模板

这一步需要额外的固定库：Transformers4.57.6、tokenizers0.22.2、Jinja2 3.1.6，且已有0.6B固定提交的tokenizer.json与tokenizer_config.json。它与默认标准库实验分开。

仓库的研究缓存不随公开项目提交。若你没有缓存，可从[固定文件页](https://huggingface.co/Qwen/Qwen3-0.6B/tree/c1899de289a04d12100db370d81485cdf75e47ca)取得这两个小文件，放在同一个本地文件夹；无需model.safetensors。具体SHA和安装命令在Lab24 README中。

将下面的`你的本地文件夹`替换成真实路径：

```text
python -X utf8 labs/24-qwen3/template_probe.py --tokenizer-dir "你的本地文件夹"
```

脚本先核文件SHA，再以`local_files_only=True`加载，缓存缺失就报错，不自动联网。输出默认、硬False、软/no_think与旧历史四组序列化结果。

你会看到硬False补空think段，软指令原样留在正文，旧assistant思考被去掉而答案保留。这证明模板按固定规则处理输入；它不证明模型会正确解题或总是遵守指令。更复杂的同轮工具保留行为见[模型专题](../models/qwen3)。

### 两串编号还原出同一段文字，能接着用旧缓存吗？ {#qwen4-pieces}

先看[Qwen4 分词说明](https://huggingface.co/Qwen/Qwen4-35B-A3B/blob/c93e56b88723044caa5fb44d752795e41f7a0cc8/README-tokenizer.md)里的两段**发布方示例**。用户真的在句尾打出了一个空格和 `<think>`。把空格临时画成「␠」，对照两份示例里这一小段的切法。

| 位置 | 从左到右的片段 | 编号 |
| --- | --- | --- |
| 参考实现里的用户文字 | `␠<`、`think`、`>` | 361、26003、29 |
| 兼容实现里的用户文字 | `␠`、`<th`、`ink`、`>` | 220、13314、741、29 |
| 两份示例里助手开头的控制标记 | `<think>` | 248068 |

[编码程序](https://huggingface.co/Qwen/Qwen4-35B-A3B/blob/c93e56b88723044caa5fb44d752795e41f7a0cc8/encoding_qwen4.py#L309-L345)把各段文字连起来显示时，只拼接字符。生成编号时还要逐段看能否识别特殊项。把两段示例的编号逐个查表，前 27 个和末尾 6 个相同，中间一份用了 3 个，另一份用了 4 个。完整序列分别有 36 和 37 个编号，拼回去的文字却完全一样。

<details class="check-question"><summary>只比较屏幕上的文字，能确认这两次送给模型的输入相同吗？</summary>

不能。两份输入从第 28 个编号起就分开了。即使使用同一个模型，也不能直接把一整份输入算好的历史状态拿给另一份续用。要复用共同前缀，还需核对实际编号、位置、模型版本和缓存实现。只凭这两组编号也推不出哪一份回答会更好。

</details>

再看反方向。两份 Qwen4 发布包的 `tiktoken.model` 大小分别为 4,827,458 和 4,579,414 字节。每份有 248,044 行，一份用回车加换行，另一份只用换行。统一换行后，两份文件逐字节相同。这次差异发生在词表文件的存法上。它和前面同一段文字如何切分，是两项可以分别核查的事。[特殊编号与普通文字](../course/05-text-language/tokenizers-and-bpe#qwen4-segments)

## Qwen4 的 FP8 版为什么比一半还大？ {#qwen4-scales}

先来试一个更小的例子。四个数原来各占两字节，共八字节。把前三个各改成一字节，最后一个仍占两字节。光是这四个数就要五字节。如果前三个数还共用一个两字节的比例尺，总计七字节。换了低精度，省下多少还得看改了哪些数。

用[两代 35B-A3B 对照图](../models/qwen-hybrid-state#same-label)里的 Qwen4 再算一次。这里另取 Qwen4 的分片记录，和上面首发 Qwen3 算式的输入分开。以下数字来自[原版索引](https://huggingface.co/Qwen/Qwen4-35B-A3B/blob/c93e56b88723044caa5fb44d752795e41f7a0cc8/model.safetensors.index.json)和 [FP8 版索引](https://huggingface.co/Qwen/Qwen4-35B-A3B-FP8/blob/96ea0a8503cae69ab63ba4710bce595e50d2998e/model.safetensors.index.json)对应的各 33 份文件头。按名字单列比例尺，避免重复计算。

| FP8 版的存储项 | 元素数 | 每项字节 |
| --- | ---: | ---: |
| 8 位浮点数 | 53,498,019,840 | 1 |
| 保持 BF16 的数，不含比例尺 | 3,325,241,968 | 2 |
| 64 位整数 | 35 | 8 |
| FP32 比例尺 | 2,015,232 | 4 |
| 短词组表的 BF16 比例尺 | 1 | 2 |

把下面的代码存为 `storage_check.py`，运行 `python storage_check.py`。只用标准库，不会下载文件。先猜一猜，少算最后一行会差几个字节？

```python
original = 113_646_523_896
values = 53_498_019_840 + 3_325_241_968 * 2 + 35 * 8
scales = 2_015_232 * 4 + 1 * 2
packed = values + scales
print(packed, packed - original // 2)
print(packed + 9_215_280)
```

第一行应得到 `60156564986 3333303038`。再把 33 个分片的长度字段和文件头加上，第二行是 `60165780266`。这里没有算索引文件、配置和分词器。可以在对照图里展开原始字节数，找对应的两项。

<details class="check-question"><summary>差额里的 35 个整数，应该每个补回 4 字节还是 7 字节？</summary>

你拿来比较的是原版张量字节数的一半。每个整数原来 8 字节，在这个基准里已经算了 4 字节，补回 4 字节即可。只有先假定每个元素一律占 1 字节时，才需要补回 7 字节。

把保留 BF16 的 3,325,241,968 个数每个补 1 字节，再加上 35 × 4 和 8,060,930 字节的比例尺，正好得到 3,333,303,038。若漏掉最后那一个 BF16 比例尺，会少两个字节。两种结果换成 GB 再保留三位小数，肉眼看不出差别。

</details>

## 排错和扩展

- 配置SHA不匹配：先确认有没有编辑原始配置。想改参数做假想模型，请复制配置再单独说明，别继续当成Qwen原型号。
- 参数比预期多一个表：检查绑权；别因为state_dict键有输入、输出两项就一定算两份独立Parameter。
- MoE数目差很多：检查专家宽度768/1536，别用备用Dense字段6144/12288。
- KV翻了一倍：检查是否把Q头代替KV头，或重复计入K/V的2。
- pass@k报错：k必须在1到记录候选数之间，输入必须是明确的整数0/1，空题集没有默认成绩。
- 输出目录存在：换新名字；不要为了重复运行删除以前的正式结果。

可以只改变B、T、KV元素字节数，画出条件缓存量；也可以构造“平均相同、覆盖不同”的小记录，逐个枚举组合。这样的扩展仍是算术实验，不需要租用GPU。

## 练习

### 1. 取消0.6B绑权

假想结构只把输入输出表拆开，参数增加多少？

<details>
<summary>展开解答</summary>

增加$151936\times1024=155582464$，总数变为751,632,384。它是修改结构后的计数，不是原0.6B独立参数量，也不代表已加载某个不同检查点。

</details>

### 2. QK Norm为什么不乘头数

0.6B有16个Q头与8个KV头，QK Norm为何共256个参数？

<details>
<summary>展开解答</summary>

公开实现对每个头最后128维使用同一组Q缩放参数，K也同理。两组各128，合计256；各头数据不同，但参数沿头共享。把128分别再乘16和8会重复计数。

</details>

### 3. 30B-A3B的KV为何是3 GiB

按48层、4个KV头、每头128、B=1/T=32768/BF16手算。

<details>
<summary>展开解答</summary>

$2\times48\times32768\times4\times128\times2=3221225472$字节，除以$2^{30}$正好3 GiB。8个被选专家不出现在KV公式里；专家MLP权重和注意力缓存是不同对象。

</details>

### 4. 一题四次恰好对一次

从四条候选中不放回选两条，至少一次正确的比例是什么？

<details>
<summary>展开解答</summary>

共有$\binom42=6$组，全错有$\binom32=3$组，成功比例$1-3/6=1/2$。直接把“对一次”除以“选两次”在这个例子碰巧也为1/2，但不是一般算法。

</details>

### 5. 平均相同，覆盖能不同吗

两题各四次，一组正确数为(4,0)，另一组为(2,2)。比较平均与pass@4。

<details>
<summary>展开解答</summary>

两组都4/8，平均正确率都是50%。第一组只覆盖一题，pass@4为50%；第二组覆盖两题，为100%。模型可能把能力集中在少数题上，也可能分散到更多题；单一平均数看不出分布。

</details>

### 6. 看到空think块能证明什么

本地模板脚本无需权重就生成了空think块，这是否证明模型已关闭某层计算？

<details>
<summary>展开解答</summary>

只能证明模板提供了这样的文本前缀。脚本根本没有模型权重或forward；它不能测网络计算、生成行为或服从率。真实模型仍根据这个前缀做后续token预测。

</details>
