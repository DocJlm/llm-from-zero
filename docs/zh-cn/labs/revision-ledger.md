---
id: lab-revision-ledger
title: 修订单实验：最后看到的记录，还能作为答案依据吗
description: 运行1024世界与32768案例的完整CPU包，逐项核值、引用、撤销和四视图，再设计GQA与MLA、稀疏专家和双卡通信的受控比较。
kind: lab
part: Mistral与小模型
order: 279
sourceChecked: 2026-12-29
code: labs/162-revision-ledger
hardware: 标准库CPU规则包已验证；B/C/D小网络、单卡与双卡训练为完整设计
prerequisites:
  - id: model-mistral-general-models
    title: Mistral通用路线：名字里的Small，究竟小在哪一笔账
    link: /zh-cn/models/mistral-general-models
related: [paper-mistral-general, course-inference-kv-cache, course-mixture-of-experts, course-checking-answer-evidence]
sources:
  - title: Mistral4采用实现
    url: https://github.com/huggingface/transformers/blob/dded62b5e641816d552098b1b8de578d17121740/src/transformers/models/mistral4/modeling_mistral4.py
    version: 低秩KV、softmax路由与共享分支的机制依据；本包不依赖框架
  - title: Mistral Small4固定卡片
    url: https://huggingface.co/mistralai/Mistral-Small-4-119B-2603/tree/a11f36bebf709121056b1dbcc943d1c6afbe494d
    version: 原创实验研究问题的背景，不复现官方模型训练或成绩
  - title: Large 4 的两份层间引用表
    url: https://huggingface.co/mistralai/Mistral-Large-4-1T-A52B/blob/6c0166e17ab8a3d504ff1553804abec9fb0993dc/config.json
    version: 6c0166e1，12 月 29 日补充两段独立的 Python 小练习，下载包沿用原版
---

<script setup>
import RevisionLedgerLab from "../../.vitepress/theme/components/RevisionLedgerLab.vue"
import MinistralTable from "../../.vitepress/theme/components/MinistralTable.vue"
</script>

# 修订单实验：最后看到的记录，还能作为答案依据吗

## 1. 先动一动记录，再判断该引用哪条

仓库交接单先写`SET E2 R1 V6`，再写`SET E2 R3 V2`，随后写`CANCEL E2 R3`。E2当前值是V6，引用R1。答案选择的是未撤销记录中修订号最大的一条；修订号不等于它在文本里的位置。

下面的小例把R1与R3设为相同值V6。你可以把旧版放到后面，逐条阅读，或撤销全部记录。观察“值正确”和“引用正确”什么时候分开。

<div id="revision-ledger"></div>
<RevisionLedgerLab />

交互使用三个修订帮助手算；完整下载语料每个实体有四个修订。当前已运行的是CPU规则程序与独立核验。B/C/D提供完整神经训练设计，训练入口尚未实现；规则全对不是神经网络已经学会任务。

## 2. 下载后，用四条命令核对并重跑

下载[修订单CPU包](/labs/revision-ledger/revision-ledger-v1.zip)，解压后在包目录运行：

```powershell
python -B -X utf8 verify_saved.py reference-run
python -B -X utf8 run.py --output my-run
python -B -X utf8 verify_saved.py my-run
python -B -X utf8 test_contracts.py
```

第一条核随包参考产物；第二条重新生成完整语料与规则结果；第三条独立求解、重算指标并校验身份；第四条检查关键行为与非法输入。输出目录`my-run`必须不存在；再次生成时换一个新名字。不要加`-O`，它会关闭Python断言，包会明确拒绝。

只需Python标准库，不下载模型或调用网络服务。参考运行与隔离复跑使用CPython3.13.7，六份产物逐字节相同；没有据此承诺所有Python版本具有相同随机序列。README解释入口，DESIGN.md给出完整A/B/C/D合同，SOURCES.md与LICENSE.md记录来源及许可。

