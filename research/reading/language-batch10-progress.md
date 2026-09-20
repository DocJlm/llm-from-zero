# 语言与训练资料第十批检查点

检查点：累计459条，372份全文/完整教学源码、32份重复映射、55份非教程。第十批a—d新增20条（19全文+1去重）。

本批范围：base-llm第11章PEFT/LoRA/QLoRA与全部配套Notebook、游戏知识底稿；第12章RLHF/DPO；第13章量化/DeepSpeed与完整量化Notebook；第14章FastAPI与四份服务源码。

阅读边界：不执行上游脚本、不调用教师API、不训练/量化/部署；Notebook文字、教学源码和保存文字输出完整读取。量化冗长日志后段移除重复时间戳/logger前缀，保留并逐项读完全部层测量、警告和进度。图像/外部原论文仍按逐条read_scope留缺口。

关键发现：
- QLoRA数据切分与问答证据不足；只检查input_ids非空不能排除labels全-100。
- RLVR不等于无reward hacking；PPO负优势clip平台方向文字解释错误；GRPO需处理组奖励标准差为0。
- DeepSpeed章ZeRO2节省上限、64卡1T容量与自己公式矛盾；状态公式表不是实际训练峰值/实测。
- 量化Notebook标题7B而实际1.5B，AWQ生成错误解释量化；能顺利生成不等于通过能力评测。
- FastAPI宽泛异常捕获把400改500；同步预测放async仍阻塞；部署子目录缺models文件需要从C8复制。

继续：第14章Linux/uv与Docker、配套重复源码；第15章Git/CI、第16章安全、第19—20章多模态；随后tiny-universe、code-your-own-llm、diy-llm、llm-algo-leetcode。PDF与未看图表另有待核查范围。保持每20条更新并持续阅读。


## 479 条检查点

累计 479 条：385 full_text_read、36 duplicate、58 non_tutorial。新增 20 条已逐份落盘到 language-batch10e—10i.jsonl。base-llm 余 47 项（含未抽取 PDF）。本段读完 Linux/uv/Docker、Git/Jenkins、安全威胁建模、ViT/CLIP、BLIP2/LLaVA、统一多模态，以及 Seeker Omni 配置和特殊 token 源码。

需要原始证据复核：GPT-4o 未公开内部编码器设计，不能由端到端推断无编码器；Qwen3-Omni 的首包延迟表注明理论冷启动条件，不能在正文写成普适实测；CLIP 配套仅前向损失，无训练循环。Seeker YAML include 使用全局 seen，重复无环包含可能误判为循环。继续逐层读多模态工程的模型、数据与训练代码，并检查长篇配套教程。图像/外链/PDF缺口仍独立保留；没有执行上游代码或租GPU。


## 499 条检查点

累计 499 条：404 full_text_read、36 duplicate、59 non_tutorial。新增完整 1599 行 Seeker Omni 教程（原文自注未完工）及模型/数据读取/冻结/检查点/调度源码，见 language-batch10j—10k.jsonl。base-llm 尚余 27 项（含 PDF）。静态阅读发现：图像注入快路径只比整批占位总数可能跨样本错配；top-p过滤丢弃跨阈值token；EOS需要逐样本完成状态；全-100文本标签无保护；RoPE与autocast下QKV dtype的潜在不一致待运行验证。继续数据准备与两个实际训练循环。


## 519 条检查点

累计 519 条：411 full_text_read、36 duplicate、72 non_tutorial。新增两份训练循环（589/737行）、下载清洗与入口元数据，见 language-batch10l—10m.jsonl。关联配置调查发现清单初筛未包含YAML/TOML，已从同一固定提交获取6份并核对Git blob SHA，加入清单（已显示阅读全文，阅读笔记下一小批落盘）；因此base-llm总量由187增为193，当前待记录13份，含PDF1、配置6、数据预处理源码6。

训练逻辑问题：val_dir未使用；epoch恢复会从第0个epoch再跑全部epochs；梯度累积尾数直接丢弃，非更新边界保存不保留部分梯度；E2E三个组件非事务保存，缺vision文件仍继续恢复；YAML入口固定avgpool和冻结LLM，未开放文中部分功能。数据问题：清洗压平换行损伤代码/诗歌；原始下载覆盖不触发中间缓存失效；Flickr按image train列表筛选值得保留，但尚无验证评估。


## 539 条检查点

累计 539 条：426 full_text_read、36 duplicate、76 non_tutorial、1 partial。language-batch10n—10o 保存数据构建源码、6份追加配置，以及TinyTransformer正文/完整源码/Notebook、Qwen2源码带读、SentencePiece包装。base-llm非PDF文件均已逐份处理（149全文、10重复、33元数据）；600页PDF已下载校验并抽取页文本，但仅物理页1—4和目录实际阅读、第4页视觉查看，明确partial，不能算全读或整体重复。

