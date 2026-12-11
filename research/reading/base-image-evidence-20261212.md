# 九页旧图能补到哪一步

2026-12-12，回到 Datawhale《大规模语言模型：从理论到实践》的同一提交 `b46efecd456cde9b3b0a572d289996dd106a1425`。重看测试版 PDF 的物理第 266—270、456、520、531、547 页。[上游署名及 CC BY-NC-SA 4.0 说明](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/README.md)按原项目保留。这里记录观察与独立复算，不分发配图、数据、教材原文或上游代码。原项目的许可说明不自动适用于其引用的每份第三方材料。

[核对程序](base-image-evidence-20261212.py)与[本次结果](base-image-evidence-20261212.json)先按[固定清单](../manifests/datawhalechina--base-llm.json)核 Git 对象和长度，再检查插图路径、物理页、图像对象和内容。用 Poppler 逐页渲染上述九页，另用 PyMuPDF 放大查看五处。原 PDF、对应的五篇 Markdown 与七幅 PNG 分别保留摘要。同样的画面在 PDF 内可能采用另一种压缩方式，比较的是解码后的颜色和透明度。

## 调试器看到了什么

- 物理 266 页，[图 2.1](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/docs/chapter8/02_data_processing.md#L110)。第一条记录展开后有正文和四个标注，每个标注同时存类型、起点、终点和原文。标注按原文件顺序的起止对是 (3,7)、(9,13)、(16,33)、(35,38)。第一段长五个字符，终点 7 本身也要读。转成 Python 切片要取到 8 之前。展开区是 15000 条记录中的一条。
- 物理 267—269 页。先从单个训练文件收集类型，再合并两个文件，排序后为每类按 B、M、E、S 分配四个编号，另留 0 给 O。图上的字典只展示前三类。九类合计 37 个标签，和配套文件一致。排序只固定了同一组类型的编号方式，不能保证新增类型以后旧编号不变。
- 物理 270 页，[图 2.2](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/docs/chapter8/02_data_processing.md#L291)。弹窗里的 2837 是训练文件中规范化前的不同字符数。另对回十二个可见计数，包括全角逗号 28101 次、句号 14938 次、右全角括号 5723 次、左全角括号 5614 次。后续代码增加了规范化、验证文件和特殊符号。最终表长见[第八章实算](base-ner-spans-20261212.md)。这里补核了样本与计数，没有把截图外的调试会话算成已看。

## 截图里能读到两条半

物理 456 页，[图 14-23 和 14-24](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/docs/chapter14/03_docker_deploy.md#L262)。请求正文和返回的原文相对应。响应里前两条结果的类型都是 `sym`，范围为 [4,6)、[7,9)。第三条只看得到一个字符、类型 `bod` 和起点 14，滚动区域的底部没有给出终点，也不能由截图知道总条数。若按[对应的解码函数](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/code/C14/ner_deployment/predict.py#L57)处理单字符标签，预计终点会是 15。这一项是从源码推得，未作为读到的字段录入。没有运行服务、模型或容器。

物理 520 页，[图 16-10](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/docs/chapter16/02_threat_modeling_analysis.md#L176)。四个界面都只截取了当时可见区域。截图能说明输出有重复现象，不能给出完整序列长度、结束原因、资源峰值或成功比例。只比对静态画面，没有复写提示、逐个数重复符号或向服务发请求。七幅图中只有这一幅含独立的 PDF 透明度蒙版。蒙版与 PNG 透明度逐像素相等。RGB 有 7475 个位置不同，其中 7278 个完全透明，剩余 197 个位置的最大通道差为 1，完全不透明区域相同。其余六幅 RGB 全部相同。

## 抄到等式，就能抄到唯一答案吗

物理 531 页，[图 19-3](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/docs/chapter19/01_multimodal_definition.md#L128)。左边是手写笔记，中间标了阅读区域，右边是识别结果。放大后可对照出上半部分的平方比，和下半部分开关两态的电流倍数。右边下半段交替出现小写 k、大写 K。为核算，先假设两者表示同一正数。按右侧末行、消去非零电流，得到

$$
R_1+k^2(R_2+R_3)=4(R_1+k^2R_2),\qquad
k^2(R_3-3R_2)=3R_1.
$$

右端写有结果 3。仅凭图中可见的等式，取三个电阻数值 (3,1,4)，k 取 3 时两边都为 48。换成 (4,1,6)，k 取 2 时两边都为 32。两组是为检查信息是否足够而构造的数。它们说明还需要原题条件，不能据此指认识别器抄错了答案。上半部微小手写下标、原题和原始扫描件仍未逐字核对。没有运行 OCR。

物理 547 页，[图 20-5](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/docs/chapter20/01_blip2_llava.md#L69)。原图里的框、对话、详细描述和推理四处确实印着省略标记。此次增加图像对象 6609 与原 PNG 的像素对照。同例的展开内容沿用[先前对附录表 14 的核查](base-llm-llava-table-20261211.md)，没有将补充内容记到截图上。

## 怎样复核范围

脚本默认从 `.references/datawhalechina/base-llm` 取原件。第 16 章的图在 `.references/base-llm-figures-20261212/docs/chapter16/images`，第 20 章的图在 `.references/base-llm-llava-20261211`。在具备对应快照、Poppler、PyMuPDF、Pillow 和 NumPy 的环境，从仓库根目录运行 `python -B -X utf8 research/reading/base-image-evidence-20261212.py`。已从临时目录独立重做九个整页及五处局部渲染并核对摘要。渲染器版本变化可能影响 PNG 字节，原图与 PDF 对象的比较另外计算。

新增通读篇数为零。上述补看不改变[整份 PDF 的范围记录](language-base-pdf-final-scope.md)，尤其不填补滚动区外的信息。