ZIP大小2991762字节，21成员，SHA256为：

```text
d4cf2e4c8230cc9e3700a8f151becbe96e63ea8daf31ab13592e2ebf2864ff93
```

## 3. 一条记录怎样变成模型能读的离散符号

本实验自定义128符号，不借用商用模型tokenizer。E0–E7表示八个实体，R0–R63表示修订号，V0–V7表示八个值。控制符提供事件边界，不能把“6”同时当作修订号、值和实体。

| 事件或答案 | 例子 | token数 |
| --- | --- | ---: |
| 写入 | SET E2 R1 V6 END | 5 |
| 撤销 | CANCEL E2 R1 END | 4 |
| 无关备注 | NOTE V3 V7 END | 4 |
| 提问 | ASK E2 END | 3 |
| 已知答案 | ANS V6 REF R1 EOS | 5 |
| 全部撤销 | ANS UNKNOWN REF NONE EOS | 5 |

完整输入以BOS开头，包含所有事件，再接ASK。输入中没有答案、世界SHA、split、构造编号或切片标签；这些可以出现在维护字段中，却不能喂给模型。保留词表位与PAD不进入有效文本。

重复SET、重复CANCEL、撤销不存在记录、CANCEL先于对应SET都是非法输入。解析器检查完整语法和事件关系后才返回答案，不把坏输入的前半段当成功结果。

## 4. 分割世界，避免换一个问法就进入测试集

固定种子314159生成1024个唯一世界。每世界八个实体，每实体从0–63无放回选四个修订，各值从0–7抽取，再用四位mask决定哪些被撤销。实际生成1024次、拒绝重复0次；生成器仍保留重复检测，不能因为本次没碰撞就删掉规则。

把世界按实体/修订排序成规范JSON，计算SHA后排序，前768个训练、后128个开发、最后128个测试。每世界八个查询，因此分别有6144、1024、1024个世界问题。所有视图跟随同一个世界，不能让同一世界的E0问题在训练、E1问题在测试。

按SHA排序是确定分割方法，不是匿名化或能力保证。它防止这里已知的世界跨集泄漏，但不能替代后续检查任务是否太简单、标签分布是否偏斜或模型是否利用无关特征。

## 5. 同一世界的四视图，分别改变什么

| 视图 | 事件顺序与备注 | 最长输入合同 | 本次实际范围 |
| --- | --- | ---: | ---: |
| V0 | 固定SET顺序，再撤销 | 292 | 188–260 |
| V1 | 随机合法拓扑顺序 | 292 | 188–260 |
| V2 | V1边界插入32条NOTE | 420 | 316–388 |
| V3 | V1边界插入256条NOTE | 1316 | 1212–1284 |

“合法拓扑”只要求每条CANCEL位于它对应的SET之后；不同实体和修订可以交错。NOTE位置与内容使用分开的派生随机流，不接收答案。NOTE不改变世界真值，但会改变位置和输入长度。

四视图、八查询、1024世界共32768案例。训练世界的V0–V2共18432条可训练案例，V3在所有split都禁止训练。训练世界V3检查同世界的长度变化，测试世界V3同时包含新世界和长度变化；这两类分母分别报告。

本次实际最长1284不取代合同上界1316。上界覆盖允许的更多撤销事件，不能按一次抽样最大值偷偷缩短设计。

## 6. 值正确、引用正确与完整正确分开存

包保存三条故意错误的规则：取最后到达SET；取最高修订但忽略撤销；先求出正确值，却引用最后到达SET。最后一条是诊断消融，依赖完整求解器，不能当作独立预测模型。

以下为完整32768案例的真实规则结果。完整正确必须五token答案同时正确，格式合法率另存。

<MinistralTable label="完整CPU规则结果与四视图稳定性" :min-width="880">

