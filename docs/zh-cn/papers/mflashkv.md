---
id: paper-mflashkv
title: 带读 MFlashKV：换成 SSD 以后，哪一行数字能比较
description: 从一次 4 KiB 缺块读到图 13 的并发实验，区分容量单价、每 token 等待时间和满足延迟门槛的最大吞吐。
kind: paper
part: 长上下文推理与存储
order: 387
originalTitle: "MFlashKV: LLM Model and Storage Infrastructure Co-Design for High-Performance Sparse Attention Serving"
originalUrl: https://github.com/MiniMax-AI/MFlashKV/blob/bb41d635687cb3e2e5ae3ab09d13bcba4e5e1ae8/docs/MFlashKV-MiniMax.pdf
sourceChecked: 2026-12-11
prerequisites:
  - id: model-minimax-m4
    title: M4 的索引分支与共享 KV
    link: /zh-cn/models/minimax-m4
related:
  - lab-lookahead-kv
  - model-minimax-m4
  - course-inference-cache-allocation
sources:
  - title: MFlashKV 系统报告
    url: https://github.com/MiniMax-AI/MFlashKV/blob/bb41d635687cb3e2e5ae3ab09d13bcba4e5e1ae8/docs/MFlashKV-MiniMax.pdf
    version: bb41d635，图 1、7、9、13，表 2–3，第 21 页的负载设置。
  - title: MFlashKV 发布说明
    url: https://www.minimax.io/blog/mflashkv-open
    version: 2026-12-07，单位容量成本的价格月份与公开引擎范围。
---

# 带读 MFlashKV：换成 SSD 以后，哪一行数字能比较

论文里有两句话，读起来像在回答同一个问题。一句说换用 SSD 后每 GB 便宜了约 99%，另一句说解码能接近全显存的速度。如果顾客问“我这次生成一千个 token 会便宜多少”，这两个数字够用吗？

先写下你想比较的对象。一 GB 是容量，一次输出 token 的毫秒数是时间，一秒内整个系统吐出的 token 数是吞吐。容量便宜，可能容纳更多同时活跃的会话；一个会话要等多久，还要看它什么时候提出读请求、读多少、读能不能藏进计算窗口。

## 顺着图 9 找真正离开显存的数据 {#bytes-on-a-miss}

图 9 上半部是索引，常驻高带宽显存 HBM。每个 16-token 块的索引从 4,096 字节压成 288 字节，先用它选出要看的块号。下半部是注意力主路的数据，每块 4 KiB。命中了就复用显存里的主路块；缺了才向 SSD 发起读取。图中每个读请求的箭头来自下半部。

