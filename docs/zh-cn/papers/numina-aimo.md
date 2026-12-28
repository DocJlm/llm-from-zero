---
id: paper-numina-aimo
title: 带读 NuminaMath，48 条解题路径怎样交出一个整数
description: 跟随一道配对题，拆开两阶段微调、程序反馈、剪枝和投票，回到源码检查竞赛分数的分母。
kind: paper
part: 数学推理与模型评测
originalTitle: How NuminaMath Won the 1st AIMO Progress Prize
originalUrl: https://huggingface.co/blog/winning-aimo-progress-prize
order: 284
sourceChecked: 2026-11-08
code: labs/64-test-time-selection
prerequisites:
  - id: course-test-time-compute
    title: 同一个模型，多想一会儿能换来什么
    link: /zh-cn/course/11-reinforcement/test-time-compute
related: [model-mathstral, lab-candidate-selection, course-answer-verifiers]
sources:
  - title: Numina 与 Hugging Face 作者博客
    url: https://github.com/huggingface/blog/blob/e72169858732cc03ef01c574bb62450c60175f93/winning-aimo-progress-prize.md
    directoryLabel: "同篇博客的固定版原稿"
    version: 2024-07-11 发布，正文与八张原图
  - title: 竞赛推理 Notebook
    url: https://github.com/project-numina/aimo-progress-prize/blob/712e1abbcbcf870dccf4c6a3e7837e2967bd7d7f/kaggle-solution.ipynb
    version: 固定提交，23 个单元
  - title: 两阶段训练配置
    url: https://github.com/project-numina/aimo-progress-prize/tree/712e1abbcbcf870dccf4c6a3e7837e2967bd7d7f/training/configs
    version: 同一提交的两份 SFT 配置与 ZeRO-3 配置
---

# 带读 NuminaMath，48 条解题路径怎样交出一个整数

把数字 1、2、3、4 分成两对，要求每对的大数至少是小数的两倍。有几种分法？把 1 和 2 放在一起，剩下的 3、4 不合格。把 1 和 3 放在一起，剩下的 2、4 正好合格。最后把 1 和 4 放在一起，剩下的 2、3 又不合格。只有一种。