新发现：packed resume追加但重读源文件开头；SFT预分配meta不能当完成标志；预训练默认180000*32*340约19.6亿输入token位置（满batch假设），不等于唯一数据量。TinyTransformer编码器与解码器共用idx导致因果训练未来泄漏、残差归一化代码不符公式、crossattention强制源目标等长；Notebook只测形状。Qwen教程将rsqrt误释为平方根导数、推理mask可有可无需限定、expand后reshape不保证零拷贝。继续TinyLLM主线与配套代码。


## 559 条检查点

累计 559 条：445 full_text_read、36 duplicate、77 non_tutorial、1 partial。language-batch10p—10q 完成 TinyLLM 全文与训练/模型/采样/数据配套、TinyAgent 五份、TinyRAG 七份、TinyEval 正文和指标。TinyLLM 默认标称BF16但实际autocast固定FP16且scaler关闭；init_from=resume未实现，训练100001次更新，日志仅末microbatch损失。RAG长行切块混用token与字符，rstrip().isspace()循环逻辑不能找到词边界，Notebook确实显示英文去空格。TinyEval多选仅预测一个字母时predicted_answer为空，all(empty)导致误给半分；指标解析器本身必须有反例检查。没有执行上游程序/API。继续评测剩余代码、扩散模型及GraphRAG。


## 579 条检查点

累计579条：456 full_text_read、36 duplicate、86 non_tutorial、1 partial。language-batch10r—10s完成TinyEval剩余代码与Notebook、补抓并校验9份配置/样例元数据，以及TinyDiffusion完整567行正文和6份源码。Tiny-universe清单由76增至85，余38份。新增问题：Qwen2模板写<im_end>而非<|im_end|>；greedy与采样评测不对称；多参考答案支持被注释；DDPM预测的是聚合噪声而非单步增量，采样方差代码beta与正文tilde_beta不同，入口误传不存在device参数；图像评测删除Inception分类头却用特征softmax算IS，真实图二次normalize与fake范围不同，全部真图先resize299导致约53.6GB FP32张量。上游报分/2小时陈述不作为复验结果。继续GraphRAG和其余配套。


## 600 条检查点

累计600条：472 full_text_read、36 duplicate、91 non_tutorial、1 partial。language-batch10t—10u 完成1325行GraphRAG正文、714行核心代码、全部prompt/API接口/Notebook与样例，以及663行TinyIMGRAG正文/全配套。Tiny-universe余17份：CDDRS两稿与内嵌CLIP源码、Notebook和数据说明。GraphRAG抽取示例加入原文没有的随机森林优于SVM关系；消歧分支存在format/标签/ID键多重不一致，chunk在抽取前缓存导致失败后不重试，全局分数字符串排序。ImageRAG只再生成一次不复判；CLIP缓存只按batch序号，图片排序/模型更换后可能旧缓存错配；图引导加载SDXL两次导致瞬时双份显存。所有是静态阅读全文所得，未执行API/GPU/数据库；5+3图与外链原文仍未计已读。


## 620 条检查点
- 累计620个唯一路径：484全文、36重复、99元数据、1PDF部分阅读。新增10v—10x。
- tiny-universe全部85项文本/教学代码已分类阅读（61全文、24元数据）；图片、外链原论文/独立仓库仍有缺口，不能称全部资料完成。
- CLIP模型/分词源码与两个Notebook读完：提示和标签曾使用ImageNet训练集挑选，零样本不意味着未用下游标签选提示；候选softmax非校准置信度。
- CDDRS两个稿件实质不同，均完整覆盖。发现中文空格计数、短块丢弃、分块标点去除后再次按标点切导致上限不保证；readme缺encode及两个类方法；查询增强结果并未使用；confidence人为按引用数量累加。
- code-your-own-llm开始主线；环境命令有激活缺失/拼写等问题，硬件预算缺配置口径。后续继续数据/架构/SFT/RL并核对配套代码。


## 640 条检查点
- 累计640个路径：492全文、36重复、111元数据、1PDF部分阅读；新增10y的20条中12条为真实元数据/空文件，未伪报20篇正文。
- code-your-own-llm数据1662行、52cell Notebook、5个教学检查脚本、5090训练报告读完；余架构/SFT/RL三章。
- 关键问题：Notebook cell34先用后定义results；质量脚本只抽样/字符启发式；数据正文声称无BOS而Notebook明确有BOS；报告d10为133M而主文表42M；最终时间戳含RL但总墙钟可能还停留SFT阶段。
- 7个0字节文件逐个记录，未当教程。
