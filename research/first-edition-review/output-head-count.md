# 在第 901 节辨认参数总数和被扣除的嵌入

[正文练习](../../docs/zh-cn/course/09-modern-architectures/architecture-budgets.md#count-output-head)采用固定作业源码构造的三个模型形状，选第一档展开。词表矩阵与独立输出头各有 19,298,688 个元素，位置矩阵有 49,152 个；24 个块加最后一层归一化共 42,532,224 个。完整模型、排除输入/位置嵌入的标签和块内主要矩阵估算各有不同分母。[计算源文件及实际范围](../reading/diy-llm-scaling-counts-20261210.md)

普通构建的输入为 `c5dbb027b`，618 项测试通过。索引有 9,161 个目标，467 条查询中新增的两条均在首位找到本节。构建仍有大分块提示；公式与读者包另核 20,029 处和 148 份。浏览器从首页搜索，逐格读取六个数，回车展开、空格收起，并刷新锚点。三种模拟宽度各核三档字号。数字与再次创建的 PyTorch meta 模型各模块形状逐项相符。[生产构建](output-head-count-build.json) · [测试](output-head-count-test.json) · [搜索](output-head-count-index.json) · [实际成品结果](output-head-count-render.json)

此记录证明的是参数形状与普通成品的读者路径。训练性能、GPU 峰值、真实采样和公网访问均不在这次检查之内。
