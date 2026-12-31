# 同一行得分、两种标记与两套相同配置

2027-01-01。对应读者版本 `5ae2b2eb1` 中的五篇专题。按[八个固定输入与五个页面摘要](../manifests/model-preflight-20270101.json)复查。另读了下列发布页的指定段落。没有把重新取回文件或局部复读登记成全文阅读，也没有运行模型。

## 哪个比例可以乘以 660

先从 [Anthropic 系统卡目录](https://www.anthropic.com/system-cards)确认版本。目录跳转在检索工具中没有取到文件。直接请求[出版方 PDF](https://assets.claude.com/7996e9381a207d0a7254bfc3aa6d8a39cb4f5fa9.pdf#page=218)成功，23,589,638 字节与原先留存的文件逐字节相同。用 Poppler 重看第 218、224、225 页。

- 第 218 页第一项终端任务在 Opus 和 Sonnet 两列的变化方向不同。按 5.5 到 5.6 的顺序，前者从 69.2% 到 73.0%，后者从 68.8% 到 67.9%。下方科学任务有另一组数。
- 第 224 页的 15.2% 以请求计，13.5% 以受影响的试验计。第 225 页给出 66 个任务、每题十次，按单个型号共有 660 次试验。用 660 作分母复算两项新分数的伯努利标准误，四舍五入后为 1.7 和 1.8 个百分点。复算沿用各次独立的假设。同一题的十次失败若有共同原因，复算不会消除这一依赖。
- 两页说明还提到回退模型与离线资源。报告中这两个型号的成绩反映相应的运行条件。第 225 页下半已经换到 70 项任务的科学组。见[模型专题](../../docs/zh-cn/models/claude-repairs.md)及[按次与按题的对照](../../docs/zh-cn/papers/claude56-score-units.md)。

## 为什么一项更低，另一项会更高

对照 [GPT-6.3 Astra 原文](https://deploymentsafety.openai.com/gpt-6-3-astra)图 19 之前的说明，再渲染 [PDF 第 72 页](https://deploymentsafety.openai.com/gpt-6-3-astra/gpt-6-3-astra.pdf#page=72)，页脚印作 71。图中两边分别询问一份回答里是否有重大事实错误，以及用户指出的具体错误是否再现。评判器分开工作，不能要求后一组标记都落在前一组里面。

最高常规推理档位下，原错误再现的比例按 6.3 Astra、6.2 Astra、6.2 Sol 的顺序为 3.4%、3.5%、4.3%。换到重大事实错误这一项，第一款略高于后两款。长时设置里第一款两项为 2.1% 和 2.5%。数字取自相邻说明，横轴为模拟延迟的平均值，24 小时是预算上限。图注限定在选出的 1,000 份会话。[专题](../../docs/zh-cn/models/gpt6-factuality.md)这段只对照图中型号。另看了[十二月的补充卡](https://deploymentsafety.openai.com/gpt-ada)开头与输入输出脚注，描述另一项受限预览。没有把补充卡的名称当成原图新的一列。

## 版本、配置与缓存

- 从 [MiMo 专题](../../docs/zh-cn/models/mimo-v2-5-6.md)取得五份固定配置。Flash 的 [RL](https://huggingface.co/XiaomiMiMo/MiMo-V2.6-Flash-RL/blob/9ab15d2b55a7c40b0886b26ca22ef3b52f1d9f92/config.json) 与 [MOPD](https://huggingface.co/XiaomiMiMo/MiMo-V2.6-Flash-MOPD/blob/a4e75e0c97f418be3bca40d6371c3a09638c0b94/config.json) 各 8,068 字节，摘要相同。Pro 的 [RL](https://huggingface.co/XiaomiMiMo/MiMo-V2.6-Pro-RL/blob/c8cea722e6b03e0358b9e0ae3684b6d9c6fa01e8/config.json) 与 [MOPD](https://huggingface.co/XiaomiMiMo/MiMo-V2.6-Pro-MOPD/blob/e94b6b4e3b4fb80f7093c87a4c4e26b093dfc66a/config.json) 各 9,263 字节，也有相同摘要。两组按已有的层类型约定，窗口层分别占 39/48 和 60/70。靠配置内容无法区分同组的训练阶段。[蒸馏版](https://huggingface.co/XiaomiMiMo/MiMo-V2.6-Distill-Qwen-9B/blob/4ebd5043501b335f24e4968767f3995ab43e60a4/config.json)要读入文本配置再数，线性与完整注意力分别有 24 层和 8 层。
- 从 [DeepSeek 1214 配置](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214/blob/1589ebaad349c28fa53ee02584ff0b48c1728522/config.json)核回四个主键值来源层和八个索引来源层。只取前者对应的压缩比 2、2、2、1。沿用[专题的紧凑存法](../../docs/zh-cn/models/deepseek-shared-history.md#bytes-per-token)，一套 356 字节。三个两词元一组的层在奇数长度时各差半组，比直接用 890 乘长度少 534 字节。从 0 到 4,096 及配置容量的最后两种长度，共 4,099 次逐层取整，均与按奇偶分开算的结果一致。不包含完整运行时分配。[发布说明](https://api-docs.deepseek.com/news/news261214/)讨论并行条件下任务完成耗时，不能把这个字节数换成节省的小时数。
- 对照 [Kimi 发布文](https://www.kimi.com/news/kimi-k3-2-flash)日期、开头、产品说明及分工例子。2026 年 12 月 25 日文中介绍了 100 万词元上下文、图片与视频输入，举例由 K3.1 Pro 协调多个 K3.2 Flash 执行分任务。文中的 API 与权重是当日后续计划。没有从这句话推断当前接口现状或权重是否已开放，也没有把具体案例里的耗时变化推广为固定加速比。见[对应专题](../../docs/zh-cn/models/kimi-k3.md#flash-teams)。

[复算程序](model-preflight-20270101.py)的普通模式检查保留的证据与专题源文件。加 `--live` 时从固定链接重读六个 JSON 和两个 PDF，只在内存中处理。网页观察与图表目视结果单列，不由命令自动判读。首次探查时，把两种 PDF 地址当成同样的路径深度来提取文件名导致下标越界，改用末段和完整地址，重跑在线与离线模式均通过。
