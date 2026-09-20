# 1301 请求生命周期研究交接

2026-09-21。本轮限定研究已完成，停止写入，交根任务接收；不表示正式章、实验或网站已验收。

## 产物

- `inference-request-lifecycle-acquisition.md`：最初范围与最终获取分别记录。
- `inference-request-lifecycle-reading.md`：现有课程、原结果、上游文件的真实阅读范围与未读项。
- `inference-request-lifecycle-notes.md`：可供1301组织讲解的中文技术笔记、统一符号/shape、纸面例子与常见错法。
- `inference-request-lifecycle-pytorch-mode.md`：子代理完成的固定 PyTorch 模式来源补读；主研究者全文接收，参与范围披露。
- `inference-request-lifecycle-sources.json`：12份采用来源的 URL、字节/SHA、行范围与14份本项目继承依赖。
- `inference-request-lifecycle-freeze.json`：以上连同本交接共6份研究产物、12份来源、14份依赖的32条身份。freeze本身不循环列入自身。

缓存11份在 `.references/inference-request-lifecycle/`，另直接复用旧 autograd.rst。上游缓存不提交；根任务可私有备份研究文档及身份台账。

## 已核清、可进入章稿的内容

1. 固定 Transformers v4.57.6 / `753d61104116eefc8ffc977327b441ee0c8d599f`，沿用0505和1002；没有升级到浮动新版。两篇采用文档全文读，所采用模板/生成/停止/streamer类与函数完整读，必要调用点读到；不称整个引擎已审。
2. messages→模板→token IDs 与 attention mask→单路生成→停止→显示。logits取最后位置，逻辑前缀宽度不等于每次实际forward宽度；支持时入口可只保留末位logits。给定$B,P,V,M,t$的含义与每步ID形状已写明。
3. EOS检查最新ID；显式新增预算在普通input_ids路径映成$P+M$；停止条件可以同一步共同成立。显示隐藏特殊token与停止不是同一开关。
4. stop string不是固定ID串匹配，支持跨token和末token的多余文本；判定器不删文本，也没有完成段起点隔离。`_sample`实际先append/stream后stop，不保证停止串尚未显示。
5. TextStreamer缓存IDs统一decode，以换行/CJK/最后空格启发式输出，支持batch1，可输出空字符串块；token步、可见文本块、UTF-8字节块不可混计。GPT-2慢tokenizer的byte恢复与RFC3629仅为这个边界提供固定来源，不冒称所有tokenizer或HTTP实现已验收。
6. PyTorch沿2.8 / `ba56102387ef21a3b04b357e5b183d48f0afefc7`。eval、no_grad/inference_mode、采样配置是不同问题；本版本generate的no_grad装饰器不替代设置eval。

## 可复用的真实结果与纸面例子

Lab23报告SHA `6203a0b2706b46f37becf980df5bfc8d2851591d5ab3e20f78a9d9c50148ee43`。本轮只读取四个sampling摘要和greedy四步trace：greedy新IDs `[1,3,4,6]`、截断上限2新IDs `[1,3]`等，属于旧手写条件表实验；不当真实LM语言质量或字节解码验证。

笔记的模板串、END片段、$P=5,M=2$、UTF-8拆段均明确为纸面说明，没有假称某个模型输出或实际tokenizer切分。旧1002的Qwen模板只按原版本/原验证范围继承；本轮未重新加载tokenizer或模型。

## 实际检查与停止边界

仅做文件获取/读取、标准库JSON/AST边界定位和字节SHA；所列源/依赖身份与缓存复用关系已在封版时核对。0模型前向、0分词器调用、0采样、0训练、0权重下载、0部署/服务、0Lab重跑、0性能测量。没有执行上游示例或生成新的模型回答。

没有新正式正文、Lab实现或实验设计执行，也没改课程目录、旧研究、Git。剩余工作是根任务接收后组织1301章稿；若未来确需真实模型演示，须另给具体输入/环境/调用预算，本轮没有默认启动它。

未覆盖：beam/投机/辅助/custom generation、完整模型forward与cache实现、fast/Rust tokenizer、TextGenerationPipeline、异步streamer、HTTP/SSE/取消异常服务、确定性或硬件性能。源码里看见这些分支的名字不算其实现通读；以上限制已在reading逐条保存。
