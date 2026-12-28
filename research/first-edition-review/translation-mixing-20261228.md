# 一样的分数能排到哪里，一样的总和能保住什么

以私有作者 `74b3c7728eb736d265fe6f2c5cb0bc0d5f83c58b` 复读五篇带读和 30 道自查题。上游复查仅限下列图表、方法段、文件字段与数值，不新增外部全文阅读。现有下载包按需取出，执行文件逐一比对，临时目录已释放。没有发布站点、运行上游权重或新增音频。

## 翻译的方向和评分分母

[程序](translation-counts-20261228.py)核对两份来源清单的 5 份 PDF 和两份冻结数据。[记录](translation-counts-20261228.json)保存输入散列、物理表行、分组统计与独立评分结果，不包含测试集原文。所有页号从 PDF 第 1 页起数。

- [Hunyuan-MT](../../docs/zh-cn/papers/hunyuan-mt1.md)复查[比赛系统论文第 5 页](https://aclanthology.org/2025.wmt-1.36.pdf#page=5)的 AutoRank 列。[官方总结](https://aclanthology.org/2025.wmt-1.22.pdf)第 14、18 页解释自动分的线性映射、片段微平均和名次范围。第 19、20、47 页定位同一系统同一方向。按文字流读取，70.3 后面可能紧接下一行的 7–8。核对三个表格的原页局部并按坐标重取横行，受限组为 2–3，全体和附录均为 5–6。四领域等权是 69.9，不能把它当作按片段平均的 70.3。另核[原报告表 10](https://arxiv.org/pdf/2509.05209v2#page=12)显示的两方向及均分。
- [HY-MT1.5](../../docs/zh-cn/papers/hy-mt15.md)复查[第 4 页的逐词元反向 KL](https://arxiv.org/pdf/2512.24092v1#page=4)和表 1 两个 WMT 数值。用自然对数重算原三候选及新二候选例子。固定乙前缀的访问率为 1/4，两个方向的加权代价约 0.0920、0.1277。这里仅描述一个指定预测位置。
- [Hy-MT2](../../docs/zh-cn/papers/hy-mt2.md)核[原表 4](https://arxiv.org/pdf/2605.22064v2#page=10)的 7B 行，按 4506 和 2838 行加权得到 83.13737。对[固定数据](https://github.com/Tencent-Hunyuan/Hy-MT2/tree/ff1903ecaa724e10951a23c16817a2413c752b35/IFMTBench/data)的 7344 行用 Python 和内存 SQLite 分别核复合键、三字段去重、中文和西班牙语指令的交集。1081 个已有编号对应 1072 个不同的原文与语言方向组合。不能由重复文本直接判定所有约束相同。相对每组都有七种版本的假设，实际少 223 行。正文代码直接在两份输入旁运行，打印 1081、1072、1037。4.07 个百分点使用教学假设，不是模型成绩。

另运行[预约通知实验](../../docs/zh-cn/labs/reservation-translation.md)的评分小包。8 题、7 条手写回答，语义严格通过 7/8，约束和联合通过均为 6/8。此包只检查教材自己的协议，没调用 IFMTBench 评委。

## 残差与专家

[另一程序](mixing-equations-20261228.py)核两份 PDF 的固定版本和相关段落。[实验结果](mixing-equations-20261228.json)保留 3 个缓存模式、20 轮归一化的原矩阵、比率及反推例子。

- [mHC](../../docs/zh-cn/papers/mhc.md)复查[原文第 8、14 页](https://arxiv.org/pdf/2512.24880v2#page=8)中理想上界和有限迭代的区别。正文用行内平方差和列归一化推导能量差。另以两个三阶置换矩阵、五个混合系数和 27 个向量，在 4860 种有理数组合上比对恒等式，含重复组合。Lab135 的 results.json 与原包逐字节相同。特定矩阵第一列和为 1.02439019，平方和约 1.00059472，不能从这一列读出谱范数的精确值。
- [Hunyuan-Large](../../docs/zh-cn/papers/hunyuan-large.md)核[原报告第 5–6 页](https://arxiv.org/pdf/2411.02265v3#page=5)公式和紧邻说明。以四个正批量比代入原式和化简式，分界为 4。把 0.31 当精确值才有反解 61.5，不能作为作者披露的批量设置。Lab145 的参考、路由和缓存检查结果文件分别与原包相同。42 次 CPU 前向，12 类坏缓存被拒绝，三种模式下共享与复制的去重存储分别为 4608 与 9216 字节。

## 如何复核

在原作者工作区执行两份 Python 文件，依赖已固定的本地一手资料、Git 对象、PyMuPDF 及 CPU Torch。两份程序采用[来源文件辅助程序](paper_inputs_20261228.py)与[按需取包程序](lab_archive_20261228.py)。后者读取的早期作者包还与本批提交逐包比对散列。沿用实际来源与许可，未将上游快照放入版本库。

[Markdown 检查](paper-render-20261228.mjs)传入 `translation-mixing-20261228`，按[六个新增小节](translation-mixing-20261228-probes.json)核原有标题、公式、站内页面和自查题计数。[五页渲染记录](translation-mixing-20261228-render.json)分别保存普通和搜索结果。paper-links、translation-lab、expert-cache、glm53-branch-interactions、search-markdown 五个测试文件共 24 项通过。这些结果不包含改后全站构建或线上检验。
