# 落选专家的分数怎样影响路由梯度

共学讨论的提问者发现，先取两个最高分再做 softmax，与先对全体做 softmax、取两个最高概率、再按其和归一，算出的权重相同。回到固定版本的第 06 份 Notebook，零基第 12 格的参考路由器确实执行了最后一次除法。假定第二与第三名之间有间隔，令选中集合为 $S$。对入选项，权重等于 $e^{z_i}/\sum_{j\in S}e^{z_j}$。全体分母抵消了，反向传播也会经过这次除法。在这个局部区域内，落选的分数对这一加权输出的解析导数为零。[共学原问及 A6、A7](https://github.com/datawhalechina/llm-algo-leetcode/blob/518cc451c51a1e86d6e17f304147135d2a8cb379/team_study/part2_l1_202606/group_topic_2.md) · [06 路由练习、测试与参考代码](https://github.com/datawhalechina/llm-algo-leetcode/blob/518cc451c51a1e86d6e17f304147135d2a8cb379/02_PyTorch_Algorithms/06_MoE_Router.ipynb)

取四个分数的指数为 8、4、2、1；前两位专家分别返回 3 和 −3。实际执行第 06 份的路由类，令门控矩阵为单位矩阵，得到约 2/3、1/3 的权重，加权输出约为 1。所选两个分数的导数约为 4/3、−4/3。参考代码内部把 logits 转成 FP32，全局分母抵消后，两个落选分数仍有约 $-1.59\times10^{-8}$ 和 $-7.95\times10^{-9}$ 的舍入残差。省去最后一次归一化时，输出变为 0.8，落选两项的导数变为 −8/75 和 −4/75。这里比较的是路由打分；例子里的专家只返回常数，没有训练专家网络。

第 07 份 Notebook 的零基第 11 格通过 `scatter_add_` 累加**入选后归一化**的权重，然后除以 token 数；分配次数另除以 token 数乘 K。在上面的单 token 例里取辅助损失系数 1，两个入选专家的分配频率均是 1/2，辅助损失恒为 2，四项导数只有 FP32 尾差。保留分配频率，改用四个**截取前**的全局概率来算，损失为 1.6，第三项导数为 −16/75。两种写法需要不同的输入。[07 负载练习、测试与参考代码](https://github.com/datawhalechina/llm-algo-leetcode/blob/518cc451c51a1e86d6e17f304147135d2a8cb379/02_PyTorch_Algorithms/07_MoE_Load_Balancing_Loss.ipynb)

第 07 份的解说还把完全均匀时的值称为理论最小值。取三个专家、两个 token，每次选两个，两个 token 的指数得分分别为 (1,9,0.5) 和 (1,0.5,9)。第 0 位两次入选、两次都只分到 1/10。由参考函数实算，三个分配频率为 (1/2,1/4,1/4)，三个平均权重为 (1/10,9/20,9/20)。损失为 $3(1/20+9/80+9/80)=33/40$，小于均匀参考值 1。上游测试中的两组数据能区分那两个构造，无法证明这个下界。[输入、实际导数与反例](algo-moe-gradients-20261210.json) · [原单元提取及分数复核](algo-moe-gradients-20261210.py)

本次重读共学原问、第 06 与第 07 份 Notebook 对应公式、练习、测试和答案，CPU 实际调用两份参考定义。新输入、独立公式及比较代码为本书核查所作。既有正文与镜像映射继续沿用，新增独立教程数为零。[固定版本的许可说明](https://github.com/datawhalechina/llm-algo-leetcode/blob/518cc451c51a1e86d6e17f304147135d2a8cb379/LICENSE)

沿第 07 份文末的 Switch 引用，回查固定 v3 第 7 页公式 4–6、第 33 页图 14 的伪代码，以及 Mesh TensorFlow 的 `_switch_gating`。论文的 $f_i$ 按单个最大项计数，$P_i$ 汇总每个 token 对**所有**专家的原始概率。图 14 和对应实现先对专家轴求均值再乘 $E^2$；单个路由组内化简正好是 $E\sum_i f_iP_i$。辅助统计位于容量筛除之前。第 07 份作业改为每次选两个并累加选中后权重，故上面的 33/40 属于作业定义。已有第 907 节的四 token 例则用论文的 Top1 定义算到 0.964，两个反例的输入和分母可逐行区分。本次回查页码和代码，未执行 Mesh TensorFlow。[原论文第 7 页](https://arxiv.org/pdf/2101.03961v3#page=7) · [第 33 页图 14](https://arxiv.org/pdf/2101.03961v3#page=33) · [实现第 1344–1369 行](https://github.com/tensorflow/mesh/blob/e6798a2610a2c2f4c4cd236d8214422cb1ecc00a/mesh_tensorflow/transformer/moe.py#L1344-L1369) · [第 907 节既有例题](../../docs/zh-cn/course/09-modern-architectures/mixture-of-experts.md)
