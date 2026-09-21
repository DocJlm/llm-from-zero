# 换电脑交接：内容进度与尚未完成的工作

2026-09-21，`/root/quantization_affine_source`。这是内容盘点，配合 root 的总 HANDOFF 使用；不替代最终提交、压缩包、1502 构建与浏览器验收记录。本次停止是用户要求在当前章节收尾后换电脑，不是整书完成。总 goal 应保持 active。

## 1. 先看这几个结论

- 主线已推进到第十五编开头。第十二编、第十三编、第十四编已经有成组正式正文与分章验收记录；1501 已正式接入，1502 正由 root 完成最后的网站收尾。**本次交接所说的 213 篇内容页，是站点内容数量，不是完整首版的完成判据。** 本作者读取 README 时它仍写 212 篇内容页与 7 个导航页；最终数量、源码身份和1502验收状态以 root 此次总 HANDOFF 为准。
- 已有大量模型专题、论文带读、原创实验和真实研究笔记，不能把已有工作重新列为全未做。反过来，某个家族已有几篇正文，也不代表该家族历史、分支、当前版本和资源条件已经完整覆盖。
- 第十五编后续、第十六编多模态、第十七编独立研究与综合项目，以及模型家族与资料通读的缺口尚未完成。公开仓库和 GitHub Pages 的完整首版发布尚未交付。
- 1503 已有原创设计和已接收的一手来源。**本次检查时预期候选文件尚不存在，Lab85 只留下未完成的起步设计；没有 Lab85 实现或运行结果。** 不要因来源齐了就登记章节完成。
- 不需要为了交接重跑旧训练、模型、Lab 或历史浏览器测试。下一台电脑先核对总 HANDOFF 所列提交与归档，再按具体接续任务补需要的检查。

## 2. 下一台电脑先读哪些文件

建议按这个顺序接续，不要一开始遍历全部阅读台账：

| 文件 | 先解决的问题 |
|---|---|
| root 本次写的总 HANDOFF | 最新提交、桌面 ZIP、恢复环境、1502 最终构建/浏览器结论，以及用户暂停要求。本文写作时该交接仍在收尾，不猜它的最终路径或结果。 |
| `AGENTS.md`、`research/PROJECT.md` | 总范围、私有持续备份与完整验收后公开的边界；easy-vibe 只参考讲法和网站形式，内容独立组织。 |
| `README.md`、`research/EDITORIAL.md` | 本地阅读/构建入口、目录、文章元数据、写作与证据标准。README 的计数可能落后于最新一次接入。 |
| `research/implementation-log.md` 的末尾、`research/backup-log.md` | 找最近正式接入和备份记录。它们是按时间追加的历史，不应把早期“正在写”当成后来仍未完成。本文未全文重审这两个长日志。 |
| `research/curriculum-applications.md` | 第十五编1501–1514的知识依赖、已有内容排重与后续计划。开头的当时状态是历史快照。 |
| `research/reading/application-structured-intake-design.md`、`research/application-structured-source-acceptance.json` | 下一章1503的完整任务、八节/六题设计及已接收来源范围。 |
| `research/reading/application-structured-lab-design.md` | Lab85暂停点、已协调的七字段方向与仍未冻结的合同；不要直接拿它开始执行。 |
| `research/model-source-inbox.json`、`research/model-inbox-reconciliation-20260921.json` | 模型家族的已做范围、剩余方向，以及四个过期状态已经如何纠正。 |
| `research/reading/README.md`、`research/reading/progress-summary.json` | “路径已读”和“完整教程通读”的口径；随后只打开当次需要的分组队列与来源台账。 |

`.references/` 是上游固定快照，按约定不进 Git；依赖、虚拟环境、构建缓存也不能假定会从 Git 恢复。它们是否包含在本次 ZIP、如何校验，由 root 总 HANDOFF 说明。研究笔记、manifest 和已保存实验结果属于应接续保留的证据，不能用重新下载的滚动 main 静默替换固定版本。

## 3. 课程与实验目前到了哪里

