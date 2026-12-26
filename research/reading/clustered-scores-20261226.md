# 同样答对 555 次，成绩有多稳

2026-12-26。接续[比较两个成绩时要问什么](../../docs/zh-cn/course/14-evaluation-reliability/comparing-uncertain-scores.md)。以下把[Claude 的修复成绩](../../docs/zh-cn/models/claude-repairs.md)与 [GPT 的计分单位](../../docs/zh-cn/models/gpt6-factuality.md)放在同一类问题里。这里核对近期发布材料并做两个手算问题，未自行运行这些模型。

## 七百次里有多少次算新题

给 70 道题，每道让模型独立开一个会话做 10 次。即便会话之间互不传递消息，同一题的难度仍然可能让十次结果很相似。假设只有对和错，每次同权，下面两份成绩单都能显示 79.3%。

| 人为构造的分配 | 每题答对的次数 | 总共答对 |
| --- | --- | ---: |
| 大部分题难度接近 | 5 题各对 7 次，65 题各对 8 次 | 555 |
| 有一批题反复失败 | 14 题全错，1 题对 5 次，55 题全对 | 555 |

从同一张成绩单有放回地抽题，哪一份成绩更容易被抽到的题目影响？第二份里，把一道全对的题换成一道全错的题，一次就能少十个正确结果。第一份里，替换一道题最多相差一次。

令 $r_i$ 为第 $i$ 题答对的比例。把各题当成独立抽样单位，题目数 $n=70$。用 70 个比例的样本标准差除以 $\sqrt n$。平均数的标准误可以这样估计。

$$
\widehat{\mathrm{SE}}_{\mathrm{题}}
=\sqrt{\frac{\sum_{i=1}^n(r_i-\bar r)^2}{n(n-1)}}.
$$

[标准库算例](clustered-scores-20261226.py)先用分数精确计算方差，再开方。得到 **0.3100 和 4.8254 个百分点**。如果把 700 个回答都当作概率相同的独立二值试验，代入 $\sqrt{\bar r(1-\bar r)/700}$，两份都会得到 1.5317 个百分点。公式回答的问题不同。若只关心这组固定题在重新采样时的波动，还要另看每题内部的重复情况。

这些是假设数据。在二值、等权、保留一位小数的约定下，枚举 0 到 700 次成功，只有 555 次会显示 79.3%。只凭发布页的一个百分比，不能反推出每题得分、重试、部分分或采用的完整统计程序。

## 回到两份实际报告

在 [Anthropic 12 月 21 日发布页](https://www.anthropic.com/claude-opus-5-6-and-sonnet-5-6)的评测段找到同名的两行，又从[系统卡目录](https://www.anthropic.com/system-cards)进入原件。检查 276 页 PDF 中第 218、224、225、226 页的原页图。第 218 页核表头与两行共 18 个数，另对照第 224 至 226 页的 8.5 和 8.6 节。没有把检索命中和这四页当成整份报告通读。

- [第 224–225 页](https://assets.claude.com/7996e9381a207d0a7254bfc3aa6d8a39cb4f5fa9.pdf#page=224)的 Terminal-Bench 4.1 有 66 道题。Opus 5.6 与 Sonnet 5.6 各有 660 次试验，分别为 73.0% 与 67.9%。报告在各次试验独立的口径下列出 1.7 与 1.8 个百分点的标准误。审读时还要留意环境、替代模型参与和训练数据重叠的自查范围。
- [第 225–226 页](https://assets.claude.com/7996e9381a207d0a7254bfc3aa6d8a39cb4f5fa9.pdf#page=225)的 Terminal-Bench-Science 0.1 是另一组 70 题，分别为 79.3% 与 74.9%。这里按题目分组，作者给出 4.0 和 4.4 个百分点。两组题都描述了离线环境、预置资源、推理档位与上下文处理方式。不能只把 660 替换为 700，就用上一行的误差口径。
- 这份报告中的两种新模型开启了安全措施和服务端回退。涉及回退的请求比例与涉及回退的试验比例分母不同。举例说，第 224 页给出 Opus 5.6 的两个比例为 15.2% 和 13.5%。不能按请求百分比直接乘以题数。报告还说明了任务公开带来的材料重叠，观察到重叠和测得它对得分的影响是两件事。

## 同名测试的两张表能直接合并吗

把 [OpenAI 的 GPT-6.3 Astra 发布页](https://openai.com/index/introducing-gpt-6-3-astra/)开头表格与 [Anthropic 系统卡第 218 页](https://assets.claude.com/7996e9381a207d0a7254bfc3aa6d8a39cb4f5fa9.pdf#page=218)对照。前者只核表头、两行数字和附近说明，另查[系统卡首页](https://deploymentsafety.openai.com/gpt-6-3-astra)的 12 月 11 日发布日期。后者还对回发布页中的重复列。下面用各自表内的 GPT-6.3 Astra 减去列出的比较对象，单位为百分点。

| 任务及比较对象 | OpenAI 表内差 | Anthropic 表内差 |
| --- | ---: | ---: |
| Terminal-Bench 4.1 与 Opus 5.5 | +1.5 | −1.9 |
| Terminal-Bench 4.1 与 Fable 5.2 | +1.5 | −0.7 |
| Terminal-Bench 4.1 与 Gemini 4 Neon | +6.1 | +2.1 |
| Science 0.1 与 Opus 5.5 | +15.6 | +20.2 |
| Science 0.1 与 Fable 5.2 | +4.3 | +4.3 |
| Science 0.1 与 Gemini 4 Neon | +8.4 | +8.4 |

第一行两边的 Astra 都写 67.3%。差值变号是因为 Opus 5.5 的两处表值分别为 65.8% 和 69.2%。第 224 页说明 Astra 一项引自 OpenAI，不能因此当成双方各实跑一次。没有拿到统一逐题记录，无法将差异归因于某一个参数、工具或模型版本。也不拿 Opus 5.5 的值代替 5.6，不把这两张表平均成一个新排名。

## 复查

```powershell
python -B -X utf8 research/reading/clustered-scores-20261226.py
python -B -X utf8 research/reading/clustered-scores-20261226.py --paper $pdf
```

第一条可离线运行。第二条另需 Poppler 的 pdftotext，以及从[官方入口](https://www.anthropic.com/document/claude-opus-5-6-sonnet-5-6-system-card)取得的固定 PDF 文件路径。程序核 SHA-256、两行数字和所选统计条件。OpenAI 表的八个数由人工按列抄录。表头顺序另由原页目视复核。[记录](../manifests/clustered-scores-20261226.json)只含所选数值、计算和范围。原始报告及渲染页不分发。
