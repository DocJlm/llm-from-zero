# 从两幅图回到选模代码和原始笔记

Datawhale《大模型基础》600 页测试版使用固定提交 b46efecd456cde9b3b0a572d289996dd106a1425。本次重看物理第 216 页，核查物理第 531 页对应的原始 PNG。PDF、两篇配套 Markdown 与 PNG 均按 Git blob 对回清单。[文件与算术记录](base-llm-classification-ocr-20261210.json)

## 第 216 页的“更优”由谁判断

在 PDF 页脚 215 的训练流程图，前两个框显示英文渲染报错，第三个框在右侧截断。相同提交的 Markdown 第 13–27 行有七个节点、八条有向边。数据准备、建模、定义损失与优化器之后才进入循环。每轮训练接评估，再判断是否更优。是则保存后回到训练，否则直接回到训练。这一分支在纸面渲染中看不全。[原图定义](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/docs/chapter7/01_text_classification.md#L13-L27)

沿着箭头回查代码。“更优”是本轮准确率严格大于历史最佳，相等时沿用此前权重。保存文件中写的是模型参数。数据加载把上游的 test 划分传给 valid_dataset，每轮选模都使用它。若要在新文章上报告最终成绩，就需要预留另一批没有参与挑轮次的文章。课本可以用这段讲清命名、用途和样本身份的区别。本次静态核了上述入口。[数据来源](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/docs/chapter7/01_text_classification.md#L54-L61) · [验证集构造](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/docs/chapter7/01_text_classification.md#L265-L269) · [比较与保存](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/docs/chapter7/01_text_classification.md#L433-L452)

## 第 531 页的 OCR 示例能核到哪一层

在 1,413 × 649 原图中，左栏是手写电路笔记，中栏用带编号的区域框标出标题、正文和插图，右栏排出由文字、公式、电路图组成的页面。右栏第一幅电路到等效图之间有箭头；后半页用开关断开与闭合两种电流列等式，最后给出 k=3。原图足以核对三栏的数据流和这段排版结果，左栏若干细小下标仍只能按可读范围记录。[原始 PNG](https://raw.githubusercontent.com/datawhalechina/base-llm/b46efecd456cde9b3b0a572d289996dd106a1425/docs/chapter19/images/19_1_3.png)

能看清输出末行，还可以进一步问“这一行孤立出来足够解出 k 吗”。按右栏末式消去非零电流，并统一大小写符号，得到 $R_1+k^2(R_2+R_3)=4(R_1+k^2R_2)$。只保留这条等式，让 $R_1=R_2=1$，取 $R_3=6$ 时 $k=1$ 成立，两边同为 8。取 $R_3=10/3$ 时 $k=3$ 也成立，两边同为 40。这是另构的两组分数算例，用来说明复核原题还需要电阻条件。此次没有给 OCR 打整页准确率，也没有运行识别模型。[分数复算](base-llm-classification-ocr-20261210.py)

该 PDF 在原台账继续保留“全文文字和逐页视觉检查已完成，个别图像仅部分可读”的范围。本次细化两处配图和训练代码，新增教程数为零。[原始范围记录](language-base-pdf-final-scope.md)
