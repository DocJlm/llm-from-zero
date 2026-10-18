# 《零基础入门大模型》换机交接
> **最新续作定位（2026-10-18，1614六交互局部验收）**：Goal active，父ee5d7a41d1c7bfba4d37afec0615c10278c7825a，7bde4c洁净。上一第8节轮与本轮均progress。接收research/dit-interactions-acceptance-v1.json；整书未完成未公开。
>
> **下一步从第4节接续整章复读**：第1—3节共37小节已经0a094a/b6a00c/1732cb全文作者复读，无正文改动。继续第4—8节与六答案，核文字/六交互边界，再正式1614接入、related/导航、严格公式/链接、全站构建、本地整页答案/交互/搜索/收藏/阅读恢复/手机验收。已过局部组件不重复重做；只核整页整合或新变动。不要再开已齐备B/C/D设计或重跑旧实验，完整runner/全矩阵执行不作为默认前置，无默认云GPU费用。
>
> **候选**reading/multimodal-dit-course-candidate.md130408B/SHA9d87c98f57bf337be34b20c185c8f0ecee180ace9e9a2ec1158e22a463defc7b，八节110主小节+六答案+六组件。仅在1.9/2.8/3.11/4.8/5.11/6.15末尾插入DiffusionTransformerLab，正文原字节保持；d887dd最终static-v3：568公式/96显示/9表/24来源，SFC无错。正式页仍不存在，正式站点238内容+7导航。
>
> **组件**docs/.vitepress/theme/components/DiffusionTransformerLab.vue29657B/SHA3168554b6ba945685a02c144c1f3fa20dcb14ce105acd0a5748d3806808abaff；utils/dit.mjs7777B/SHA86b2bb211d90c8c88c3d4b8693489f6d8783aa3e53ed82dcc426e809bd00158d；data/dit-examples.json3834B/SHA5fd7f2410fac67ba9eef76ccb3b1ec3fc4ef69b5319121016dcdfa7ac0ab7a0d。33b54a只读导出8旧来源/7预算模型，主题仅两新增行。六模式patch/attention/modulation/gradient/budget/guidance，全部解析而非模型成绩。
>
> cc12ae Node10项先9过、scalar项因strictEqual(-0,0)中断；numeric-v1保留。test-correction-v1把数学零断言改为===0，无容差/无产品改动；0fbb19只按name-pattern补scalar项1/1通过，前9不重跑。原测试源码可逆恢复原SHA，utils/data保持。不要把此处首失败和旧A的FP64模型失败混为一谈。
>
> **局部浏览器**74ed72 controls-v1共33真实控件检查通过，含六实际剪贴板/键盘展开、CFG作者s≤1单分支、重排和模型预算；无异常/console warning/error/失败请求。首visual-v1在已过5项后因手机视口找桌面主题开关超时，0c07d8保留；dde462桌面快照找到真实开关，修测试视口。
>
> 首15截图全看，修标签避开连线、预算表头换行、舍入与宽表滚动说明；visual-corrections-v1保存逆修复链，7ef3fe静态v2。d62709最终visual10项过，手机预算数字不再靠横滚；另外四宽表ArrowRight移动185/240/88/129px。浅色两指定文字对比5.8015/5.3716，深色8.0990/7.5722，非全站WCAG认证。
>
> 最终17图也全看，图注圆下→圆旁另修，caption-correction-v1保存；605b46核图注及三替换图。35PNG全部已看，采用17（替换3 attention，其他14模式未变）。完整清单见output/playwright/dit1614/screenshot-review-v1.json。长组件图同宽高视口，只捕捉时隐藏fixture导航；真实390×844视口图未隐藏导航。严禁把局部fixture称为正式1614全页验收。
>
> 4da387/ed8e27/31fb93确认三版全站兼容build exit0；最终build-v3命令162.189秒、构建器157.53秒，当前源身份一致，chunk>500k提示原样保留。source/log/output在output/playwright/dit1614。7e2b66关浏览器dit1614；32e249核唯一Node PID14204命令为tmp/dit-preview/5184后停；4cc270确认session53503 exit1是主动停止。三个build会话均终结，无待poll进程。独立fixture源在research/dit-local-preview-v1.json，tmp不提交。766385核仓库PRIVATE。
>
> 研究记录reading/multimodal-dit-interactions-v1.md。使用frontend-design/Playwright/verification技能；Vue官方useId等只局部条款查询。没有新模型源码/论文/Datawhale全文信用、新独立代理或公开部署。
>
> **A与上轮保持**：A_GUIDE/a_read_evidence/a-evidence绑定5旧报告35完成案例+1 FP64失败；read-only总览false是正确历史状态，FP32两项/三次固定数组SGD不覆盖旧报告。9cc590上轮新答案9组全过，原候选130030B及两次数学分隔符排版失败/索引125澄清可由上轮receipt逆恢复；不用重跑。当前六答案新增交互前已作者复读，但第4—8/六答案的本轮整章连续审阅仍须接续。
>
> **D冻结**：15节21874B/SHA9b7bf98d3724ef1157cc61cc9c8cd6b699d1e38c7644fd4d141b15e4049277e6，与D_NUMERIC_DETAILS共同采用。2aca2e生成4JSON，53e5df13项标准库/d5dee5读回。126训练配置/660未启动作业、66个B训练别名；新62完整训练243000计划更新、诊断30096、B/D唯一完整训练581301。B419+C54+D660=1133作业无环，另1虚拟根。B/C跨D资源定义已闭合，runtimefalse；旧B/C pending字段不改，读取D绑定补充。
>
> D将bootstrap加载、资源计量、完整执行分开。CPU P按环境实例化不隐含GPU，G05仍双设备/H仍CUDA-NCCL；保持规范批、H尾批成本、AMP成功/尝试时钟、20vs7+13完整恢复。PR整行缓存4*r*max(N,M)，实际M/K未知；K13/M17只是检查输入。磁盘计初始/最终潜及PNG/NPZ，512MiB元数据与1.25+2GiB只是预留政策。全部峰值/速度/费用null。旧13项与后来补充细则边界见D资源reading/ledger，未实现ZIP64 50K writer。
>
> **B冻结**：512原创图288/96/128；53413e材料11组、ca98cc contact-v2仅标签，旧16文件不动。15去噪器+449095参数确定性AE，419未启动作业/3别名，933a6a9组/494080读回；B_SPEC与B_NUMERIC_DETAILS共同采用。无真实AE/cache/成绩，不借Lab109未执行权重。
>
> **C冻结**：12节19382B/SHAb2a6596440f89ad9bba8ea085c3b53c64835e472e2e7548eb3d9ef135e098c9c，与C_INPUT_DETAILS共同采用。54未启动作业，H/P分开，9个50K指标批/450000计划图；主去噪400624/解码450688/输出450752，分支样本187866400/API12523900。f80df7有限8项/e76ac0读回，无TF/特征/权重/模型/GPU；二维FID7不是模型成绩。旧np.bool与SciPy警告保留。
>
> C来源c9029c ledger17项2533直接行/83重复卡映射，另Keras24行；evaluator653全读，diffusers0.35.2仅指定片段。9资产HEAD200正文0，真实权重/参考hash与M/K未知，6模型卡图未看。旧获取94705已ef18a1退出0。类表360/417冲突见勘误，Lab109四选另核一致；旧源/表/规格/报告保持。DiT许可证第53行原尾空格不得删。
>
> 旧1614正式11+supp14页图文、作者12文本2650行/Notebook7单元已读；timm1.0.22旧7全文1001行/2局部325行，SHA匹配。README两展示图/未用timestep_sampler未补读。Datawhale9.5两图已看/错引已核，其他图缺口与两PDF未通读保持；本轮无新上游/论文/Datawhale信用。
>
> 1613正式已验收；Lab109 B163/C35/D250、Lab108 B60/C28/D102仍未启动/null/runtimefalse，旧失败保持。1503–1514独立审阅授权已完成，不重派、不扩16xx。
>
> flow matching后续单元、视频/统一多模态、第17编、模型家族、论文博客、Datawhale逐篇与完整首版范围不变。每批持续私有commit/push；完整验收后才公开DocJlm/llm-from-zero和Pages，已有授权。全部交付完成后才goal complete。历史标记后12558B/SHA1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2保持。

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
