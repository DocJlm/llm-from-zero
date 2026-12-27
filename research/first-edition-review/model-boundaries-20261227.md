# 相同输入经过不同的文字边界、模板和路由

2026-12-27。[目录核对](model-directories-20261227.md)对应作者提交 `0f64f96b9`，四篇专题和三处相向入口对应 `233618d55`。本轮新增范围限于下述文件与方法。原阅读台账中的报告、图表和许可范围未扩张。没有下载大模型权重、运行服务、训练或调用云 GPU。

## Kimi K3 同一句话的三种装法

[课文](../../docs/zh-cn/models/kimi-k3.md#word-pieces)和[分词主线](../../docs/zh-cn/course/05-text-language/tokenizers-and-bpe.md)使用同一组文字。逐段读取[原版](https://huggingface.co/moonshotai/Kimi-K3/blob/f831ab66814297da540d832a5235f8e904f29d06/encoding_k3.py#L479-L493)与[后版](https://huggingface.co/moonshotai/Kimi-K3/blob/0352df43ab9ad7b90c37b473adbcdda2d4a7a66b/encoding_k3.py#L479-L502)的内容处理、图片占位、普通文字和分段对象定义，另看调用位置及[分词文件](https://huggingface.co/moonshotai/Kimi-K3/blob/f831ab66814297da540d832a5235f8e904f29d06/tokenization_kimi.py)的预分词表达式、单段编码和逐段拼接。正文取这两个提交实际使用的函数，未将讨论中的提案描述扩展到所有 K3 变体。

[复核代码](k3-segments-20261227.py)先核两个版本的提交、内容函数文件的 SHA-256、两端普通词表与分词文件身份。普通词表 2,795,286 字节，163,584 个条目，只在内存读取。对两个固定散列的文件各提取已经查看的六个定义，不导入外部项目或加载模型。普通文字编码采用 tiktoken 的 `encode_ordinary`，预分词表达式由原代码中的常量列表重建。没有初始化全套对话分词器或编号控制符。

[结果](k3-segments-20261227.json)中“北京”“大模型”“notebook”“人工智能”“模型”“大A”各做三个输入。整段、相邻两段、中间夹图片占位，总计 18 组，每组前后两版都实际调用。六组单段均未改变。相邻文字的四组普通编号改变，其中“人工智能”由三项变为一项，“大模型”与“大A”则保留原值。另六组插入图片占位后左右文字仍分开处理。标记 `[图1]` 是自拟的替身，未送入文字分词，也没有生成视觉 token。

## 三款 Mistral 的后版模板

[推理档位一节](../../docs/zh-cn/models/mistral-general-models.md#template-calendar)与[聊天标签主线](../../docs/zh-cn/course/10-finetuning/chat-templates-and-labels.md)区分了输入文字、助手区间和训练标签。对照 Large 3 Instruct、Medium 3.5、Small 4 三个模型各自的旧版和后版。文件来自[六份模板、六份分词配置及其他变更文件](model-texts-20261227.json)。对模板的日期、角色、推理设置、生成区间和结束标记作针对性核对，未把完整配置和整套工具调用记为逐项通读。

[程序](three-chat-templates-20261227.py)使用 Transformers 4.57.3 的[渲染与字符跟踪实现](https://github.com/huggingface/transformers/blob/v4.57.3/src/transformers/utils/chat_template_utils.py)和 Jinja 3.1.6。传入固定的日期格式化函数，不改系统时间。每版跑两次自定系统消息和五次默认系统消息。五个日期覆盖 2024 和 2025 年 3 月 1 日、2025 年元旦、2100 和 2000 年 3 月 1 日，包括整百年与整四百年规则。

[42 次渲染](three-chat-templates-20261227.json)中，默认开场白的旧占位符按当天与前一天替换后，前后两版对应文本完全相同。自定系统消息下对应文本也相同。旧版模板没有生成区间标记，运行时发出缺标记提示，得到空区间。后版各标两段，分别是数字 6 或 7 加上四个字符的结束标记。Large 3 改推理档位未改渲染文本，另两款变更了设置。没有执行分词、训练损失、响应解析或真实模型答题。不能据此推断训练时实际计分范围。

## Mixtral 的两种分母

[早期模型专题](../../docs/zh-cn/models/mistral-early.md#selected-denominator)与[论文的八选二滑块](../../docs/zh-cn/papers/mixtral.md#route-two)相连。核对[初始支持提交第 24 至 34 行](https://github.com/mistralai/mistral-inference/blob/eb3d6c271eedd52a30e9d2125c959b97a36d9f72/mistral/moe.py#L24-L34)和模块创建位置。只把经过长度、原 Git 对象号和 SHA-256 验证的方法体放入[微型算例](mixtral-selected-20261227.py)。门给出指定分数，专家输出是教学常量，没有原模型参数。其余六个模块本轮收到的行数均为零。代码仍会进入循环，不能从零行断言零开销。

[实测](mixtral-selected-20261227.json)在两种落选分数下均得到 7.000000476837158 和 5.0。省去再次归一化时，第一行依次为 4.0 与 5.090908527374268。网站原先的双坐标专家 0、1 分别给出 (1, 0) 与 (0, 1)。在这两位始终入选的输入上，用八倍第一坐标加四倍第二坐标即可对回标量。[四项单测](../../tests/model-directory-examples.test.mjs)包含这个投影对照。网页滑块用另一组默认分数，适合观察落选者分数的影响，不要求把两套输入的绝对数值直接对齐。

## Molmo3 处理器

[课文](../../docs/zh-cn/models/molmo-grounding.md#processor-location)只更新加载方式的差异。两端 `processor_config.json` 和 `config.json` 分别移除了处理器映射与模型映射。查[旧卡](https://huggingface.co/allenai/Molmo3-8B/blob/b00d957bc9516a4483c7ee83d63718c25a53c108/README.md)和[新卡](https://huggingface.co/allenai/Molmo3-8B/blob/41612eb8cacef77d4e635c7c4b934c659fd9e41b/README.md)的加载、图像、视频、分割结果解码与依赖说明。旧卡使用远程实现，新卡说明 Transformers 5.26 起有内置支持。实际下载分片头、读取张量形状和位置评分的范围继续沿用[既有记录](../reading/molmo-grounding-20261210.md)。本次没有比较两套环境的模型输出。

## 混元的头维与专家计算

[稠密模型](../../docs/zh-cn/models/hunyuan-dense.md)与[A13B](../../docs/zh-cn/models/hunyuan-a13b.md)引用 4.57.3。按[八个文件的范围](model-members-20261227.json)对照 `47b0e478` 与 `f49b28ca`。前版原来是从安装包取件，此次对回八个 Git 对象和[旧清单](../manifests/hunyuan-dense-a13b-code-v1.json)。后版按文件对象读取。正文采用的位置中，本次针对性复读 Q/K/V 与输出投影、门控、专家派发和共享分支。未把配置文件、包入口或模块化源码的身份核对当成通读。

四份建模文件中，稠密版与专家版各自的 `head_dim` 选择、四个投影构造表达式在两个版本的语法树一致。显式头维会参与计算。这里只比对注意力的构造表达式，未重跑整段注意力、RoPE 或长上下文缓存。

[前版 MoE](https://github.com/huggingface/transformers/blob/47b0e478f324b54f177ea7998a0791870fdd0324/src/transformers/models/hunyuan_v1_moe/modeling_hunyuan_v1_moe.py#L231-L300)由门返回原始分数，外层继续算概率、选前几名并再归一化。[后版 MoE](https://github.com/huggingface/transformers/blob/f49b28caecaa62d8ada68f639d06aad8b2aea7b6/src/transformers/models/hunyuan_v1_moe/modeling_hunyuan_v1_moe.py#L225-L301)的门一次返回三项，选中权重和编号也在其中。后版另设成组专家模块，门投影和上投影先连接，按实际命中的专家取矩阵。两个版本的外层最终都把结果加回共享分支。

[局部运行](hunyuan-router-20261227.py)只使用经过文件身份核验、逐段检查的前版两个及后版三个 `forward`，没有执行完整外部模块、构造器、类装饰器或各加速后端。四个专家选两个，每行两维，专家中间层三维。共享分支指定为输入除以八，路由矩阵与专家权重均由代码固定。两组分别用三行和四行，前者全部选 0 和 1，后者依次选 0 和 1、2 和 1、0 和 3、2 和 3。与实际 A13B 的专家总数和入选数分开。

[结果](hunyuan-router-20261227.json)在 PyTorch 2.9.1 CPU 的 FP32 下两版输出最大绝对差均为 0。另用逐行、逐专家的算法复算，先取最大的两个原始分数再做 softmax，最大绝对差分别约为 2.61 与 2.98 乘以十的负八次方。算例没有并列分数。未核实其他精度下的舍入、并列时的选择、权重转换工具、旧远程适配器或在线服务。
