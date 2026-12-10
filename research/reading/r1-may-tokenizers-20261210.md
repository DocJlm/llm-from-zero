# 同为 8B 的两个 R1 学生，分词器与训练起点各从哪里来

2025 年 5 月 28 日的发布公告给出更新后大模型的身份。8B 发布卡第 2 节另列学生，说明教师为 R1-0528、起点为 Qwen3 8B Base。作者在第 4 节分别交代结构与分词配置。初版六个 Distill 学生中的 8B 使用 Llama 3.1。五月学生有 36 层、32 个查询头和 8 个键值头，每头宽 128。[公告](https://api-docs.deepseek.com/news/news250528) · [固定的五月模型卡](https://huggingface.co/deepseek-ai/DeepSeek-R1-0528-Qwen3-8B/blob/6e8885a6ff5c1dc5201574c8fd700323f23c25fa/README.md) · [固定配置](https://huggingface.co/deepseek-ai/DeepSeek-R1-0528-Qwen3-8B/blob/6e8885a6ff5c1dc5201574c8fd700323f23c25fa/config.json)

大模型更新段落用 AIME 2025 的 70.0 与 87.5 举例，另述以前每题平均约 12K token、更新后约 23K。五月卡的采样说明采用 16 份回答估 pass@1、最大生成长度 64K。卡中 8B 学生另有单列结果。变长的生成、改变的权重与后训练同时存在，这组记录不能把准确率差拆成每一项措施的贡献。初版仓库所列 64 样本、32,768 最大长度则属于另一份设置。[五月卡的两张结果表](https://huggingface.co/deepseek-ai/DeepSeek-R1-0528-Qwen3-8B/blob/6e8885a6ff5c1dc5201574c8fd700323f23c25fa/README.md#2-evaluation-results)

逐份读了教师、学生与 Qwen 基座 tokenizer 配置中与特殊标记相关的字段，比较全部配置键、基础 BPE 的词表和 merge 规则。学生和教师的 tokenizer_config 数据值只差 add_bos_token，分别是 false、true。学生的基础 BPE 与 Qwen 基座相同，新增标记记录数则分别为 28 与 22。教师的基础词表为 128,000 项，学生为 151,643 项。基础词表数、新增标记的记录数与模型配置中为输出保留的行数分别登记。[三个版本和摘要](r1-may-tokenizers-20261210.json)

用本地 tokenizers 0.22.1 对每个 tokenizer.json 实际编码、解码六个固定输入，共十八组。未添加额外控制标记，解码保留输入中显式写出的特殊标记。中文例句让教师产生六个编号、学生七个，均能还原同一句。分解的 A 加锐音在学生端与预组字符 Á 同为 43701，教师的两种输入分别得到两个编号和一个编号。句首标记在教师与学生端各占一个位置，编号为 0 和 151643，在基座端分成十一个位置。这些结果只检验固定分词文件和这些输入；未运行自动对话封装、权重推理或模型评测。[复算程序](r1-may-tokenizers-20261210.py) · [家族正文](../../docs/zh-cn/models/deepseek-r1.md) · [初版研究报告带读](../../docs/zh-cn/papers/deepseek-r1.md)
