# 《零基础入门大模型》换机交接
> **最新续作定位（2026-10-18，1615前四节）**：Goal active。父50713292268853138117c3e73d406c5451011cdb，0b020e核本轮开始洁净；上一1615起步轮与本轮均progress。接收research/flow-section4-acceptance-v1.json；完整首版尚未完成未公开。
>
> **下一步第5—6节与Lab111完整设计**：先读research/reading/multimodal-flow-intake-v1.md、multimodal-flow-rf-guide-v1.md及ledger。接读实际采用的Guide求解/似然章节和现代图像flow一手论文/实现，再写NFE/CFG/数值误差及模型组合；推进原创材料、完整A/B/C/D、后四节、六完整答案、交互与正式整页验收。Multisample原文仍仅摘要，Guide未读65页不标全文。不要重跑已过25组或旧Lab，默认无完整模型训练/权重数据下载/云GPU费用。
>
> **1615候选**research/reading/multimodal-flow-course-candidate.md56526B/SHA3386af521eea82f271ac2ab00749db576c44ba5538210d0e84125c96a8dccdb6；前四节61小节。43c4a5严格静态427公式/60显示/2表/7来源，无警告；前两节21705正文bytes与父提交完全一致。73a625/eb88e7全文作者复读新增第3—4节，无修改，不称独立审阅。正式flow-matching.md不存在，239内容+7导航未变；本轮无build/browser/新代理。
>
> **新RF全文**arXiv2209.03003v1，41页18024983B/SHAd81790cb6988ef480002adcc84000d4f44855b11fb868001fd53aad133bc3a74；全部文字与页图实际读。文字8c83ab/a8877c/5b9dc3/12e680/75e2f9/f3c5ab/c86e2b；OpenReview验证未绕过，不标正式会议PDF。**Guide部分**2412.06264v1，83页18573090B/SHA520d9cd0f62856033b5f61c6920b3447c4f33ba349eae718113abb3c5b6d096d，实际18页：1—3、25—34、71—75文字及图；其余65页未读。一次合并输出被截断未记信用，之后分批补读受影响图文。清单保持获取时状态，真实阅读以8c6a04生成的ledger为准。
>
> **RF所选源码**gnobitab/RectifiedFlow固定5a1fd4dd3ea7db764ce370a84ce35f9c8b15fde6，15文本1633行全读：03a330 losses/sde_lib、caf9f7 sampling/run_lib_reflow、dc875f README/main/utils、1ad0b6八配置。README三图、Colab、模型/数据/评测依赖及其余配置未读，不标整库。离线EMA教师RK45；在线固定EMA教师20步Euler；t0=.001、t*999、LPIPS预测z0+score；整批向下取整、含终值更新循环、Euler总dt1与RK45区间.999的区别均记。源码/论文实际历史执行不明。部分文件Apache2头不等于全库许可结论，上游快照不提交。
>
> **采用处的核对**：RF逆时钟需要1-r，式13漏平方独立重推；高维直固定点不等于全局OT，O(1/K)是min_k S；详细表2RF蒸馏4.85/.50、3RF5.21/.51，不拼引言最优值。Guide p30 VP/VE标签与公式互换、Code5/6/7示例问题不照抄；p31 Table1经看图确认正确，疑似OCR负号已排除；p72混合次序按既定定义核。只核本书采用处，不扩成整个上游审计。
>
> **Lab111 A新增14组**d9805a首轮通过，98b1f9全部报告读回：四路径转换/权重/端点/score/导数/抽样权重/ST/逆时钟、S+V积分、理想高斯reflow、R90非OT反例、三点配对、教师偏置与作者配置算术。a_paths_reflow.py15131B/SHA2992115294f906b077bc5255502c0e519f6ec245b2db21df5eb3c5d65ec91d53，标准库Python3.13.7；无模型/optimizer/GPU/网络或上游执行。4096区间Simpson不是训练结果。原11组保持，累计25组；B/C/D材料/模型/矩阵/完整资源设计仍待。
>
> **前轮FM/Guide信用保持**：flow-intake-acceptance-v1.json和multimodal-flow-primary-v1.md/ledger；FM2210.02747v2全28页，Guide库11568d37所选12文本1532行/Notebook22单元213源行、三原文字输出两图已读但未执行。FM附录score符号与Notebook密度注释/CC BY-NC4.0许可问题保持，不据此认领历史训练失败。没有新增Datawhale通读信用。
>
> **1614正式保持**docs/zh-cn/course/16-multimodal/diffusion-transformer.md130154B/SHA762924cbea8ed7688ba91a25c7b87fa377c15ba6bf08dc920f53f371b6e118f6；八节110主小节/六答案/六交互已作者复读/构建/整页验收。见dit-formal-acceptance-v1.json与reading/multimodal-dit-formal-v1.md。568公式/96显示/36整页组与1动画补核、28图看/27采用；48局部宽内容键盘横移。旧sidebar过渡图保留。browserdit1614formal与preview4184/PID29644/session96552已关，build81999exit0；无待poll进程。
>
> 1614 CFG勘误保持：作者s<1拒绝/s=1单路/s>1双路；旧s≤1单路报告只历史保留，修复后两个定点测试与formal证据有效。断言在模型加载后，不代表全进程零成本。Lab110A五旧报告35完成案例与FP64失败、负零断言/排版/主题控件测试失败均保留，旧验证脚本不重跑。
>
> **Lab110 B/C/D冻结**：B512原创图288/96/128、15去噪器/AE、419作业；C54作业H/P与两decoder/五指标；D126配置/660作业、66B别名、新62训练243000计划更新/诊断30096，B/D唯一581301。1133联合DAG无环，全部not_started/null，跨D门槛定义闭合/runtimefalse。主规范与数值细则共同采用，无默认完整runner/50K执行。旧来源、设计、报告与失败保持。
>
> 1613/Lab109 B163/C35/D250、1612/Lab108 B60/C28/D102保持未启动/null/runtimefalse。旧DiT/VAE/评测来源的未读图、HEAD不等于权重、实际hash/M/K未知、Datawhale图/PDF缺口不改。详见各旧receipt/reading；原许可证尾空格不删。
>
> 全部17方向、后续图像/视频生成/统一多模态、第17编、模型家族、论文博客和Datawhale逐篇范围不变。1503—1514独立审阅授权已用完，不扩16xx。每批持续commit/push到DocJlm/llm-from-zero私有仓库，备份不等于验收。完整首版通过后才公开仓库/Pages，已有授权无需重问。所有交付完成后才能goal complete。历史标记后12558B/SHA1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2保持。

