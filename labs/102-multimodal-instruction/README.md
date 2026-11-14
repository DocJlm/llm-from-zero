# Lab102：一条图文记录怎样进入训练batch

本Lab已完成原创输入、作者审核、数据审计、真实编码/batch对照、偏好修订映射、CPU随机小模型、生成输入和严格评分检查；完整模型训练协议已写好。[1606正式章节](https://github.com/DocJlm/llm-from-zero/blob/main/docs/zh-cn/course/16-multimodal/multimodal-instruction-data.md)已接入九节正文、六组练习和七组交互，通过限定作者源核对与本地浏览器验收。目前没有预训练模型训练或效果评测，详见[接入记录](../../research/reading/multimodal-instruction-course-browser-review-v1.md)。

第 1606 节补充了随机小模型的两组 20 步实验：只监督末轮与监督全部助手轮各用相同的 160 次有序抽取，第 10 步恢复后核到最终参数。逐记录损失和与检查点随读者包提供。

从同一张记录页的两列开始：问VALUE与问DETAIL会得到不同答案；文件副本不应被当成独立来源，两个问题也不能因为用了同图就删掉其中一个。六个记录本进一步覆盖历史多图、同轮图序、缺失证据和区域归属。三条纯文本任务用于混合batch检查。

`author-spec.json`定义原件，`author-answers.json`是作者逐条给出的答案，`author-reference.json`保存事先手算的比较、坐标和数量。它们先于渲染器与待测审计实现落盘。PNG、消息、来源/许可、证据与关系保存在`inputs-v1/`；[冻结清单](inputs-v1/freeze.json)绑定55个输入文件及作者规格、36个数据检查/16个编码检查计划。后续实现不得读取`author-reference.json`来生成自己的判定。

当前39张原件/变体支持36条视觉记录和3条纯文字记录；50次图片出现、47个助手轮，train/dev/test分别25/7/7条。六个不可回答例均有实际像素相同、隐藏VALUE不同的见证。五份明确方向的偏好已通过真实编码，其中P01–P04可以进入后续训练协议，P05只作开发诊断；P06维度冲突继续排除。冻结输入中的`encoding_status=not_run`和`eligible_for_training_now=false`保留制作时状态，最新资格另存于编码报告，不覆盖历史输入。

作者已看六张对照总图并读全部39条消息/证据；三个额外字节/像素副本经完整身份比较，无需另把相同像素视为新内容。实际检查范围见[材料审核](../../research/reading/multimodal-instruction-material-v1.md)。`build_inputs.py`只用于首次建立材料，现有目录存在时拒绝覆盖；不要为了运行实验重新生成或改写冻结输入。

在本目录安装`requirements.txt`中的数据层依赖后运行：

```shell
python run.py --out results/my-audit --cases all
```

输出目录必须是results下不存在的新目录；原输入只读。`--cases A25,A26`只跑所选反例，报告会标`full_matrix=false`。数据层只使用标准库和Pillow，不加载分词器或模型。

已保存的[完整运行audit-v2](results/audit-v2/report.json)实际36/36通过，六组手算参考通过，运行前后冻结输入不变。查看[正常输入逐条证据](results/audit-v2/baseline.json)及[逐例修改与结果](results/audit-v2/case-results.jsonl)，可看到9个关联分量、归并来源、各轮可见图、字段与裁剪见证，以及五份接收/一份排除的偏好。首轮audit-v1中四个数量比较失败来自测试驱动把明细列表取作数量，失败产物原样保留；不能把它改称首轮全绿。

三个输出/参数保护检查和一次A36子集运行也已通过，详见[数据层审查](../../research/reading/multimodal-instruction-data-audit-v1.md)。数据层的“accepted”仅表示本批已审核原创数据满足合同，既不是自动OCR事实验证，也不是训练完成。

真实编码使用Qwen2-VL-2B-Instruct固定修订的模板、快速分词器、慢速图像处理器与M-RoPE位置函数。准备[Lab101固定文件](https://github.com/DocJlm/llm-from-zero/blob/main/labs/101-image-resolution/README.md)和对应源码快照；环境版本为CPU Torch2.9.1、Torchvision0.24.1、Transformers4.57.3、tokenizers0.22.1、NumPy2.3.5、Pillow12.3.0和Jinja2 3.1.6。程序验证本地来源身份并强制离线，不加载模型权重：

```shell
python audit_model_inputs.py --out results/my-model-inputs
```

输出目录同样不可覆盖。当前默认采用`encoding-spec-v2.json`与`span-cases-v2.json`，旧规格保留用于解释历史失败。[model-inputs-v3报告](results/model-inputs-v3/report.json)保存39条单独编码、39×2种监督×2种padding×2种顺序的312次批内对照。每批实际形状39×347，50次图片出现、11,856行图像patch、2,964个视觉token；末轮助手监督387个有效目标，全部助手轮监督443个。图片重复出现逐次保留，纯文本行没有虚拟图片。

查看`solo/`和`batches/`内的NPZ与trace，可检查实际IDs、labels、attention mask、像素、grid、三轴位置和图片归属。16项编码检查、12项字符边界检查、一次缓存dtype拒绝均通过。偏好映射使用完整处理器序列；组合字符经NFC后仍追踪回原始码点，重复子串的修订必须两侧位置对应。`reference-fixture.npz`中的对数概率是明确给定的常数，用于检验缓存与归约，不是模型计算值。

第一轮因裁剪宽度手算参考错误而停止，原失败目录保留；第二轮通过原定检查后，发现重复片段可能指向错误的chosen位置，于是补齐检查并在第三轮通过。完整过程、分母例子与限制见[编码审查](../../research/reading/multimodal-instruction-encoding-v1.md)。三个编码CLI保护检查也已实际通过。

模型适配层只接收必要消息和实际图像。原件族、文件名、坐标审核表、答案见证和期望结果不进入模型提示。六组共享同一版式，按记录本留出只能检查本实验来源隔离，不代表自然文档或新模板泛化。

在同一固定CPU环境运行随机小模型：

```shell
python check_tiny_model.py --out results/my-tiny
```

入口绑定已保存的model-inputs-v3及其SHA；不会重新执行编码矩阵，也不自动改用别的输出目录。[tiny-model-v1](results/tiny-model-v1/report.json)的22项检查实际通过：三条混合记录共41个有效目标，单独/合批与左右padding的logit对照、纯文本对merger的零梯度、全局目标加权、两步SGD及恢复、四个真实偏好对的三种评分与参考冻结。tiny有18,088个随机参数，1,600个可训练merger参数，109个实际ID一一映到256词表。

`random-reference.pt`及对应logits/logps来自本次随机tiny真实前向；编码阶段的常数参考fixture仍是作者给定值。两个CPU副本顺序计算的梯度对照没有启动DDP。完整记录见[CPU机制审查](../../research/reading/multimodal-instruction-tiny-v1.md)。

[模型实验协议](REAL_MODEL_PROTOCOL.md)规定固定2B的SFT/LoRA、三种偏好目标、恢复、单卡/多卡和资源记录；[训练计划](training-plan-v1.json)保存20窗×8条的确切抽取顺序、有效分母及FSDP分组。它们是预先给定的设计，不是已训练20步的日志。LoRA的PEFT0.18.0来源只做选段核查，预训练/LoRA注入/分布式通信均未执行。

[生成与评分](EVALUATION.md)提供prepare_evaluation.py和score_predictions.py。39条prompt已剥最终答案，实际长度55–340；输入/输出截取/评分反例首轮55项通过。完整作者汇总反例保留39条分母中的错误、缺失和图序错误，独立评分CLI得到36/39及条件36/37；这不是模型质量。四项CLI输出保护已检查，原输入与旧结果不改。

[来源与许可](SOURCES.md) · [数据与检查合同](CONTRACT.md) · [偏好子合同](../../research/reading/multimodal-instruction-preference-contract-v1.md)
