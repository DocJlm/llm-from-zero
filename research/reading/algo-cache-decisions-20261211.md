# 缓存容量、分组尺度和头宽的三次对照

这三份 Datawhale Notebook 已有逐篇记录。本轮再次定位原始文件，补看两幅第零格 SVG 并执行九个指定代码格；有标准答案的练习先载入参考实现再运行原测试。源文件及图的 Git blob 都已对回固定版本，图片不随教材分发。[逐文件标识和数值](algo-cache-decisions-20261211.json) · [执行格号与复算程序](algo-cache-decisions-20261211.py)

1. **增长图从历史字节数分出三种观察量。** 表示容量看每词元的表示宽度，组织效率看页数和尾页浪费，前缀复用看命中哪些历史。给原函数一个 129 词元的请求，每页 128 个位置，无论把可复用前缀设为 0 或 128，都要两页、尾页空 127 个槽。函数返回的表示字节没有随已匹配的前缀变化。图最右侧先固定工作负载，再测显存、延迟、吞吐和质量。[增长图与分页算例](https://github.com/datawhalechina/llm-algo-leetcode/blob/518cc451c51a1e86d6e17f304147135d2a8cb379/01_Hardware_Math_and_Systems/11_KV_Cache_and_Memory_Growth.ipynb)
2. **量化图将计算通路和缓存通路分开。** 两条通路都从尺度出发，末端再检查恢复值。原参考类在 CPU 上用 int8 整数码与 FP32 尺度模拟误差。它保存的尺度是 127 除以组内最大绝对值，恢复时用整数码除以这个尺度。给一行七个数，前四个绝对值至多 1，后三个中有 11。每四项一组需 7 B 编码和 8 B 尺度，合计 15 B，超过七个 BF16 数的 14 B；整行共用一个尺度只需 11 B。两种分组的均方误差分别约为 0.0000233、0.0006765。这是特定输入的精度与附加存储权衡，不能直接套到 DeepSeek 的打包 FP4 缓存或硬件 FP8 算子上。[量化图、原类及测试](https://github.com/datawhalechina/llm-algo-leetcode/blob/518cc451c51a1e86d6e17f304147135d2a8cb379/02_PyTorch_Algorithms/41_FP8_and_KV_Cache_Quantization.ipynb)
3. **配置别名只在前提成立时才能代用。** MLA 账本的解析函数优先读显式头宽，缺字段时退回隐藏宽度除以查询头数。用固定 Qwen3.5-0.8B 的文本配置，显式值为 256；只在内存副本删去这一项，原函数会从 1,024 ÷ 8 推出 128。在 1,536 个位置、6 个普通注意力层、2 个 KV 头、BF16 下，原容量函数分别给 18 MiB 和 9 MiB。若头宽正确，却把 24 个主干层全填为普通注意力，则变成 72 MiB。必须先核清哪些层保存这种 KV，以及它们实际的投影维度。[MLA 账本与别名回退](https://github.com/datawhalechina/llm-algo-leetcode/blob/518cc451c51a1e86d6e17f304147135d2a8cb379/02_PyTorch_Algorithms/71_MLA_KV_Cache_Architecture_Benchmark.ipynb) · [对应读者章节](../../docs/zh-cn/models/qwen-hybrid-state.md#state-and-kv)

这批新增两个实际图像阅读条目，三份原有 Notebook 的全文计数不重复增加。原测试和新增输入均在 CPU 上执行，未进行 GPU 性能测试。
