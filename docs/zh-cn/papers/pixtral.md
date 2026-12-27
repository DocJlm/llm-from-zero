---
id: paper-pixtral
title: 带读 Pixtral 12B，读图分数算了什么
description: 沿四张关键图表复核图块位置、评测的 92 段对话与 121 轮问题，并比较同一回答如何被不同规则计分。
kind: paper
part: 多模态模型与视觉评测
originalTitle: Pixtral 12B
originalUrl: https://arxiv.org/abs/2410.07073v2
order: 296
sourceChecked: 2026-11-14
prerequisites:
  - id: course-visual-evidence-evaluation
    title: 这句视觉回答到底依据哪里
    link: /zh-cn/course/16-multimodal/visual-evidence-evaluation
related: [model-pixtral, lab-seat-map-packing, course-visual-sequences, course-visual-evidence-evaluation]
sources:
  - title: Pixtral 12B 原文
    url: https://arxiv.org/abs/2410.07073v2
    version: 2024 年 10 月 10 日 v2
  - title: MM-MT-Bench 公开数据
    url: https://huggingface.co/datasets/mistralai/MM-MT-Bench/tree/0d94c4edef2c971a37c1407a9b99dcdf9003410b
    version: 固定 0d94c4e
  - title: 多轮评测器
    url: https://github.com/mistralai/mistral-evals/blob/d61811fcd34b7802109538bacc28e70d8633f261/eval/tasks/mm_mt_bench.py
    version: 固定 d61811f
---

<script setup>
import TurnWeight from '../../.vitepress/theme/components/TurnWeight.vue'
</script>

# 带读 Pixtral 12B，读图分数算了什么

