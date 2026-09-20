# 第七编701–702与Lab30：制作设计

2026-09-20。已检查第5编目标/采样/PPL接口、第6编完整decoder和Lab28源码，及第四编Lab16完整续训实现。尚未进行新语言模型训练，本文件为先行设计和资源边界。

## 两章分工

1. 701 `from-documents-to-training.md`，拟ID `course-first-lm-training`：把原创UTF-8学习笔记先按文档分成训练/验证/测试，再仅用训练文档建立字符词表；列清BOS/EOS/PAD/UNK、移位、文档内分块、右侧padding、batch有效标签数；加载Lab28的TinyDecoder，逐项连接AdamW/反传/更新/日志；保存最近及验证最佳检查点，并核连续/恢复一致。
2. 702 `reading-training-results.md`，拟ID `course-reading-lm-training-results`，先修701：用同一次真实运行的完整训练/验证损失、有效token分母、均匀/训练unigram基线、初始/最好/最后生成文本，说明模型到底学到了什么。训练流中的单批loss与对全训练集的eval NLL分开；生成策略与原分布NLL分开；验证选步，测试只最终报告；过拟合按实际曲线解释，不预设它出现或正则必有效。

每篇6题details详解。前置回链实际已有506、606、411，不重复重新讲完整Transformer、PPL、采样公式或续训通则，但必要shape/具体数据/分母在当页完整列出。正文只先写research草稿，待root移动。

## 数据与划分

- 计划24条原创中文学习笔记，每条约30–70个码点，明确文档ID和split（16训练、4验证、4测试），附编写说明。先固定并保存语料/划分，再建词表，不根据验证效果补字或调整样本。
- 字符方案仅作最小训练桥梁；按Python Unicode码点分字符，不声称字符就是token的普遍定义或字素簇。特殊ID固定PAD0、UNK1、BOS2、EOS3，其他字符按训练集字符的Unicode排序分配。
- 验证/测试未见字符映射UNK，分别记录原字符/位置/计数与目标比例；命令行前缀可选择严格拒绝未知字符，默认不静默替换。含UNK的NLL是映射后token序列概率，不能称完整原文概率或无条件跨分词PPL。
- 每文档独立加BOS/EOS，再按最多32个输入位置切块，窗口从序列offset取最多33项，输入/标签错一次，offset每次加32。相邻块共享一个边界输入token，但目标位置不重复，首字符和EOS都恰评分一次；不把跨文档后一篇首字作为前一篇EOS的标签。
- 每batch最多4个块，右侧PAD补齐、对应labels=-100。Lab28没有padding attention API，但此协议只有右侧padding，因果mask使有效位置看不到右侧PAD；无跨样本注意力，PAD目标不计损失。验证此性质，不能推广到左padding或任意mask。

## 复用与训练预算

- 直接导入只读 `labs/28-transformer-block/decoder.py`，锁定SHA256 `446c6f866c3ca20fd4d690a1d5c24c73248e7bb90e9beac49ddb19dc589510b1`。不复制/改造第二套decoder，不修改Lab28。继承其CPU/float64合同与无dropout设计。
- 模型：context32、width32、heads4、hidden128、layers2、默认不绑权，初始化沿Lab28标准差0.1。词表V由冻结train决定，参数为`26496 + 64V`。若V≤256，参数≤42880；权重+梯度+Adam两份矩估计的原始float64张量合计约1.31MiB，不含激活和PyTorch运行时，不当实测峰值。
- 固定seed与CPU单线程/确定性算法，AdamW lr0.003、betas(.9,.95)、eps1e-8、weight_decay0.01、foreach=False，grad clip1；最多200次更新、每20步eval所有train/validation块。最后不满batch保留，按真实有效目标均值训练，eval汇总sum/count。lr先用常数，无scheduler状态就明确不创建虚假scheduler。
- 一次20步工程试跑只检查有限损失、速度、内存与日志合同；不靠反复看验证生成调整质量。随后固定200步正式运行；即使生成差也如实保留。CPU目标是合理短小运行，先实测再报告时间，不预填“几秒训练会聊天”。
- 正式连续200步与77步保存+恢复到200步分别执行；同一数据顺序/每步loss/全部参数/Adam状态/最佳选择必须一致。两个分支是续训验证，不从中挑更好结果。可另用少量步数做缺优化器/缺游标/缺采样器RNG的反例，测试不访问holdout。

## 检查点与生成

- 保存schema、完整模型/优化器配置、步数、模型与优化器状态、词表、数据与Lab28源码SHA、当前文档块排列/游标/轮次、采样器Generator状态、Python/Torch全局RNG、最佳验证指标与最佳模型快照、已发生的评估记录。
- 每步更新且梯度清零后保存。重建对象/加载状态以后最后恢复RNG。`torch.load(..., map_location='cpu', weights_only=True)`只读取自己生成或明确可信文件，不放宽加载模式。拒绝旧输出目录、数据/词表/源码不一致与坏游标。
- 评估固定顺序，无随机抽batch；临时切eval/no_grad并恢复原模式，不消费训练采样器。生成用独立Generator，避免展示样例改变训练轨迹；只生成固定前缀和固定seed的少量样本，保存所有输出。
- 无KV缓存，生成超出32位置后只喂最近32个输入，位置重新从0起；这是有损截断设计。PAD/BOS不作为可选新token，UNK若出现显式显示，不悄悄删除。生成过滤后的分布不用于验证NLL。
- 当前Lab28只支持CPU且检查device/dtype，GPU不伪装成加一个参数就可用；只在正文给迁移需要修改/验证的设计，不运行GPU或租云。

## 验证清单

文档ID/split不交叉、train-only词表及未知字符处理、目标全覆盖无重复/无跨文档标签、右padding因果不变、有效分母和unigram平滑基线可手算、参数确实更新且损失有限、完整恢复/采样器边界跨epoch、错误配置/哈希/游标拒绝、eval与generate不改变训练随机流、EOS/长度/未知前缀边界、日志与保存模型独立复算。所有实测与设计分别记录，未发生的过拟合不硬写成现象。
