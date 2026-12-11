# 少搬 384 MB 能直接读成快了 384 倍吗

2026-12-11。补读 Datawhale llm-algo-leetcode 固定提交 `518cc451` 的[编译图册](https://github.com/datawhalechina/llm-algo-leetcode/blob/518cc451c51a1e86d6e17f304147135d2a8cb379/topic_discussion/compiler_graph_optimization/07_visual_assets.md)。页中六处各标为待生成，结尾写已补齐。按六个文件名对回[同版资源目录](https://github.com/datawhalechina/llm-algo-leetcode/tree/518cc451c51a1e86d6e17f304147135d2a8cb379/docs/public/topic_discussion/compiler_graph_optimization)，逐件核 Git blob，渲染后查看。部分文字超出框、被后面的框盖住或在画布边缘截断，另从原件的 text 元素核对相应长句。未把渲染图和上游快照放进读者包。

| 图 | 实际观察与对应问题 |
| --- | --- |
| graph_to_backend_chain | 高层图到融合、降级到低层表示、后端与测量依次列出。若只看图节点数，还不知道中间张量在哪里物化。 |
| fusion_cost_map | 两个算子之间的中间值涉及分配、布局交接和访存。图下半部另问后端能否保留合适的内核形状。 |
| lowering_schedule_ladder | 高层表示之后单列合法化、显式循环与存储、调度、生成代码。合法的变换还可能产生过多同步。 |
| backend_constraint_map | 从布局、内核形状、启动方式追到寄存器和片上容量。布局转换和占用率下降会改变代价。 |
| divergent_optima_board | 同一张图在两个后端可以选择不同的融合范围和分块。上面一条路着重减少启动，下面一条路受资源限制。 |
| compiler_benchmark_decision | 先固定负载，比较实现并解释差异，随后才决定继续、调整、切换或放弃。没有工作负载时，图本身给不出接受结论。 |

## 两种不同的中间数

复读 [09 AI 编译器与计算图优化](https://github.com/datawhalechina/llm-algo-leetcode/blob/518cc451c51a1e86d6e17f304147135d2a8cb379/01_Hardware_Math_and_Systems/09_AI_Compilers_and_Graph_Optimization.ipynb)与 [19 算子融合导论](https://github.com/datawhalechina/llm-algo-leetcode/blob/518cc451c51a1e86d6e17f304147135d2a8cb379/01_Hardware_Math_and_Systems/19_Operator_Fusion_Introduction.ipynb) 各 13 个格子的教学文字和源代码，分别按原序执行第 6、9、12 格，格号从 1 数。两个文件均已有阅读身份，本次补算不增加份数。

第 09 份的 `graph_cost` 取原操作数 $n$ 和融合后的分组数 $g$，把 `intermediates` 记为 $\max(n-g,0)$。对一条没有分叉、同组内不落地的链，在 $1\le g\le n$ 时，$n-g$ 恰好是被消掉的内部边界数，剩余边界却是 $g-1$。计算原格子给的三个方案，可以看到差别。

| 分组数 | 原例布局改写数 | 原公式的中间数 | 原公式总分 | 实际还需要交接的组间数组数 |
| ---: | ---: | ---: | ---: | ---: |
| 4 | 0 | 0 | 4 | 3 |
| 2 | 1 | 2 | 5 | 1 |
| 1 | 1 | 3 | 5 | 0 |

若都不改布局，原式正好给 $g+(4-g)=4$。无论在哪两步间切开，分数都不变。第 12 格还用几个主观约束相加决定后端。把输入全设为 1，三个结果同为 3，代码挑排在前面的 CPU。这里没有三个后端的速度测量。

## 先问 384 的单位

第 19 份的 `memory_traffic` 只数中间数组的一写一读。四次一元操作，每个数组 64 MB，若四步分开，需要 $3\times2\times64=384$ MB。把四步合并，中间往返变成 0。原例把第二个数用 `max(fused, 1)` 改成 1，再做整除得到 384。真实分母为 0，无法形成这里的倍数。换一种大小单位，按同样做法会得出另一个数。

再把最初读入和最后写出的一对 64 MB 加回来。在不引入重排、分叉、额外读写或重算的约定下，四组、两组和一组分别为 512、256、128 MB。首尾比较，逻辑传输量之比为 4。这个比值不能直接换成运行时间比。最后一格 `fusion_decision` 里固定前两项为真，只把名为 `needs_reorder` 的布尔量从假改成真，返回值也从假变真。需要重排及可以高效重排是两个不同条件，不能据这个演示就把重排当成收益。

## 给每一次读写留下地址

从[本书 Lab69](../../labs/69-kernel-tiles/mechanisms.py)重跑 13 项双输入向量加法，核对 26 次读和 13 次写。该向量作为下一段一元链的起点，它自身的访存另外记。对每个元素依次加二、乘三、取与零的较大值、减五。三个可能的切口各取保留或消掉，得到八种分组。每组读一次输入、写一次结果。额外三个超出长度的位置始终不读写。

所有分组的 13 个答案都和直接公式相同。按组数从一到四看，读写总元素数为 26、52、78、104。去掉首尾 26 个，剩余数与第 19 份中间往返公式逐项吻合。这里是教学程序里的逻辑数组操作，没有运行 GPU 编译器，也没有量 HBM 流量或延迟。[课程中的地址与掩码](../../docs/zh-cn/course/12-training-systems/kernel-tiles.md)

[取图程序](algo-figure-sources-20261211.py)的 `--reading compiler` 分支把原图、渲染件与来源记录放在 `.references/algo-compiler-figures-20261211`。两次用 `python -I -B -X utf8 research/reading/algo-compiler-20261211.py` 跑[对照](algo-compiler-20261211.py)，[八种切分及原格子输出散列](algo-compiler-20261211.json)逐字节相同。
