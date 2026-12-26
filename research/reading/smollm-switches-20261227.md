# SmolLM3 的模板改了哪一格，缓存由谁打开

2026-12-27。核对[第 1002 课](../../docs/zh-cn/course/10-finetuning/chat-templates-and-labels.md#assistant-span)、[第 1303 课](../../docs/zh-cn/course/13-inference-deployment/kv-cache.md#four-plus-three)、[模型专题](../../docs/zh-cn/models/smollm.md#switches)和[训练带读](../../docs/zh-cn/papers/smollm-training.md)新增的两个对照。沿用[原有阅读范围](smollm-cards-code-notes.md)。这一轮只更新第三代的模板、配置与两段行为验证，未给第一、二代或 Playbook 增加通读记录。

## 先查变更落在哪个文件

[取件程序](smollm-switches-20261227-inputs.py)通过 Hugging Face 的固定版本接口核对[前版](https://huggingface.co/HuggingFaceTB/SmolLM3-3B/tree/a07cc9a04f16550a088caea529712d1d335b0ac1)与[后版](https://huggingface.co/HuggingFaceTB/SmolLM3-3B/tree/fcdab600285a1a9288ed2b08a38e2499bb9cca79)。现场查询时，指令版默认分支返回 fcdab600，Base 返回 d78a42f7。两个指令版各有 12 个文件。逐项比对文件名、长度、Git 文件对象号以及有记录的 LFS 摘要，只有 chat_template.jinja 有差异，长度从 5,598 变成 5,572 字节。未下载权重。分片身份仅按上游清单比较，先前实际读取文件头的版本见[文件头记录](../first-edition-review/smollm-headers-reread.md)。

实际取回两个指令版各自的模型配置、生成配置和模板，后版的三个分词文件，以及 [Base 版](https://huggingface.co/HuggingFaceTB/SmolLM3-3B-Base/tree/d78a42f79198603e614095753484a04c10c2b940)的模型与生成配置，共 11 个位置、17,275,928 字节。逐件复核上游对象或数据摘要。三个仓库版本的卡片元数据均标记 Apache-2.0。这里保留版本、书目、校验值和自拟输入的结果，分词器、模板、软件包与模型文件均未加入下载。软件实现按 [Transformers 固定源码](https://github.com/huggingface/transformers/tree/753d61104116eefc8ffc977327b441ee0c8d599f)及其原许可查阅。

## 看同样的输入为什么能标出不同的目标

完整读了[后版模板](https://huggingface.co/HuggingFaceTB/SmolLM3-3B/blob/fcdab600285a1a9288ed2b08a38e2499bb9cca79/chat_template.jinja)，逐行比较[前版](https://huggingface.co/HuggingFaceTB/SmolLM3-3B/blob/a07cc9a04f16550a088caea529712d1d335b0ac1/chat_template.jinja)的差异。系统消息里的模式指令优先，模板先查关闭指令。课堂示例把系统自定义开头固定，避免当日日期进入输入。两版在助手消息这一支都写角色开头，关闭思考时都补一个空区段。后版把这两件事移到了回答标注区间外，正文移除开头换行、写结束符和换行的步骤仍在区间内。工具消息的分支没有作为助手回答。本轮没有执行工具调用。

[第 1692 行起的标注逻辑](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/tokenization_utils_base.py#L1692)先取得字符范围，分别找首字符和末字符所在的词元，再填入助手掩码。这里固定分词器、消息、思考开关与是否加入待生成提示。先核对新旧输入编号逐个相同，再比较助手掩码。前缀单独编码时打开生成提示，检查它与完整样本开头的编号完全一致。

| 样本 | 思考开关 | 输入长度 | 前版标记 | 后版标记 | 后版标记的位置，从零算 |
| --- | --- | ---: | ---: | ---: | --- |
| 2+2 与回答 4 | 关 | 27 | 10 | 3 | 24、25、26 |
| 同上 | 开 | 23 | 6 | 3 | 20、21、22 |
| 再问 3+3，回答 6 | 关 | 46 | 20 | 6 | 24、25、26、43、44、45 |
| 同上 | 开 | 38 | 12 | 6 | 20、21、22、35、36、37 |

实际分词器的 pad 与结束编号均为 128012，指令版模型配置的 pad 却为 128004。只查模型配置无法得知这份分词器怎样补齐。四种样本均无补齐，按分词器的 pad 编号直接删目标，每轮都会误删真实的结束符。全体目标位置都大于零，减一后都能定位到预测它的那一格。这里只验证这个版本的编码、标记与移位关系，没有推断训练时实际的损失掩码。

## 看直接调用和连续生成分别收到了什么

- [配置类](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/models/smollm3/configuration_smollm3.py#L218)在没有显式列表时按层间隔生成旋转开关。[指令版模型配置](https://huggingface.co/HuggingFaceTB/SmolLM3-3B/blob/fcdab600285a1a9288ed2b08a38e2499bb9cca79/config.json)显式列出 36 项，Base 用间隔 4，读出的列表相同。注意力中先看当前层开关，再另查有无缓存对象。检查第 147 至 191 行的调用顺序和[第 377 至 428 行](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/models/smollm3/modeling_smollm3.py#L377)的动态缓存创建、返回分支。以下均从没有旧缓存开始。
- [加载检查点时](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/modeling_utils.py#L5092)会尝试另取生成配置。[指令版生成文件](https://huggingface.co/HuggingFaceTB/SmolLM3-3B/blob/fcdab600285a1a9288ed2b08a38e2499bb9cca79/generation_config.json)没写 use_cache，按[生成配置类](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/generation/configuration_utils.py#L348)的默认值取真。随后[生成代码](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/generation/utils.py#L2563)把本次生成配置里的值传入模型。上述六个 4.57.6 Python 文件均与固定源码逐字节相同。读取限于这些相关分支，没有核读整个库。

[小模型程序](smollm-switches-20261227-trial.py)使用随机种子 712、四层、宽度 32、中间宽度 64、四个查询头、一个 KV 头、每头宽度 8、词表 64。参数 37,152 个。CPU 单线程，FP32，eager 注意力。先构造关闭缓存的模型，保存相同权重，将单独的生成配置换成指令版文件，只把三个特殊编号映射到小词表。重新加载后核对每个参数相等。每次强制贪心解码三步，覆盖发布文件中的采样设置。

| 入口 | 直接算一次是否返回缓存 | 三次生成调用分别送入的位置数 |
| --- | --- | --- |
| 只由模型配置初始化，沿用默认值 | 否 | 4、5、6 |
| 另载入上面的生成配置，沿用默认值 | 否 | 4、1、1 |
| 两种模型都另行开缓存 | 是 | 4、1、1 |
| 两种模型都另行关缓存 | 否 | 4、5、6 |

六次生成均从 3、5、7、11 开始，随后三次都选出 11。用前向钩子记录各次实际输入宽度与开关。第三次结束时，开启缓存的四层各有两块形状为 [1,1,6,8] 的数组，共 1,536 字节。另做逐步重放，送入第七个编号后为 1,792 字节。分别处理到四、五、六、七个位置时，与整段重算的末格 64 个分数相比，最大绝对差依次为 0、约 7.45×10⁻⁸、约 5.96×10⁻⁸、约 5.96×10⁻⁸。没有做吞吐、峰值显存或已发布权重的质量测量。

## 复核条件

Python 3.13.7、Torch 2.9.1+cpu、tokenizers 0.22.1。两次运行 Transformers 分别为 4.57.3 和 4.57.6，后者使用按 SHA-256 锁定的临时 wheel。除版本名外，记录的配置、编号、掩码、调用宽度、缓存与数值差均一致。[合并回执](smollm-switches-20261227-trial.json)保留一份结果。第一次调用时实验文件还在错误的目录层级，定位根目录即失败。放回本目录后完整跑两次。再次获取实现源码时，部分原始文件地址返回 503，改从同一提交的 GitHub 内容接口回读核对。

在根目录运行取件程序。保留 Python 断言，使用 `python -B -X utf8`，程序打印的目录名位于 .references 下。等 verified 出现后，在另一终端设置 `HF_HUB_OFFLINE=1`、`OMP_NUM_THREADS=1` 与 `MKL_NUM_THREADS=1`。以同一解释器运行小模型程序，依次传入临时目录路径和版本号。先跑 4.57.3，再跑 4.57.6。只在第二轮结束时对比完整回执。核对完后，在取件程序打印的临时目录内创建名为 reviewed 的空文件即可释放该目录。已存在回执时程序要求运行结果逐项一致，跨环境检查应另存结果并比较误差。

另把第 1002 课新代码在独立空缓存目录直接运行一次。允许下载分词器和模板，采用第二轮的软件版本，输出为 `27 10 [24, 25, 26]`。出现 Windows 缓存链接提示及常规 HTTP 下载回退提示。没有改系统设置。代码块摘要由[回归检查](../../tests/assistant-targets.test.mjs)锁定。两处临时目录均已释放。
