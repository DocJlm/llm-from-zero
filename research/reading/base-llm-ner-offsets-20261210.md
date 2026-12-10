# 调试窗、请求窗和返回窗里的位置数

Datawhale《大模型基础》600 页测试版这次回到物理第 266、270–271、456 页及同提交的四份原始 PNG。第 270 页正文提到图 2.2，图与图题在第 271 页。逐个按上游 Git blob 识别原图；下述界面内容限于图内可见区域。[文件身份、尺寸与复算](base-llm-ner-offsets-20261210.json)

图 2.1 有三个红色标号，分别指向断点、调试启动按钮和单步操作。变量窗展开了 15,000 项列表中的第一条，字典含文本和实体列表，可见四个实体记录；第一项有起止位置和类型。图 2.2 的弹层显示字符及频次，底部变量栏标为 2,837 个不同字符；图中有滚动条。这些数字是上游调试窗在当时显示的值。本次没有取得这次调试运行的全部内存内容。[图 2.1 与数据说明](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/docs/chapter8/02_data_processing.md#L104-L118) · [图 2.2 与映射代码](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/docs/chapter8/02_data_processing.md#L288-L305)

该章第 298 行的规范化函数给出一张字符替换表。取其完整定义，在 Python 单独运行“Ａ⑩，站”，得到“A⑩,站”，“站”仍在下标 3。用同一输入改做 Unicode NFKC 会得到“A10,站”，“站”移到下标 4。训练样本代码逐字符生成标记，并把 end_idx 当作**含在实体内的最后一个位置**。若擅自改了规范化而继续沿用原标注下标，就可能把标记贴到一个逗号上。[样本转标签的位置规则](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/docs/chapter8/02_data_processing.md#L439-L462) · [本次执行的程序](base-llm-ner-offsets-20261210.py)

图 14-23 可见 JSON 文本输入和执行按钮。图 14-24 可见 HTTP 200、响应体中的业务码 0，以及两项完整实体的位置对 4、6 和 7、9。把原请求文本按 Python 的半开区间切片，这两项都能还原图中的实体；若把右端也包含进去，则会额外带入标点。第三项只露出一部分，响应框还有滚动区域。只能将这两项记作图中已核的返回，既不能推断全部响应长度，也不能由图中 200 推断预测准确率。[原始请求与响应图](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/docs/chapter14/03_docker_deploy.md#L262-L275)

本批新增的是四幅配图的阅读范围和一段固定规范化代码的复算。无服务调用、模型推理或整份语料重跑，新增教程路径数为零。[PDF 全文与图页的原始范围](language-base-pdf-final-scope.md)
