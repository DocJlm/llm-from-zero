# 1203 Roofline完整候选交接

日期：2026-09-20。状态：完整作者候选及有限检查已完成，保留`status: draft`，交root接入第十二编；不等同于网站验收。作者现停止修改以下正文。

## 交付身份

| 路径 | 字节 | SHA256 |
|---|---:|---|
| `research/drafts/training-systems-roofline-chapter.md` | 34,791 | `06f37326e61ff51e5134e6fd233fe15554729cc8decd7457e95155d04c2e0c91` |
| `research/reading/training-systems-roofline-chapter-check.md` | 9,908 | `abb73bd9c50f757726ba4449ae0efe98aa35222326a414e7c89e543f0a88b654` |

本交接文件不自包含自身SHA，避免循环身份；回传时另给实际文件SHA。没有另建冻结脚本或修改旧研究冻结清单。

## 内容完成范围

1. 从学习助手一层的加偏置、缩放、ReLU三步前向出发，逐项解释28N/12N字节；融合未减少这些算术，但可能减少往返。明确只算前向，反向保存与重算另有条件。
2. 用寄存器、片上共享内存/缓存、设备显存、主机及互连建立存储边界；有限解释SM、kernel、线程块、warp与访存合并，不扩成CUDA教程。
3. 给出F、Q、P、B单位和口径，区分驻留容量与执行累计流量；从两个不等式推导时间max下界与速率min屋顶，交点为P/B。
4. 用同一组假想2 TFLOP/s、100 GB/s条件算升级计算/减少流量；用FP32方阵64、256解释复用潜力；所有时间均为带条件下界，无实測速度主张。
5. 解释相容精度/稀疏/指令路径、经验带宽不等于无条件上界、GB/GiB与请求/物理流量；落在斜线区域不证明实测通道饱和。
6. 严格串行例中分段2 ms与总资源项1.1 ms的区别；整体强度按流量加权、相同计数与同一接口才可合并；Amdahl固定比例和扩卡外推条件。
7. 六道详解覆盖融合、容量/流量与单位、屋顶选择、理想矩阵流量、阶段约束、精度分母与Amdahl/异步计时。

完整实际读取范围、定点CUDA新采用段、原研究身份、一次数值执行和渲染首次失败均在check记录。沿用此前全文论文研究，并未把本次笔记回读申报为新一轮通读；没有重新普查资料。

## 接线合同

- ID：`course-compute-and-bandwidth`；order：1203。
- 约定正式路径：`docs/zh-cn/course/12-training-systems/compute-and-bandwidth.md`。
- 前置1201：`course-training-step-execution`，标题《一次参数更新，程序到底做了什么》，同目录`training-step-execution`。
- 前置1202：`course-training-memory-lifecycle`，标题《为什么能加载，却不能完成一次更新》，同目录`training-memory-lifecycle`。
- 第九编已有前置：`course-architecture-budgets`，`/zh-cn/course/09-modern-architectures/architecture-budgets`。
- 现存正文链接还有第七编`/zh-cn/course/07-first-training/moving-training-to-gpu`。三个related ID已核存在。

1201/1202是root批准的整批路径；作者静态检查当时文件尚不存在，检查按明确待接线路由处理。root后续告知两页已落正式目录，正式整批核查由root完成。正文HTML维护注释也保留这一接入状态；root正式制作时可去掉draft标识和该维护注释。

## 检查结果与边界

- 一次标准库数值进程：10组算术和正文唯一Python块实际执行，通过；0模型、0训练、0GPU、0硬件benchmark。
- 原稿136处公式：24显示+112行内，严格KaTeX且实际Markdown渲染一致；六个解答展开块通过。最初表头紧贴英文的上标未被识别，已经改成纯文本除法单位；失败事实见check。
- 最终按独立审读补练习5同FLOP/同存储边界条件，未改公式/数值/代码；前后公式与代码组合SHA相同。未为文字修订重跑数值。
- 未做全站build、浏览器、手机宽度或插图验收，没有把未完成范围写成通过。root正在另制带条件、空心算例屋顶点的SVG，该图不在此稿/此检查包内。

只改授权的这三个文件，没有操作Git、docs、catalog或labs，也未改任何原始资料与旧冻结包。后续root按此稳定身份接入、排版和私有备份。