例如主路这次要四块，其中三块已经在显存，本步要补 4,096 字节。即使索引压得更小，这个缺块也不会缩成 288 字节。若有人把“每个被选块”都乘上 SSD 页大小，请他先写出本步的驻留集合。这个小检查正是[缓存实验第一步](../labs/lookahead-kv#cache-walk)要做的事。[原文图 9](https://github.com/MiniMax-AI/MFlashKV/blob/bb41d635687cb3e2e5ae3ab09d13bcba4e5e1ae8/docs/MFlashKV-MiniMax.pdf#page=15)

## 图 13 比的是哪一种工作负载？ {#sessions-and-turns}

作者记录了 429 条 DeepSWE 会话，共 51,225 个请求，再以闭环方式重放，每条会话有十个副本。一次会话按记录中的思考间隔发出下一轮请求。平均请求的 114.4K 个输入 token 中，约 113.8K 来自先前历史，新输入约 0.65K。四舍五入后的两项加起来不必与显示总数的末位完全相等。

测试将预填充与解码分开，三个预填充实例和一个覆盖 16 个数据并行注意力 rank 的解码实例参与运行，32 个 SSD 分布在四个节点。各系统重放记录中的输出，并对推测解码采用相同的模拟接受过程。这一设计能让不同存储路径面对可比的服务请求。拿这份输出记录无法评价生成答案是否更有帮助。[工作负载与部署，第 21 页](https://github.com/MiniMax-AI/MFlashKV/blob/bb41d635687cb3e2e5ae3ab09d13bcba4e5e1ae8/docs/MFlashKV-MiniMax.pdf#page=21)

表 2 给出各基线的用意。全 HBM 组用来观察显存足够时的延迟差；MFlashKV 的 DRAM 变体保留提前选块和缓存策略，改用主机内存作后备层；Janus 代表另一种 SSD 预取调度。同一负载上换比较对象，回答的问题也会变。[原文表 2](https://github.com/MiniMax-AI/MFlashKV/blob/bb41d635687cb3e2e5ae3ab09d13bcba4e5e1ae8/docs/MFlashKV-MiniMax.pdf#page=22)

## 14.2 与 17.1 毫秒各是哪一组？ {#same-load}

图 13 的行表示并发会话数。列 (b) 报告全系统输出吞吐，单位为千 token/秒；列 (c) 的 P50 TPOT 是按请求统计的每输出 token 用时的中位数。读同色柱子前先对齐所在行。

| 并发会话 | 方案 | 输出吞吐（千 token/秒） | P50 TPOT（毫秒） |
|---:|---|---:|---:|
| 768 | 全 HBM | 38.8 | 14.2 |
| 768 | MFlashKV，SSD | 38.5 | 14.2 |
| 1,152 | MFlashKV，SSD | 47.6 | 17.1 |
| 1,536 | MFlashKV，SSD | 51.6 | 21.2 |
| 1,920 | MFlashKV，SSD | 53.8 | 23.1 |

在 768 并发上，两个 P50 都显示 14.2 ms，用图中已舍入的吞吐相除，$38.5/38.8\approx99.2\%$。正文报告约 99.3%。改看 1,152 并发，SSD 方案的吞吐增加，同时自身的 P50 从 14.2 升到 17.1。图中这一行没有列出全 HBM 的 P50；不能把 768 并发的全 HBM 延迟挪过来配对。若要回答最慢一部分请求如何变化，还要去读同图的 P90、P99 列。[原文图 13 与 §8.2](https://github.com/MiniMax-AI/MFlashKV/blob/bb41d635687cb3e2e5ae3ab09d13bcba4e5e1ae8/docs/MFlashKV-MiniMax.pdf#page=22)

## 延迟门槛一改，哪一组吞吐还能用？ {#latency-gate}

服务约定先写“P50 不超过 20 ms”。在上表 SSD 的四个负载点中，只有 768、1,152 并发合格，最高合格吞吐是 47.6K。放宽到 25 ms，1,920 并发也合格，最高变成 53.8K。表 3 的两列正是这样读出来的。下面这段 Python 可以直接用显示值复算：

~~~python
points = [(768, 38.5, 14.2), (1152, 47.6, 17.1),
          (1536, 51.6, 21.2), (1920, 53.8, 23.1)]
for limit in (20, 25):
    allowed = [row for row in points if row[2] <= limit]
    print(max(allowed, key=lambda row: row[1]))
~~~

第一个元组应为 `(1152, 47.6, 17.1)`，第二个为 `(1920, 53.8, 23.1)`。Janus 在作者测试的四个负载点上 P50 均高于 25 ms，表 3 用横杠表示该列没有合格点。它在图 13 确实输出了 token。此表取的是**已测试范围内**的最大值，不能外推更高并发时的极限。[原文表 3](https://github.com/MiniMax-AI/MFlashKV/blob/bb41d635687cb3e2e5ae3ab09d13bcba4e5e1ae8/docs/MFlashKV-MiniMax.pdf#page=23)

## 怎样把 99.4% 换回它的单位？

图 1 给出作者采用的两项单价：HBM 每 GB 220 美元，SSD 每 GB 1.25 美元。用同一单位算 $1-1.25/220\approx99.43\%$，是单位**容量**的估算差。发布文给出的价格口径为 2026 年 11 月均价。解码仍使用加速器、显存、网络、存储节点和电力。要估算一次请求的总账，至少还需各层驻留量、服务负载、设备使用时长及相应单价。[原文图 1](https://github.com/MiniMax-AI/MFlashKV/blob/bb41d635687cb3e2e5ae3ab09d13bcba4e5e1ae8/docs/MFlashKV-MiniMax.pdf#page=1) · [作者的价格说明](https://www.minimax.io/blog/mflashkv-open)

<details><summary>若窗口能完全盖住一次读，文件还要读吗？</summary>

只要主路需要的块缺失，数据仍要传输。完全重叠消去的是主路到达后额外等待的时间。同一条请求序列在实验中调大计算窗口，检查文件读取次数和累计字节是否改变，再检查等待格数。[实际文件读取与假设时钟](../labs/lookahead-kv#two-clocks)

</details>
