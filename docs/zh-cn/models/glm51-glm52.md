---
id: "model-glm51-glm52"
title: "GLM 5.1到5.2：多给时间之后，还要解决什么？"
description: "区分长任务预算、跨层索引复用、百万上下文与MTP接受长度，核对实际配置和评测分母。"
kind: "model"
part: "开放权重模型的现代演进"
order: 126
family: "GLM"
sourceChecked: "2026-12-27"
versions:
  - GLM-5.1
  - GLM-5.2
prerequisites:
  - id: course-inference-speculative-decoding
    title: 先让便宜模型猜几步，大模型怎样确认
    link: /zh-cn/course/13-inference-deployment/speculative-decoding
related:
  - paper-bebop
  - lab-bebop-rejection
  - model-glm5
  - course-multi-token-prediction
sources:
  - title: "GLM-5.1官方发布文章"
    url: https://z.ai/blog/glm-5.1
    version: "2026-04-07，完整可见正文与指定图态；视频未完整观看"
  - title: "GLM-5.2官方发布文章"
    url: https://z.ai/blog/glm-5.2
    version: "2026-06-16，完整可见正文与六图"
  - title: "Bebop原报告v1"
    url: https://arxiv.org/abs/2606.12370v1
    version: "30页全文，图表与算法核读"
  - title: "IndexCache原报告v1"
    url: https://arxiv.org/abs/2603.12201v1
    version: "18页全文，13页图像覆盖图表与公式"
  - title: "固定SGLang拒绝采样核函数"
    url: https://github.com/sgl-project/sglang/blob/bffef64776ad9003ef93415a76d016952c39a19a/python/sglang/srt/speculative/reject_sampling.py
    version: "核函数与选定调用区段静态读取"
  - title: "SGLang 拒绝采样的后续入口"
    url: https://github.com/sgl-project/sglang/blob/41fef804426dff5190b361ebb41a7deb5ec7844b/python/sglang/kernels/ops/speculative/reject_sampling.py
    version: "41fef804，第 1127 至 1162 行，参数与分支条件"
---

# GLM 5.1到5.2：多给时间之后，还要解决什么？

本文按2026年4月与6月两个发布快照讨论演进；后续的任务训练与混合架构见[GLM 5.3与Flash](/zh-cn/models/glm53)。先读[GLM-5](/zh-cn/models/glm5)，再看“更长任务”怎样改变实验口径与系统瓶颈。

## 1. 先看一项必须反复改的任务

你要让一个检索服务更快，但有一条硬条件：每100个应找到的近邻，至少找回95个。删掉计算当然能提速，漏掉太多答案就不合格。模型要修改代码、测试召回率、测查询速度，再根据结果决定下一步。