| 规则 | 值正确/32768 | 完整正确/32768 | 四视图全对/8192 | 四视图输出稳定/8192 |
| --- | ---: | ---: | ---: | ---: |
| 完整回放 | 32768 | 32768 | 8192 | 8192 |
| 最后到达SET | 12551 | 9881 | 1018 | 2032 |
| 忽略撤销 | 18368 | 16556 | 4139 | 8192 |
| 正确值＋最后引用 | 32768 | 9881 | 1018 | 2032 |

</MinistralTable>

沿“最后到达SET”一行横着看。值正确的 12551 条里，只有 9881 条连引用也正确，剩下 $12551-9881=2670$ 条都像开头的 V6 一样，单查值发现不了问题。换成“正确值＋最后引用”，全体值都对了，引用错误却仍有 $32768-9881=22887$ 条。其中有 2048 条在全部撤销后交出 UNKNOWN 加普通修订号，连答案格式也不符合要求。这 2048 条已经算在 22887 条里。

再沿“忽略撤销”一行往右看。8192 组问题每组的四次回答都一样，只有 4139 组全对。因此还有 4053 组在四种视图下始终交出同一个错误答案。稳定性和正确性要分开看。

metrics.json还按split、视图和四个重叠切片汇总，共288行指标与16行四视图汇总。切片是全部撤销、仅撤销最高版、同值不同修订、最后到达的SET不是最高版；它们可以重叠，计数不能直接相加。UNKNOWN precision/recall无分母时记null，不能写0或100%。

## 7. 两份求解逻辑，避免一起相信生成器

生成器按事件回放更新状态；oracle另写整数语法，从全部SET键集合减去CANCEL集合，再找最高修订。核验器不调用生产规则或统计函数，逐题比对世界、输入、query、答案、切片、规则输出与每个指标分母。

还要检查反事实。所有8192世界问题插入NOTE后答案不变，修改其他实体也不变；7717个问题可以新增更高合法修订，应切换答案，撤销它再恢复。475个问题的最高修订已是63，明确跳过“再加一”，不造非法R64。

文件哈希只检查身份，不能独立证明语义。核验负控故意改坏一个指标，同时更新manifest与冻结anchor，仍会因重算不一致而拒绝。包内expected.json只在全量语义bootstrap通过后冻结；隔离复跑再检查冻结身份。这比“生成器说自己对了”多了一条可检查路径，但两份逻辑仍需要代码审阅，不能当作形式化证明。

## 8. B：先比较两种注意力保存方式

下面是尚未实现训练入口的完整设计。随机初始化四层因果解码器，宽128、词表128、输入输出表不共享、SwiGLU中间384、RMSNorm、FP32。两组保持这些条件，只替换注意力：

| 条件 | GQA组 | MLA组 |
| --- | --- | --- |
| Q头数 | 4 | 4 |
| KV或低秩宽 | 2 KV头，每头32 | q低秩64，kv低秩32 |
| 每头位置/非位置部分 | 标准32维head | nope16、rope16、V32 |
| 每层每token持久KV元素 | 2×2×32=128 | 32+16=48 |

MLA低秩路径加入RMSNorm，采用已读偶奇输入RoPE布局；初始不加YaRN或位置温度。参数数与运算量不严格相同，需打印真实参数账，比较的是固定层宽与训练token预算，不称严格同容量。

每组种子17、29、43；AdamW，lr3e-4，betas(0.9,0.95)，weight_decay0.1，clip1。1000优化步，100步预热后余弦降至3e-5，有效batch32；按内存选择microbatch，用梯度累积补足并记录。仅在五个答案token上计算交叉熵，事件和query不计算loss，训练不出现V3。

每100步在开发集贪心生成五token，EOS结束；分别报无约束合法率与受约束正确率。只用开发集选checkpoint，测试最后运行一次。保存值、引用、完整正确率、UNKNOWN precision/recall、四切片与每种子结果，不多次采样挑正确答案。

### 先用三个位置分清两种共享 {#positions-versus-values}

