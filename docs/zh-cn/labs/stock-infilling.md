---
id: lab-stock-infilling
title: 给库存函数补一个符号，看模型用上了哪条线索
description: 切换入库与出库、训练格式和提问顺序，检查首符号、停止位置和拼回函数后的运算；下载标准库 CPU 实验。
kind: lab
part: 代码生成与评测实验
order: 288
hardware: CPU，Python 3.10 及以上，标准库；单卡和多卡另有扩展设计
code: labs/164-stock-infilling
prerequisites:
  - id: course-next-token-objective
    title: 下一个 token 的训练目标
    link: /zh-cn/course/05-text-language/next-token-objective
related: [model-codestral, paper-fill-in-middle, course-sequence-packing]
sources:
  - title: 原创 Lab164 固定实验
    url: https://github.com/DocJlm/llm-from-zero/tree/main/labs/164-stock-infilling
    version: 72 个父函数、四个已拟合计数模型与 reference-run
  - title: Efficient Training of Language Models to Fill in the Middle
    url: https://arxiv.org/pdf/2207.14255v1
    version: PSM 与附录 D 的 SPM 顺序
---

<script setup>
import StockInfillingLab from '../../.vitepress/theme/components/StockInfillingLab.vue'
</script>

# 给库存函数补一个符号，看模型用上了哪条线索

仓库收到九件货，函数应该做加法。若同样的九件货被领走，就要做减法。把运算符挖掉，让一个**只记得最近两项**的模型来补。它能不能利用代码下方的事件说明？先试着在同一题上把“入库”改成“出库”，观察最先预测的符号有没有跟着翻转。

## 动手换一条线索

下面展示测试集中的 stock_62。PSM 表示前缀在先、后缀随后，再生成中段；SPM 的顺序是后缀、前缀、中段。AR 从左往右续写，只给光标前面的文字。每项选择都会调出 CPU 参考运行里对应的一条记录。先保留混合训练和 PSM 看事件变化，再换成 SPM 看模型最后能见到什么。

<StockInfillingLab />

在 PSM 下，模型预测前的最后两项是事件词和中段标记。训练表里“入库”和“出库”各自对应不同的运算。改为 SPM 后，右侧信息仍在输入里，末尾两项却变成变量名与空格。这个计数模型最远只查两项历史，因此相同末尾会查到相同的计数。空格显示为一对引号之间的空白，它也占一项。该限制属于这次小实验；长上下文 Transformer 的证据应回到[论文的格式消融](/zh-cn/papers/fill-in-middle)。

## 跟踪一次首符号正确、完整交付失败的生成

保留混合训练，选择 SPM 和入库事件。模型先给出加号，随后又生成了空格、数字 3、换行与注释起始符组成的片段。四个新 token 的预算用完，模型还没给出结束符。拼回原有后缀后，函数计算成了加三，原本的九件出现在注释里。代码仍可解析，库存为 10 时却得到 13，参考答案应为 19。

因此每条预测要分别记录：第一个符号对不对、预算用完前有没有结束、拼回原文能否解析、行为检查是否通过。输入取 −5、0、7、101，检查器只解释变量、有限整数和加减表达式。校验比较用的真值来自题目事件，生成模型本身接触不到这列标签。有限输入上的正确也只证明这四项检查。

## 这张次数表怎样学出来

实验先造 72 个不同编号的库存函数。每个函数有入库、退回仓库、出库、领走四种改写。先按父编号切为训练 48、开发 12、测试 12，之后才派生视图。这样不会出现“测试里的出库函数，已经以同编号入库版参与训练”的情况。训练集中见过这四个事件词，测试考查的是同样规则能否用于新编号。

对每个训练文档，程序从第二个 token 开始，给「历史 → 下一项」加一次计数。历史最长为两项，遇到训练中没见过的历史就缩短一项。生成取次数最高的 token，平票按字符串排序。估计损失时则给词表内每项加 0.1 的平滑量，这样从未出现的目标也有有限的负对数概率。运行四组训练，每组都看 192 份文档。普通顺序共 2496 个预测目标，两种纯填空各 3072 个，混合组 2784 个。格式标记占位置，文档数相同仍可能有不同的 token 预算。

## 从下载包重放

[下载库存补全 CPU 实验包](/labs/stock-infilling/stock-infilling.zip)。解压后进入含 run.py 和 verify.py 的 stock-infilling 目录，使用 Python 3.10 或更高版本。

~~~shell
python -B verify.py reference-run
python -B run.py --out my-run
python -B verify.py my-run
~~~

第一条复算随包的参考结果。第二条实际拟合四个模型，第三条核对新输出、完整切分、逐题计数和评分器正负例。已有 my-run 时给下一次运行换一个新目录。打开 **predictions.jsonl**，筛出 parent 为 62、model 为 mixed、format 为 spm 的记录，就能核对网页里的中段；**summary.json** 按训练方式、开发或测试集合和提问格式汇总；**split.json** 可以确认各题属于哪个集合。共有 4 个模型 × 2 个评测集合 × 3 种请求格式 × 48 份输入，即 1152 条记录。

## 怎样将实验扩大到神经模型

先在 CPU 上检查一个小因果解码器的标签右移、结束位置、掩码与缓存。用一对只有事件说明不同的输入，看右侧证据是否真的改变首符号的对数概率。再做单卡对照，分别固定文档暴露数和有效目标位置数。包内 TRAINING.md 给出了四层、宽 128 的网络设计、三个种子、开发集选点和保留测试集的步骤。按每步 4096 个有效目标计，262144 个位置对应 64 次更新。

多卡数据并行时，各卡的有效目标数可能不同。若一张卡有十个有效位置，另一张只有两个，把两张卡各自的平均损失直接取平均，会让第二张卡的每个位置获得过大的权重。应汇总损失和并除以全局的十二个位置，同时考虑框架对梯度按卡平均的规则。另查恢复后的样本编号、有效分母、学习率及参数差，才能知道新增设备是否仍在做原来的比较。这里的神经网络和硬件测量属于扩展设计，随包真实结果来自 CPU 计数模型。

<details class="check-question"><summary>SPM 已给出整个后缀，为什么纯 SPM 组仍只有 24/48 个首符号正确？</summary>

预测符号时最近两项始终相同，入库类与出库类又各占一半。模型对这 48 份测试作出同一种首符号选择，恰好对一半。
</details>

<details class="check-question"><summary>填成“加号、空格、正号”，一定算错误吗？</summary>

在入库题中，拼回后是 count + +9，按整数算术与增加九件相同。精确字符串匹配会失败，有限行为检查可以通过。能否按时结束还要单独记录。
</details>

<details class="check-question"><summary>如果把训练方式与提示顺序同时改了，能把分数差都归给提示吗？</summary>

需要先固定同一份次数表，只换提问顺序，再固定提问顺序改训练表。网页的两个选择器可以分别完成这两组对照。
</details>

真实模型还涉及分词边界、状态缓存和线上指标。对照 [Codestral 家族专题](/zh-cn/models/codestral) 中的一条实际请求，可以找出它与本实验输入的区别。