| 范围 | 可以继承的已有成果 | 还不能据此声称什么 |
|---|---|---|
| 第一至十一编 | 已有从入门、Python、数学、PyTorch、语言建模和 Transformer，到小模型训练、数据预训练、架构、后训练、强化学习的正文与实验链。对应设计入口包括 `curriculum-foundations.md`、`curriculum-data-pretraining.md`、`curriculum-modern-architectures.md`、`curriculum-adaptation.md`、`curriculum-reinforcement.md`。 | 本次只做总览盘点，没有重新逐篇核这些编的正文、练习、来源与验收，也没有重数全部单元。旧设计中的局部“待写”须结合后续日志核对，不能直接作为当前缺章表。 |
| 第十二编：训练系统 | PROJECT 与后续记录明确已有15个正式单元，覆盖资源、精度、重计算、并行、性能与恢复等；有相应局部检查记录。 | 纸面模型、小规模代码检查、引用测量不等于全套真实多机/GPU训练成绩。 |
| 第十三编：推理部署 | 1301–1311 已正式制作，包含缓存/调度、量化、推测解码、本地部署、服务接口与基准记录；有分章审校、构建与桌面/窄屏验证。 | 不能把 Lab79 小文本检查变成实际模型转换，把 Lab80 人工协议测试变成已启动 vLLM，或把 Lab81 离线测试变成真实吞吐对照。 |
| 第十四编：评测、可靠性与机制 | 1401–1412 已按阶段完成正式接入。末端1412的日志记录完整八节六题、来源范围、公式/交互与局部浏览器检查。`research/curriculum-evaluation.md` 提供全编分工。 | 章节中的人工计数、手写张量、任务包和论文结果有各自身份；不得改写成在用户设备上重新测得的结论。旧来源笔记也不自动等于完整“论文带读”栏目页面。 |
| 第十五编开头 | 1501 客户端职责、协议/内容/应用状态与重试边界已经接入。1502 提示组装正文和 Lab84 已制作；最终站点收尾由 root 负责。 | 不把1502仍在进行的本次浏览器收尾提前标通过，也不因此声称第十五编结束。 |
| Lab84 | `research/application-prompts-lab-validation.json` 记录 root 完整静态读六文件，首次5项离线测试通过，组装 CLI 一次退出0，并核三份完整 messages 与正文相同。产物在 `labs/84-prompt-assembly/results/reference-v1/`。 | 这是固定 V0/V1/V2 的0/1/2演示组装，未调用模型/API/tokenizer；字符、UTF-8字节不是token，不代表演示提高回答质量。 |

Lab 编号延续到84，不意味着每个目录都做了真实模型运行，也不意味着83种前置方法都可用一个命令重新验收。后续应继承各实验已有的唯一执行范围，只有改动或实际问题才安排必要复验。

## 4. 1503 / Lab85 的精确暂停点

1503拟正式路径为 `docs/zh-cn/course/15-applications/structured-output.md`，id `course-structured-output`，order1503。当前有 `research/reading/application-structured-intake-design.md`；它从1501的协议/内容/应用状态和1502的任务合同接续，讲 JSON、schema、自动业务检查与人工核对，不把“能解析”当“事实正确”。

已落盘并接收的来源见 `research/application-structured-source-acceptance.json`：

- RFC8259固定915行文本，root实际全文阅读；外部引用未由此通读。
- JSON Schema Core/Validation固定2022-06-10草案，root实际读采用的11个范围；**不是两份规范全文**。
- XGrammar正式论文18个物理页，root与本作者分别实际读全部文字、图表与附录；仅论文阅读，未运行语法引擎或模型。独立审阅在 `research/reading/application-structured-xgrammar-independent-review.md`，其中记录了印刷与算术疑点，不应照抄成实现规则。
- 已发现 `research/reading/application-structured-validator-primary.md` 文件，但本次未读其内容或认定其最终接收状态。恢复时由 root 的最终交接与该记录确定固定 `jsonschema` 实现采用范围。

