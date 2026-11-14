# BigCode 代码补全与训练格式

后续在 CPU 实跑 Second State 的 StarCoder2-3B Q4_K_M，固定权重长 1848976448 字节，服务端为 llama.cpp b12383。量化文件未声明预分词器类型，加载器提示会回退到 default。本次直接传入官方分词器产生的整数序列，同时用官方词表反解六份生成的编号，逐条核对停止字符串前的输出。六种输入均在换行停止；四份可通过语法检查，十二次实际调用中仅一个用例命中。另外两份保留额外空格，语法阶段已失败。此处根据生成记录更新前次仅完成分词和手写补全的状态。见 generation-audit.json 与 Lab188 的 generation-tests.json。[量化发布](https://huggingface.co/second-state/StarCoder2-3B-GGUF/tree/7fca3e2da2ce31df411461e2cb9cae2d2b492f35)

已对照 SantaCoder 固定模型卡的模型摘要、架构、补空示例和显式拼写说明，StarCoderBase 的模型摘要与补空示例，以及 StarCoder2-3B 的摘要和发布配置。三者模型卡分别给出 2048、8192、16384 的上下文长度。StarCoder2-3B 配置写明滑窗 4096，30 层、24 个查询头、2 个键值头；SantaCoder 配置写多查询注意力，24 层、16 个注意力头。旧 StarCoderBase 仅读公开卡片。两款开放分词器的 JSON、代码、输入与结果分别记录。没有载入这三个生成模型的权重。[SantaCoder 卡片](https://huggingface.co/bigcode/santacoder/blob/bb3be599767d93ce716293e9193c027e855a9524/README.md) · [StarCoderBase 卡片](https://huggingface.co/bigcode/starcoderbase/blob/88ec5781ad071a9d9e925cd28f327dea22eb5188/README.md) · [StarCoder2 配置](https://huggingface.co/bigcode/starcoder2-3b/blob/733247c55e3f73af49ce8e9c7949bf14af205928/config.json)

报告 v1 共 61 页，本批核对第 16 页 5.1 节、第 30 页 7.5 节与第 31 页表 16，另读同页 RepoBench 的题目、提取规则与截断预算以区分两种评测。训练描述先以 50% 概率选仓库，再对其中分出的代码块以 50% 概率变换。因此在所述方案中，一个可变换块被选中的边际概率为四分之一，同一仓库内各块共享第一步选择。这个推导不直接给出被变换词元占比；仓库名元数据排除在变换外。3B 训练集取 17 种编程语言，不能把报告对整体源档案的语言覆盖数照抄为 3B 的训练集大小。[第 16 页](https://arxiv.org/pdf/2402.19173v1#page=16)

第 30–31 页单行填空每例采样 20 个，温度 0.2、top-p 0.95，报告平均完全匹配；与“20 次中有一次能通过测试”的定义不同。按显示值复算 7B 减 15B，在 Java、JavaScript、Python 上分别高 20.6、22.8、12.7 个百分点。作者在正文说明 15B 的 FIM 比例在大部分训练期间低于原定值；这组点不构成控制其他变量后的参数规模实验。表 15 的执行结果预测与表 16 的文本匹配属于两种题型。[第 30 页](https://arxiv.org/pdf/2402.19173v1#page=30) · [表 16](https://arxiv.org/pdf/2402.19173v1#page=31)

Lab188 两个相同前缀、不同返回要求的原创函数分别用两个分词器、两种标记拼写编码，八份完整记录含字面片段、编号和字符偏移。一个拆开的伪标记可与空缺前的空白共同形成一个词元，因此用偏移与原串交集确定覆盖范围。原生三个标记在 SantaCoder 中分别为 49153、49155、49154，在 StarCoder2-3B 中为 1、3、2（按实际输入的前、后、中排列）。两条手写补全交叉填回，四种组合都能解析；六个正确输出、六次错误变量引用均运行检验。保留生成模型单卡与多卡实验设计。下一步接 BigCode 家族、论文表 16 与 Lab188 正式页面。
