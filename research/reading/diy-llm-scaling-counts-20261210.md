# “约 70M”这一档，脚本实际数了什么

固定 `diy-llm` 缩放作业有一个扩展名为 `.text` 的 17 行配置说明，在 Markdown、Notebook、PDF 三份清单之外。它给出三套宽度、层数和头数。第一行用 `embedding params` 标记 12 × 层数 × 宽度平方。按实际实现，这一项近似计算重复块中的投影和前馈矩阵；它既不使用词表大小，也没有算位置嵌入。[固定配置](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment3-scaling/%E9%85%8D%E7%BD%AE.text)

从同一提交的分词器读出基础词表大小 50,257，沿训练构造传入长度 128 和四倍宽的前馈层。在 PyTorch 的 meta 设备上构建三次。逐模块数元素、调用实现自己的计数函数，并核查输入和输出权重是不同对象。

| 配置标签 | 重复块大矩阵主项 | 输入词表与位置嵌入 | 源码报告的非嵌入数 | 全参数数 |
| --- | ---: | ---: | ---: | ---: |
| 约 70M | 42,467,328 | 19,347,840 | 61,830,912 | 81,178,752 |
| 约 130M | 113,246,208 | 25,797,120 | 139,107,328 | 164,904,448 |
| 约 300M | 254,803,968 | 38,695,680 | 293,595,648 | 332,291,328 |

`get_num_params(non_embedding=True)` 扣去输入词表与位置嵌入，保留独立输出头。训练代码的估算分支把这个数和累计 token 数传给 FLOPs 近似。源文件中的“约”标签没有取代模型对象的实际形状。此次没有分配整套训练权重、运行前向或测量 GPU。配置说明已完整阅读，分词器只核文件身份与基础词表大小。[逐项来源范围](diy-llm-scaling-counts-20261210.jsonl) · [三档复算](diy-llm-scaling-counts-20261210.json) · [运行代码](diy-llm-scaling-counts-20261210.py) · [第 901 节](../../docs/zh-cn/course/09-modern-architectures/architecture-budgets.md#count-output-head)