本次对 `research/reading/application-structured-course-candidate.md` 的读取返回“路径不存在”。此前作者有开始写作/七字段计划的消息，这不足以证明有已保存候选。因此本文只确认**尚未取得落盘正文**，不猜另一路径或内存草稿；若暂停后 root 收到其他文件，应在总 HANDOFF 补上实际路径与身份。

Lab85 的唯一已有设计：`research/reading/application-structured-lab-design.md`，5,050字节，SHA256 `51db790622fea084eea03e66e6162a262db3a163dccda38beb36c7ed54c5be76`。它明确暂停于设计起步，未获实现接收。

尚需完成：完整层状态/错误位置合同、intake十二组错误对应的约二十条全原文fixture、人工期待表、实际schema逐字对齐、文件布局/唯一`--out`/字节上限、五至六项针对性检查设计；然后才是代码、独立审查与首次有限离线验证。`labs/85-structured-output/`未由本任务创建，没有schema、fixture、validator、tests或运行报告。

已经协调但未形成稳定schema文件的七字段为 `schema_version/material_id/material_version/gradient/updated_w/calculation/batch`。继续时保留这些关键边界：

1. `stop/length/refusal/service_error`来自明确的人工协议事件，不能由解析失败猜拒答。`length`即使带完整对象也不能据此交付。
2. 分开标准JSON解析、本地重复键/非有限数政策、schema、自动业务检查、人工`calculation/needed_record`核对；未做的层写`not_checked`。
3. `NaN`不是标准JSON常量；`1e400`是合法数字语法，但可能在浮点表示阶段成为无穷。转义后同名的重复键按本书政策拒绝，不称标准语法MUST。
4. 数字正确与字段齐全仍不足以给完整业务通过；好的对象也先进入`needs_human_review`。不以人工期待复制出“实际报告”。
5. 只用固定本地人工材料；没有模型、自动修复生成、XGrammar或通用生产沙箱。当前没有授权因为换电脑而提前执行它。

## 5. 后续课程、模型专题与精读还缺什么

第十五编按 `research/curriculum-applications.md` 继续：1503结构化输出；1504有限工具；1505可追溯文档索引；1506词法检索；1507向量检索；1508融合/重排；1509完整RAG；1510检索与答案分开评测；1511工作流与Agent；1512恢复/记忆/长期任务；1513指令与权限边界；1514综合应用交付。此表是已批准的接续设计，不是这些章已经写完。

第十六编仍需系统落实图像/音频表示、ViT与跨模态对齐、视觉语言模型、语音、扩散/流匹配、图像视频生成及相应数据/训练/评测。第十七编仍需从问题、文献、复现、控制变量、消融、失败记录和成本分析走到训练与应用综合项目。本次未发现并验收两编的完整正式正文，不能因前文已有多模态家族或研究方法片段就视为替代整编。

模型进度以两个模型索引交叉看，下面是其明确记录的已做与剩余，不是本次重读原报告：

| 家族 | 已有局部成果 | 仍保留的缺口 |
|---|---|---|
| OpenAI、Anthropic | 早期GPT与gpt-oss专题/实验；Constitutional AI历史专题及长任务工程来源范围。 | 指令/偏好/推理、多模态、当前系统卡和家族演进须继续；机制研究课程不自动补齐Claude全家族。 |
| Google/DeepMind | Gemma1/2/3、3n和Gemini1.0/1.5/2.5/3的正式专题/带读及限定审校；Gemma4另有已读范围。 | T5Gemma、APS等分支、尚缺内容和发布前新资料；不能沿过期inbox把已完成历史稿重列为未写。 |
| DeepSeek、Qwen | V3与Qwen3首发报告/配置/专题/小实验已有局部验收。 | 家族索引仍列关键历史/后续及专用、多模态分支。索引“来源方向待做”可能落后于主线已采用的新研究，先对照台账，勿盲目重读。 |
| Kimi、MiMo | K2/Muon三篇与Lab；K3、Linear、Attention Residuals已有来源范围；MiMo7B与V2-Flash专题/实验。 | Kimi早期/后续关键演进、多模态与各家未覆盖分支；固定研究范围不等于完整家族。 |
| Llama、OLMo | Llama1/2/3/4与Code Llama若干专题/带读；OLMo1/2/3专题、带读和Lab。 | 其余分支及发布前核查；Tülu/Molmo需单独覆盖。Meta Muse只在PROJECT中作待查条目，不可偷换成Llama5。 |
| SmolLM/SmolVLM、Pythia/TinyStories | SmolLM已有专题/带读与CPU小实验；Pythia/PolyPythias原文、代码范围与三检查点实验。 | SmolLM3完整报告/未覆盖代码、SmolVLM、TinyStories等仍按索引补齐。 |
| 其他必需家族与专用模型 | `model-source-inbox.json`仍单列GLM、MiniMax、Hunyuan、Seed、Mistral/Ministral、Phi、Granite、Nemotron和Embedding/reranker/reward/code/math。 | 本次没有逐家寻找潜在零散成果，不能断言一份来源都没有；但没有据此认定这些家族系统专题已经交付。 |

