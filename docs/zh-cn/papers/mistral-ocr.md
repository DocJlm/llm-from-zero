---
id: paper-mistral-ocr
title: 带读 Mistral OCR，胜率的分母是什么
description: 逐图辨认模糊匹配、盲评胜率与公共基准，用分栏顺序和跨列表头解释评分分歧。
kind: paper
part: 文档识别与版面评测
originalTitle: "Introducing OCR 4"
originalUrl: https://mistral.ai/news/ocr-4/
order: 299
sourceChecked: 2026-11-14
prerequisites:
  - id: course-visual-evidence-evaluation
    title: 这句视觉回答到底依据哪里
    link: /zh-cn/course/16-multimodal/visual-evidence-evaluation
related: [model-mistral-ocr, lab-document-blocks, course-visual-evidence-evaluation, course-image-resolution-and-documents]
sources:
  - title: 第四代发布原文与盲评图
    url: https://mistral.ai/news/ocr-4/
    version: 2026 年 6 月
  - title: 第三代发布原文与分组图
    url: https://mistral.ai/news/mistral-ocr-3/
    version: 2025 年 12 月
  - title: 初代发布说明
    url: https://mistral.ai/news/mistral-ocr/
    version: 2025 年 3 月
---

# 带读 Mistral OCR，胜率的分母是什么

假设一张预约牌只有一处错误。识别结果读对了两个时间，却把它们颠倒，读者就会把闭馆时间记成开馆时间。现在给这份结果打分。逐个找数字，两个都在。按表格的格子查，两个都错。请带着这个例子去看发布说明里写着 74%、85% 和 98% 的三幅结果，先找每个数字下面到底数的是什么。[三代发布原文](https://mistral.ai/news/mistral-ocr-3/) · [四代发布原文](https://mistral.ai/news/ocr-4/)

## 第三代的两种图该怎样并排读

原文有一张把新旧版本放在一起比较的图，总体胜率标为 74%，对手为第二代。再看分语言和材料类型的识别图，中文组的模糊匹配标为 97.1，手写子集标为 88.9。模糊匹配允许字符序列之间存在一定差异；胜率记录一对候选中哪份更受偏好。假如两份候选都能读对绝大多数字，版面更清楚的一份仍然可能在偏好比较中胜出。[第三代图表](https://mistral.ai/news/mistral-ocr-3/)

也不能把中文组与手写子集相减，声称中文比手写容易 8.2 分。中文页面也可能是手写，两个分组的文档难度和构成可以不同。要研究书写方式的影响，可以取同一批中文句子，分别印刷和手写，在两组使用相同的参考转写、预处理和评分规则。

## 第四代的约 72% 怎样复算

找到人工盲评图。发布方描述了 600 余份文档、12 种以上语言。评审看同一输入下的两份输出，在隐藏系统身份的情况下作比较。对五个对手逐一读图，胜率依次为 82.3%、74.5%、70.0%、66.4%、65.7%。把五个印刷数各算一次，得到 $(82.3+74.5+70.0+66.4+65.7)/5=71.78$，四舍五入就是约 72%。这次手算复核的是五个图上数字的等权均值。[盲评图与方法](https://mistral.ai/news/ocr-4/)

若一组只有 10 次比较，另一组有 100 次，两个组的胜率直接取平均，就给第一组每一票十倍的权重。要回答“总共赢了多少票”，还需要每组实际比较次数、平票的处理和未四舍五入的计数。文档数量也不能直接充当五组所有比较的共同分母。

### 同样是两组胜率，合起来怎么算？ {#two-votes}

用两组自拟的票数试一次。第一组 10 票赢了 9 票，第二组 100 票赢了 60 票。把两组看得一样重，结果是 $(90\%+60\%)/2=75\%$。若每一票同样重要，就要把 69 票除以 110 票，得到约 $62.73\%$。两种算法差了约 12 个百分点，连一张票都没改。

把“票”换成“标注区域”，就能检查多张计算卡各报一个正确率时该怎样合并。[先试两张卡的预约牌题](/zh-cn/labs/document-blocks#combine-regions)，再回来看这两组假设票数。

## 同一个公式，评测器能打出两个结果吗

第四代原文将 OlmOCRBench 写为 85.20，总览图显示为 85%。另一个 98% 属于内部多语言数据集。原文还逐项分析了评测误差，其中有参考答案本身的转写问题、数学表达等价但写法不同、公式是否拆成多个块、分栏阅读顺序，以及页眉和标题如何归类。[公共与内部基准、误差讨论](https://mistral.ai/news/ocr-4/)

拿两栏排版举例。左栏从上到下写“星期一、星期二”，右栏对应写“18:00、20:00”。先读完整左栏再读右栏，四段文字都对，却失去了两天各自和哪个时间配对的信息。若任务是按日回答时间，可以逐行核两个配对；若任务是复原原版排版，还要核原图中四个框的位置。两条规则都应提前写明。[对照区域和阅读顺序](/zh-cn/labs/document-blocks)

回到原文的例图时，先选一个会影响使用者的错误。保存输入页、两份输出、评审依据，再说明你究竟检查了转写、格子关系还是读者偏好。版本、请求与坐标应怎样记录，可接着读家族页。[Mistral OCR 的返回记录](/zh-cn/models/mistral-ocr)

<details class="check-question"><summary>能从 74% 推出 100 个字符里读对 74 个吗？</summary>

图里的比较对象是两代系统的输出。统计字符需要另一份逐字符参考，并约定插字、漏字和替换怎样计分。

</details>

<details class="check-question"><summary>为什么不能拿 98 减 85，得到这次升级提高了多少？</summary>

两个数来自不同的评测集。测升级幅度要在同一批输入、同一规则上比较新旧两个版本。

</details>

<details class="check-question"><summary>表格没有一个错字，怎样给它设计一道仍有可能答错的题？</summary>

问“星期二大厅几点关闭”，并要求指出对应的原图格子。把两天的时间交换后，全文搜索仍可命中正确数字，格子核查会发现归属错误。

</details>
