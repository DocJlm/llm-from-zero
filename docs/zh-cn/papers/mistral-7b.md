---
id: paper-mistral-7b
title: Mistral7B带读：每层只留一小段，信息怎样继续向前
description: 从局部依赖推导层间可达范围，计算GQA与滑窗KV账，追踪循环cache、分块prefill和历史窗口边界。
kind: paper
part: Mistral与稀疏专家
order: 271
originalTitle: Mistral 7B
originalUrl: https://arxiv.org/abs/2310.06825v1
sourceChecked: 2026-10-27
code: labs/160-label-window
prerequisites:
  - id: model-mistral-early
    title: Mistral早期路线：少留一些便签，还是多备几组专家
    link: /zh-cn/models/mistral-early
related: [paper-mixtral, lab-label-window, course-causal-attention, course-inference-kv-cache]
sources:
  - title: Mistral 7B technical report
    url: https://arxiv.org/abs/2310.06825v1
    version: v1，9页；表1至表2、窗口与guardrails讨论
  - title: 7B发布日参考实现
    url: https://github.com/mistralai/mistral-inference/tree/85448190c8cecaa746e6153020fc7f80bc65b160
    version: 固定2023-09-27提交；模块化与单文件路径分别核对
  - title: Mistral7B-v0.1配置
    url: https://huggingface.co/mistralai/Mistral-7B-v0.1/tree/27d67f1b5f57dc0953326b2601d68371d40ea8da
    version: 固定仓库文本revision；配置不等于历史训练预算
---

<script setup>
import MistralWindowLab from "../../.vitepress/theme/components/MistralWindowLab.vue"
</script>

# Mistral7B带读：每层只留一小段，信息怎样继续向前

## 1. 如果桌面只能留四张便签

你读到登记簿第15个位置时，桌面只能放12、13、14、15四张便签。位置9写的颜色已经不在桌上，但位置12的表示可能在上一层处理时读过9。

这就是报告中滑动窗口与层间传播的关系。每层限制直接参与注意力的历史位置；多层叠加以后，信息可能沿着中间位置向前传。它没有承诺早期记录的所有细节都能保留下来。

先固定本章约定：W包含当前位置，下标从0开始。这样W=4时最多回看3格，不会在推导到一半时换一种窗口定义。

## 2. 写出一行不偷看的mask

当前位置q可以读取位置k，当且仅当：

$$
\max(0,q-W+1)\leq k\leq q.
$$

右侧不允许未来，左侧限制距离。若用加到attention分数上的mask，允许位置加0，禁止位置加负无穷，softmax后禁止位置的权重为0。真正实现还要考虑padding和不同样本，不能只写一个三角形就默认batch已隔离。

报告图中的窗口与正文区间写法存在一格差异。固定发布日单文件实现使用的`triu(diagonal=-W)`也会在足够远离起点时包含W+1格；它的循环缓存容量却为W。这个具体路径差异值得检查，不能将所有名叫“窗口”的参数自动视为相同定义。

<div id="mistral-window"></div>
<MistralWindowLab />

把W改成1，可以看到无论叠多少个这种局部层，都没有从别的位置接收信息的路径。再将W恢复4，把依据移到8，分别观察两层与三层。

## 3. 为什么L层最多向前传L(W−1)格

第一层位置q的依赖范围是q−W+1到q。第二层读取的最早中间位置为q−W+1，而那个位置的第一层又最多向前读W−1格。重复这个过程，L层得到：

$$
\text{最早可达位置}=\max(0,q-L(W-1)),\qquad
\text{最大跨度}=1+L(W-1).
$$

残差连接保留当前位置的信息，不会额外把更远的位置拉进依赖集合。对32层、W=4096，这个上界为131041个位置；报告用约131K说明层间传播，不能把它读成每层缓存131K个token，或131K长度任务已经可靠完成。

还要区分训练上下文。报告表1写8192，固定v0.1配置中的`max_position_embeddings`写32768；配置字段说明某个实现的设定，不足以证明训练每条样本都使用那个长度。

## 4. GQA和滑窗怎样共同影响KV账

先只算缓存张量。设batch为B、层数L、保存位置数S、KV头数H，单头维度d，每元素b字节，K与V各一份：

$$
M_{KV}=2BL S H d b.
$$

取B=1、L=32、H=8、d=128、b=2。滑窗S=4096时为536870912字节，即0.5GiB。若保存32768个位置则为4GiB；若再把KV头数改成32，则为16GiB。

| 对照 | 位置数 | KV头 | 仅KV张量 |
| --- | ---: | ---: | ---: |
| 4096滑窗GQA | 4096 | 8 | 0.5GiB |
| 完整32768 GQA | 32768 | 8 | 4GiB |
| 完整32768多头参考 | 32768 | 32 | 16GiB |