在[原文带读](/zh-cn/papers/mistral-general#large4-two-kinds)中，第 17 层和第 39 层复用的东西不同。先把三个历史位置编号为 0、1、2。为方便看清谁取了什么，下面只给每个位置放一个数，跳过查询、解压与加权。可以直接在 Python 里运行，不用安装模型。

```python
def read_two(tokens, values):
    return [values[i] for i in tokens]

positions_16 = [0, 2]
positions_39 = [1, 2]
values_17 = [8, 4, 2]
values_35 = [5, 7, 1]

print(read_two(positions_16, values_17))
print(read_two(positions_39, values_35))
print(read_two(positions_16, values_35))
```

<details class="check-question"><summary>第二行和第三行用的是同一份内容，为什么结果不同？</summary>

第一行得到 `[8, 2]`，第 17 层照第 16 层给的位置取自己的数。第二行得到 `[7, 1]`，第 39 层自己选位置，到第 35 层取数。第三行是故意拼错的对照，换回第 16 层的位置以后，结果变成 `[5, 1]`。后两行都读了位置 2，所以末项相同。只查最后一个数会漏掉错误。

</details>

这些数字由我们指定。程序只检查两种引用关系，没有运行 Large 4，也没有测量缓存速度。

## 9. 缓存48/128不是速度提升的预测

每个checkpoint先用相同小批次比较整段前向与逐token缓存：FP32 logits最大绝对误差不超过1e-5，逐层核缓存shape。以四层、batch1、1024token、FP32为例：

$$
M_{GQA}=4\times128\times1024\times4=2\ \mathrm{MiB},\qquad
M_{MLA}=4\times48\times1024\times4=0.75\ \mathrm{MiB}.
$$

仅持久缓存少了62.5%。展开K/V、注意力分数、权重与其他张量未计，CPU矩阵效率也可能不同。记录时间或RSS时要说明进程、采样与测量窗口，不把这份元素比例写成吞吐加速比。

## 10. C：单卡先换专家，再单独改变长度缩放

使用上述原创小网络，不换成119B模型。在GQA骨干上比较dense FFN与8个路由专家、top2、1共享专家，每专家中间128。softmax路由、选中权重归一、共享直接加回。dense每层147456参数；MoE含router全库443392、单token所涉148480，差额1024也要报告。

主比较保持B的三种子、1000步、答案loss和优化器。保存选择频率、负载CV、router熵，以及实体/事件类型分布。三个消融分别为去共享、冻结路由、选中概率不归一；每项改变的容量或尺度明确列出。额外负载均衡loss若采用，要先登记系数，不按结果临时挑选。

长度实验单独冻结权重，在事件边界插入0/32/256/768条NOTE，最长3364token，训练仍只见V0–V2。比较原RoPE、YaRN factor4、YaRN加位置温度beta0.1，原长度设1024，运行最大位置4096。一次只变一个开关，保留完整正确率、引用位置分桶和logits差异；能运行到4096不表示质量达标。

GPU支持时用BF16，否则FP32；先做同权重小批前向容差检查，不宣称不同精度训练轨迹相同。记录设备、驱动、框架、峰值显存、输入/输出token总量与时间。FP32 AdamW可先按约16P字节加激活和缓冲估算；BF16是否保留FP32主权重取决于实现。OOM先减microbatch并加累积，保留失败记录，不删测试切片。

### 两个词元重复选中几个专家 {#two-sets}

先不训练。上面的 8 个路由专家中，每个词元选 2 个。一份名单有 $8\times7/2=28$ 种选法。给甲、乙各发一份名单，共有 $28\times28=784$ 对。猜一猜，完全不重合、重合一个、两个都重合，各有多少对？

```python
from itertools import combinations

choices = [set(pair) for pair in combinations(range(8), 2)]
counts = [0, 0, 0]
for first in choices:
    for second in choices:
        counts[len(first & second)] += 1
print(counts)
```

<details class="check-question"><summary>为什么输出是 [420, 336, 28]？</summary>

固定甲的一份名单。乙完全避开它，可以从剩余 6 个编号里选两个，共 15 种。只重合一个，可以在甲的 2 个里挑一个，再从其余 6 个里挑一个，共 12 种。完全相同只有 1 种。三项各乘甲的 28 种选法，就得到程序的输出。

每种情形都有 4 次路由选择，涉及的不同路由专家依次为 4、3、2 个。共享专家没有参加抽选。如果要统计两次前向涉及的不同专家，还要把它计入一次。

</details>

把这个问题换成 [Mistral 5 的 512 选 10](/zh-cn/models/mistral-general-models#mistral-five-overlap)，就能把编号重合数换算成权重字节数。这里枚举的是所有可能的名单对，不能当成真实路由器选中它们的频率。

## 11. D：双卡分专家，先核答案再量通信

两设备各放4个路由专家，注意力与共享专家复制；token按top2派发、计算后合并。先把同一单设备checkpoint转成分片，核相同输入下logits容差与完整答案，再比较训练或吞吐。DDP只是复制全模型，不算专家并行；张量并行与专家并行要分别记录。

若每批有效token数N、宽H=128、激活每元素s字节，top2单向派发的上界有效载荷为：

$$
V_{send}=N\times2\times H\times s.
$$

返回另计，本卡专家命中可减少跨卡量，padding和通信协议又会增加其他开销。同步计时、预热次数、测量窗口、拓扑、端到端与单算子时间分别保存；不能用更大batch的吞吐代替单请求延迟。

没有多GPU时保留拓扑、分片映射、单进程逻辑模拟的校验方案与待运行命令合同，不造设备日志。完整设计在ZIP的DESIGN.md中。本实验不要求租云卡，也不将EAGLE加速或原模型官方成绩纳入尚未实现的训练验收。

## 12. 六道练习及答案

<details class="check-question"><summary>先到R5、后到R1，哪个是当前版本？</summary>

若均未撤销，选择R5。后到不代表修订号较大；撤销R5以后才回到剩余记录中的最高版。
</details>

<details class="check-question"><summary>R1与R3都写V6，R3已撤销，为什么V6/R3仍不完整正确？</summary>

值碰巧对，但R3不能证明当前有效状态。答案必须给出V6及仍有效的最高修订R1，分别检查值和引用才能发现这类错误。
</details>

<details class="check-question"><summary>同一世界E0在训练、E1在测试，算未见世界测试吗？</summary>

不算。模型已见过该世界的记录。世界内所有问题与视图必须一起分割；这里只改变查询不能证明对新世界的泛化。
</details>

<details class="check-question"><summary>四视图输出都一样，为什么仍可能错？</summary>

错误规则也可能不受重排或NOTE影响。“忽略撤销”在8192组中全部稳定，却只有4139组全对。稳定性必须与真值正确性联合报告。
</details>

<details class="check-question"><summary>GQA2MiB、MLA0.75MiB，能否说整体快了62.5%？</summary>

不能。62.5%只是该设置下持久KV字节的减少比例。临时量、矩阵计算与运行开销另有影响，速度必须实际测量。
</details>

<details class="check-question"><summary>压缩KV、稀疏专家、量化和draft分别改变什么？</summary>

压缩KV改变保存历史的表示；稀疏专家改变每token调用的分支但仍需存专家库；量化改变数值存储与scale开销；draft增加辅助计算和缓存，由目标验证接受候选后才可能获益。不能用一个稀疏率替代所有资源和质量指标。
</details>

回到[家族页资源交互](/zh-cn/models/mistral-general-models#mistral-resource)区分三种真实配置的几何账，再读[原文带读](/zh-cn/papers/mistral-general)中的路由、图像与后端路径，检查每项结论是否有对应的来源和范围。
