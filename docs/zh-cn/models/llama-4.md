---
id: model-llama-4
title: Llama 4：只选一个专家，为什么仍要存下那么多权重
description: 从输入路由门、共享专家和参数账，走到分块注意力、NoPE、图像接入与长上下文证据。
kind: model
family: Meta Llama
versions:
  - Llama 4 Scout
  - Llama 4 Maverick
part: Llama架构与训练演进
order: 118
sourceChecked: 2026-09-20
prerequisites:
  - id: course-decoder-block
    title: 完整的微型解码器
    link: /zh-cn/course/06-transformer/decoder-block
  - id: model-llama-history
    title: 从LLaMA 1到Llama 3.3
    link: /zh-cn/models/llama-history
related:
  - lab-llama-routing
  - paper-llama-3
  - course-hybrid-attention
sources:
  - title: Llama 4官方发布博客
    url: https://ai.meta.com/blog/llama-4-multimodal-intelligence/
    version: 页面标注2025-04-05；2026-09-20核查正文及当时图版
  - title: Llama 4固定模型卡
    url: https://github.com/meta-llama/llama-models/blob/0e0b8c519242d5833d8c11bffc1232b77ad7f301/models/llama4/MODEL_CARD.md
    version: Scout与Maverick规模、训练数据、上下文和评测条件
  - title: Llama 4固定参考实现
    url: https://github.com/meta-llama/llama-models/tree/0e0b8c519242d5833d8c11bffc1232b77ad7f301/models/llama4
    version: moe.py、ffn.py、model.py、args.py与vision/embedding.py
---

# Llama 4：只选一个专家，为什么仍要存下那么多权重

学习助手刚读到“导数”，下一层可以让它经过一个擅长处理当前表示的专家；读到下一段程序时，又可能选另一个专家。这里的“专家”是一组可学习的矩阵，不是预先写好职责的数学老师和程序员。

如果每个token只选一个专家，能不能只下载那一个？通常不能。下一个token选谁还没有确定，同一批请求也可能同时用到许多专家。每次用多少权重，与服务需要容纳多少权重，是两笔账。

Llama 4把这个区别放到了型号表上。本篇沿着一条输入经过的路径，解释专家、注意力和图像模块怎样一起工作，再看公开训练信息和评测究竟说明了什么。它依据模型卡、发布博客和参考代码；这些材料没有提供一份完整可复现的预训练配方。

## 1. 先把型号表的四列分开

固定模型卡给出以下数据。B表示十亿个参数，M表示百万个token。

| 公开型号 | 每token激活参数 | 总参数 | 路由专家数 | 标称上下文 |
|---|---:|---:|---:|---:|
| Scout | 17B | 109B | 16 | 10M |
| Maverick | 17B | 400B | 128 | 1M |