这些数没有包括权重、Q、临时repeat、attention分数、分配器和其他运行开销。发布介绍在8192位置下谈“减半”，报告在32768下谈“8倍”，比较长度不同，两句话可以同时成立。

## 5. 槽位可以取模，位置不能跟着倒退

容量为3的cache先后写入位置0至6。物理槽位0/1/2最终放6/4/5，按时间读取的顺序应是4/5/6。模型给位置6计算RoPE时仍使用绝对位置6，不能因为写入槽0就把位置当成0。

cache不仅是一个数组，还包括有效长度和样本身份。旧内存即使没有被清零，只要逻辑有效范围正确就不能被读入；反过来，数组里恰好有数也不能证明它属于当前样本。重置与不同长度batch因此属于正确性检查。

## 6. 一大段prompt分块时，何时写入cache

假设W=3，旧cache含0、1，下一块一次输入2、3、4、5、6。计算块内位置2时，需要0、1、2。若先把cache覆盖成块尾4、5、6，旧的0、1就丢了，而且新留下的三个位置对query2全是未来。

正确的概念顺序是：保留旧KV，与当前块KV按绝对位置组成可用集合；对块内每个query施加各自局部因果mask；计算后再把下一块需要的末W位置留在cache。

固定模块化实现有旧KV拼接路径，历史单文件多token路径只取当前块。理解了差别，就不会因为两个文件都能生成文字而认为它们都支持任意分块prefill。[实验包](/zh-cn/labs/label-window)用有理数加权和比较完整、逐token与分块结果，避免把数值误差混入最初的索引练习。

## 7. 速度图能说明什么

报告把滑窗、滚动cache和分块处理一起用于推理效率讨论。减少直接访问的历史长度，确实改变需要处理的张量；但从结构到延迟之间还有kernel、batch、prompt长度、并发和硬件。

因此读速度图时要保留原测量条件。这里的0.5GiB是明确假设下的张量账，不能据此推算任意机器的tokens/s，更不能用一个没有加载模型的算术脚本复现报告速度。

## 8. 性能与安全表里都要找反例

表2里Mistral7B对Llama2-13B多数任务更高，但Natural Questions为28.8对29.0。报告中的总体描述应和具体表格一起读，不能删掉反向的一格。

guardrails部分又有两种实验。175条unsafe提示在特定系统提示条件下全部被拒绝，只覆盖那组提示和条件。另一个自反分类把acceptable作为正类，precision为99.4%、recall为95.6%。这里的recall是在良性样本中接受了多少，不是恶意请求检出率。

举一个与论文样本无关的假设：100条良性请求接受95条、100条恶意请求接受10条。良性召回为95%，恶意检出为90%。正类一换，问题就换了；安全结论必须写明正类、分母和提示条件。

## 9. 用原文与小实验各回答一类问题

原文回答早期模型采用哪些结构、报告怎样评价；固定源码帮助定位窗口、cache和接口的具体含义；原创实验用可控输入检查因果关系。它们之间可以互相约束，却不能互相替代。

接着读[Mixtral](/zh-cn/papers/mixtral)，观察当注意力回到完整上下文、FFN换成稀疏专家时，哪些账发生改变。再用[抽屉标签](/zh-cn/labs/label-window)设计同数据对照，把“结构允许”与“实际学会”分开。

## 10. 检查你有没有把四种长度混在一起

<details class="check-question"><summary>1. W=3，q=5时本章允许读取哪些位置？</summary><p>3、4、5。若把左端写成q−W且包含端点，会多出位置2。</p></details>
<details class="check-question"><summary>2. 两层W4的跨度为什么是7，不是8？</summary><p>每层新增最多3格历史，两层新增6格，再加当前位置，共7格。</p></details>
<details class="check-question"><summary>3. 32层约131K的可达跨度说明缓存也有131K吗？</summary><p>没有。每层直接缓存仍由自己的窗口决定；更远影响通过中间层表示传递，任务质量也需要另测。</p></details>
<details class="check-question"><summary>4. 位置6写入容量3的槽0，RoPE应使用哪个位置？</summary><p>绝对位置6。物理槽号决定存储位置，不改变序列位置。</p></details>
<details class="check-question"><summary>5. 为什么不能先写入整块最后W个KV，再计算块内所有query？</summary><p>块内早期query可能还需要旧cache；提前覆盖会删除依据，还可能只留下相对它而言的未来位置。</p></details>
<details class="check-question"><summary>6. acceptable为正类时，95.6的recall是什么含义？</summary><p>良性样本被判为可接受的比例。它不是恶意请求的检出率，后者需要另一分母。</p></details>