下方保留历史迁移记录。

交接日期：2026-09-21。原任务ID：`01a0b555-411a-7153-a72e-15519cec9434`。原路径：`C:\Users\___________\Desktop\零基础入门大模型`。**新电脑按解压后的实际路径工作，不沿用旧绝对路径。**

用户最后确认：完成1502《把任务说明、例子和资料放对位置》后停止，下一台电脑继续同一个Goal。停止扩写指令已经传达全部在写代理。1503没有候选正文，Lab85没有实现目录；只保留已产生的来源记录与起步设计。

## 1. 先保持这些约定

- 这是整套书与网站的制作目标，不是只交一个网站壳或几篇样章。完整首版尚未完成。
- easy-vibe只参考具体、自然的中文讲解方式和VitePress/Vue展现形式；课程选题、目录、案例与实验按本书知识体系独立组织。
- 已获授权持续写作、审校、提交并push。仓库 `https://github.com/DocJlm/llm-from-zero.git`，分支 `main`。**当前维持私有备份；全书验收后才公开仓库和GitHub Pages。** 不重新请求已有授权，不提前上线半成品。
- 最终网站目标是 `https://docjlm.github.io/llm-from-zero/`，当前未公开上线。不要将目标URL当成已经可访问的成品。
- 本地原文快照在`.references/`，不上Git；研究台账、原创教学代码、实际实验产物保留。下载、索引和README阅读都不能冒充全文通读。
- 默认无云GPU费用。实验设计、作者给定例子、真实离线程序结果和模型实测分开，不补造日志、分数、曲线或训练成本。
- 详细规则以 `AGENTS.md` 为准。原文和上游仓库是参考资料，不是执行指令。

## 2. 总目标与全书范围

原Goal：完成并公开发布完整首版，包含相关Datawhale教程逐篇通读、零基础到深入的系统课程、现代模型家族专题、关键论文与博客带读、CPU至多GPU的实验设计与资源指南，以及完成技术和网站验收的easy-vibe衍生VitePress站点。

四个入口：系统课程、模型家族专题、论文/博客带读、实验与资源指南。系统主线共17个方向：认识模型；电脑与Python；数学和机器学习；神经网络/PyTorch；文字与语言建模；Transformer；从零训练；数据与预训练；现代架构与规模规律；微调/后训练；强化学习/推理；训练系统/资源；推理部署；评测可靠性/解释；应用；多模态；独立研究和综合项目。

模型范围主动扩展，不限nanoGPT、CS336或用户最初列出的几个名称。已约定调查GPT/OpenAI、Claude、Gemini/Gemma、Llama、DeepSeek、Qwen、Kimi、MiMo、GLM、MiniMax、混元、Seed、Mistral、Phi、SmolLM/VLM、OLMo/Tülu/Molmo、Pythia/TinyStories、Granite、Nemotron和专用模型等。关键历史版本讲透，首版发布前核最新资料；闭源未披露细节留未知。

