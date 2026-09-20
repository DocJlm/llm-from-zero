# 1209完整候选交接

2026-09-20。正文已完成，已停写，供root安排独立审读与正式接入；尚未网站验收或运行通信实验。

候选：`research/reading/training-systems-collectives-course-candidate.md`，43,844字节、733行，SHA256 `7b3fd23404ef765ad61243f4c2cb6e86f4abca22f1a3e9c1a2b05f42e1a70bf9`。

root已认可标题《多个进程怎样交换结果》、id `course-distributed-collectives`、order1209、正式目标 `/zh-cn/course/12-training-systems/distributed-collectives`。part与现行第十二编一致；未创建正式文件。

## 完成内容

完整10节：rank/group/device与root编号；同一四rank输入上的六原语；参与/顺序/shape/语义合同；SUM与有效目标分母；变长split转置与token行派发；归约/收集两阶段ring；小大消息、树与algbw/busbw；CPU Work/GPU stream与别名生存期；三层实验设计；六份完整推导/详解。

章节从数组的接收者和排列出发，不重复基础矩阵、反向传播或完整DDP推导。梯度归约、状态分片和专家派发保留具体承接点。源码接口和版本沿已封collectives研究，精确继承范围及身份列在 `training-systems-collectives-course-author-check.md`。

## 实际检查

作者全文回读并纸面核六题。一遍静态文档检查通过：108公式（27显示、81行内）KaTeX、Markdown AST/YAML、6details、3前置身份、2related、3正文内链，以及无虚构Lab/结果路径。没有用程序计算教材算例，没有导入Torch或运行通信。

CPU模拟61远程消息/7个ring快照/16检查、两进程Gloo的12应用collective发起以及GPU方案全部写成**设计**。1微秒和4ms两个时长明确是假设。正文没有Lab71编号、源码命令、报告路径、实测延迟/带宽或成功日志。真实实验制作不在本轮范围。

实际0模型、0自动求导、0数值模拟、0worker、0collective、0GPU、0benchmark；仅Markdown写作/解析、公式语法与文件身份/导航元数据读取。没有Git/网站/原研究修改。

## root接收时关注

正文较长的表和少数显示式仍需正式页窄屏排版；本轮不声明视觉通过。技术审读建议重点看src/group_src、reduce非根结果、all-gather完整尺寸、ring单向/双向、NCCL wait当前流与CPU完成的区别。正式接入可以分行排版，不应改变这些条件。

后续1210/1211/专家并行目前只用正文文字承接，未加入尚不存在页面的死链；未来页面可用时再接导航。本次三份Markdown已稳定，可按项目既有流程私有备份；“备份”不等于实验或网站验收。
