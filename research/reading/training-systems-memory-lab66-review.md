# Lab66 预设计：saved tensors 与统计定义审读

2026-09-20。全文读 root 当前 `research/reading/training-systems-execution-design.md`，另读 root 提出的 weakref 修订消息。这里只核定义和固定2.8接口，不审 decoder 全部实现，不运行任何 Torch、数值或设备实验，不修改设计。

## 可以采用的部分

- hook/control 各两步，复用相同 decoder 与输入，只比较观察是否改变计算，不从两步 loss 推论能力进步。
- 参数、梯度、Adam 两矩的61952字节明确是条件数组账，不是峰值；step按29个Parameter对象单列。
- forward hooks只存普通元信息，不把输出保存在容器中；历史地址不能直接当时点活跃并集。
- backward默认释放保存资源，并不代表模型参数、loss、logits或其他外部引用都消失。

参数总量1936与29对象在此继承 root 的设计，不宣称本审读重新完整审过 decoder 或执行过参数计数。矩初始化和step dtype 则直接回核了固定2.8源码。

## 实施前需固定的观察口径

**pack返回与生命周期。** `graph.py:238–319`明确允许`pack(t)->t.detach()`，禁止返回值持有原输入Tensor引用以避免引用环；unpack返回同值/shape/dtype/device的Tensor。detach对象共享底层storage，是有意的保存，不是又拷贝一份数据。metadata容器不持原Tensor或packed的强引用。pack/unpack不原地修改输入。

**优先简单事件账。** pack记录只承诺“本次前向曾登记的保存槽及其当时storage元信息”。一次保存有一个pack，unpack可以被调用多次；两个槽可共享storage，保存内容可能含权重或输入。它不能直接回答前向结束活跃量，更不能回答整个训练峰值。

**若采用weakref时点集合。** root 提议弱引用autograd实际保存的`packed=t.detach()`，而不是只弱引用原t，这是正确的对象选择。在阶段边界临时读取仍有效的弱引用，同一时点按(device,storage起始地址,nbytes)归并；结果限定为“本检查点仍可经本观察器packed弱引用访问的storage集合”。dead只说明这一包装对象不再可达，其他别名可能还持底层storage，不能称已释放字节。官方合同不保证包装对象寿命代表所有底层数据寿命。读取后清掉临时强引用，避免列表、生成器、闭包或最后循环变量跨过边界。该观测不是全体活跃Tensor枚举，不必增加训练臂。

**hooks作用范围。** 应覆盖模型和loss的前向构图，否则名称要限定到实际观察的部分；例如只包model不能称含交叉熵保存数据的完整前向。对照臂与hook臂比较loss、梯度、更新参数和状态；不要求Python包装对象个数一致，因为hook可以改变打包路径。

**观察状态不要插入状态。** Optimizer的state是defaultdict(dict)。只读观察用`state.get(p)`，不用`state[p]`给未初始化参数生成空字典。报告区分“字典项存在”和“矩张量已创建”。

**dtype、清梯度和快照要明确。** 固定模型float64不等于固定全局default dtype；非capturable/fused的step依全局默认dtype取float32或float64，且放CPU。记录/固定global default dtype有助说明初始化和step；不提前猜测。使用哪一种zero_grad必须显式写明。若对照需要clone参数/梯度/状态，它们是观察器额外副本；不得把工作模型的数组账叫整个进程实际峰值。比较快照保留多久影响可达性，设计应写清比较副本不参与saved packed集合与工作状态账。

## 证据范围与未验项

直接证据：固定提交`ba56102387ef21a3b04b357e5b183d48f0afefc7`的`torch/autograd/graph.py:238–319`，`notes/autograd.rst:752–899`，`tensor_view.rst:1–100`，`adam.py:1–271,345–539,882–969`，`optimizer.py:211–217,372–406,997–1050`。具体SHA与实际全文/部分范围见本包reading-ledger。

本次意见已消息交root和KL独立审校代理。尚未执行weakref方案、查看pack数量、核某个具体中间Tensor最终寿命、比较hook数值或测内存；这些属于后续获批实现。当前没有因此增加实验预算的要求，也没有建议为观察器另造释放追踪框架。
