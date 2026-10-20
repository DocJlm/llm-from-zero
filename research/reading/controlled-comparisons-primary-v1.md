# 1704采用来源：条件组合、共同背景与随机性层次

2026-10-20，父2eb94c84677dfbcdfea3ef22e15fa7e2a3a1ea23。服务1704与Lab118，不把来源获取、旧已读论文或代码执行重复登记为新通读。

## 当前阅读与排重范围

21a218读1701元数据与开头62行、1405元数据与开头70行、完整Lab115 README；用这些范围确认研究约定、配对计数与新四格设计的区别，没有重读全部前16编。当前课程计划仍要求1704的对照、消融、随机性与开发/确认设计；1411的内部干预和1405的统计计算采用回链，不再生成相同计算矩阵。

8618ba读旧`evaluation-uncertainty-primary.md`中Bouthillier的已有阅读说明；输出曾合并截断，不视为本轮完整再读。随后单独回到原页：94a1c6完整读p2文字，093c3e完整读p3、p14文字，e67fc9完整读p4文字与p10文件前52行。实际看p3、p14原页图，以及p4原页图。PDF仍是官方23页版891227B/SHA `7befbc13cc306daa9fa7dbff71b2c3da1aca245a22c7ebc1c7def28593ae857f`；本轮只记定点重读，不记整篇新通读。

| 来源 | 本轮实际采用范围 | 具体观察与限制 |
| --- | --- | --- |
| [NIST二水平全因子](https://www.itl.nist.gov/div898/handbook/pri/section3/pri3331.htm) | 网页L6—46文字/表格表示，3因素示例；未打开立方体图片 | 因素组合、标准排列和执行顺序不是同一对象。作者四格与0/1饱和表示自行推导，不从网页移植制造业响应值；不用其笼统正交性句子推断任意异方差记录的系数互不相关。 |
| [NIST随机区组](https://www.itl.nist.gov/div898/handbook/pri/section3/pri332.htm) | 网页L5—82文字及表格/加性表达 | 同一可控背景内安排条件有助于比较；执行块、来源簇与独立单位需要分开。本章不将其简单加性模型作为所有模型任务已满足的假设，也不扩写拉丁方/分数因子设计。 |
| [Bouthillier等MLSys2021](https://proceedings.mlsys.org/paper_files/paper/2021/file/0184b0cd3cfb185989f858a1d9f5c1eb-Paper.pdf) | 上述p2/3/4/14文字及p10范围段，p3/4/14图 | 训练内随机性、超参数选择及给定模型比较不同。p4横轴明确STD，不能把条长当可相加方差贡献；p14自己保留固定seed下仍未消除的数值波动。旧版软件限制不是本书现代库安装建议；p10框架不直接覆盖固定API。 |
| [Python3.13 random文档](https://docs.python.org/3.13/library/random.html) | 网页L7—52、L151—154：实例不共享状态、seed/getstate/setstate与random | “不共享状态”不等于统计独立证明；保存状态与只保存起始种子不同。网页当时显示3.13.16，实验实际3.13.7，分别记录；未读完整文档或MT论文，也没有研究安全随机数。 |
| [PyTorch v2.9.1 randomness源文](https://github.com/pytorch/pytorch/blob/v2.9.1/docs/source/notes/randomness.rst) | 既有文件前68行重读 | 相同seed不保证跨发布/CPU与GPU一致，其他库与独立Generator有自己的状态。本章只采用范围提醒，不复制尚未采用的整套CUDA/DataLoader设置。 |

官方MLSys当前出版页也打开核题名/作者和原PDF入口；不是正文阅读的替代。NIST全文书PDF、分数因子与其余检索结果未采用，不记阅读信用。当前来源HTML由591d38实际获取，三原件都在忽略目录`.references/research-methods/controlled-comparisons-v1/`；所有原件/选页身份见`research/manifests/controlled-comparisons-sources-v1.json`。

## 本书自己的推导与实验

四格表、三父材料权重、Q6集中贡献、两次删除差额、三格不能识别第四格的反例和概率尺度/对数几率尺度反例均为本书构造。0/1编码中乘积系数为差中之差I；不与−1/+1编码的不同缩放混称。条件平均作用采用明确的背景权重，不把系数当无条件因果归因。

Lab118的八题四格是32个作者给定的二元值；并非模型生成或人工评测结果。真实执行的是Fraction运算和Python私有Random实例：同种子但初始化示意多取一次后续改变；独立状态实例消除这项状态挤占。`study-design-v1.json`的真实任务、对照与训练扩展仍是设计、未执行，null身份和控制状态不补成假记录。

341cae在源文件冻结后执行八项检查、一次CLI、一次已有结果拒绝；6e81fe完整读测试输出与实际报告。原报告含Python3.13.7和输入/脚本SHA，题等权I=1/8、父材料等权I=1/12。三个命令已终止，无旧Lab或上游模型运行。没有真实训练/GPU/性能数字，也没有新的Datawhale通读信用。
