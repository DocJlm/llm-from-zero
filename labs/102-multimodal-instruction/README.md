# Lab102：一条图文记录怎样进入训练batch

本Lab已完成输入生成、作者逐条/逐图审核、首批输入冻结和数据层审计。真实processor/batch、偏好token映射、训练协议和章节整合仍待完成。请勿把当前文件视为已完成的训练复现。

从同一张记录页的两列开始：问VALUE与问DETAIL会得到不同答案；文件副本不应被当成独立来源，两个问题也不能因为用了同图就删掉其中一个。六个记录本进一步覆盖历史多图、同轮图序、缺失证据和区域归属。三条纯文本任务用于混合batch检查。

`author-spec.json`定义原件，`author-answers.json`是作者逐条给出的答案，`author-reference.json`保存事先手算的比较、坐标和数量。它们先于渲染器与待测审计实现落盘。PNG、消息、来源/许可、证据与关系保存在`inputs-v1/`；[冻结清单](inputs-v1/freeze.json)绑定55个输入文件及作者规格、36个数据检查/16个编码检查计划。后续实现不得读取`author-reference.json`来生成自己的判定。

当前39张原件/变体支持36条视觉记录和3条纯文字记录；50次图片出现、47个助手轮，train/dev/test分别25/7/7条。六个不可回答例均有实际像素相同、隐藏VALUE不同的见证。六份偏好候选中五份通过数据来源审核，一份维度冲突留待复核；真实编码尚未检查，全部`eligible_for_training_now`仍为false。

作者已看六张对照总图并读全部39条消息/证据；三个额外字节/像素副本经完整身份比较，无需另把相同像素视为新内容。实际检查范围见[材料审核](../../research/reading/multimodal-instruction-material-v1.md)。`build_inputs.py`只用于首次建立材料，现有目录存在时拒绝覆盖；不要为了运行实验重新生成或改写冻结输入。

在本目录安装`requirements.txt`中的数据层依赖后运行：

```shell
python run.py --out results/my-audit --cases all
```

输出目录必须是results下不存在的新目录；原输入只读。`--cases A25,A26`只跑所选反例，报告会标`full_matrix=false`。数据层只使用标准库和Pillow，不加载分词器或模型。

已保存的[完整运行audit-v2](results/audit-v2/report.json)实际36/36通过，六组手算参考通过，运行前后冻结输入不变。查看[正常输入逐条证据](results/audit-v2/baseline.json)及[逐例修改与结果](results/audit-v2/case-results.jsonl)，可看到9个关联分量、归并来源、各轮可见图、字段与裁剪见证，以及五份接收/一份排除的偏好。首轮audit-v1中四个数量比较失败来自测试驱动把明细列表取作数量，失败产物原样保留；不能把它改称首轮全绿。

三个输出/参数保护检查和一次A36子集运行也已通过，详见[数据层审查](../../research/reading/multimodal-instruction-data-audit-v1.md)。16个模型编码检查尚未执行；数据层的“accepted”仅表示本批已审核原创数据满足合同，既不是自动OCR事实验证，也不是训练完成。

模型适配层只接收必要消息和实际图像。原件族、文件名、坐标审核表、答案见证和期望结果不进入模型提示。六组共享同一版式，按记录本留出只能检查本实验来源隔离，不代表自然文档或新模板泛化。

[来源与许可](SOURCES.md) · [数据与检查合同](CONTRACT.md) · [偏好子合同](../../research/reading/multimodal-instruction-preference-contract-v1.md)