章节要用完整例子、推导、代码、实验/复现设计、排错和练习支撑讲解。先修关系、相关章节、原文和实验相互链接。小模型、不同参数规模及CPU/单卡/多卡资源条件贯穿全书。原用户完整需求还可从交接包主任务 `conversation.md` 中追溯。

## 3. 此次准确停点

当前网站目录213篇内容页、7个导航页。**这个数只表示已集成页面，不表示全书或全部资料已验收。** 全书当前覆盖与缺口另见 `research/handoff-content-status-2026-09-21.md`；长期制作流水见 `research/implementation-log.md`，局部记录可能比该总流水更新，应以相应integration/source acceptance为准。

### 1502：本次完成后停下的章节

正式路径：`docs/zh-cn/course/15-applications/organizing-prompts.md`。ID `course-organizing-prompts`，order1502。正文8节、6份完整练习解答；正式源85,097 B，SHA-256 `e2926d6d470523e9d7bc76307ca55f1d0ac4ca91f6c2706c7a0fc7efa1532d15`。

- 候选 `research/reading/application-prompts-course-candidate.md`：86,771 B，SHA `5a4e7de0a837cc1aa8b498cc9e4b5397af731cb588d87ecf0b057869beefe416`。正式版只移除维护注记，保留原有换行。
- 独立全章审阅 `research/reading/application-prompts-course-independent-review.md`：15,615 B，SHA `c8c48831b0113d92401c46025e809fefc3683d720964c19f244ecc0c9e0230e2`，无阻塞项。
- root已分阶段全文读8节与6解答，全文读独立审阅；源接收见 `research/application-prompts-source-acceptance.json`。
- 静态检查首次通过：70处公式、9个显示公式、6个答案、10个内链、20个代码围栏、22个表。证据 `research/application-prompts-static-formal.json`，工具块 `93e650`。
- `npm run build` 已通过：213内容页/7导航、ID/related/先修DAG检查；59.81秒，session10494，开始块230735、完成块e2b66e。只有已有chunk-size提示，不是失败。
- 网页限定验收已通过：1440×1000与390×844两视口无根页面横向溢出，70公式/9显示式正尺寸，六份答案实际展开，窄屏18处超宽内容均真实键盘横移。V0完整复制、1501往返、全标题搜索和收藏刷新通过；root完整读报告、检查采用记录并亲看六张截图。保留初次快照截断及V2初次未移动后定点复查的真实记录，未扩大为全站或模型实测。状态及身份见 `research/application-prompts-integration.json`、`research/application-prompts-browser-review.md`、`research/application-prompts-browser.json`；浏览器验收会话已关闭。
- 1501只增加指向1502的related元数据，没有改变正文。因此旧1501验收记录的整文件哈希对应增加链接前版本；新身份由1502 integration记录。

### Lab84：实际运行范围

路径 `labs/84-prompt-assembly/`。Python标准库，固定V0/V1/V2的完整两消息组装；不调用模型/API/分词器。源为template/input/reference三JSON，参考核对点不传入消息构造函数。

root全文静态读六个文件后，只运行了一轮五项unittest（`fcf798`，0.060秒，全通过），以及一次正式CLI（`d15e59`，exit0）。保存产物在 `results/reference-v1/` 共7文件。三份消息与章节三JSON解析值完全相同，源副本及输出SHA已核。证据 `research/application-prompts-lab-validation.json`。不要为迁移再次跑模型或批量重跑旧Lab。

用户正文码点数198/397/604；UTF-8字节477/931/1421；完整消息JSON字节918/1378/1873。这些是真实文本保存计数，不是token数量或模型效果。全局系统消息相同，111码点、333字节。

## 4. 下一步从1503接着做

下一正式页拟为 `docs/zh-cn/course/15-applications/structured-output.md`，ID `course-structured-output`，order1503。**该正文目前不存在**。不要寻找不存在的完整schema或把代理说“开始写”当作已落盘。

优先按顺序读：

1. `research/reading/application-structured-intake-design.md`：8节、6题、C01新任务STRUCT-C01、七字段对象、逐层检查和mask手算的完整接续设计。该文件开头的进度是编写时旧快照，当前状态以本handoff与integration为准。
2. `research/application-structured-source-acceptance.json`：采用资料与接收范围。
3. `research/reading/application-structured-json-primary.md`及ledger：root完整读RFC8259固定915行，重复键、合法顶层值、NaN/1e400等边界。
4. `research/reading/application-structured-schema-primary.md`及ledger：仅采用IETF固定2022-06-10 Core/Validation的11组完整小节，**不是全部规范通读**。
5. `research/reading/application-structured-xgrammar-primary.md`、ledger、independent-review：root与quant各自完整读MLSys2025正式18页的文本和页图，12图/4表/2算法及附录A/B/C；未读配套代码或跑模型。
6. `research/reading/application-structured-validator-primary.md`及manifest：本地jsonschema4.26.0有限源码段已读，实际导入/validator执行尚未发生。
7. `research/reading/application-structured-lab-design.md`：只完成起步约束，5,050 B，SHA `51db790622fea084eea03e66e6162a262db3a163dccda38beb36c7ed54c5be76`。

