# 文字稿里的十一个标签究竟展示了什么

2026-12-27。沿 [Transformer 原文记录](easy-vibe-root.jsonl#L3)与[神经网络原文记录](easy-vibe-root.jsonl#L4)，补读 easy-vibe 固定版本 [130e9b75](https://github.com/datawhalechina/easy-vibe/tree/130e9b75b28b524e8cc74e615fd9733a4e2b330d/docs/.vitepress/theme) 中的配套源码。原来两篇正文的阅读范围保持原样。

[逐件记录](teaching-panels-20261227.jsonl)共 13 个路径、1,042 行、41,668 字节。七份注意力组件里有一份由两个位置引用，另有三份神经网络组件。神经网络面板还需要中英两份语言条目和一份导入映射。逐行看了这 13 个文件，含模板、脚本、样式及配套文字，没有运行上游组件或把它们复制到本书。另复读[已登记的语言选择函数](application-boundaries-datawhale-records.jsonl#L12)，这次不重复计路径。来源许可与修改范围见[本书说明](../../THIRD_PARTY_NOTICES.md)。

## 卡片上哪些数会真的跟着输入改变

神经元组件将三个乘积相加再加偏置。对默认输入按十进制分数复算，和为 −0.21。界面先显示两位小数的乘积，激活结果显示四位。层类型页再次点选已选项会关闭详情，架构页再次点同一项则保留详情。两处都要沿语言键找到实际文字。两种语言的六个层类型、五个架构按相同键排序，代码字符串逐项相同。组件提供的语言对象只有简中和英文。已知的第三种语言在这份对象内找不到时会转向英文。未列在语言映射里的语言先得到简中键。缺键时又有另一条处理路径，直接返回键名。

七份注意力组件的比例、名目和描述是预先写好的。归一化和颜色都可以在纸上核验。聚焦位置右边两项合计占 5%，所以这组数字不能充当因果掩码的运行结果。八种角色的名字也没有附带八个头的训练和干预证据。读层结构时还要看输入是否右移。把右移后的输入读到当前格，仍未读到这格负责预测的下一个符号。

## 用本书程序确认一个边界

[复核程序](teaching-panels-20261227.py)逐件校对固定提交下的清单、内容、引用行号和语言键，再在 CPU 上用本书 [Lab25](../../labs/25-attention/attention.py) 的列表运算与 [PyTorch 2.9 的缩放点积注意力](https://docs.pytorch.org/docs/2.9/generated/torch.nn.functional.scaled_dot_product_attention.html) 对算。输入另造，不含原站例句。查询全部取零，未遮住的分数相等，值的第三项由 −1 改成 11。用双精度，关闭随机丢弃。

| 三个值 | 可以看见本格与左边 | 所有位置互见 |
| --- | --- | --- |
| 2、8、−1 | 2、5、3 | 3、3、3 |
| 2、8、11 | 2、5、7 | 7、7、7 |

表中是手算结果。两种实现的最大绝对差相对手算均不超过 4.45 × 10⁻¹⁶。修改末项时前两格保持原值，说明这个试验中未来输入没有传到前两格。第一格输出为 2，还能确认对角格参与了计算。对应[第六编的可见性说明](../../docs/zh-cn/course/06-transformer/causal-attention.md)。

另在 CPU 上检验构造函数的边界。只提供隐藏宽度与层数时，[LSTM](https://docs.pytorch.org/docs/2.9/generated/torch.nn.LSTM.html) 因缺少输入宽度拒绝创建。补入宽度 4，以两个样本、三个位置、两层、隐藏宽度 5 得到输出形状 (2, 3, 5)，末态与记忆均为 (2, 2, 5)。[多头注意力](https://docs.pytorch.org/docs/2.9/generated/torch.nn.MultiheadAttention.html) 的总宽度为 4、头数为 2，保留各头权重时形状为 (2, 2, 3, 3)。另查 [Keras 卷积](https://keras.io/api/layers/convolution_layers/convolution2d/) 和[注意力](https://keras.io/api/layers/attention_layers/multi_head_attention/) 的参数表，卷积步长用 strides，注意力需要单头的 key_dim。两套库的参数名不能直接替换，没有运行 Keras。

[运行结果](teaching-panels-20261227.json)包含环境、原文件身份与逐点误差。只对表示、遮挡和接口做小规模核对，没有训练模型、渲染上游页面或评估模型能力。