作者博客里的题把 4 换成了 14，图上三条解题路径分别写下 144、144、2002。两票赢了一票。读到这里可以先遮住榜单，问两个问题。144 真的是正确答案吗？如果某条程序超时，它还有机会投票吗？第一个问题可以自己算，第二个要沿着模型以外的程序找答案。[作者博客与 SC-TIR 示意图](https://huggingface.co/blog/winning-aimo-progress-prize)

## 用十来行代码核一张图

无论还有多少个数，最小的那个终究要有一位搭档。依次试所有合格搭档，拿走这一对，对剩下的数做同一件事。没有数剩下说明已经凑出一种完整配对，应返回 1。每次先拿最小数固定了列举次序，同一分法不会因为先写哪一对而被多算。

~~~python
from functools import cache

@cache
def pairings(numbers):
    if not numbers:
        return 1
    first, *rest = numbers
    count = 0
    for partner in rest:
        if partner >= 2 * first:
            left = tuple(x for x in rest if x != partner)
            count += pairings(left)
    return count

print(pairings(tuple(range(1, 5))))   # 1
print(pairings(tuple(range(1, 15))))  # 144
~~~

这里的缓存只保存“这组剩余数字能配成几种”的结果，两个分支遇到相同剩余集合便可复用。这样得到的 144 有独立的计数依据。图中的投票器看不到这个计数器，它只拿到了各条路径的输出。

## 训练材料里为什么有程序的返回值

设模型写了一段程序想查一个中间结果。若训练样本只含题目和最终答案，途中该在什么位置查看程序输出、报错后怎样接着推，缺少可模仿的样例。Numina 先从 DeepSeekMath-Base 7B 出发，用题目与文字解答做监督微调，再接着用含解题文字、Python 和运行返回值的样例训练。两个阶段都更新整套模型参数。第二阶段的数据构造会执行生成的程序，再对照最终答案筛选轨迹；答案吻合仍可能伴随中间失误。[训练方法及代码入口](https://github.com/project-numina/aimo-progress-prize/tree/712e1abbcbcf870dccf4c6a3e7837e2967bd7d7f)

打开两份训练配置能看到，第一阶段每个训练块容纳 2048 个位置，训练 3 轮；第二阶段块长 1024，训练 4 轮。两边每设备批量都是 4，单机 8 个进程、每步累积一次，所以全局每步为 32 个块。块可以装下多条短样本，32 个块不必恰好是 32 道题。在这两份配置里，学习率都是 $2\times10^{-5}$，第二阶段的预热比例由 0 变成 0.1。作者还同时更换了数据。直接比较前后得分，无法把全部增益归给某一个改动。[固定训练配置](https://github.com/project-numina/aimo-progress-prize/tree/712e1abbcbcf870dccf4c6a3e7837e2967bd7d7f/training/configs)

## 一次报错怎样成为下一轮输入

博客把这套办法叫作**带工具反馈的自一致性解码**（SC-TIR）。同一道题先复制成 48 条提示。每条开始生成，走到程序需要输出的位置时暂停，由执行器返回结果，程序把它拼回这条路径的文本。于是下一轮看见了先前的尝试和反馈。多条路径可以并行；同一条路径要根据刚刚的报错修改算法，则必须等待反馈。

图中有条路径的计算超过五秒，随后尝试换一种枚举法。源码另有几个容易错过的细节。第 16 单元（按零起始编号）检查有没有完整代码块。默认允许重试时，一直没有生成过代码的路径会回到原提示。正常执行分支只取最后一个完整代码块，长返回值只保留前 200 个字符再附截断提示。最后一轮可以提交已经形成的答案，遇到新写出、尚待执行的代码时，循环不再给它下一次反馈机会。读源码时先定位 <code>process_code</code>，再看主循环何时传入 <code>last_step</code>。[固定推理 Notebook](https://github.com/project-numina/aimo-progress-prize/blob/712e1abbcbcf870dccf4c6a3e7837e2967bd7d7f/kaggle-solution.ipynb)

配置给 48 条候选各留最多 4 轮，每轮最多 2048 个新 token。这样每题最多有 192 个候选轮次，新生成 token 上限为 393216。实际记账还要记录各轮何时遇到停止标记、留下多少路径、工具调用用了多久。若用换模型或加候选来比较成绩，固定“每题 48 条”还不足以固定时间或总计算量。

试着在纸上画四格，每格装一轮生成。第一格写出的程序可以把结果传给第二格，第二格传给第三格，第三格传给第四格。第四格已经没有下一格。对照第 16 单元，最后一轮会在调用 `postprocess_completion` 之前返回。因此这份配置最多走 **48 × 3 = 144 次代码反馈调用**。前面配对题的答案恰好也是 144，两者只是在数字上碰巧相同。

## 从路径尾部到一张整数票 {#vote-filter}

在第 18 单元，有效数字经过取整，非负结果再对 1000 取余。因此 1007 和 7 会投给同一项。代码给容差参数的默认值为 0.2，不过它先对原浮点数取整，再拿这个整数与其浮点表示求差。试输入 2.49 和 2.51，会分别得到票值 2 和 3。想检查一个数离最近整数有多远，需要把原浮点数保留到比较结束。

再拿两张票试一次。把字符串 `-0.4` 和 `bad` 交给 `filter_answers`。前者先舍入到 0，通过非负检查，后者无法转成数字，被丢弃。留下的列表是 `[0]`。只交 `bad` 则得到空列表 `[]`。现在才让 `get_majority_vote` 读这两个列表，你会发现它们最后都交出 0。

前一个 0 是有效票选出的值，后一个是空票时的回退值。同票时，这份代码会选最早遇到的那个值。Lab64 另有适用于固定题池的平票规则，先按答案数值排序。把 7、3 依次作为两张有效票交给竞赛程序会得到 7。这说明报告“用投票”时，最好同时交出平票约定和原始顺序。[计票函数](https://github.com/project-numina/aimo-progress-prize/blob/712e1abbcbcf870dccf4c6a3e7837e2967bd7d7f/kaggle-solution.ipynb) · [本书的候选选择实验](/zh-cn/labs/candidate-selection)

## 先分清哪一张成绩表

作者报告首次 AIMO 进度奖私有榜答对 **29/50**。公开榜另有 50 题。文中的 KTO 偏好训练试验得到的 27/50 来自公开榜，而且这项训练没有应用到最后的 SFT 模型。把 29 减 27，无法算出 KTO 对最终模型的影响。要做那项比较，应固定起点、题集、工具、候选宽度、深度和预算，再比较两个检查点。

为了减少围着小榜单调参造成的偏差，团队另外用 83 道 AMC 题、90 道 AIME 题，以及 MATH 中符合整数输出条件的四级 754 题、五级 721 题选择方案。作者在小集上换多个种子观察波动。Notebook 的本地演示默认只取验证集的前十条再打乱，运行那个入口得到的分母需要自己查看。博客的 MATH 表也有另一套条件，读表时应分别看是否使用代码反馈和表注中的解码方式。[验证集与评测说明](https://huggingface.co/blog/winning-aimo-progress-prize)

## 把自己的一次比较设计出来

CPU 上先运行前面的整数配对计数器，用同一题的手写候选检查选答与过滤。若进一步比较真实模型，先冻结题目版本和未见题，固定模型、模板及种子，分别保存首次回答、仅投票和带工具再投票的结果。每题记录原始轨迹、有效票、工具超时次数、生成位置数和实际交付的值。先在单卡上用少量题校验整条记录链，再让多张卡按题号分片，按稳定的题号与候选号汇总。给同一题设置同样的总时间，并把失约或空票纳入分母。由工具带来的提升、由多采几次带来的提升，才有机会分别估计。

<details class="check-question"><summary>把配对计数器的空集合返回值改成 0，会发生什么？</summary>

成功配完的分支也贡献 0。递归树中没有一条分支能给总数加 1，四个数和十四个数的结果都会变成 0。
</details>

<details class="check-question"><summary>48 条路径都恰好生成一轮便结束，能报告使用了 192 次代码执行吗？</summary>

只能由条件知道有 48 个候选生成轮次。是否生成完整代码、是否轮到执行器、调用成功与否，都要读每条事件。192 是四轮设定下的生成轮次上限。
</details>

<details class="check-question"><summary>若两种方法都交出 0，还要留哪个字段才能判断过程？</summary>

至少保留有效票数与空票回退标志。若要核对平票，还要保留每个票值的频数和首次出现次序。
</details>

回到另一份数学模型的发布文，可以辨认哪些预算有明确数字，哪些只能等进一步披露。[Mathstral 专题](/zh-cn/models/mathstral)
