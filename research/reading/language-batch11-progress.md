# 语言模型/训练阅读检查点 11

2026-09-19；累计 684 个路径已记录：520 全文、45 去重、113 非教程、6 partial。正文与代码只做静态精读，没有运行上游脚本或把上游日志当作本项目实测。

本次从 664 推进到 684：language-batch11c 至 11h 新增 20 条，其中 15 全文、5 重复。完整覆盖 assignment1 Transformer Notebook、三个消融模型和训练差异、diy-llm 第 3—6 章、MoE 三个实现、FlashAttention Notebook；英文第 2 章完整读后记录翻译去重，三个 MoE 代码及 FA Notebook 按字节一致去重。

主要发现：Transformer Notebook 未传入 mask；MoE TC 掩码输入无法屏蔽专家偏置；EC/Top2 的 .tolist()/.item() 切断 router 梯度；MiniLM 缺因果注意力、padding 占容量。FA Notebook 默认 CPU 张量却用 CUDA Event 计时、sdpa 不保证 Flash 后端；章节将 FA2 split-Q 与 split-KV 混淆，online 分块归一化作用域未写清。GPU 章节存在 65B BF16 权重进 80GB、带宽换算少十倍等资源错误，需用原始规格与公式重算。

已处理路径的仓库：happy-llm、so-large-lm、llm-preview、llms-from-scratch-cn、tiny-universe、code-your-own-llm、post-training-of-llms；这不表示外链图表/论文已全部核完。base-llm 还留 PDF 的图文对照 partial；diy-llm 125 路径未读（含 11 未下载 PDF），另 5 篇 PPL 只有图的页面保留 partial；llm-algo-leetcode 743 路径待继续分类/去重/通读。

下一步按依赖读 diy 第 7—8 章 GPU 编程与分布式，配套 assignment2，再读扩展律、推理、数据、评测、RLVR 与剩余作业。图像与引用论文缺口分别保留，不能以文章全文状态冒充已核。

## 704 路径检查点

再新增 20：language-batch11i/11j/11k，16 全文、4 元数据。累计 536 全文、45 重复、117 元数据、6 partial。完整阅读 diy 第7/8章及 assignment2 的 README/导读、基础data/nn_utils/optimizer、PyTorch与Triton FA、attention测试与adapter、通信demo/profiler、分片optimizer及两套测试/common。没有运行上游。

新发现：GPU编程CUDA示例x未定义、Python英文未注释、Triton tanh指数溢出；分布式正文ReduceScatter带宽多除world_size，DDP缺zero_grad。assignment2 PyTorch FA固定64块丢尾、接口缺causal参数；Triton Q向floor丢尾、KV ceil无边界检查、没有backward，test adapter尚全为NotImplemented。ShardedOptimizer动态加参数缓存不刷且重建丢状态，外层state_dict和scheduler未代理；demo无梯度归约。保存这些缺口用于后续原创测试设计。

剩余diy路径105，继续基线完整model、DDP bucket/overlap/benchmark与两Notebook；上述导读的阅读全文不等于原始PDF已读。


## 726 路径检查点

新增 22 条（11l/11m/11n/11o）：18 全文、4 元数据；累计 554 全文、45 重复、121 元数据、6 部分。diy-llm 剩 83 路径，另有已标 partial 图像缺口；llm-algo-leetcode 仍有 743 条未读。

- 系统作业两份 Notebook 全部教学文字/代码/保留输出读完；作业1 cell39 嵌入 tile 图已目视。重复代码与独立文件逐行比对后记录范围，Triton Notebook 另有 backward 实现，不能误去重。
- 规模规律第9章 940行及 Assignment3 全部7个文本/代码文件读完。
- 实质疑点：Assignment3 两个拟合入口把 FLOPs 当参数量 N；只用固定 N 的训练轨迹无法识别完整5参数缩放面；最优 D(N) 的系数反写。模型eval仍执行 F.dropout、训练记录用单batch training loss，因此曲线不支持跨规模泛化结论。
- 第9章把二维直方图率直接推广 n^(-1/d)、M=D/N增大说成更易过拟合、μP无条件跨规模保证，多处参考文献编号不一致/似占位，须在原创课中重新推导并查原文。
- 以上均为静态研究审查；未运行上游训练或分布式代码，未租GPU。继续第10章推理与后续数据作业。


## 748 路径检查点

新增22条（11p/11q/11r）：16全文、6元数据；累计570全文、45重复、127元数据、6部分。diy余61路径，algo余743路径。

第10章推理1188行、第11章数据1049行与FastText代码，以及assignment4的导读/5处理脚本/adapter/6测试和元数据已逐篇读完。图注与外部图本体分开记。

重要核查：GQA投影计算量应4BTD(D+Dkv)，不是MHA的8BTD²；GQA长序列decode理想算术强度应H/Hkv而非1。缓存NumPy例子的attention结果根本没参与生成。数据清洗把50–100000词写成字符，电话regex残留左括号；实际adapter抽取返回1、多接口尚未实现。WET解析器按行前缀切分且把模型评分写死0/1，不能当真实置信度。数据Notebook尚未读，接下来补全与训练器。


## 768 路径检查点

新增20条（11s–11x）：18全文、2元数据；累计588全文、45重复、129元数据、6部分。diy剩41路径，algo仍743路径。

- Assignment4两Notebook全部85个教学cell、结果/警告已读；机械进度刷新排除，作业二cell20的100条原始网页转储仅抽查，范围明确记录。预置训练包6文件与第12–14章全文（664/823/1106行）已读。Assignment5导读、SFT/EI/GRPO helpers、数学grader1080行等9文件已读。
- 新问题：MinHash教学代码用字符ngram且估计Jaccard替代作业要求的词ngram+真实Jaccard；格式化题的accuracy与格式门控耦合；PPO章节有冻结critic、terminal reward/advantage混淆；RLVR将AlphaFold误当RL实例、REINFORCE回报求和重复、GRPO代码与公式不对应。
- SFT/EI脚本热更新vLLM权重时未清prefix cache，尾部不足梯度累积批次被丢弃；SFT保存代码被注释，EI仅权重不能精确续训；数学验证器有单位清洗误判与平台/超时边界。
- 未执行上游训练或访问在线WandB报告。继续GRPO主循环/作业讲义与后续多模态章节。


### 检查点：788条路径

新增20条路径（11y—11zh）：GRPO两份脚本、229单元Notebook、1342行对齐作业译文、评测作业4份、多模态/推理/LeCun三篇完整章节、完整英文资源核算翻译、两份课程索引、4份提示模板与环境配置、FastText精确重复映射。累计 788 条：{'non_tutorial': 131, 'full_text_read': 604, 'duplicate': 47, 'partial': 6}。新增prompt/config已从固定提交下载并校验Git blob SHA，尚未执行上游训练/安装。

新发现：GRPO的奖励/格式解析与模板耦合；pyproject依赖和vLLM版本有严格条件；SigLIP负例标签错误；多模态与世界模型观点存在过强归因。剩余diy主要英文对应章节、PDF及图片附件；下一段继续llm-algo-leetcode基础与教学代码，同时保留diy附件队列。
