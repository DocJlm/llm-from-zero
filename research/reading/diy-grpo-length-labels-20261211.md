# 同一份长度归一化作业，为什么两个版本把优胜者写反了？

固定版本 Notebook 的第 190 个单元把 `masked_mean` 和 `masked_normalize` 的验证准确率分别写成 63.38% 和 69.37%。PDF 物理第 72 页依次写 69.37% 和 63.38%，后一行还有“+1.4%”。两份材料都指向同名的四幅图。PDF 把插图标签当成了可见文本，许多中文字形也丢失；方法名、数字和插图文件名在该页仍可辨认。[作业 Notebook](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment5-alignment/README.ipynb) · [同提交的 PDF，第 72 页](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment5-alignment/README.pdf#page=72)

回到 `val/acc` 原图，图例把青线标为固定分母，把橙线标为按有效长度取均值。按纵轴上 0.58 至 0.68 的六条刻度线标定，在两个最右端圆点中心读数，约为 0.694 和 0.634。图支持 Notebook 中两项数值的归属；用 Notebook 印出的数相减，差 5.99 个百分点。这里的图读数只能核对大致位置；精确到百分数小数点后两位的数值来自 Notebook。没有从像素反推答对题数、题目总数或重跑时的波动。[固定原图](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment5-alignment/images/grpo_length_norm_eval_acc.png) · [像素坐标和计算结果](diy-grpo-length-labels-20261211.json)

另一个容易混淆的地方是分母出现在哪里。第 190 单元的说明提到优势除以组内标准差。但对应驱动的这组循环只切换 `length_norm`，两次都沿用关闭标准差归一化的默认设置。帮助函数先得到逐 token 损失，再把每条回答的有效位置损失求和；前一方法按有效长度取均值，后一方法用固定常数 1,024 相除。两者在梯度归约时改变了每条回答的贡献。此处的两条准确率曲线不能证明某次打开标准差开关使训练变好。[实验配置](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment5-alignment/cs336_alignment/grpo_experiments.py#L602-L623) · [分母所在的源码行](https://github.com/datawhalechina/diy-llm/blob/3afe8d3883167c1417d796f50c24e1f039f34a01/coursework/assignment5-alignment/cs336_alignment/gpro_helper.py#L405-L412)

本次补核同一作业在两个版本间的标签差异，新增通读路径为零。原有 42 幅图的观察、CPU 小张量反传与 PDF 缺字范围均保留。[原有图表与反传记录](math-grpo-figures-20261210.md) · [本次核对程序](diy-grpo-length-labels-20261211.py)