GLM 5.1发布文章把这种过程延长：原VectorDBBench每次只有50轮工具调用，作者另加外层优化循环，允许每次提交前自行调用工具。600多次提交、6000多次工具调用后达到约21.5k QPS；原50轮设置的最佳结果为3547 QPS。两者展示“增加预算后还能否进步”，**不是同预算下模型快了六倍**。[5.1发布文章](https://z.ai/blog/glm-5.1)

最终曲线中红叉表示召回率不达95%，哪怕QPS更高也不是合格的新纪录。学习这张图，要同时读目标和约束，而不是只追最高点。

## 2. 长任务证据也有强弱

第二个案例是KernelBench Level 3的50个GPU程序。作者报告GLM 5.1的几何平均加速3.6倍、Opus 4.6为4.2倍；每题单H100、最多1200轮，比较PyTorch eager，并用两名模型审计者检查是否利用题目漏洞，取较低加速，单题上限50倍。几何平均不是每题都达到相同倍数；模型审计也不是正确性的数学证明。

第三个案例用8小时自评循环生成Linux风格网页桌面。它说明作者提供了持续检查与修订的执行框架；正文和一个演示视频不能替代对所有窗口、保存、恢复、键盘操作的独立验收。“运行更久仍有收益”是需要任务证据支持的能力，不是给任何任务无限加时的保证。

读基准时还要检查执行器。5.1的Terminal-Bench 2.0在Terminus和Claude Code下分别报告63.5、69.0；时限、输出上限与运行次数不同。5.2表格改写Terminal-Bench 2.1，却仍列5.1为63.5、69.0，来源没有充分解释旧分数是否按新版重测，因此不能直接把差值称为严格同条件提升。

## 3. 5.2为什么还要改注意力索引？

想象每层注意力先从很长的历史中筛出2048个位置，再认真读它们。如果连续几层选的位置非常相近，每层重新筛选仍会浪费计算。5.2文章称IndexShare：一层计算top-k位置，后续几层复用这份位置列表。

公开配置的78个主层中，21个标为full、57个为shared；最前面0、1、2层都是full，之后6、10……74层计算新索引。不能把“每四层共享”机械理解为全模型刚好四分之一层数。选中相同位置，也不意味着各层的Q/K/V权重或注意力输出相同。[固定5.2配置](https://huggingface.co/zai-org/GLM-5.2/blob/cf457fa734ab149ffef225f80893eb38c6ff5cdc/config.json)

Transformers v5.12.0的对应实现中，shared层根本不实例化自己的indexer，而接收上一层传来的`topk_indices`；各层仍更新自己的主注意力缓存。eager/SDPA路径会把索引展开成mask，其他支持的内核可以直接用索引，不能仅凭配置名字推断所有后端都有相同速度。[固定注意力实现](https://github.com/huggingface/transformers/blob/e0e7504bca2bfd1b85bb0eedb148f7b250226f06/src/transformers/models/glm_moe_dsa/modeling_glm_moe_dsa.py#L347)

博客链接的三月论文正式题名是[IndexCache](https://arxiv.org/abs/2603.12201v1)，博客使用IndexShare这个名称。论文的第一条方法不更新权重：固定一份校准数据，从所有层都计算索引开始，每次试着去掉一层索引器，选语言建模损失最小的候选，然后在新结构上继续搜索。固定相同数据有助比较，但贪心搜索没有全局最优保证。

第二条方法允许训练。假如F层要替后面几层选位置，它就不只模仿自己的注意力分布，还同时模仿所服务各层的分布。各目标停止求导、权重固定时，平均多个forward KL与先平均目标再算KL，对索引器的梯度相同；loss值一般不相等。

用两个三位置目标p₁=(.8,.1,.1)、p₂=(.1,.8,.1)举例，平均目标是(.45,.45,.1)。若索引器q=(.6,.2,.2)，对logit的梯度就是q减平均目标，即(.15,−.25,.1)。下降一步会降低第一、第三项logit，提高第二项；它是在为几层寻找共同有用的位置，不是把每层输出强行变成一样。

论文在30B-A3B、47层的底座上比较了固定均匀布局、校准搜索和跨层训练。不能直接把附录“保留1/4”理解成精确25%：印刷布局的30B是12/47，GLM-5是22/78；六月5.2公开配置则是21/78，属于另一个版本。附录还报告了失败方案：局部注意力输出余弦相似度的最优布局，并未带来最佳任务分数。丢掉少数关键位置的影响可能传到后续层。

<IndexReuseLab />

## 4. 一百万上下文，不是每项评测都用一百万

5.2配置声明`max_position_embeddings=1048576`，RoPE基数8000000；5.1对应202752和1000000。更长上限给长任务留出空间，不证明所有历史事实都能可靠找回，也不表示每个基准按这个上限运行。5.2脚注中HLE-with-tools为300000，SWE-Bench Pro为400K，Terminus为256K；三个外部长任务评测才声明1M。

文章说1M处每token FLOPs减少2.9倍，这是索引复用的计算收益口径，不能直接改写成KV显存也缩小2.9倍。长上下文还会受到缓存、传输、调度和CPU开销限制。

服务吞吐图的归一化基准统一是**5.1在32K**。5.2的1M点6.97不是比5.1在1M快6.97倍，旧模型在该处标的是超出上下文。若比较两者都给出的约200K点，应计算4.69/2.77≈1.69。先统一横轴与分母，倍数才有意义。[5.2原图与脚注](https://z.ai/blog/glm-5.2)

IndexCache论文自己的性能表采用H100节点、SGLang的8路attention数据并行。200K上下文时，30B模型预填充19.5→10.7秒，约1.82倍；每GPU单请求解码58→86 token/s，约1.48倍；满KV时每GPU总解码197→297 token/s，约1.51倍。三种测量不互换，也不能把一张卡口径再当全节点总量。其任务评测为200K总窗、留32K输出：MRCR/GraphWalks排除过长输入，另外几项中间截断，不能称所有原始长文都被完整保留。

## 5. 多预测几个字，怎样少做重复劳动？

MTP先提出后续候选，再由目标模型验证。5.2把前一步选中的位置与相应目标KV用于后续草稿步，减少重复索引和不必要的草稿KV访问；训练与推理都要对应。共享预测头参数、共享索引列表、共享KV是三件事，不能只写成“共享模型”。

作者用GLM 5.1底座和相同训练数据做七步消融：接受长度4.56→5.10→5.29→5.47。约20%的提升来自整串改动；最后TV损失这一项是5.29→5.47，约3.4%的相对提升。这个消融不是所有硬件上的延迟承诺，也不能把七步实验与Bebop三步设置直接拼成一张表。

为什么TV与接受有关，见[Bebop带读](/zh-cn/papers/bebop)及[Lab132](/zh-cn/labs/bebop-rejection)。接受多几个字有机会减少目标验证次数，但缓存完整提议概率、残差采样与更复杂的kernel也要花时间。

### 旧路径找不到文件，采样方法就失效了吗 {#kernel-move}

如果按老教程在新版 SGLang 里找 `srt/speculative/reject_sampling.py`，可能连文件都找不到。先把两次变化分开。

1. 打开[原版第 159 行](https://github.com/sgl-project/sglang/blob/bffef64776ad9003ef93415a76d016952c39a19a/python/sglang/srt/speculative/reject_sampling.py#L159)，找到接收候选词和两组概率的入口。沿[改名记录](https://github.com/sgl-project/sglang/commit/216b750c8f5b80c3875b27b198b39a09bae871a0)去 `kernels/ops/speculative`。这次移动前后都是 6,103 字节，文件内容逐字节相同。
2. 再看[后来的同名入口](https://github.com/sgl-project/sglang/blob/41fef804426dff5190b361ebb41a7deb5ec7844b/python/sglang/kernels/ops/speculative/reject_sampling.py#L1127-L1162)。这时文件已有 38,987 字节。原来的 14 个位置参数都还在，星号后多了一个只能按名字传的开关 `block_verification`，默认关闭。

看第 1157 行开始的条件。先打开开关，让目标和草稿概率都用 32 位浮点数。若批量从 127 变为 128，还会进入这个分支吗？

<details>
<summary>展开看分支选择</summary>

127 满足“小于 128”，128 恰好不满足。即使批量只有 1，把其中一组概率换成 16 位浮点数也不满足条件。没有进入这个分支，只能说明程序要继续检查后面的代码。它没有告诉你哪一个词会被接受，也没有给出能快多少。词能否通过验证要回到[草稿与目标的概率](../labs/bebop-rejection)去算。

</details>

这里核对的是开源实现的两个特定版本。仅凭这处条件，无法确定 GLM 发布文章的服务用了哪条实现路径。

## 6. 长轨迹训练与调用协议一起变化

5.2文章描述先进行多个专家的on-policy distillation，再处理更长的工具轨迹。上下文压缩会使同一任务跨过不同输入窗口，作者采用带critic的PPO与token级优势、token级loss。不能照搬GLM-5无critic的组相对目标，把整个家族写成一套不变算法。

反作弊部分先用规则找可疑动作，再由模型判断意图；被拦动作得到替代观察，轨迹继续。高召回规则、判断模型与替代反馈都有误判边界，不能据流程图宣称已经消除奖励作弊。正文列出的命令是作者说明攻击面的例子，不是读者需要执行的教程。

固定5.2聊天模板只把明确的`high`映射为High，其他值默认Max；关闭thinking时另走空思考标记。它对图片、音频、视频内容直接插入“不能处理这类输入”的提醒。词表里出现媒体token，不能推翻模板和text-generation发布定位。[5.2模板](https://huggingface.co/zai-org/GLM-5.2/blob/cf457fa734ab149ffef225f80893eb38c6ff5cdc/chat_template.jinja)

## 7. 发布物该怎样核对？

5.1/5.2各自的配置、生成参数、分词配置、模板、README和LICENSE要分别固定revision。两个LICENSE均为Zhipu AI 2026 MIT；论文许可、框架代码许可与模型发布许可仍分别处理。

模型卡也会有笔误：5.2 README的Transformers版本写`v0.5.12+`，发布配置写`5.12.0`，上游存在v5.12.0标签。安装前应核真实标签和采用实现；不能把每个README数字都当作已验证命令。本页没有执行部署或下载权重。

还发现5.2博客图中PostTrainBench的GPT-5.5为25.0，表中为28.4；MCP图77.0，表76.8。本文不在冲突数字间擅自选“正确答案”。未公开训练样本量、专家蒸馏硬件总量和完整超参数，也不靠“两天”倒推出费用。

## 8. 六个核对题

<details><summary>21.5k比3547高约六倍，能说同预算下胜出吗？</summary>
不能。原50轮与600多次提交、6000多次调用的预算不同；它支持额外优化预算仍可能有效，不能单独隔离模型与执行框架的贡献。
</details>

<details><summary>shared层是否直接复用上一层输出？</summary>
不是。这里复用的是top-k位置列表；本层仍有自己的注意力投影、缓存和计算。源码要跟到返回值，不能只看名称。
</details>

<details><summary>配置里的1M能作为所有评测的上下文长度吗？</summary>
不能。配置上限、任务实际窗口和有效利用能力是三个量。按每项脚注记录窗口与输出上限。
</details>

<details><summary>为什么不能把接受长度增加20%全归给TV？</summary>
4.56到5.47包含多步训练、IndexShare和TV等连续改动；TV最后一项是5.29到5.47，增量与总量不同。
</details>

<details><summary>有图片token就能直接把图片传给文本模型吗？</summary>
不能。需要模型与处理链支持。此固定5.2模板明确把媒体内容转成不支持提醒，不能把token命名当能力证明。
</details>

<details><summary>从哪些现成材料开始复查？</summary>
先读两个固定发布物和官方脚注，再沿具体字段找实现；用Lab132验证接受算法，用GLM-5的Lab131区分训练权重和求导。IndexCache的两类方法按本页范围核读；5.3分支、各部署后端与真实服务性能仍需独立证据。
</details>