“17B”没有说整个模型只有17B权重；“128个专家”也没有说每个token都经过128个专家。这里还包括共享的计算部分，因此不能用总参数直接除以专家数，求出一个专家有多大。博客另有Behemoth预览：约2T总参数、288B激活参数、16个专家；它是公开介绍的教师模型工作，不能当成已经交付、可以下载复验的型号。[固定模型卡](https://github.com/meta-llama/llama-models/blob/0e0b8c519242d5833d8c11bffc1232b77ad7f301/models/llama4/MODEL_CARD.md)、[发布博客](https://ai.meta.com/blog/llama-4-multimodal-intelligence/)

Scout和Maverick接收文本与图像，输出文本和代码。能描述图片不等于能直接生成图片。模型卡正式列出12种支持语言，其中没有中文；训练数据涉及更多语言，也不能直接替代中文任务的效果验证。做中文学习助手仍要准备自己的错别字、混合公式、代码注释和长材料测试。

模型卡给出的Scout、Maverick预训练量分别约40T、22T token。博客对家族训练混合另有“超过30T”的概述，不能把家族概述强行当成每个型号共同的精确预算。数据截止日期是2024年8月，发布日期是2025年4月；两个日期回答的问题不同。

数据来源包括公开数据、授权数据及Meta产品与服务中的部分信息，例如公开帖子和与Meta AI的交互。分析不同代模型时，应分别读各代的数据说明，不能把某一代对来源的描述沿用到全家族。固定卡还报告Scout、Maverick的预训练分别使用约500万、238万H100-80GB GPU-hours；这是作者报告的设备时间，既不是本教程实测，也不包含任意新项目的全部研发预算。

## 2. 路由器怎样把一个向量送进专家

先不用十亿参数。设输入向量只有两维，候选专家有三个：

$$
\begin{gathered}
x=[1,-0.4],\\
R=\begin{bmatrix}1.1&-0.5&0.2\\-0.3&0.8&-0.4\end{bmatrix}.
\end{gathered}
$$

路由器先做矩阵乘法：

$$
s=xR=[1.22,-0.82,0.36].
$$

若每次只选一个，最大值1.22对应专家0。固定实现保留选中分数，其余改为负无穷，再做sigmoid：

$$
\begin{gathered}
g_e=\begin{cases}
\sigma(s_e),&e\in\operatorname{TopK}(s),\\
0,&\text{其他专家},
\end{cases}
\\ \sigma(z)=\frac{1}{1+e^{-z}}.
\end{gathered}
$$

因此专家0的门值约为0.7721，其余为0。这里没有softmax，也没有把选中门值重新归一化到和为1。若把这段替换成“top-1后softmax”，唯一留下的权重就会变成1，输入缩放已经改变了。[`MoE.forward`的路由计算](https://github.com/meta-llama/llama-models/blob/0e0b8c519242d5833d8c11bffc1232b77ad7f301/models/llama4/moe.py)

### 门放在输入，不能随手移到输出

设一个专家接收宽度为$d$的行向量，中间宽度为$h$，使用三组无偏置投影：

$$
A_e,B_e\in\mathbb R^{d\times h},\qquad C_e\in\mathbb R^{h\times d},
$$

$$
f_e(u)=\bigl(\operatorname{SiLU}(uA_e)\odot uB_e\bigr)C_e.
$$

SiLU定义为$z\sigma(z)$，逐元素乘号$\odot$把两个中间分支组合。固定代码把门值乘到专家输入上，再加共享FFN：

$$
y=f_{\rm shared}(x)+\sum_{e\in\operatorname{TopK}(s)}f_e(g_ex).
$$

博客对Maverick还明确说明，稠密层与MoE层交替使用；MoE层把每个token送往共享专家及一个路由专家。因此不能把整网每一层都画成128个路由专家。具体层间隔由配置决定。

有些MoE写法把门乘在专家输出上，那会得到$g_ef_e(x)$。两者不能因为形状一样就互换。看一个所有投影权重都为1的标量专家：$f(u)=\operatorname{SiLU}(u)u$。取$x=2,g=0.5$：

$$
\begin{gathered}
f(gx)=f(1)\approx0.7311,
\\ gf(x)=0.5f(2)\approx1.7616.
\end{gathered}
$$

这段代码可以直接运行：

```python
from math import exp

def silu(z):
    return z / (1 + exp(-z))

def expert(u):
    return silu(u) * u

x, gate = 2.0, 0.5
print(f"输入门：{expert(gate * x):.6f}")
print(f"输出门：{gate * expert(x):.6f}")
```

输出分别为`0.731059`和`1.761594`。原因不是浮点误差：门既改变非线性函数的输入，也改变另一个相乘分支。[专家与共享分支实现](https://github.com/meta-llama/llama-models/blob/0e0b8c519242d5833d8c11bffc1232b77ad7f301/models/llama4/moe.py)、[共享FFN](https://github.com/meta-llama/llama-models/blob/0e0b8c519242d5833d8c11bffc1232b77ad7f301/models/llama4/ffn.py)

### 逻辑上只选一个，代码也一定只算一个吗

不一定。这个参考实现把没选中的专家输入置零，再以批量矩阵乘法计算专家。因为没有偏置，零输入的专家输出也是零，数值上可以实现相应路由。但它仍可能执行没有贡献的矩阵运算。

生产实现通常还要按路由结果整理token、调用稀疏内核，并处理跨设备通信与负载不均衡。“最终只有一个路由专家贡献结果”没有自动完成这些工程工作。

参考实现的路由输入还调用了`detach()`，会切断这条分支往输入和路由器回传的梯度；专家权重本身仍可在梯度模式下获得梯度。因此阅读推理参考代码时，不能把它原样称为完整的路由训练实现。[`MoE.forward`、`Experts.forward`与`batched_swiglu`](https://github.com/meta-llama/llama-models/blob/0e0b8c519242d5833d8c11bffc1232b77ad7f301/models/llama4/moe.py)

## 3. 参数账：同样用18个参数，为什么要存42个或48个

沿用小矩阵，先只算一个路由层。路由器有$dE$个参数，$E$个专家各有三组投影，每个专家有$3dh$个参数。每个token选$k$个专家时：

$$
\begin{gathered}
P_{\rm resident}=dE+3Edh,
\\ P_{\rm used}=dE+3kdh.
\end{gathered}
$$

第一式算这层需要持有的路由器和所有专家权重；第二式算一个token计算路由分数并进入选中专家所涉及的参数集合。路由器仍要给所有候选专家打分，所以第二式也有$dE$。

| 原创小模型条件 | 路由器 | 所有专家 | 驻留合计 | 每token选中专家 | 每token使用合计 |
|---|---:|---:|---:|---:|---:|
| $d=2,E=3,h=2,k=1$ | 6 | 36 | 42 | 12 | 18 |
| $d=2,E=6,h=1,k=1$ | 12 | 36 | 48 | 6 | 18 |

这两行由 [Lab 46](/zh-cn/labs/llama-routing)实际创建的小张量并调用`numel()`核对。实验的共享分支是固定的$0.25x$，没有额外可学习参数；真实Llama 4的共享FFN、注意力、词嵌入等必须另算，不能把这个局部公式直接当成17B的分解。

两个token都选同一个专家，不会把权重复制两份。两个token选不同专家，本批使用的专家集合会扩大。若讨论分布式服务，还要说明权重驻留在一张卡还是多张卡，以及是否允许从其他内存搬运。参数集合、矩阵乘法次数和运行时内存峰值不是同一个指标。

### 从参数换成字节，只得到容量的一部分

假设每个参数都恰好占2字节，BF16的纯权重下限为：

$$
M_{\rm weight}=P\times2.
$$

如果理想地每个参数都压成4bit，则改乘$0.5$字节：

| 条件估算 | Scout 109B | Maverick 400B |
|---|---:|---:|
| 全参数BF16 | 218 GB，约203.0 GiB | 800 GB，约745.1 GiB |
| 理想全参数4bit | 54.5 GB，约50.8 GiB | 200 GB，约186.3 GiB |

GB按十进制，GiB按$2^{30}$字节。这张表没有包括量化比例尺、未量化模块、KV缓存、临时激活和软件开销；不是可用显存需求测量。官方说Scout可在单张H100上运行时带有INT4条件；Maverick的“单个H100主机”也不能读成“单张H100”。[发布博客的部署条件](https://ai.meta.com/blog/llama-4-multimodal-intelligence/)

长上下文还会增加KV缓存。对保留所有位置、各层KV头数一致的普通条件估算：

$$
M_{\rm KV}=2LBT H_{\rm KV}d_hb.
$$

$L$是层数，$B$是批量，$T$是保留token数，$H_{\rm KV}$是KV头数，$d_h$是每头宽度，$b$是每元素字节数；最前的2对应K和V。这里必须使用实际型号配置和实际缓存策略。10M这个长度标签没有提供这些量，也没有承诺10M请求在最低权重配置下能运行。

## 4. 有的层看整个过去，有的层只看当前块

Llama 4把交错的位置处理称为iRoPE。理解时先分开两个问题：**允许看哪些token**，以及**怎样让向量知道位置**。

### 分块因果mask限制连接

令块大小为$C$，位置从0开始。先看从位置0输入多个token的整段前向，参考代码构造的分块因果条件可以写成：

$$
\begin{gathered}
b(p)=\left\lfloor p/C\right\rfloor,\\
\operatorname{allow}(q,k)=(k\le q)\land(b(k)=b(q)).
\end{gathered}
$$

这里$b(p)$是位置$p$所属的块编号。取$C=3$：位置2能看0、1、2；位置3刚进入新块，只能看3；位置4能看3、4。它不是“随时向前看最近三个位置”的滑动窗口。块边界是固定分组，窗口边界则跟着查询位置移动。

如果每层都这样分块，后面块就无法通过注意力取得前面块的信息。穿插全局层后，信息可以先在全局层跨块汇集，再由后续局部层继续加工。因此不能只看某一层的mask，就断言整网是否能跨块交流。[`Transformer.forward`构造mask，`TransformerBlock.forward`选择mask](https://github.com/meta-llama/llama-models/blob/0e0b8c519242d5833d8c11bffc1232b77ad7f301/models/llama4/model.py)

### NoPE不等于没有顺序，也不等于可以看未来

参考实现按层条件选择是否使用RoPE。NoPE层不做这里的旋转位置编码，并采用全局因果注意力；RoPE层在配置了块大小时采用分块因果注意力。实际层间隔和尺寸由模型配置决定，通用参数类的默认值不能代替发布型号配置。

NoPE层仍然受因果mask限制，而且输入表示已经经过前面各层。去掉这一层的显式位置旋转，不会抹去所有上下文中的顺序信息。[层条件与配置字段](https://github.com/meta-llama/llama-models/blob/0e0b8c519242d5833d8c11bffc1232b77ad7f301/models/llama4/model.py)、[`args.py`](https://github.com/meta-llama/llama-models/blob/0e0b8c519242d5833d8c11bffc1232b77ad7f301/models/llama4/args.py)

### Q倍率改变分数的尖锐程度

启用相应选项时，NoPE路径还把位置$p$的查询向量乘上：

$$
\begin{gathered}
a(p)=1+s\log\left(1+\left\lfloor\frac{p+1}{F}\right\rfloor\right),
\\ Q'_p=a(p)Q_p.
\end{gathered}
$$

公开默认字段为$F=8192,s=0.1$。位置8190时倍率仍是1；位置8191时才变为$1+0.1\log2\approx1.0693$。这里的$p+1$和取整会影响边界，不能直接改写成平滑的$\log(p/F)$。

对固定K，注意力分数从$QK^\top/\sqrt{d_h}$变成$a(p)QK^\top/\sqrt{d_h}$。当$a(p)>1$时，一般会让softmax更偏向高分项，相当于降低温度，而不是让分布更平均。它和修改RoPE旋转频率是两种操作。[查询倍率实现](https://github.com/meta-llama/llama-models/blob/0e0b8c519242d5833d8c11bffc1232b77ad7f301/models/llama4/model.py)

长文prefill、逐token decode和接着已有缓存追加多token，使用的形状并不一样。固定参考代码在单token分支没有构造同样的局部mask；追加多token时，mask宽度与已缓存键长度也需要另查。写自己的实现时，要让“整段计算”和“分段缓存计算”在同一可见性规则下对齐。Lab 46保留了小反例来检查这种差别；块mask本身也不等于缓存会自动丢弃旧块，参考代码仍按最大序列长度分配缓存。

## 5. 一张图怎样进入同一条序列

文字先经过词嵌入，图像先经过视觉编码器，二者最后都要成为语言层能接收的向量。Llama 4博客称其采用早期融合：文本与图像表示进入共同的语言模型。这里不是把JPEG文件字节直接当成普通单词，也不是每张图都只变成一个向量。

固定视觉接入代码中有一个容易误会的步骤：`pixel_shuffle`重排的是**视觉编码器已经产生的patch特征**。设教学例子中的特征网格为$4\times4$，每格2维；当空间边长缩成一半时，可以把相邻位置的信息移到通道：

$$
4\times4\times2\quad\longrightarrow\quad2\times2\times8.
$$

前后都是32个元素。序列位置由16个降到4个，每个位置更宽；这一步本身是重排，不是凭空消灭四分之三的信息。后面的投影、非线性和尺寸变换才进一步决定语言模型实际接收到什么。

固定实现再经过投影，将视觉表示放到文本嵌入序列中预留的图像位置，随后进入共同语言层。尺寸必须对应：预留位置数量、编码后图像token数量和投影后的语言宽度不能各写各的。[`PixelShuffleMLP`与`VisionEmbeddings`实现](https://github.com/meta-llama/llama-models/blob/0e0b8c519242d5833d8c11bffc1232b77ad7f301/models/llama4/vision/embedding.py)

这与 [Llama 3.1报告的视觉研究](/zh-cn/papers/llama-3)有所不同：后者在语言层之间加入跨注意力，让文本查询图像表示。两条路线都需要编码、对齐、数据和评测，但图像信息进入语言层的位置不同，资源账也不同。

早期融合不意味着从第一步开始所有模块都同时训练。官方博客还描述了基于MetaCLIP的视觉编码器，以及冻结语言模型时对视觉侧进行适配的阶段。博客写预训练最多48张图、后训练测试最多8张；固定模型卡声明的图像理解测试范围则为最多5张。它们是不同材料记载的范围，不能合成一个统一保证，更不能把测试张数当成所有训练样本的固定张数。[博客视觉训练描述](https://ai.meta.com/blog/llama-4-multimodal-intelligence/)、[模型卡输入条件](https://github.com/meta-llama/llama-models/blob/0e0b8c519242d5833d8c11bffc1232b77ad7f301/models/llama4/MODEL_CARD.md)

## 6. 公开训练流程里，哪些步骤在解决不同问题

训练不是先完成一切，再加一轮“让回答更好”的黑箱。可以把官方材料中的几件事分别放回目标上。

**预训练与训练参数迁移。** 博客介绍了MetaP，用于从较小实验向较大规模迁移超参数。公开材料没有给出足够完整的公式和配置，不能仅凭名称把它等同于另一种参数化方法。可学习的原则是先用较小、可比较的实验选设置，再检验扩大规模后是否仍成立；这仍需要验证。

**中间训练。** 长上下文和特定能力会在后续阶段加强。博客对Scout描述的预训练及后训练长度为256K，并展示到10M的长度泛化结果。训练长度、允许输入长度和具体任务上有效的长度是三项不同事实。把推理配置中的最大长度改到10M，并不等于完成了对应训练。

**轻量SFT、在线RL、轻量DPO。** Maverick的公开后训练叙述按这个顺序展开。SFT阶段用模型判断并去掉超过一半的容易样本，保留更难的材料；RL阶段继续更新策略，并筛选适合当前能力水平的提示。容易样本太多，训练可能反复练已经会做的事；全部都是完全做不出的题，也可能很难形成有区分度的学习信号。但“更难”不等于“更好”，错误标签和不可验证要求不能靠难度分数解决。

**教师帮助学生。** 博客明确描述Maverick使用Behemoth的共同蒸馏信号，并提到软目标与硬目标之间动态调整权重。软目标保留教师对多个token的概率信息；硬目标只保留选定答案。公开材料没有给出完整混合日程，所以不能编出一条精确损失公式当成Meta训练配方。Behemoth的预览结果也不能作为可下载教师实验已经复现的证据。

这些材料说明了方向和部分条件，没有公开全部RL损失、奖励组合或训练数据。不能把“在线RL”自动改称GRPO，也不能把参考仓库中的推理类当成这些阶段的训练器。[公开训练与后训练描述](https://ai.meta.com/blog/llama-4-multimodal-intelligence/)

## 7. 怎样读10M上下文与性能图

给学习助手塞进一部长书，至少可以问三种不同的问题：找出某句话、解释某一段、跨多个章节消解矛盾。长度一样，难度和证据并不一样。

### 找到针，不等于完成所有长文任务

博客的needle-in-a-haystack图把目标信息放在不同长度和深度，测试能否找回。Scout文字图覆盖到10M；另一个视频面板仍有失败格。图没有提供每格的完整重复次数和原始样本，不能数一数蓝格就宣称获得了某个精确统计成功率。

这个实验支持特定格式下的检索能力，不直接验证跨文档推理、引用准确性或对矛盾材料的判断。评测学习助手时，应再加入目标信息相似的干扰项、多个证据位置、需要组合的条件，以及答案根本不在材料中的情况。[博客长上下文图及说明](https://ai.meta.com/blog/llama-4-multimodal-intelligence/)

### 累计平均损失可能掩盖最后一段的困难

博客代码曲线图写的是累计**平均**负对数似然。令第$i$个位置的损失为$\ell_i$，位置$t$处的值为：

$$
\bar\ell_t=\frac1t\sum_{i=1}^{t}\ell_i.
$$

假设前90个位置损失都是1，最后10个突然升到3，末尾累计平均值也只有：

$$
\bar\ell_{100}=\frac{90\times1+10\times3}{100}=1.2.
$$

总体曲线仍可能显得平稳，但最后一段已经明显更难预测。读这种图时，应区分累计平均、每段平均、总和与困惑度。若损失用自然对数，困惑度还需要取指数；不能把NLL纵轴直接叫PPL。

### 榜单必须带上生成协议

博客的指令模型对照表对本系模型使用零样本、温度0，并限定为不采用额外思考计算的对照；外部模型的分数来源和部分测试区间也有脚注。页面标注发布于2025年4月，但核查时的图包含后来的对照型号，所以这里不把整个图版称为首发当天的静态排名。

对我们的学习助手，更有价值的是固定一套题、提示、输出长度和采样条件，再记录正确率、引用、延迟与资源。某些题更强不能推广成每项任务都更强；总参数更多，也不能替代这样的比较。[博客性能表与脚注](https://ai.meta.com/blog/llama-4-multimodal-intelligence/)

## 8. 把本篇变成能动手的小实验

[Lab 46](/zh-cn/labs/llama-routing)不需要下载模型权重。它用二维向量核对输入门，用绝对位置核对分块mask，用真实小张量核对参数集合，并把缓存容量公式的条件逐项列出。先改专家数，再改专家宽度，观察“每token使用量”与“全部驻留量”怎样分别变化，比直接背17B和400B更有用。

若进一步使用正式模型，可以沿学习助手的同一组任务比较：纯文本问答、带图表问题、同一证据出现在不同深度的长材料。固定输入内容与答案标准，单独记录模型配置、量化方式、上下文、输出长度和批量。推理、LoRA、全量微调、从零训练各有不同资源组成，不能用一条INT4部署描述推断训练条件。

## 练习与解答

### 1. 两个小路由层每token都使用18个参数，它们一样大吗

使用第3节两组配置计算驻留数。若每个参数2字节，纯权重各占多少？能不能据此推出真实显存峰值？

<details>
<summary>解答</summary>

第一组路由器$2\times3=6$，所有专家$3\times3\times2\times2=36$，共42，纯权重84字节。第二组路由器$2\times6=12$，所有专家$3\times6\times2\times1=36$，共48，纯权重96字节。选中集合分别为$6+12=18$和$12+6=18$。驻留不同，使用量相同；还没有算输入、激活、缓存和运行库，所以不能得到显存峰值。计算次数也不能直接用18代替。

</details>

### 2. top-1 sigmoid与top-1 softmax有什么区别

两个分数都是0，已经按固定规则选中了专家0。分别对选中分数做sigmoid，或在屏蔽其他专家后做softmax，门值是多少？

<details>
<summary>解答</summary>

sigmoid给出0.5；只剩一个有限分数的softmax给出1。前者送入专家的是$0.5x$，后者是$x$。即使选中了同一位专家，结果通常也不同。这里先规定了并列时选谁；实际实现的并列处理还应单独固定，不能用并列行为解释门函数差异。

</details>

### 3. 为什么标量专家也能反驳“把门移到输出”

对$f(u)=\operatorname{SiLU}(u)u$，取$x=2,g=0.5$计算两条路径。若只把SiLU换成恒等函数，会不会变得相等？

<details>
<summary>解答</summary>

输入门约0.731059，输出门约1.761594。若把SiLU换成恒等函数，专家变成$f(u)=u^2$，于是$f(gx)=g^2x^2=1$，而$gf(x)=gx^2=2$，仍不相等。相乘的两个分支本身也会引入非线性，不能只盯着激活函数的名字。

</details>

### 4. 分块注意力与滑动窗口，在位置3处一样吗

位置从0开始，块大小或窗口宽度都为3。分别列出位置3可以看的键。全局NoPE因果层呢？

<details>
<summary>解答</summary>

分块注意力只看$\{3\}$；包含当前位置、最多三个位置的滑动窗口看$\{1,2,3\}$；全局因果层看$\{0,1,2,3\}$。三者都不能看4。NoPE是否旋转位置与mask是否允许未来是两个问题。经过全局层后，位置3的表示可能已经包含前块信息，后续局部层处理的是这个更新后的表示。

</details>

### 5. 查询倍率在哪一个位置变化

用教学配置$F=4,s=0.1$，计算$p=2,3,6,7$的倍率。若某查询的两个原始分数为0和1，倍率增大后，第二项softmax概率怎样变？

<details>
<summary>解答</summary>

四个倍率分别为$1$、$1+0.1\log2$、$1+0.1\log2$、$1+0.1\log3$，约1、1.069315、1.069315、1.109861。第二项概率是$e^a/(1+e^a)=\sigma(a)$，随$a$增加而上升。取整使倍率分段变化；增大Q缩放使分布更尖锐，不是温度升高后的平滑化。

</details>

### 6. 长文图看起来稳定，是否证明最后一段可靠

一份评测给出针检索成功和整段累计平均NLL为1.2，但未提供每段损失。请给出与1.2相容的两种分布，并提出更接近学习助手需求的补充测试。

<details>
<summary>解答</summary>

100个位置都为1.2是一种；前90个位置为1、后10个为3也是一种。总平均相同，末尾表现不同。应补每段损失、多个证据的组合问题、干扰材料、证据缺失时的回答，以及引用是否指向支持结论的原段。还要固定题目数和重复次数。找回一条针与正确综合多处证据可以同时出现不同结果，不能互相替代。

</details>

Meta 在 Muse 首发的预训练图中把 Llama 4 Maverick 作为参照。两份模型需要各查自己的架构与评测版本。[沿 Muse 各分支找证据](/zh-cn/models/meta-muse)
