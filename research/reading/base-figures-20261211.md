# 两幅黑图的原始动画与四处被截掉的图表

2026-12-11。接续 [600 页测试版的实际范围](language-base-pdf-final-scope.md)。固定到 [Datawhale 的 base-llm 提交 b46efecd](https://github.com/datawhalechina/base-llm/tree/b46efecd456cde9b3b0a572d289996dd106a1425)。这次只查下列七个物理页和对应的同版来源。[收据](base-figures-20261211.json)中的十个原件逐件核 Git blob、长度及 SHA-256。README 的许可段指向 CC BY-NC-SA 4.0。原图、原文件、导出的画面都没有编进本书或下载包。

## 黑图在原始动画里讲了什么

重新用 Poppler 渲染物理 5、31，两个题注上方仍是黑块。对照原始动画时，从零开始每隔 30 帧取一幅，另看各自最后一帧。检查所有抽出的画面，按帧序排成小图，未把间隔换算成固定秒数。第一份取 56/1,632 帧，第二份取 36/1,050 帧。均为抽看，未逐帧通读。

- [第 1 章引用处](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/docs/chapter1/01_nlp_intro.md#L33-L37)和[时间轴动图](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/docs/chapter1/images/1_1_1.gif)。抽到的第 0 帧为黑色，随后出现刻度。时间轴依次标出图灵测试、乔治敦与 IBM 的演示、ELIZA、SHRDLU、统计机器翻译、Word2Vec、Transformer、BERT、GPT-3 和 ChatGPT。年份的位置由点标出，说明文字在上方换页。末尾可见轴仍在，说明已退场。这个例子提醒我们导出静态教材时要选择有信息的画面。这里记录动图标签，没有用它作为各项历史事实的唯一依据。
- [第 2 章公式与题注](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/docs/chapter2/05_Word2Vec.md#L17-L37)和[词与文档的矩阵动画](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/docs/chapter2/images/2_3_1.gif)。先给行和列标词与文档，再把原矩阵移到左侧，右侧出现内维为 $k$ 的两因子，最后用体育词解释其中一个方向。另看第 990 帧原尺寸。按式 2.10，右因子 $H$ 的形状是 $k\times n$，一篇文档应沿一列读。该帧水平摆在第一行的 0.9、0.1 属于不同的列，不能据这一行断言第一篇文档恰好取这两个系数。下方给出的文档例子没有把省略位置的值全画出。

### 一篇文档的一列能直接读成概率吗

用一个独立的二阶例子核对。取 $X=\begin{pmatrix}2&1\\1&2\end{pmatrix}$，$U=2^{-1/2}\begin{pmatrix}1&1\\1&-1\end{pmatrix}$，$\Sigma=\operatorname{diag}(3,1)$。两个单位正交方向使 $X=U\Sigma U^\top$。若把奇异值并入左因子，右因子就是 $U^\top$。第二列有一个负分量。即使原矩阵没有负项，奇异向量的坐标也不能直接解释成概率。再同时反转两边的第二个方向，重建矩阵完全不变。用有理数对两次矩阵乘法与正交性逐项复算，结果在收据的 `svd` 字段中。这个算例没有把动画里省略的格子补成假数据。

## 四处裁切分别补到了哪一步

| PDF 物理页 | 同版材料 | 实际看到的部分 |
| --- | --- | --- |
| 88 | [交叉注意力图的源码](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/docs/chapter4/12_transformer.md#L13-L33) | 页面左边有编码器输出，右边在计算权重处断开。源码的另一条路把目标序列接到解码器状态，由它提供查询。上下文向量再指回目标序列。图里把权重到上下文画成一条边，讲公式时还需交代按权重汇合值向量。 |
| 129、130 | [表 5-4 的 HTML 单元格](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/docs/chapter5/14_GPT.md#L161-L211) | 页末和次页都丢了右列一部分。源表给出的比较依次涉及架构、可见范围、预训练目标、输入表示、长度、归一化、使用方法和任务。长度与归一化举的是特定代际。最后两行列举侧重的用途，不能读成其他用法一律不存在。 |
| 216 | [分类流程图的源码](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/docs/chapter7/01_text_classification.md#L9-L27) | PDF 出现列表不受支持的报错。源码从准备数据到建模、损失和优化器，再进入迭代、评估和是否更优的判断。更优则先保存，两个分支都回到迭代。图中没有终止条件，读者实现时要另写训练预算。 |
| 575 | [Seeker-Omni 架构图的源码](https://github.com/datawhalechina/base-llm/blob/b46efecd456cde9b3b0a572d289996dd106a1425/docs/chapter20/03_simplified_omni.md#L555-L615) | 页面可见词嵌入和带门的视觉投影相加。继续读源码可以看到 Dropout，带旋转位置与因果掩码的分组查询注意力，前馈层的门值相乘，两处残差，以及最终归一化、共享权重的输出头和分数。只核了图的连线，未由图推断实现已正确运行。 |

[复核脚本](base-figures-20261211.py)已在新临时目录再次渲染、抽帧，逐件核对保存的摘要。以上是对不同表示的补读。原 PDF 内的黑块和裁切仍在，既有记录列出的调试截图、OCR 小字与原作者明确省略的内容未据此补齐。