独立“论文与博客带读”入口也还不是完整课程清单。nanoGPT/nanochat、固定年版CS336、Smol/Ultra-Scale Playbook与数据/系统/多模态等资料按已有台账继续，先检查已做范围，再补课程实际缺口。`model-source-inbox.json`的某些宽泛剩余方向（如评测、机制）已被后续主线采用了一部分，不能解释为该方向所有材料都未读；同样不能因写了1401–1412就自动把所有独立带读页登记完成。

## 6. 资料通读与发布仍有独立缺口

`research/reading/progress-summary.json`当前保存2,807个带完整记录的来源路径，`whole_corpus_complete:false`。它明确包含练习、代码、引言等，**不是2,807篇独立教程，也不是最新全部一手论文的实时计数**。本次没有运行汇总脚本更新数字。

系统/应用组的完整清单审计要看新版指向：`systems-corpus-coverage-audit.md`保留第180批旧表，但开头要求转看第219批。`systems-handoff-batch219.md`记录固定母集6,060路径，602独立完整正文；媒体2,579项中2,121项未有逐项记录，正文引用待看下限1,323；另有partial/外部不可得范围。旧`systems-queue.jsonl`为零不等于全清单完成。这些历史计数用于定位后续工作，不能把所有界面图片与外部产品扩成课程选题。

基础/语言组另有 `foundations-progress.md`、`foundations-remaining-queue.json`、`language-inventory-review.md`、`language-remaining-queue.json`；本次只发现入口并作有限检索，没有逐项审计其最新待读数。easy-vibe有自己的队列与style记录；学习其自然讲解方式，不转用其内容目录。所有“已下载”“已建索引”“读过README”“论文在来源表里”仍不能替代真实全文记录。

全书最终还须完成：内容覆盖查漏、模型/资料截止日复核、统一术语和交叉链接、资源条件核对、实验设计与真实测量区分、整站搜索/导航/公式/图片/交互/移动阅读验收、许可证与来源说明，然后公开 `DocJlm/llm-from-zero` 并验证 GitHub Pages。当前持续私有push只是备份；本次交接不改变完整首版前不得公开半成品的约定。

## 7. 本盘点的实际阅读范围

本次完整读取README、PROJECT、EDITORIAL、curriculum-applications、curriculum-evaluation、reading/README、progress-summary、model-source-inbox、model-inbox-reconciliation、systems-corpus-coverage-audit、systems-handoff-batch219、application-structured-lab-design、application-structured-source-acceptance和application-prompts-lab-validation。部分读取implementation-log末尾、evaluation-progress开头及可见增量、1503intake前55行；基础课程/SmolLM等只做指定词句检索。1503intake和若干来源的更早全文阅读属于已有任务记录，不冒称本次重新完成。

有两次过宽文件发现输出被截断，只用于定位，没有算作完整文件清单或正文阅读；一次候选读取明确失败，已在暂停点保留。没有逐份审计所有台账，没有重新读全站正文或全部模型报告，没有运行实验、validator、模型、构建、浏览器、统计或研究汇总脚本。此任务只新增本文，未修改任何课程、实验或旧研究记录，未操作Git。
