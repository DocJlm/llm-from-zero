# 可训练参数没变，为什么有梯度也没更新？

打开 [InternLM3 第 04 课](https://github.com/datawhalechina/self-llm/tree/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/InternLM3)的笔记本，先把单元格左边的执行序号写下来。第 18 格只写了一次 get_peft_model，下面却打印出两层 PeftModelForCausalLM。再往下，参数量和训练结果的执行序号反而更早。现在有两个问题。这样的嵌套能不能复现？它能不能证明上游训练时的模型也是这样？

## 用十六个张量做对照

[CPU 实验](self-internlm-20261214-optimizer.py)只在随机初始化的小模型上检查机制。选 LlamaForCausalLM 的两层配置，词表 40，隐藏宽 64，前馈宽 128，16 个查询头对应 1 个 KV 头。四个注意力投影各加一对矩阵，两层合计 16 个可训练张量。每组固定种子 23，先做一次 SGD 更新。实验组接着对已有模型用同一个默认名称再挂一次同规格 LoRA，对照组保留原状。其余条件相同。

|检查项|保留原状|再次挂载|
|---|---:|---:|
|包装层数|1|2|
|可训练参数个数|6,272|6,272|
|当前 16 个张量中仍在原优化器里的个数|16|0|
|第二步反向后有非零梯度的当前张量|16|8|
|原优化器执行一步后发生变化的当前张量|16|0|
|按当前参数新建优化器，再做一步后发生变化的张量|16|8|

在 [PEFT 0.11.1 的目标层处理](https://github.com/huggingface/peft/blob/v0.11.1/src/peft/tuners/lora/model.py#L213)中，已有的 LoRA 层会进入 update_layer。[同版本的矩阵构造](https://github.com/huggingface/peft/blob/v0.11.1/src/peft/tuners/lora/layer.py#L109)按适配器名称重新赋值。名称和形状相同，张量对象也可能已经换了。旧优化器还拿着上一组对象。实验先比较对象身份，再逐张量比较更新前后数值。最后一行验证新建优化器能更新现有张量，无法挽回被换掉的权重或训练状态。

遇到类似情况，先从明确的底座和适配器存档恢复，只挂一次。确定可训练集合后再建优化器。要续训还要核实优化器状态、步数、调度器和数据位置。只做推理则无需这一步。参见[低秩更新](../../docs/zh-cn/course/10-finetuning/lora-low-rank-updates.md)。

## 回到原笔记本，哪些是确定的？

格号从 0 起。格 17、18 的配置与挂载输出分别标 19、20。格 19 打印参数，格 21、22、23 配置训练参数、构造训练器和执行训练，序号依次是 15、16、17、18。末格 25 加载 checkpoint-2796 又从 1 开始。单凭这些结果不能把格 18 的两层结构追认成训练器构造时的状态，更不能断言原训练发生了对照实验中的故障。

**尺寸能对上。** 第 12 格以及[指令模型配置](https://huggingface.co/internlm/internlm3-8b-instruct/blob/28c99415adaf61767bd1c619f4f99f308fdfd223/config.json)给出 48 层、隐藏宽 4096、每头宽 128。Q 有 32 个头，K 和 V 各 2 个头。由[投影定义](https://huggingface.co/internlm/internlm3-8b-instruct/blob/28c99415adaf61767bd1c619f4f99f308fdfd223/modeling_internlm3.py#L277)，后两者的输出宽度只有 256。输入词嵌入与输出头不共享。第 17 格的目标只含 Q、K、V、O，秩为 8。

```python
h = 4096
base = 2 * 128512 * h + 48 * (2 * h * (4096 + 256) + 3 * h * 10240 + 2 * h) + h
lora = 48 * 8 * (2 * (4096 + 4096) + 2 * (4096 + 256))
assert base == 8_804_241_408
assert lora == 9_633_792
assert base + lora == 8_813_875_200
```

按每个原参数 2 字节，恰好对上[权重索引](https://huggingface.co/internlm/internlm3-8b-instruct/blob/28c99415adaf61767bd1c619f4f99f308fdfd223/model.safetensors.index.json)的 17,608,482,816 字节。这里只核到 435 条索引名、两个分片名与配置算术，没有下载分片。LoRA 数和总数与格 19 的打印一致。

**两份训练表不能拼接。** 图 460 中前两格执行号为 26、27，训练进度 791/2796。配置看起来相近，能见的三行数值却全都不同。

|步数|图 460|格 23 保存表|
|---:|---:|---:|
|10|2.8599|3.0571|
|20|2.8313|2.8311|
|30|2.5172|2.4968|

格 23 有 279 行，最低一行是第 2680 步 2.0849，末行第 2790 步 2.3804。TrainOutput 给出的 2796 步汇总损失约 2.42808。两份记录是否同次运行未知。图 461 的系统提示已写入角色，仅凭自报身份的一句话也不能区分底座能力、提示和微调效果。

## 为什么三轮最后少了九条？

[独立计数脚本](self-internlm-20261214-schedule.py)用一个标量参数和 3,729 条相同的人工输入运行 Trainer，记录每次前向的行数和轮末的全局更新步数。单进程、每批 1 条、每 4 批更新一次、计划 3 轮。

- 按 [4.47.1 的计划步数](https://github.com/huggingface/transformers/blob/v4.47.1/src/transformers/trainer.py#L2207)，3729 整除 4 得 932，总上限为 2796。
- [实际迭代](https://github.com/huggingface/transformers/blob/v4.47.1/src/transformers/trainer.py#L2463)会在一轮结束时处理最后一个不满四批的组。因此第一轮和第二轮各看 3729 条，各更新 933 次。
- 留给第三轮的步数是 2796 − 933 − 933 = 930，实际处理 3720 条。总共处理 11,178 条，相对三整轮少 9 条。最终进度 2 + 3720 / 3729 = 2.997586484312148，与上游记录相合。

这里的 9 是没有再走到的行数，无法推断具体是哪 9 个例子。此实验不复刻语言模型、损失和硬件速度。

## 同一条消息怎样多出一个开头

[离线分词](self-internlm-20261214-cpu.py)锁定并核验 [InternLM3Tokenizer 源文件](https://huggingface.co/internlm/internlm3-8b-instruct/blob/28c99415adaf61767bd1c619f4f99f308fdfd223/tokenization_internlm3.py)、词表和[对话模板](https://huggingface.co/internlm/internlm3-8b-instruct/blob/28c99415adaf61767bd1c619f4f99f308fdfd223/tokenizer_config.json)。这个特定版本的模板自己放了一个 BOS，分词器默认也会加 BOS。把“蓝色。”作为用户消息。

|入口|开头三个 ID|总长度|
|---|---|---:|
|第 01 课直接用模板取 ID|1、128132、556|12|
|第 02、03 课先渲染文字，再按默认设置分词|1、1、128132|13|
|第二次分词时传 add_special_tokens=False|1、128132、556|12|

另两组带系统消息和多轮历史的例子也分别从 24、34 变成 25、35。去掉第二次自动添加的特殊标记，三组均与直接入口逐项相等。只比较 ID，未验证它对回答的影响。参见[对话标签](../../docs/zh-cn/course/10-finetuning/chat-templates-and-labels.md)。

第 04 课训练时另有一处区别。格 5 把分词器的补齐和结束编号都改成 128131，表示一轮结束。固定[生成配置](https://huggingface.co/internlm/internlm3-8b-instruct/blob/28c99415adaf61767bd1c619f4f99f308fdfd223/generation_config.json)本身接受 2 和 128131 两个停止编号，补齐为 2。不能由分词器赋值反推模型的生成配置。按历史数据 84c3486 还原第 7 格，3,729 条长度 34–281，均未触及 384，移位后的有效目标数为 3–172。每条都保留结束标记。模板渲染完整回答还会接一个换行 ID 27965，去掉这一项后逐条与手写输入相同。已复现格 6、9、10 的显示内容，未把样本文本写进清单。

## 把图片放回各自的上下文

[逐图记录](self-internlm-20261214.jsonl)含 42 个路径和 40 个不同图像。另沿三条外部引用追到[派生库固定提交](https://github.com/riannyway/self-llm/tree/415fdedf63421487f39d39a3b416f76a3c8a66f6/models/InternLM3/images)，其中两张的 Git 对象与 462、463 相同。

- [第一代](https://github.com/datawhalechina/self-llm/tree/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/InternLM)图 426 先报找不到脚本，切到文件所在目录才加载。图 434 能手算验证 2 × (7/2) + 3 = 10，截图只显示工具代码。图 425 只有一行英文答案，缺少检索证据。
- [第二代](https://github.com/datawhalechina/self-llm/tree/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/InternLM2)图 440 的镜像栏与 442 的实际加载日志出现不同 PyTorch 版本。图 451 显示五次训练日志和第 51 步保存记录，图 452 为合并命令输出，无法证明读回一致。448 的问候客户端也出现在 591、830。439 与旧记录 590 同图。
- 第三代图 456 中聊天 POST 返回 200，404 属于另两类 GET 路径。图 458 的第一问只展示到导数。代入 a = 1 可独立得到切线 y = (e − 1)x − 1。第二问要有极小点须 a > 0，代入 x = ln a，极小值小于零等价于 ln a + a² > 1。左边在正半轴严格递增且 a = 1 时等于 1，故 a > 1。这是另算的答案，画面没有展示这一步。
- 462 的小图是 o1 在不同计算量下的 AIME pass@1。第 05 课另外链接的柱状图不在本地媒体表，只在派生库找到。图中数学与科学用准确率，编程用百分位。按 [OpenAI 原文](https://openai.com/index/learning-to-reason-with-llms/)，AIME 2024 上 o1 单次采样平均约 74%，64 次采样投票约 83%。不能把阴影柱顶当成单次正确率，也不能据此还原具体搜索树或断言 InternLM3 有相同成绩。参见 [o1 原文带读](../../docs/zh-cn/papers/o1-learning-to-reason.md)。

## 复查边界

[脚本](self-internlm-20261214.py)与[清单](../manifests/self-internlm-20261214.json)绑定 self-llm 的 e0fe14a、模型资料的 28c9941、三份独立 CPU 记录、同图关系及外链对象。沿用原有逐文记录。self-llm 与模型卡报告 Apache-2.0。其余第三方图表、用户界面和示例素材权利另计。没有复制原图、模型分词表或第三方实现进教材。

在根目录、固定快照和已审阅的文件可用时，用 Python 3.12.10 依次执行三个脚本，均加 `-B -X utf8`。分别是 `self-internlm-20261214-cpu.py`、`self-internlm-20261214-optimizer.py` 和 `self-internlm-20261214-schedule.py`，位于 research/reading。使用 Transformers 4.47.1、tokenizers 0.21.0、SentencePiece 0.2.0、PEFT 0.11.1、Accelerate 0.34.2。训练机制对照用 torch 2.4.1+cpu 单线程，未用教程所列的 2.3.0 GPU 环境。最后用带 Pillow 的 Python 运行核查脚本。两轮结构化输出摘要分别相同，计时不参与比较。仅分词测试执行了逐行检查过且哈希固定的分词器实现，没有执行教程单元或上游模型代码。
