# 基础资料的局部技术核查

核查日期：2026-09-19。这是阅读中的局部核查，不表示整个上游教程已经跑通。

## PyTorch 张量页

上游固定版本：`datawhalechina/thorough-pytorch@4fe55664dc6b37dd32d551a96e317a61ba69e83e`，`source/第二章/2.1 张量.md`。

该页将所有索引都称为共享内存，把 `reshape` 可能返回拷贝引申为“官方不推荐”，并将广播按实际复制讲述。2026-09-19 实际访问的官方文档说明：基本索引返回视图，高级索引读取返回拷贝；`reshape`、`reshape_as`、`flatten` 的调用者不能依赖返回值是否共享存储。共享存储和同一个 Python 对象也应区分。

来源：[Tensor Views](https://docs.pytorch.org/docs/2.14/tensor_view.html)，实际检查正文中 indexing 和 reshape 两段；未通读全部 API 链接。

广播从末尾维度对齐，匹配尺寸、尺寸 1 或缺失的轴，并可在不复制底层数据的条件下展开。正文可以先画概念上的重复值，但资源核算不能按已复制的输入张量计算。

来源：[Broadcasting semantics](https://docs.pytorch.org/docs/2.14/notes/broadcasting.html)，实际检查 General semantics 与数据不复制的说明。

本次运行环境未安装 torch；没有执行上游 PyTorch 单元，也没有以 NumPy 结果冒充 PyTorch 实测。后续教学实验需要在统一依赖环境中验证。

## 数学材料需要对照原文的位置

固定版本：`datawhalechina/math-for-ai@8a73d6b3c037981f575b877c77b7c7eda9ea32cc`。

- `docs/ch2/ch2_习题.md` 2.5(b)：系数矩阵写了 5 行，右边向量只有 4 项，当前题干无法组成同形的等式。需要找原版题目纠正，不应猜补缺失数字。
- `docs/ch2/ch2_3.md`：解误差 `||x-x*||` 与残差 `||b-Ax||` 要区分；相同解集可以有不同参数表达。
- `docs/ch2/ch2_8.md`：仿射映射可降维；保持维数的结论需可逆等条件。一般仿射子空间不是都叫超平面。
- `docs/ch2/ch2_10.md` 式 (10)：求和下标与自由下标不一致。按照前面的基变换定义，应得到 `sum_j f[k,j] b[j,i] = delta[k,i]`。
- 同页 2.1.1：右边的二次型是范数的平方，后两式左边遗漏平方。
- 同页 1.6 和后文：向量/余向量的 `(1,0)`、`(0,1)` 约定前后冲突；Kronecker 展开有顺序与重复列问题。正式书稿须重新推导，不能只修一个排版字符后照搬。

这些是按本批实际阅读全文得到的定位。图片本身、引用视频以及英文原版尚未核查，未将这些外部材料算作通读。

## 第三批 PyTorch 代码接口核查

- `source/第三章/3.6 损失函数.md`：KLDivLoss 的第一个参数应为对数概率；默认 target 是普通概率。batchmean 按批大小归一，与逐样本 KL 的通常定义一致。仅检查定义、约简和 warning 段：[官方 KLDivLoss](https://docs.pytorch.org/docs/2.14/generated/torch.nn.KLDivLoss.html)。
- `source/第三章/3.9 优化器.md`：当前 `zero_grad(set_to_none=True)` 默认把梯度置为 None。优化器对 None 会跳过该参数；零张量梯度仍可能触发动量等状态更新。因此原教程清零后不重新 backward 而连续 step 的示例不能跨版本直接解释。仅检查该 API 参数和三条行为说明：[官方 zero_grad](https://docs.pytorch.org/docs/2.14/generated/torch.optim.Optimizer.zero_grad.html)。
- `source/第二章/2.3 并行计算简介.md`：DDP 在常规训练步对梯度作 all-reduce，各进程用各自优化器更新一致的副本。初始化同步、buffer 广播与每步梯度归约需分开讲。仅检查此通信说明：[官方 DDP](https://docs.pytorch.org/docs/2.14/generated/torch.nn.parallel.DistributedDataParallel.html)。

以上为文档/静态代码核查，未实际执行 PyTorch 程序。其余具体问题见 foundations-003.jsonl；未把所有公式与上游原版完成逐式核对。
