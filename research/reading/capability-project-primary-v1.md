# 1708：固定基座、LoRA与保持能力的来源范围

2026-10-20。获取清单在 `research/manifests/capability-project-sources-v1.json`，10份小文件共570388B，快照均在忽略目录`.references/capability-project-v1`。获取状态仍为acquired_not_credited_as_read，以下单独限定实际读取范围；没有新的论文全文或Datawhale通读信用。

## Qwen固定版本的边界

先由官方模型API取得提交`c1899de289a04d12100db370d81485cdf75e47ca`，再按提交取得README、LICENSE、config、generation_config、tokenizer_config。f5f5c4实际核发布者文件身份，460811完成获取。权重没有下载，本地SHA没有验证，完整tokenizer模型也未下载或执行。

845c0e完整读取config；370d9f读取模型卡Model Overview/最低Transformers版本段，0222e5读取非思考切换与采样说明。采用已有后训练模型作固定起点，不声称当前最新。模型卡的上下文32768与config位置上限40960不同，项目长度1024，不将后者包装成经过验证的长上下文能力。[固定模型卡](https://huggingface.co/Qwen/Qwen3-0.6B/blob/c1899de289a04d12100db370d81485cdf75e47ca/README.md)

370d9f检查tokenizer_config中EOS与生成前缀分支：关闭思考时，模板仍插入空think块；训练时不能靠“关闭思考”概述猜标签边界。该次阅读只核这个分支，未验证工具、多轮或所有模板情况，也没有实际分词。[固定模板配置](https://huggingface.co/Qwen/Qwen3-0.6B/blob/c1899de289a04d12100db370d81485cdf75e47ca/tokenizer_config.json)

370d9f读取Transformers v4.57.1 modeling_qwen3.py第158—185、427—443行，c7bd81读取39—86行。Q/K/V/O使用各自head数与head_dim，MLP为gate/up/down三矩阵，RMSNorm只含一份scale，语言头声明共享。808b40按这些形状得到预计596049920个唯一参数和r8七矩阵LoRA的5046272参数。API库存比预计唯一数多一份embedding的数量，这是数值对应；未读取权重张量，不能断言两个存储张量逐字节相同。后续加载时必须验证实际共享与trainable列表。[固定实现](https://github.com/huggingface/transformers/blob/v4.57.1/src/transformers/models/qwen3/modeling_qwen3.py)

## 初始化不能凭名字推断

Context7定位PEFT现行说明后，本项目另外固定v0.17.1源。0222e5实际读developer guide Initialization段22—40行；370d9f读layer.py第256—279行。默认A采用Kaiming-uniform，B为零；Gaussian选项使用不同A分布，不能混写。这里只采用普通Linear、默认初始化和alpha/r，不把未读的PiSSA、DoRA、量化或Embedding分支算成本项目已核功能。[固定指南](https://github.com/huggingface/peft/blob/v0.17.1/docs/source/developer_guides/lora.md)、[固定实现](https://github.com/huggingface/peft/blob/v0.17.1/src/peft/tuners/lora/layer.py)

既有 `adaptation-primary-lora.md` 是前轮LoRA v2全文记录，本轮845c0e只复读其前48行教学观察，用于提醒GQA非方阵计数、冻结不等于停止反传，以及rank/模块覆盖需共同声明。本轮没有重新通读LoRA原论文或再加一份全文信用。

## 改进与保持不是一个数字

实际取得[LoRA Learns Less and Forgets Less v2](https://arxiv.org/html/2405.09673v2)。先误查v3得到404，随后官方版本页确认只有v1/v2；失败没有写成阅读。HTML提取纯文字用于定位，目录输出曾截断，不据此声称全文阅读。

370d9f实际读提取文本160—197行（第3节全部实验设置）、218—227行（4.3—4.4及邻接图说明）、246—255行（4.7）。采用的观察是：学习与保持应同时呈现；不同数据的权衡不同，低rank结果不能外推全部LoRA；方法应有预先约定的学习率搜索。作者比较的是指定代码/数学数据与模型条件，不是本项目短记录任务。未查看原图曲线、附录或重跑实验，不引用图中的精确点值，也不将其r256建议改成通用最优参数。

本项目因此保留全量与LoRA各自两档学习率、三seed、新任务/旧探针分项及开发集门槛。r8是本项目有限预算选择，效果未知；没有拿论文结论当作“本项目LoRA一定遗忘更少”的证据。

## 尚未获得的证据

依赖组合尚未安装/实跑，模型/tokenizer尚未加载；实际模块名、参数共享、答案token边界、FP32/BF16行为、LoRA保存/合并、跨rank梯度分母和恢复均需后续实现验证。资源表目前是明确数组假设下的算术下限，不是显存实测。只下载LICENSE不算逐条法律审阅；本轮不随代码分发上游模型或源文件。