有人问模型“图里哪个选项正确”，模型写下“答案是 D”，评分程序却给了零分。错在哪儿？有可能它看错图，也有可能裁判只在最后一行寻找指定格式。读 Pixtral 12B 的时候，可以先翻到第 7 页图 5。一道甲虫题的两个回答都指向 D，写出了指定结尾的版本通过匹配。再翻回图 2，才知道分数之外还要问的另一件事：输入保留了哪些像素和位置线索？[报告正文](https://arxiv.org/html/2410.07073v2)

## 图 2 与附录 B，一起移动两个图块

先看图 2 右侧的两张图。每张图单独编号行、列，展平后一起送入视觉 Transformer。上方小方格表示哪些块允许互看。再向上看，图块向量投影之后才插入语言序列里的行间和结束标记。[图块手算](/zh-cn/models/pixtral)

附录 B 把四维向量分成两个二维平面，一对随行号旋转，一对随列号旋转。假设查询 q 在第 1 行、键 k 在第 3 行，行号一同加 5，两者之间仍隔两行。数学上，旋转矩阵满足 $R(a)^\mathsf{T}R(b)=R(b-a)$。列方向独立地用同一性质，所以内积只依赖两个位置的相对位移。这里比较的是内容向量固定时的位置变换；图像内容换了，q 与 k 也可以换。

第 20 页等式开头用了不同的 x、y，末行却把两个向量都写成 y。取零位置、x=(1,0,0,0)、y=(0,1,0,0) 就能检查。原内积是 0，把两个向量都换成 y 就是 1。读代码时再看作者怎样分配频率与拼接行、列相位，保持同一特征维的配对关系。[原文附录 B](https://arxiv.org/abs/2410.07073v2) · [旋转实现](https://github.com/mistralai/mistral-inference/blob/9eaeb91c17450e09021b6065a1d5cc69876507c8/src/mistral_inference/rope.py)

## 表 2 的每个分数先问分母

短答案题可以对字母或数值，开放式读图题还要看回答是否完整。第 5 页的 MM-MT-Bench 给每轮配一份参考回答，裁判将候选与参考比较后给 1–10 分。固定公开文件含 92 段对话。69 段问一次，18 段问两次，4 段问三次，1 段问四次，合计 $69+18\times2+4\times3+4=121$ 个待答轮次。均分若按轮相加除以 121，四轮对话的权重就是单轮对话的四倍。

源码切出第 n 轮问题时，会送入该轮以前的人工参考历史。想测“模型把第一轮看错后能否自行纠正”，需要另存上一轮真实回答，并把它放回第二轮输入。两种实验即使使用同一张图，也在回答不同问题。[评测源码](https://github.com/mistralai/mistral-evals/blob/d61811fcd34b7802109538bacc28e70d8633f261/eval/tasks/mm_mt_bench.py) · [双轮座位题](/zh-cn/labs/seat-map-packing)

固定数据文件按类别计数为图表 21、表格 24、PDF 页 19、示意图 20、其他 8。报告第 5 页的表格与 PDF 页分别写为 19 和 24。总数恰好一致，按类统计时应说清采用哪个版本。源码还把各类别与各轮序的均分放在一起作宏平均，复算时要保留每题的类别和轮序。[固定评测集](https://huggingface.co/datasets/mistralai/MM-MT-Bench/tree/0d94c4edef2c971a37c1407a9b99dcdf9003410b)

## 同样加一分，为什么第四轮影响更大？ {#turn-weight}

拿唯一一段问了四轮的示意图对话做实验。假设所有回答都得 5 分，只把第四轮从 5 分改成 6 分。把 121 个回答放在一起算，平均分只增加 $1/121$，约为 0.00826。换到下面的第二条刻度，增加的分数却超过了 0.11。多出来的影响从哪儿来？

<TurnWeight />

看[评测器的汇总函数](https://github.com/mistralai/mistral-evals/blob/d61811fcd34b7802109538bacc28e70d8633f261/eval/tasks/mm_mt_bench.py#L213-L233)。它还把每个回答分别放进两个组。按图片分有五组，按第几轮回答分有四组。先在每组内算平均，再把九个平均数相加除以 9。按钮下面的条数只数当前图片类别，下面这张表把所有类别都算进来。

| 统计方法 | 组名与回答数 |
| --- | --- |
| 按图片类别 | 图表 30、示意图 30、表格 29、PDF 页 21、其他 11 |
| 按轮序 | 第一轮 92、第二轮 23、第三轮 5、第四轮 1 |

这次改分会让示意图组的均分增加 $1/30$，也会让第四轮组的均分增加整整 1 分。其余七组不变，九组均分的平均值因此增加 $(1/30+1)/9$，约为 0.11481。

保持示意图和第四轮的选择，勾上“同时给同一段对话的首轮减 1 分”。所有回答的总分没动，示意图组内也刚好抵消。但第一轮有 92 条回答，减去 1 分只让该组均分下降 $1/92$。所以第二条刻度仍增加 $(1-1/92)/9$，约为 0.10990。若只看到一个总分，还得查作者报的是哪一种平均。这里的加减分是为了读懂代码，不能反推表 2 每轮的真实分数。[对照座位图里的两轮回答](/zh-cn/labs/seat-map-packing#seat-history)

## 表 4 到表 8，沿着一份回答追分数

先在表 4 对比不同提示语。图 5 的甲虫题未说明怎样提交选项，模型可能给出正确解释，却没有写出程序所需的结尾。明确要求格式后，要重新调用模型，回答本身可能改变。表 5 的实验则保留已经生成的回答，改变读取答案的规则。第一级多接受一种结尾，第二级再去除某些 Markdown 装饰，第三级甚至允许在长回答中找到参考值就判对。参考答案是 6 时，错写成 6000 也可能被宽松匹配捞回来。

在表 5 的 ChartQA 列，Llama-3.2 11B 从 14.8 到 78.5。把两数相减得 63.7 个百分点。这一差值描述解析规则的影响；要测这批回答里究竟有多少题读对了图，还需逐题抽查被改判的样本。表 6 针对模型偏好的回答格式改提示，表 7 在十种提示下取均值，表 8 则对不同模型分别调整评测设置。每次比较先圈出哪一项改变。[报告第 4 节及附录 C–E](https://arxiv.org/abs/2410.07073v2)

最后回到图 11 的就业担忧图。Z 世代三个“担忧”分项是 37%、30%、7%，相加为 74%。同图“不担忧”是 25%，从 100% 里减去是 75%。图下注明四舍五入，两个算法可以相差一个百分点。另一个年龄组的 82% 标在“不担忧”栏，若模型把这 82% 当成“担忧”，就把趋势方向读反了。裁判给一个总分，定位错误仍要回到具体栏位。[图 11](https://arxiv.org/abs/2410.07073v2)

<details class="check-question"><summary>把四轮对话当成四个独立请求，前几轮该填什么？</summary>

复现报告时要填截至当前轮的真实用户问题与先前参考回答。如果测试连续对话中的误差传播，则保留模型自己的历史，两种结果分别记录。

</details>
<details class="check-question"><summary>一道题同时调整提示和解析器，能从新旧分数判断哪项贡献更大吗？</summary>

不能直接分摊。可以保存两种提示各自产生的回答，再把两种解析器交叉应用在两组回答上，逐题记录分数和改判理由。

</details>
<details class="check-question"><summary>按论文表 2 抄十组打印值算相关系数，为什么还要写清取行规则？</summary>

只保留裁判分和 Arena 分都有数值的十个不同模型，用打印值复算得约 0.939。论文写 0.91。原统计所用精确输入与行集还需核实，缺失格和重复展示的宽松解析行都可能改变分母。

</details>