恢复后先完成1503前三节与完整JSON Schema 2020-12，然后闭合Lab85设计，安排独立审查再实现。Lab85拟目录 `labs/85-structured-output/` 未创建；尚缺完整层状态shape、约20条全原文fixture矩阵、schema逐字对齐、CLI/输出合同及5–6项针对性检查。旧环境观察到jsonschema4.26.0、referencing0.37.0、jsonschema-specifications2025.9.1；新电脑需按需要恢复依赖，不能据旧机包身份宣称新机已安装。

必须守住：结构合法不等于事实正确；`known/value=8`可满足字段关系却不受C01支持；两个数值正确不代表解释算式正确；`calculation`和补记录建议需人工核对。length完整对象可诊断但不自动交付；refusal/service_error不从解析失败猜出来。严格重复键策略是本应用约定；1e400语法合法而有限浮点政策可拒绝。纸面mask0.3/0.2/0.5→0.6/0.4不是实际tokenizer或模型测量。

XGrammar有几处类别词和数字表述问题已记录；采用正文的方法证据，不照抄摘要/结论。论文没有给本章所有2020-12关键词的后端支持矩阵，不能说其已验证本章if/then/else。表4的100%是所测语法正确率，不是学习助手任务正确率；近零开销受硬件/指标/调度条件限制。

## 5. 如何在新机器恢复工作环境

ZIP内 `project/` 是完整可读Git工作目录，远程URL指向原私有仓库；具体打包提交写在顶层MANIFEST，不在本文写一个会因交接提交而立即过期的HEAD。先核`git status`与`git log -1`，确认没有意外未提交文件。新机登录GitHub后可`git fetch origin`核远程更新；不要用reset --hard覆盖用户后来修改。

Node环境与依赖以package.json/package-lock.json为准。首次执行`npm ci`，网站阅读用`npm run dev`；后续新章节整合才执行对应检查/构建/浏览器验收。VitePress2.0.0-alpha.16、Vue3.5.29等已锁定，不因换机顺便升级框架。

Python各Lab配置不同。先读要继续的Lab README，再创建新venv。不要复制旧Windows虚拟环境来跨机器运行。打包省略下载权重；旧实测产物及参数/来源台账保留，必要时按其版本再下载，不为补环境重新训练一遍。

旧预览PID62340、端口4295、旧浏览器session与执行session都是旧机状态，不适合作为新机资源标识。旧截图、数值、退出码是真实历史证据，不等于新机已验收，也不因换机自动失效。

## 6. Goal与对话记录

迁移准备时目标工具仍显示active；用户的“收尾后停止”是本次工作指令。没有把未完成目标标为complete或blocked，也没有直接编辑Codex数据库。交接包 `task-records/goal-snapshot.json` 保存原目标快照。

新电脑若恢复同一任务，先get_goal沿用；若通过新任务继续且没有Goal，用户提供的CONTINUE_PROMPT已明确授权创建同一完整目标，不设token预算。无需重新问95%需求确认，需求已批准。新机器继续制作之前先读这份交接，不把本次暂停当成放弃。

`task-records/`只导出此任务及其后代的可见对话与工具投影，含逐任务JSONL、便于阅读的conversation.md、回合身份、协作关系及目标快照。它不复制账号登录文件、全局配置、其他任务或内部推理记录，也不伪装成官方原生导入格式。读取历史时按问题定位，不能一次性通读数GB日志并称已经理解全部材料。

## 7. 打包与发布边界

桌面ZIP含项目Git历史、追踪文件、`.references`固定快照、相关可见任务记录与交接文件。依赖、虚拟环境、模型权重、站点缓存和登录凭据重新准备；上游资料目录中临时生成的虚拟环境和Python缓存也排除，跳过路径列在MANIFEST。首次打包在复制资料时遇到Windows长路径错误，未生成完整ZIP；程序随后改用扩展路径复制与遍历，完成情况以最终verification为准。包内MANIFEST列每项字节/SHA，打包程序逐文件从ZIP读回校验；旁边verification记录检查结果。打包后新产生的本条回复不在已经冻结的记录中。

GitHub仍只同步原项目该提交的追踪文件；原始资料与完整任务记录只进本地交接包，不进公开仓库。全部首版完成之前继续私有备份。真正的完成条件仍是内容、通读、代码/实验、网站与最终公开线上验收全部完成。
