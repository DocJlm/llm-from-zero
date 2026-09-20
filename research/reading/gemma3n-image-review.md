# Gemma 3n 官方图表实际查看

日期：2026-09-20。本表列的是实际经 image viewer 打开的图片，未修改原图，未把下载成功计作查看。URL/SHA 在 `gemma3n-images.json` 与 `gemma3n-public-metadata.json`。

| 本地文件（均在 .references/google-primary/gemma3n/images） | 实际观察与可采用范围 |
|---|---|
| overview-0.png | 左右对照 E2 标准5.44B与条件1.91B。视觉0.3B、音频0.68B、PLE标签2.55B；右边视觉音频灰色、PLE移到fast storage虚线框。可说明卸载与条件跳过，不证明全系统只存1.91B参数。 |
| developer-guide-0.jpg | Gemma3n装饰头图，无算法或数据，不用它支持技术结论。 |
| developer-guide-1.png | Arena柱状图：Gemini1.5Pro1320、E4B1303、Llama4Maverick1292、GPT4.1-nano1288、Phi41223。底注日期June25,2025，style control removed，3n95%CI +6/−8；E4脚注4B内存/total7B，与正文8B粗称不同。只作历史截面，不能排名当前模型或把E4有效4B当全权重。 |
| developer-guide-2.jpg | 三部分：七个block跳过第5个；block包含5层；FFN套娃式8×/4×。底注E4 35层、E2 30层。应解释图用1起始block，源码层20–24为0起始。 |
| developer-guide-3.png | 横轴effective参数billions；纵轴MMLU5-shot；E2三角、E4方块、Mix-n-Match星、Gemma3 4B圆。中间星可高于E4，图无误差条；精确值以固定CSV列为作者报告，不按像素读小数。不能与IT模型卡MMLU混比。 |
| developer-guide-4.jpg | E2加载图与overview同主题，视觉/音频有optional星注。右边写1.91B但PLE保留fast storage；存储位置变化不是参数消失。 |
| slicing-chart.png | 官方slicing数据README链接的图，内容/标记与博客Mix-n-Match图一致，标题字形略有变化；已查看，不增加独立模型结果数量。 |

模型卡评测表是HTML表格，本轮全文提取逐行读完；没有单独的栅格评测图。Notebook只读40 cells教学源与代码，未把它内嵌历史输出截图当个人运行。新发现的DiffusionGemma只读概览正文，不声称完成它的架构图检查。
