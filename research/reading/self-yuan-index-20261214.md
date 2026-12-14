# 表格连续写零，模型就学会了吗？

在 [Yuan2.0 第 05 篇](https://github.com/datawhalechina/self-llm/tree/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/Yuan2.0)里，作者把两张表分别放在修改前后。第一组的角色问答只输出一串未知标记，第二组能答出角色身份。两张表末尾却都写着零。把同目录两份 Notebook 的已保存表格也排进来，差异更清楚。

| 来源 | 第 10 步 | 第 20 步 | 第 30 步 | 第 40 步 | 第 50、60、70 步 |
| --- | ---: | ---: | ---: | ---: | --- |
| 图 889，修改前 | 2.8617 | 0 | 0 | 0 | 均为 0 |
| 图 891，修改后 | 3.9303 | 0.9403 | 0.0674 | 0.0001 | 均为 0 |
| FP16 笔记本 | 3.9202 | 0.9286 | 0.0608 | 0.0001 | 均为 0 |
| BF16 笔记本 | 3.3070 | 0.8574 | 0.0624 | 0.0002 | 均为 0 |

第一、二行从截图读数，第三、四行解析固定单元的 HTML 输出。前两组截图不能拿来补齐后两组的中间过程。两本的汇总都到第 75 步，全程损失分别约 0.6546 和 0.5636。推理都用第 70 步保存的适配器，都按 BF16 加载底座。身份问答连同参考文字在各自保存的数据预览里就出现过。快照中配套的百条数据前两条又与预览不同。不能据此确定实际训练数据版本，也不能把答中这一句当成留出集表现。

## 用十个数拆开日志里的零

在 CPU 上单独执行 Transformers 4.57.3 的[损失累计分支](https://github.com/huggingface/transformers/blob/v4.57.3/src/transformers/trainer.py#L2676-L2688)和[四位舍入表达式](https://github.com/huggingface/transformers/blob/v4.57.3/src/transformers/trainer.py#L3205)。每组从零累计量开始，连续给十个相同标量，每次推进全局步号，最后记录一次。这里没有训练模型。

| 每一步的人工输入 | 过滤 NaN、Inf | 记录值 | 中间发生的事 |
| --- | --- | --- | --- |
| 0.00001 | 开 | 0 | 累加后约 0.0001，除以十再舍入 |
| 0 | 开 | 0 | 累加量一直为零 |
| NaN | 开 | 0 | 从零出发，过滤分支每次加回的量都是零 |
| 正无穷 | 开 | 0 | 走同一分支 |
| NaN | 关 | NaN | 非有限值进入累计量 |
| 0.75 | 开 | 0.75 | 累加量为 7.5 |

如果先遇到了非零的有限值，累计量就变了，不能套用第三行的结果。[参数说明](https://huggingface.co/docs/transformers/v4.57.3/en/main_classes/trainer)也区分日志过滤和梯度计算。以上对照只证明单看表格不能区分几种输入。上游记录缺少逐步原值、当时的确切实现和异常前后的梯度检查，无法从截图判定发生了哪一种。

复核时可以先对照[训练稳定性](../../docs/zh-cn/course/08-data-pretraining/training-stability.md)与[训练精度](../../docs/zh-cn/course/12-training-systems/training-precision.md)。两本里参数计数同为 9,043,968。取 [Mars 配置和投影实现](https://huggingface.co/IEITYuan/Yuan2-2B-Mars-hf/blob/51a00771cf84f2ba7b0c82e4cafcd61f13e3dfe9/yuan_hf_model.py#L261-L302)的分离 Q、K 路径，按 24 层、秩 8、四个 2,048 方阵及三个 2,048 与 8,192 之间的投影计算，结果相符。FP16 示例的转换只遍历可训练参数，打印第一项发生在转换之前，之后读的是整体 model.dtype。后一个读数无法验证每一块适配器的精度。

## 图上的两个权重加起来为什么不等于一？

[M32 教程](https://github.com/datawhalechina/self-llm/tree/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/Yuan2.0-M32)的结构图画了四个专家，标出 0.45 和 0.30。固定的[配置](https://huggingface.co/IEITYuan/Yuan2-M32-hf/blob/3f5371ba89e7468ea91a7d596371f8e4c6a63003/config.json)实际列出 32 个专家、每次选两个、开启归一化。索引 1,875 个键中能逐个找到 24 × 32 × 2 个专家权重键。

假设图上的两个数是筛选前的概率。给编号 1、2 的专家分别分配 0.45、0.30，剩余 0.25 平分给其余 30 个，编号从零起算。把各自的自然对数送给[原实现第 639–642 行](https://huggingface.co/IEITYuan/Yuan2-M32-hf/blob/3f5371ba89e7468ea91a7d596371f8e4c6a63003/yuan_moe_hf_model.py#L639-L642)，CPU 上确实选中这两个位置，得到约 0.6 和 0.4。分母是留下的 0.75。原图没给其余概率和阶段标记，这个自造例子只演示代码路径。可接到[混合专家课](../../docs/zh-cn/course/09-modern-architectures/mixture-of-experts.md)。

## 看见滑块后，沿着变量再走一步

三篇 WebDemo 的滑块都默认 512。逐一解析示例中 generate 的实参，M32 第 134 行固定 max_new_tokens 为 256，2B 第 112 行固定 max_length 为 4,000，[Index 第 121 行](https://github.com/datawhalechina/self-llm/tree/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/bilibili_Index-1.9B)固定 max_new_tokens 为 512。三处都没读滑块变量。最后一张页面恰好显示 512，盯着默认值最难发现断点。

- Index 服务第 96–108 行只构造消息。在本地把历史字段依次设为省略、空列表、一对问答，得到 TypeError、仅一条用户消息、用户与助手及新用户三条消息。图 913 的三次调用分别显式传入空列表。
- 2B 第 04 篇笔记本中，普通接口保存的 text 恰好等于提示拼上兼容接口的补全文字。后者计数为 11 + 28 = 39。另一次批量结果中 C++ 的 return 后直接到右花括号，只做文字定位，没有编译。正文第 124、174 行引用的两个 05 文件不在固定树中。另看的 04-0、04-1 两图有启动信息，但不擅自替换原链接。

## 复核范围

[32 条路径](self-yuan-index-20261214.jsonl)共 30 个不同图像，867 与 885、869 与 895 分别复用。五处未加引号的 HTML 图片引用已按源文件行号补记。[清单](../manifests/self-yuan-index-20261214.json)绑定 17 份材料。self-llm 提交 `e0fe14a35123f5cab6d32cb9e716b571bf0994cf` 标注 Apache-2.0。M32 模型卡标注 Apache-2.0，Mars 标注 other，许可文件单独核摘要。这里只提交原创观察与验证结果。

在上批清单与固定语料齐备、安装 PyTorch 2.9.1+cpu 和 Transformers 4.57.3 及 Pillow 的环境，运行 `python -B -X utf8 research/reading/self-yuan-index-20261214.py`。另在 `.references/self-yuan-index-20261214` 下按模型短名放对应 API 元数据 head.json（含文件 blob）与清单所列文件。只执行核定行段的日志、路由和消息构造，未加载权重，未启动上游服务，未复测吞吐、显存或榜单。
