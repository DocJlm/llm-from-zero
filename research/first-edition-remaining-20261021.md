# 首版剩余范围：按批准规格核当前入口

## 2026-12-27 两次检索包更新与模型专题

[隔离读者版](first-edition-review/application-edition-20261227.md)对应作者 `0c3f713b8`，读者 `de249894e`。保留 4 条历史行后，823 项站点与 28 项发布测试已通过。原有 97 条查询有一项未达到期望。“版本检查 暂存”在作者 `cffe7c6cb` 恢复首位，同时出现“调用缓存 执行器”目标排第三。作者 `d75ad3b2f` 的[整站复验](first-edition-review/acoustic-step-20261227.md)两项均排第一。保留另一条通用查询“每种语言等权”的原始第三位。

下一次独立读者重放从上述读者版续接全部后续提交。两次修改 `scripts/pages-downloads.json` 都只换现用检索包的长度和校验值，保留各自历史行。[定向复测](first-edition-review/cache-tables-20261227.json)给出两版的原值、中间值与末值。检索包现用 2149d6cc，两个退役值 89ff2d57、4bdabcee 分别核对，早期路径修订的两个原值仍需识别。重验包内章节、Lab95 样例、检索查询和交互。模型专题来源从 455 处增至 462 处，带读来源从 461 处增至 462 处，旧统计和程序摘要不能直接套用。检查重新生成的历史、目录、分包和全部搜索结果。

[版本对照](first-edition-review/model-report-versions-20261227.md)已核 116 个 arXiv 编号的版本入口，选七组报告对照相关页。未据此将其余 329 个非 arXiv 来源位置标成已全面更新。继续核指定的[外部原件](reading/foundations-external-access.md)，包括六份 Hydro 作业、CSDN 调试文章和原课堂 Drive 文件。第三方资料、旧历史及实验语音的分发依据、正式发布流程和最终线上检查仍需处理。旧预演的[本地重复文件](first-edition-review/preview-files-20261227.md)与这些独立验收项分开计算。

## 2026-12-27 两份应用实验包更新后的验收范围

[作者版复验](first-edition-review/application-reader-20261227.md)对应 `3ffe2e754`，使用最新的两份实验包，包含 Lab92 摘要、练习环境、权限对照与目录跳转修复。四个宽度分别做过本地文件核对、输入旧摘要、展开完整解答与点击目录。新结果不替代历史检查。本地恢复 ZIP 的命令见同页。

[读者历史预演](first-edition-review/plot-edition-20261227.md)止于作者 `eba7d4c99`，留有一项作者表摘要断言失败。后续[双表检查](first-edition-review/application-tables-20261227.json)各通过三项。完整读者重放需保留四条历史表差别，把两份新版 ZIP、召回率交互、手册和测试变更纳入同一输入，复查实验代码位置和分包数，按当次提交重跑。继续核实指定[外部原件](reading/foundations-external-access.md)、第三方素材和历史分发依据、模型资料时效及最终站点验收。未将预演和私有备份视为公开发布。

## 2026-12-27 图表和预览格式

[最后一次本地站点预演](first-edition-review/position-check-20261227.md)的作者输入为 5a082cdbc，已包括关闭视野预取的修改。验收记录晚于该提交。当前包内、网页和实验目录的 Lab133 图一致。对 21 张 SVG 逐图核文本、渲染和几何，另对两张资源页示例反算绘图坐标。保留原绘制文件和历史分发范围的区分，详见[图表说明](first-edition-review/plot-labels-20261227.md)。

新增[网页数组与视频](first-edition-review/raw-previews-20261227.md)及[四份包内的时序和图标核查](first-edition-review/package-timing-20261227.md)。已核清显示范围和来源的材料无需重复做同一轮定位。仍需核尚无明确依据的历史分发范围、第三方素材和模型合成实验声音，补外部作业与文章原件、冻结前的版本核验，并把 817895a6c 之后的改动和新回执一并接入读者历史。最新字节预查覆盖其中 16 次提交，没据此增加通读计数或公开站点。

## 2026-12-27 重新查卡、工作流与评分单

[第 1504 节和整站检查](first-edition-review/card-inputs-20261227.md)对应私有作者 `92f7644de`，正文与脚本已在原下载包上做单步对照。此时有 180 课、103 个模型入口、152 个原文入口、117 个实验入口和 1 个资源入口，另有 7 个导航页。新增入口数为零。这是当前目录快照，文末 10 月的早期统计仅作历史参考。

[Hello Agents 练习](reading/agent-flow-20261227.md)补完一条部分阅读，[预测文件](reading/agent-predictions-20261227.md)补核可见内容和中间运算。[外部作业原件](reading/foundations-external-access.md)新增提交差异核对，未补到六组完整题面、指定调试文章和课堂 Notebook。声音、素材与历史分发范围沿用下文的核对记录。统一读者版需纳入 817895a6c 之后的全部交付改动并检查实际发布版本，当前仅预查新增版本字节。

## 2026-12-27 图片生成范围与查分工具

[PNG 清点](first-edition-review/png-replay-20261227.md)已给当前网页的 1,958 个位置逐组定位，含[条件采样与查询修复](first-edition-review/diffusion-pixels-20261227.md)和[场景渲染复查](first-edition-review/scene-sources-20261227.md)。对 CIFAR-10 只查同尺寸对齐图块的精确 RGB，该比较没有覆盖其他格式、变换、模型权重或全部历史。其余图表、非 PNG 资源、包内独有材料、历史提交和可分发的依据仍需对照实际范围。Kokoro 讨论列表未取得，公开问题的评论未补足相应声线输出的授权说明。没有加配音任务。

本轮最终预演对应作者 56c7feda6，813 项站点测试和 28 项发布测试通过。上一轮统一读者历史的作者输入仍为 817895a6c。后续统一检查必须包含新增正文、版本补录、离线修复与应交付的回执。六组作业、调试文章及课堂 Notebook 的原始材料缺口仍按[既有记录](reading/foundations-external-access.md)处理，不能据此轮图像复算提高通读计数。

## 2026-12-27 三份修订与两轮站点检查

已核[Gemini 的新分支和集合评分](first-edition-review/gemini-choices-20261227-site.md)，以及[DA3、Cola 数值与出处](first-edition-review/model-versions-20261227-site.md)。作者 fa4ea183d 的模型专题共 455 个来源位置，440 个不同地址，126 处 arXiv 引用均已固定版本。对 116 个不同编号查了历史，三份晚于相应专题核查日期的修订核过相关段落。仍要区分早期原版与现行说明，审核其他会变化的页面、图表使用与历史交付权限。外部作业和材料未因本轮版本核对而补齐。最新统一读者演练对应作者 817895a6c，后续修改与核查回执要按实际交付范围继续接入。

## 2026-12-27 统一输入和正式发布之间还差什么

[读者提交 2731740f0](first-edition-review/reader-arrows-20261227.md)对应私有作者 817895a6c。已接入此前十次提交，核定 17 编课程、103 篇专题、152 篇带读、117 个实验页与 200 个实验包的导航及本地分包。已按读者提交重跑 801 项 Node 和 28 项发布工具测试。预演的 757 项访问检查均走回环地址。没有上传附件、公开仓库或启用 Pages。

- [基础课外部原件](reading/foundations-external-access.md)仍有六组作业、外链调试文章和课堂 Notebook 的原件缺口。保留相关补读与重复映射，不能把其他版本算作原件。
- [本轮声音核查](first-edition-review/reader-arrows-20261227-sound.md)对回两类实验语音、说明和损坏样本，不需补教材讲解。其余素材及历史可公开范围按权利来源核实。已查已知私人字段和旧讲解，不涵盖所有未知形式。
- 模型目录从[前次代表路线表](first-edition-review/approved-models-20261227.md)的 444 个来源位置变为 448 个。仅 SmolLM 的专题来源栏有变动。正式冻结时还要对各家族实际采用的版本核时效。检查记录晚于固定输入，公开内容应对应验收过的确定版本。预演与正式发布、实际公网浏览分别留证。

## 2026-12-27 关系表的编号与方向

[四处原媒体补核](reading/rag-arrows-20261227.md)已经对回固定文件、24 个嵌入标签、300 帧缩略图和密集图中的边。原有省略、重叠与遮挡仍有限制。[Lab202 及分包检验](first-edition-review/edge-budget-20261227-site.md)对应作者 eb7a3b731。另需将验收回执接入读者版本，与外部题面、许可和发布前版本检查一同继续。

## 2026-12-27 从预测表找到验证输出

[200 个现用包与内层文件](first-edition-review/tensor-files-20261227.md)核过四种指定后缀。351 个位置能在作者目录匹配独立对象。其余 2,896 个位置分别对到验证预测、训练检查点及取件卡训练记录。来源匹配不替代许可核对，[另查 NPY 与 NPZ](first-edition-review/tensor-files-20261227-arrays.md)，16,825 个有效数组位置和一个损坏样本分列。[本地检验](first-edition-review/tensor-files-20261227-site.md)已到 7ea56f6fd，后续读者版本还需纳入此次记录并完成统一验收。

## 2026-12-27 检索计分及出版入口

[评分与来源核查](reading/rank-gain-20261227.md)实跑固定 trec_eval 的采用部分、Lab92 与 Lab173。四章出版社入口可定位题名和页码。五个 Stanford 原入口仍未取得有效在线响应，三个 ACM 入口仅核元数据，继续保留已查的公开替代资料和原有阅读范围。[MIRACL 题数复算](reading/rank-gain-20261227-miracl.md)使用开发集题号和标签，未重跑论文检索。[分包检查](first-edition-review/rank-gain-20261227-site.md)已到 42070d9d5。站内歧义词的初次名次保留。下一次读者版整理需加入之后的验收记录和待核版本，正式公开与线上核对尚未执行。

## 2026-12-27 SmolLM3 的来源与实际行为

[指令版模板和配置](reading/smollm-switches-20261227.md)复核了 11 个文件位置，区分单独加载生成配置与只从模型配置初始化。[成品页检查](first-edition-review/smollm-switches-20261227-site.md)已核本次四页改动。模型专题中的日期指第三代本次复核范围。其它家族与采用材料仍须按各自原始证据核对版本、许可和使用条件。作者增量已预查至 ceb4f79ea，尚未接回统一读者提交。

## 2026-12-27 目录与全文范围

[侧栏链接的逐项核对](reading/datawhale-entries-20261227.md)覆盖六个固定站点，另查四个示例的静态入口。[十二份数学材料](reading/datawhale-entries-20261227-math.md)含五幅图与五个自行计算的检查。站外课表、原件和版本差异继续按[外部材料台账](reading/foundations-external-access.md)处理，保留授权范围。读者库增量从作者 1a202b1ae 之后继续。

## 2026-12-27 整理版增量与分包体积

[同一构建](first-edition-review/edition-sync-20261227.md)已纳入 1a202b1ae 及以前的 23 次增量。读者提交 fc5651e40。网页与 29 个独立附件本地收发一致，17 个旧区间另加一段 Git 数据的边界已复核。完整读者历史的压缩包长度仍超过平台的仓库体积建议，Pages 来源仓库与发布内容有不同的体积要求。发布前核定公开范围和实际投放方式，保留来源、许可与可复核记录，另接回本次及以后的增量。未完成外部原件核对、全部采用结论审校和线上检查。

## 2026-12-27 模型核对表和网页里的练习

[固定树 HTML](reading/datawhale-sites-20261227-review.md)补查正文导出和八道作业的具体位置，另列 41 个页面的静态检查范围。[专题与实验查阅表](first-edition-review/approved-models-20261227.md)的 29 组共 103 篇模型页，配套[四档分包复查](first-edition-review/loaded-counts-20261227-site.md)已包含前一轮 Qwen 配色修正。表中日期指向不同范围的来源核查，不能替代版本和采用结论的逐项审校。继续核相关教程、外部原件与分发条件。统一读者库仍需接回增量、复验后公开及线上核对。

## 2026-12-27 Qwen4 与两个同名规模

[固定分片](reading/qwen4-shards-20261227.md)、[普通词表](reading/qwen4-vocab-20261227.md)与[交互页面](first-edition-review/qwen4-storage-20261227-site.md)补到 12 月的 Qwen4-35B-A3B 及其 FP8 发布版。这里有实际分片头、配置及示例对照，未调用模型，也不推测托管型号参数。其它家族、外部教学原件、来源时效与许可按已有分项记录继续核实。19 次增量预查到 eee546c6b。其后修正的配色及新回执还需纳入统一读者库和最终分包，未公开。

## 2026-12-27 八份包、两版客户端和六个上游配套文件

[来源核对](first-edition-review/package-origins-20261227.md)与[私有版分包检查](first-edition-review/package-lookup-20261227-site.md)已覆盖题面重合、采集客户端、来源提示适用版本与 8c794d7ca 以前的本轮增量。全文件相同检查无法判断局部改写的出处。[六个补充文件](reading/datawhale-supplements-20261227.md)仅四个新增全文记录，保留工作流的核读范围。其余教学材料、外部练习原件、相关资料更新与分发条件需按分项说明继续核实。此后的回执尚未接回统一读者历史，最终验收和线上验证待完成。

## 2026-12-27 固定仓库的教学文件与速率复算

[七类文本资料与 PDF](reading/datawhale-texts-20261227.md)已核 5,907 条路径，含 2,617 处有范围与笔记的全文登记。不能据此断言教程和所有素材均已通读。六份脚本本次逐行读完。版本映射与空文件另列。外部原题、截图缺损与非本次文件格式继续沿用分项范围。[计数修正与计费练习](first-edition-review/training-clock-20261227-site.md)已进入本地分包，未接入最终整理版。其余来源、分发条件、近期变动、公开部署及线上实测仍需完成。

## 2026-12-27 逐项对回 Notebook、练习和灰度批次

[按路径查记录](reading/datawhale-notebooks-20261227.md)覆盖固定仓库里的 544 个 Notebook 和按名字另选的 251 处练习材料，去重后共 764 条路径。不能由此推出所有教学正文、内嵌练习、图像或外部材料均已核完。[课堂作业十](reading/leedl-axis-20261227.md)有带编号的导出稿，仍无课堂原件的同版证明。私有输入的[整站实测与读者版增量预查](first-edition-review/axis-inputs-20261227-site.md)到 5d8c50f7e。下一步核其余正文、非文件名可识别的随堂练习、许可与最新来源，纳入整理版、复验再公开。

## 2026-12-27 素材查询与逐件取回

[素材和来源复查](first-edition-review/media-lookup-20261227.md)为私有 0bb24fdfa 增加网页文件、课程、来源说明与实验包之间的查询。已验证 2,311 个位置，未扩大原件授权或听核范围。现有记录和网页改动晚于上一份整理版候选。下一次整理需纳入仓库换机页和本次新增索引，复查读者版分包和线上实际文件。

## 2026-12-27 整理版合并预演

[隔离候选 89c67a5af](first-edition-review/unified-20261227.md)已经接到私有 ec9949134。此次把上次开发站的触屏修复、两处新增段落、历史清单修订、整站构建和回环收发放在了同一份读者源码下核对。保留 689 个含旧目录的实际内容位置及对应说明。未重跑全部实验、未据此扩大许可或原文覆盖。尚需在发布输入上确认随后的仓库说明、审校与资料范围，完成公开和线上检查。[外站原件](reading/foundations-external-access.md)仍按实际取得的版本区分。

## 2026-12-27 先看访问顺序，再看终值

[两节课与实验复算](first-edition-review/reverse-records-20261227.md)含私有 471f1b8cd 的本地整站核对和随后的触屏修订。最终版要再测 320 像素宽、22 像素字号下连续点按。外部材料已补[13 处笔记画面](reading/p2s-note-images-20261227.md)及[入门课堂的图床对应](reading/leedl-linked-figures-20261227.md)。六组 Hydro 原题、调试同版文章和 LeeDL 课堂第十份 Colab 的缺口不因本次核对而改变。尚未公开。

## 2026-12-27 三个包的四份报告

[逐项核对](first-edition-review/active-records-20261227-history.md)对应私有输入 82436e37e 和整理版本 3f26219c7。两版各核 4,205 个位置，历史引用仍指向原件。现可用[离线程序](../scripts/verify-records.py)复核。仍需纳入后续提交，按最终统一版本做整站验收。外部练习及同版原件的缺口没有据此减少，尚未公开发布。

## 2026-12-27 读者版的五份清单与评分边界

[零分与空值](first-edition-review/zero-recall-20261227.md)覆盖第 204、504、1510 课，临时分包到 d44075ac5。整理版历史接回维护提交 d90966d6a 时加入 Lab91 和 Lab92 的[五份文件同步](first-edition-review/reader_lab92_chain.md)，得到本机候选 fd090ac3f。新增的常规回归和验收记录需随其后的增量纳入。再核[六章笔记](reading/p2s-expressions-20261227.md)与[第四章流程图](reading/p2s-branches-20261227.md)，外部作业原件仍按现有边界记录。未公开发布。

## 2026-12-27 从同一份下载回到课堂步骤

[24 包指定步骤](first-edition-review/reader-runs-20261227.md)已有对应记录。私有输入 f4b246ed6 的[整站分包](first-edition-review/reader-runs-20261227-site.md)与后续四档版式复测分开记录。正式统一候选需要包括最终版式。[入门课随堂练习](reading/p2s-conditions-20261227.md)有讲义与学员笔记的对应，未据此增加外部作业原题的阅读数，未对外发布。

## 2026-12-27 原目录和新入口

[制作路径](first-edition-review/relocation-20261226.md)已对回 37 处来源。三份解压对照外再核了[两条入口](first-edition-review/relocation-20261226-reports.md)。[下载页及站内核查](first-edition-review/recorded-paths-20261226.md)对应私有输入 7779a6171，临时目录已释放。24 包有逐项的路径说明和例子，实跑只覆盖所列五条入口。未改写历史记录。仍须将新改动纳入最终统一候选，完成受限外部原件的核验、公开发布及线上检查。

## 2026-12-26 候选历史、阅读位置和项目路径

[隔离候选](first-edition-review/edition-rebuild-20261226.md)已核至原件 7bf6a20c2。完整索引以重新渲染的 Markdown 逐节复现，四档跨屏续读与收藏移除均通过。外层共 6299 份站点文件和附件。旧讲解和已查的个人主目录、邮箱无命中。另查出 13 个资源和 24 个 ZIP 中留有制作根目录。需分开处理历史证据与可执行入口，仍须保留来源和校验链。此前受限的外部原件继续按实际可读范围记录。本次没有公开或执行远端部署。

## 2026-12-26 容量分析与实测模型规模

[边界与来源](reading/base-crop-zero-20261226.md)给出上游 PDF 的 13 页观察及两份容量表的复算。[第 1211 课与计算器](first-edition-review/zero-capacity-20261226.md)另核模型并行和数据并行的分工。在原私有输入 344320cda 上完成本地分包与站点核对。外部原件、最终统一候选、正式发布和线上验证仍按实际范围保留。

## 2026-12-26 交卷顺序与旧版权重

[重查 2058 个去重路径](reading/duplicate-targets-20261226.md)，按原有记录保留译文、分段阅读与非教程的差别。从中选取 [Happy-LLM 示例](reading/happy-batch-versions-20261226.md)核对请求数和循环内的等待。第 1111 课和 Lab204 在[完整预演](first-edition-review/rollout-versions-20261226.md)中来回检查，覆盖 ed2e8a55f 的网页改动与下载链接。实验室排程用的是假设秒数，未做远程训练。此前的外部材料访问限制、统一公开候选和线上验收仍需分别处理。

## 2026-12-26 部分克隆和解压长度

[第 208 课](first-edition-review/selected-labs-20261226.md)用临时目录从私有 main 实测。另从 122afc846 [重新构建网站](first-edition-review/zip-space-20261226.md)，读者侧核到 200 个实验包、560 页、184 个检索分片和两种分发路径。三页最后的文案与单位练习另在本地开发站验证。外部作业、受限资料、公开版本与线上验证仍分开记。

## 2026-12-26 收到文件以后，读者从网页能走到哪里

[实际发布历史中的源码路径](first-edition-review/repository-targets-20261226.md)按本地候选 3093b5ed0 复查。修订后的 559 个编辑入口、183 个文件和 79 个目录都能在候选中定位。对照 553 个资料面板，检查 2227 个来源位置。与上次完整核对相比另测 56 个新地址，保留三个 DOI 与五个教材页的访问问题。[纸书位置、论文副本和界面修订](first-edition-review/figure-and-ranks-20261226.md)另列。仍须核最终统一构建和真实公开站点。

## 2026-12-26 从 Notebook 重放到站点下载

[三份补读](reading/p2s-cell-order-20261226.md)来自相同课程的另一公开分支，原作业链接不变。[三课修订及下载回放](first-edition-review/notebook-order-20261226.md)覆盖七种执行顺序、两处共享文件和当前 200 个下载的外层源码。以 6969b673d 对应的临时版本 208c84fe8 核 560 页、204 个实验入口、744 项站点测试和 19 项发布测试。上游原题等访问缺口仍在，未做线上验证。

## 2026-12-26 本轮哪些输入已经核过

以下版本分别给出，避免把不同提交的结果拼成整书公开验收。

| 对象 | 本轮可按文件复查的内容 | 保留范围 |
| --- | --- | --- |
| 课程阅读 | [29 份版本清单与 5016 个核对位置](first-edition-review/scope-paths-20261214.md)、[依赖文件和分词作业](first-edition-review/animal-prefixes-20261226.md)、[Hello-Agents 练习与指定版本实跑](reading/hello-agents-dispatch-20261226.md) | [涉及登录、拒绝访问或失效的原件](reading/foundations-external-access.md)未补记。[按入口和提交核对](reading/source-links-20261226.md)已区分原始上传、课堂链接和验证页面。历史 PDF 的可见边界、配置附件、片段与去重记录分别保留。 |
| 家族和带读 | [GPT-2 发布与样例核对](reading/gpt2-sample-units-20261226.md)、[GPT-6.3 Astra 和 Claude 5.6 对照](reading/clustered-scores-20261226.md) | 后者为指定表和系统卡节选，未把一项评测推及整个模型，未做商业模型试跑。两份新资料已接回专题、[带读与实验](first-edition-review/repeat-trials-20261226.md)，[自动评分的比较](reading/astra-graders-20261226.md)另保留阅读范围。新增 [Kimi 与 DeepSeek 两条 Flash 资料](reading/flash-branches-20261226.md)，权重只查元数据。 |
| 代码与体验 | [读者工具](verify-records/README.md)和[本地还原](first-edition-review/rehearsal-update-20261226.md) | [本地复核](first-edition-review/tool-queues-20261226.md)覆盖 17 编、180 课、103 份家族专题、152 篇带读、117 个实验页面、一份资源指南、7 个导航页和 200 个现用下载。两档宽度各翻完 180 课。[按课号查找](first-edition-review/course-finder-20261226.md)和[实验编号复核](first-edition-review/lab-directory-20261226.md)核到 204 个实验入口，含指向课文的 87 个入口。资源估计、原始实跑与重复核验各按实验单独记录。 |
| 公开文件 | [网页与附件的十六份录音核查](first-edition-review/tool-queues-20261226-recordings.json)、[提交署名](first-edition-review/edition-private-email-20261226-trial.md)、[17 个本机包](first-edition-review/edition-local-packs-20261226.md) | 分批试验基于私有原件至 e7d1a4669，[增量副本](first-edition-review/edition-trials-20261226.md)后另用[两包重建](first-edition-review/edition-two-packs-20261226.md)核到原件 50a3b62d0，1773 次提交。再用[八次修改的增量](first-edition-review/tool-queues-20261226.json)核至原件 1de342a98，1781 次提交，未使用外部对象目录。所有分支、原文件、旧下载和备份目录的公开权限没有变动。 |
| 最终发布 | [本机预演](first-edition-review/tool-queues-20261226.md)从 1de342a98 对应的候选 a85cc8497 重建，已包括[上传步骤修订](first-edition-review/action-versions-20261226.md)。后续私有输入 0f9e6425c 另有全站临时构建记录 | 最终统一的源文件、发布标签、真实 Release 附件、域名、在线链接和读者功能还须验证。没有把本机分包作为公开发布。 |

## 2026-12-26 题号、分母和交付

[第 1401 课的新例子及复核](first-edition-review/same-paper-20261226.md)用包内 12 份原始记录重算。新旧站点只此一课正文有变化。720 项 Node 测试、19 项发布测试、搜索、窄屏和回读均为本机证据。

## 2026-12-26 系统媒体计数更正

[逐行对照](reading/systems-media-repeat-20261226.md)确认 12 月 14 日原第 79 表已覆盖 2,106 个原缺记录位置。12 月 26 日六批从原第 68 表另起的核对是复查，280 个位置全部重叠，新增覆盖数为零。它们的 progress.outside 不能用来安排未读任务。保留原有 12 处部分记录、视听范围与独立的非媒体清单。

## 2026-12-26 共创项目截图与记录计数

[原文与检查结果](reading/hello-agents-project-figures-20261226.md)复核 44 个位置。按十行固定输入重算部门均值，另核六个图形定义和三个共用同一内容的路径。

## 2026-12-26 旅行助手的指标版本

[原文与检查结果](reading/hello-agents-metric-versions-20261226.md)核 31 个位置，复算分组比例与 128 种布尔组合。旅行助手项目两个相邻版本使用不同的字段集合，原报告实际字段与分母仍待逐行证据。

## 2026-12-26 载入范围与工具返回

[原文与检查结果](reading/hello-agents-context-20261226.md)复核 44 个位置，另用读者包核 Lab93 的 70 次运行和 20 个输入诊断。图中百分比只做算术复核。

## 2026-12-26 表结构与行证据

[字段复查](reading/hello-agents-source-fields-20261226.md)复核 26 个位置，对回扩展章全部图号及上一批七处复用图。两张配置图中的列来自目读，没有查询真实表。

## 2026-12-26 工作流配图与交付判断

[工作流复查](reading/hello-agents-workflows-20261226.md)核 149 处引用，另从应用与检索包重放 Lab85。两次结果清单逐字节相同。未把截图或程序结果计入新的全文阅读。

## 2026-12-26 历史恢复验证

[固定私有主分支的独立恢复](first-edition-review/history-recovery-20261226.md)核 132,042 个对象。218 份只出现在旧版的文件已在本机生成替代内容。推演涉及全部 1,735 次提交，后续还须对回包外引用、处理分发范围及复核最终版本。

## 2026-12-26 第一章配图与文档中的相对路径

[配图复查](reading/all-in-rag-setup-20261226.md)核 60 个位置的 41 份不同内容，英文准备课的 25 处引用另按原文目录解析。

## 2026-12-26 修订版读者核对

[第 1706 课改短操作后的实物](first-edition-review/group-records-site-20261226.md)已核搜索、跨编导航、两种字号和本地传输。此处的 6,258 个文件属于本机分包预演，正式发布范围单列。

## 2026-12-26 练习页的窄屏复核

[7a8241c3e 的生产预演](first-edition-review/group-records-site-20261226.md)保留实际截图和读者页的核验范围。后续文字修改只影响第 1706 课的替换步骤，已在两个包上重放。

## 2026-12-26 第二编到第十七编的分组练习

[源码与读者包复核](first-edition-review/group-records-20261226.md)分别检查同键覆盖、列表分组和恢复起点缺失。当前证据限定为假设表的计算检查，不能代表硬件测量。

## 2026-12-26 入门课的来源

[课表历史和课后通知](reading/p2s-schedule-20261226.md)已核六章入口。录像编号不能唯一标识章节。保留作业原题、录像与文章的实际访问范围，未扩大为全文阅读。

## 2026-12-15 交互题头的直达搜索

[两次实际分包](first-edition-review/evidence-slots-site-20261215.md)核实“只换第三名”在生产索引可直接命中。cdc3e1c65 的 30 件本地传输和 6,259 个还原文件已核。预演范围不包含正式标签、历史可见性和线上站点。

## 2026-12-15 检索课与下载评分

[Lab92 评分器和第 1510 课](first-edition-review/evidence-slots-20261215.md)已对回，三份讲义的页码与检索记录接入正文。新教材页的本地开发版检查和先前的整站预演按版本分列。

## 2026-12-15 检索与原页

[第四、五章检索记录](reading/cookbook-retrieved-pages-20261215.md)回查三份中文讲义和练习。保留 21 页实际画面和 27 行检索材料的区别，未新增已读 Notebook 计数。

## 2026-12-15 私有历史中的来源记录

[至 bdc488b12 的复查](first-edition-review/history-fields-20261215.md)对回六份来源记录的新旧文件及七个旧参数位置。当前文件已处理，历史版本仍保留。未改变发布条件。

## 2026-12-15 读者文件树

[完整临时树与实取的 7,367 个文件](first-edition-review/source-reader-replay-20261215.md)已包含下文 Lab111 索引修复。198 份现用包未改动。四份历史包隐去本机路径后仍能用原摘要识别，历史提交和分发条件另核。

## 2026-12-15 最新传输预演

[7c14d6d89 的站点与附件](first-edition-review/download-site-20261215.md)已在本机传输并还原。保留正式标签、来源和许可、历史与线上检查。没有把单个页面载入后的离线操作等同于离线站点。

## 2026-12-15 实验索引

[临时目录的读取试验](first-edition-review/lab-linked-outputs-20261215.md)已说明 Lab111 在目录替换后需要怎样的索引。尚未合入完整试改树或更改历史，其他目录的引用用途另核。

## 2026-12-15 下载身份

[从文件摘要定位实验](first-edition-review/download-lookup-20261215.md)已实现。核对文件身份与逐项确认素材的分发依据仍须分开。

## 2026-12-15 四页变更后的预演

[站内与附件内的 198 包](first-edition-review/reader-score-site-20261215.md)均对照现用总表。上次的独立传输和还原结论只适用于当时的输入。实验命令表不替代逐个实际运行，仍保留资料、许可、历史和上线验收。

## 2026-12-15 两条评分练习

[七份下载各自的输入](first-edition-review/reader-156-157-check-20261215.md)已按包分开复跑。静态查到入口与真正运行分开计，真实分包网页与其他阅读、分发条件仍需复核。

## 2026-12-15 两份执行摘要的来源

[Lab144 和 Lab145](first-edition-review/reader-144-145-review-20261215.md)的原始包外记录各有一处本机目录变化。公开摘要保留原始身份，私有试改副本单列。新课文的短练习已实际重放，其他来源摘要与整站最终检查仍需继续。

## 2026-12-15 新练习的网页与搜索

[整站重建与两条读者路径](first-edition-review/check-calls-review-20261215.md)已完成本地核对。保留脚本大小提示，页面资源解码字节不能用于推断公网下载速度。正式标签与线上验证待全书验收。

## 2026-12-14 进程记录的引用

[Lab94 输出与摘要](first-edition-review/lab94-output-links-20261214.md)已比对原始消息和路径替换后的对应消息。保留原运行摘要，未将核对扩大为全部跨实验引用或新运行。

## 2026-12-14 基础组的作业来源

[课程起始文件和检查器](reading/p2s-f22-checks-20261214.md)对应固定作业文件。[正文和 Lab83](first-edition-review/check-calls-20261214.md)已在两套解释器上重放。未扩大 Datawhale 通读数，六个原始作业入口及调试文章仍待正文。

## 2026-12-14 源码与历史

[私有候选文件树](first-edition-review/source-trial-review-20261214.md)已核当前固定版本的全部路径和 705 项 Node 测试。没有把候选树当成独立备份，也没有消除旧提交。原历史、分发依据和正式上线仍要分别处理。

## 2026-12-14 固定配置与无缓存测试

[Lab107 隔离复核](first-edition-review/video-originals-20261214.md)已区分离线记录核对和严格原件检查。未把配置读取计作模型执行。

## 2026-12-14 路径修订后的分包站点

[当前预演](first-edition-review/reader-site-review-20261214.md)重建站点，核 6,257 个还原文件和主包、补充包的两个下载渠道。保留原历史、许可和阅读范围的收尾工作，正式上线前另选稳定版本验收。

## 2026-12-14 物理 531 页识别示例

[附图和解析页](reading/base-notes-example-20261214.md)补足示例计算所需的阻值依据，原始小字、截图外信息和其它图像缺口仍按前次范围记录。

## 2026-12-14 读者资源的版本对照

[当前 198 个下载物](first-edition-review/reader-files-20261214.md)已对照 62 份表，未在本次扫描的读者输入中再找到指定目录拼法。Git 历史和声音许可仍分开处理。下一轮按新提交复核分包和浏览器。

## 2026-12-14 Lab122 主包和补充包

[两份第二版主包的兼容范围](first-edition-review/lab122-two-archives-20261214.md)核旧输入、现用附件和站内补充包。先前分包预演没有这些变化，需在新版本重新验证。

## 2026-12-14 来源摘要和运行时要求

[三包单独复跑](first-edition-review/companion-replay-20261214.md)核独立使用范围，保留原始来源身份。Lab122 的配套版本、网页和分发检查仍需继续。

## 2026-12-14 脱敏副本与配套实验

[摘要变动和逐题复算](first-edition-review/profile-packages-20261214.md)在仓库外检查了读者输入。原始结果、配套程序和副本的关系需要逐项保留，继续检查其他三个配套包。

## 2026-12-14 来源记录和历史版本

[清单的临时链接修订](first-edition-review/reference-queries-20261214.md)已落在当前版本，历史提交和分发范围仍需在公开前复核。

## 2026-12-14 读者包与仓库历史

[实验记录里的本机目录](first-edition-review/publication-content-20261214.md)覆盖网页和附件内共 129,992 个成员。试改后还需核外层清单、跨文件引用、原历史和许可范围。

## 2026-12-14 首个实验的轻量入口与仓库容量

[首个实验和仓库容量](first-edition-review/public-inputs-20261214.md)分开计算仓库、发布附件和站点大小。原历史未改动，容量和公开范围仍需列入最终审查。

## 2026-12-14 实体分包、还原和读者访问

[实际分包脚本的本地检查](first-edition-review/physical-stage-20261214.md)覆盖 556 页、198 个实验包、19 项发布测试与 6,257 个网页文件。预演标签未发布。真实版本需要重新生成分包并核对正式地址。

## 2026-12-14 从下载包重跑分词实验

[第五编八个包内文件与外链身份](first-edition-review/source-labels-roundtrip-20261214.md)核固定样例与逐字解码。保留六个外部作业的访问限制。

## 2026-12-14 全书路径和作业边界

[双站的正文、先修、相关链接及翻页](first-edition-review/scope-paths-20261214.md)对齐 549 篇内容。Transformer 论文入口的直接下载实际包含 Lab27，独立实验页需中转。保留[外部入口缺口](reading/foundations-external-access.md)、[长 PDF 的图像范围](reading/language-base-pdf-final-scope.md)、[音频分发依据](first-edition-review/huihui-distribution.md)与最终发布前检查。

## 2026-12-14 十一仓库附件与 Notebook 独立复算

[附件和单元的独立复算](reading/systems-supplements-audit-20261214.md)对齐原表路径。保留 67 个只核身份的位置、原部分项及视听观察限制。未扩大正文通读或实测范围。

## 2026-12-14 目录空位与模型路由

[非媒体第十二份补表](reading/systems-interface-sources-20261214.md)累计核 305 / 372，另有 67 个环境、备份或元数据位置需单列。

## 2026-12-14 锁文件里的版本条件

[第十一份非媒体补表](reading/systems-version-branches-20261214.md)核 72 项，余 161。配置统计与正文阅读分开。

## 2026-12-14 两张 SVG 的原生显示

[原图复查](reading/all-in-rag-native-figures-20261214.md)补两项浏览器布局与嵌图时序证据。原 12 项部分阅读历史保留，未推断其他受限图已经读全。

## 2026-12-14 六个输入的来源与三个数据文件的重叠

[第十份非媒体补表](reading/systems-conflicting-counts-20261214.md)补 11 个位置，余 233。保留原阅读深度和权利边界。

## 2026-12-14 借相机、页码命中与同名启动

[两版整站复查](first-edition-review/routes.md)覆盖 0f2391e63 的 556 页、699 项自动测试、758 个查询和分包恢复。未替代实机检查、阅读核对及正式线上验证。

## 2026-12-14 从像素副本到向量位置

[已有附件与空标记](reading/systems-sidecars-20261214.md)、[像素组](reading/llm-cookbook-sprite-split-20261214.md)、[问答与交易行](reading/systems-record-identity-20261214.md)、[标识与序列](reading/llm-universe-index-ids-20261214.md)、[图文分词边界](reading/all-in-rag-clip-window-20261214.md)、[工作簿覆盖](reading/systems-workbook-coverage-20261214.md)补 109 个位置，余 244。索引只解码指令与固定布局，分组切分只查重复，未训练模型。

## 2026-12-14 图检索的两套步骤和三十条混合路径

[第三份非媒体补表](reading/all-in-rag-step-order-20261214.md)核 2 个位置，余 353。保留原文的两套方法，未把路径数解释成回答错误率。

## 2026-12-14 GPU 计时和跟踪分开核对

[第二份非媒体补表](reading/hello-gpu-profile-tables-20261214.md)核八份，余 355。跟踪记录不折算成性能复现。

## 2026-12-14 检索按页计数与两次作答

[非媒体第一份补表](reading/systems-score-sheets-20261214.md)核 9 个位置，剩余 363。其他附件与正文部分记录分开跟踪。

## 2026-12-14 系统方向 79 表独立复核

[64 份阶段清单独立对照](reading/systems-media-reconciliation-20261214.md)核对 79 份补表。2,106 个位置已有记录，涉及 1,793 个对象。旧的部分记录、受限的视听范围和原来未登记的非媒体位置单列。

## 2026-12-14 第五章流程导出与七对同图

[第 79 表](reading/hello-agents-workflows-20261214.md)覆盖最后 91 个媒体空位。保留原 12 个部分记录和新增受限视听范围，另查非媒体项与其余全书验收。

## 2026-12-14 分页、选取与实际词元数

[第 78 表](reading/hello-agents-context-20261214.md)补 44 个媒体位置，余 91。平台配置图只核局部，未把三种原图示意当成实测。

## 2026-12-14 从旅行助手的汇总回到评分条件

[第 76、77 表](reading/hello-agents-travel-20261214.md)新增 31 个位置，余 135。历史汇总与现有规则之间的差异未解决，不将相应分数移作教材实测。

## 2026-12-14 流程图的三道检查

[第 74、75 表](reading/hello-agents-community-20261214.md)覆盖 51 个位置，部分只核界面布局，未验证业务结果。余 166 个本地媒体位置。

## 2026-12-14 重复开窗和旧回答

[第 72、73 表](reading/hello-agents-town-20261214.md)补 19 个位置。余 217 个位置，三段声音只核信号，网络和实际引擎行为未测。

## 2026-12-14 讲次相同的两个文件和两套切块结果

[第 71 表](reading/llm-cookbook-cs229-20261214.md)补 1570，余 236 个本地位置。英文自动转写只抽查，PDF 只看指定页，归档分析没有运行 pickle 或查询模型。

## 2026-12-14 三个位置和两类证据

[第 69、70 表](reading/all-in-rag-start-20261214.md)核 60 个位置，未查看凭据页核心区域或读取群入口。余 237 个本地媒体位置。

## 2026-12-14 同图、两篇文档与两轮分块

[第 68 表](reading/all-in-rag-food-20261214.md)补 328 个位置。三处主图有数据但副图偏移越界，四个远端链接未读图片。余 297 个本地位置，不能据此认定已完成阅读。

## 2026-12-14 三轮提问和两份独立媒体

[第 66、67 表](reading/all-in-rag-omni-20261214.md)增加 11 个媒体位置，尚有 625 个。音频未听核，未重跑真实编码。

## 2026-12-14 五种字幕文件和十三步格子

[第 65 份补表](reading/llm-universe-easyrl-20261214.md)累计 1,470，余 636。llm-universe 原未记的媒体均有范围补记，三种字幕另查。

## 2026-12-14 五次同名定义与两套界面

[第 64 份补表](reading/llm-universe-interfaces-20261214.md)累计 1,469，余 637。计数只表示补表覆盖，局部遮挡项不等于细节核验。

## 2026-12-14 工作目录、内核与两份依赖清单

[第 63 份补表](reading/llm-universe-environments-20261214.md)累计 1,433，余 673。远端配置图有意遮挡，不补猜细节。

## 2026-12-14 两轮对话到达模板前的历史

[第 62 份补表](reading/llm-universe-dialogue-20261214.md)累计 1,323，余 783。三个来源逐一核正文位置。

## 2026-12-14 反复筛选四道题与模型日期

[第 61 份补表](reading/llm-universe-evaluation-20261214.md)累计 1,302。四题反复选择例为精确计数，未调用模型。

## 2026-12-14 斜率求导与重复尾块

[第 60 份补表](reading/llm-universe-loss-20261214.md)累计 1,236，余 870。未对向量模型质量和榜单时效作推断。

## 2026-12-14 两个进程交换分片并对照 Lab74

[第 58、59 份补表](reading/llm-deploy-parallel-20261214.md)至 1235 行，余 901。llm-deploy 四项非媒体核查另计。

## 2026-12-14 从图的输入形状追到导出文件

[第 56、57 份补表](reading/llm-deploy-export-20261214.md)核到 1200，余 936。含一张七帧 WebP。

## 2026-12-14 两套剪枝分数和两种分组

[第 55 份补表](reading/llm-deploy-pruning-20261214.md)核到第 1184 行，余 952。只执行上游选定片段和本地小算例。

## 2026-12-14 交换分块与量化误差核算

[第 54 份补表](reading/llm-deploy-tiles-20261214.md)核至第 1158 行，累计 1,128。新材料缓存移至项目外，检查仍核固定对象。

## 2026-12-14 最后五段编辑器演示与两版渲染

[第 52、53 份补表](reading/handy-ollama-editor-20261214.md)将原未记录媒体余数降至 997。记录只对应补看范围，不改变正文或非媒体状态。

## 2026-12-14 题名、文件标识与页码

[第 50、51 份补表](reading/handy-ollama-rag-20261214.md)含 29 张位图和页眉两处，累计 1,083/2,106。题录与论文阅读分开。

## 2026-12-14 流式分片和每次请求等多久

[第 49 份补表](reading/handy-ollama-stream-20261214.md)累计 1,052 个路径，余 1,054，接续 handy-ollama 57 条。

## 2026-12-14 三课与站点

[权重计数、日志显示与投影名单](first-edition-review/tables.md)接入第 503、805 和 1004 课。两套构建 556 页、9,541 个标题、20,761 处公式，全部 696 项测试通过。真实站点和完整内容仍待最终验收。

## 2026-12-14 两个同尺寸文件的权重身份

[第 48 份补表](reading/handy-ollama-import-20261214.md)累计 1,026 条，余 1,080 条。下一处 handy-ollama C4，固定来源图 1042 不纳入教材。

## 2026-12-14 从截图版本核对 Ollama 的地址解析

[第 47 份补表](reading/handy-ollama-host-20261214.md)累计 1,003 条，余 1,103 条，下一处第 1034 行。

## 2026-12-14 self-llm 媒体补表与推理计时

[第 46 份补表](reading/self-amd-ascend-20261214.md)累计 975 条。余 1,131 条涵盖 handy-ollama 134、llm-deploy 96、llm-universe 265、llm-cookbook 1、all-in-rag 399、hello-agents 236。

## 2026-12-14 同一个答案交给两份评分名单

[第 45 份补表](reading/self-phi4-20261214.md)累计 947 条，余 1,159，接续 self-llm 的 AMD 与昇腾材料。

## 2026-12-14 从适配器计数反查投影

[第 44 份补表](reading/self-oss-phi-20261214.md)增加 22 条到 925。余 1,181，先接 Phi-4。

## 2026-12-14 训练表末尾的零与两路专家

[第 43 份补表](reading/self-yuan-index-20261214.md)补 32 条，累计 903，余 1,203。四张损失表相互独立。下一批从 917 继续。

## 2026-12-14 七个名字与六组适配器

[第 41、42 份补表](reading/self-spatial-yi-20261214.md)共 30 条路径，871 条已有记录，余 1,235。self-llm 余 104 条。

## 2026-12-14 分数解析和排名

[第 1107 课及整站复核](first-edition-review/fractions.md)以 1da3b040c 为输入。两版各 556 页、9,538 段、20,761 处公式，本地恢复站点 6,257 个文件。通读清单、分发条件、完整首版和公开站点仍需独立收口。

## 2026-12-14 Qwen3 后段的评分与断言

[第四十份补表](reading/self-qwen3-checks-20261214.md)增加 20 条，累计 841，余 1,265。下一段 SpatialLM。

## 2026-12-14 Qwen3 两份适配器为何相差十九倍

[第三十九份补表](reading/self-qwen3-20261214.md)增加 30 个路径，累计 821，余 1,285。下一处 797。

## 2026-12-14 Qwen3.5

[第三十八份补表](reading/self-qwen35-20261214.md)补 761–764，累计 791 个路径，余 1,315。下一处 Qwen3 第 765 行。

## 2026-12-14 Qwen3-VL

[第三十六与三十七份补表](reading/self-qwen3vl-20261214.md)含视频和 34 张图，累计覆盖 787 个路径，余 1,319。下一处 Qwen3.5 第 761 行。

## 2026-12-14 Qwen2

[第三十五份补表](reading/self-qwen2-20261214.md)增加 37 个路径，累计 752，余 1,354。下一处 Qwen3-VL 第 724 行。

## 2026-12-14 Qwen2.5

[第三十四份补表](reading/self-qwen25-20261214.md)增加 25 条路径，累计 715，余 1,391。下一处 Qwen2 第 683 行。

## 2026-12-14 Qwen2-VL

[第三十二和三十三份补表](reading/self-qwen2vl-20261214.md)合计增加 27 个路径，累计 690，余 1,416。核得尺寸方向相反、同名运行的耗时不能拼接，未实测训练。下一处 641。

## 2026-12-14 Qwen1.5

[第三十一份补表](reading/self-qwen15-20261214.md)累计 663 个路径，余 1,443。固定分词实测和参数重算已记录，没有复测吞吐或训练。下一处 606。

## 2026-12-14 整站恢复

[七处交互和 6,257 文件读回](first-edition-review/weights-full.md)用 c4b23bcb7 完成普通和分包的本地检查。上轮两条 NeurIPS 论文链接本次可用。浏览器宽度模拟和本地恢复均不替代最终对外验证。

## 2026-12-14 Qwen-7B

[第三十份补表](reading/self-qwen7b-20261214.md)累计覆盖 654 个路径，余 1,452。下一处 592。

## 2026-12-14 Qwen-Audio

[第二十九份补表](reading/self-qwen-audio-20261214.md)累计覆盖 646 个路径，余 1,460。下一处 582。

## 2026-12-14 OpenELM

[第二十八份补表](reading/self-openelm-20261214.md)累计覆盖 643 个路径，余 1,463。下一处 578。

## 2026-12-14 第 1401 课

[任务权重与缺测](first-edition-review/weights-review.md)按 e6b7df786 校验。更新为 weights 预期与查询，保留 graph-paths 完整基线。所有分片按网址对齐后词频一致。

## 2026-12-14 MiniMax-M2

[第二十七份补表](reading/self-minimax-m2-20261214.md)累计 641 个路径，余 1,465。下一处 575。

## 2026-12-14 MiniCPM-2B

[第二十六份补表](reading/self-minicpm-20261214.md)补 6 个路径。累计 638，余 1,468。下一处 MiniMax-M2 第 568 行。

## 2026-12-14 MiniCPM-o 公式识别

[第二十五份补表](reading/self-minicpmo-lora-20261214.md)补 15 个路径。累计 632，余 1,474。下一处 556。

## 2026-12-14 MiniCPM-o 视频和语音

[两份补表](reading/self-minicpmo-20261214.md)覆盖 520–541，累计 617 个路径，余 1,489。下一处 542。

## 2026-12-14 Llama 3 与 3.1

[第二十二份补表](reading/self-llama3-20261214.md)累计覆盖 595 个路径，余 1,511。下一处 520，注意第 522 行的普通链接。

## 2026-12-14 第 1004 课

[从梯度到参数更新](first-edition-review/optimizer-review.md)按 c142e0848 检查，预期切换到 optimizer，整站基线仍是 graph-paths。媒体补图从 489 继续。

## 2026-12-14 聊天历史

[第二十一份补表](reading/self-chat-history-20261214.md)含第 479–481 与 518–519 行，累计覆盖 562 个路径，余 1,544。下一处 489。

## 2026-12-14 三代 InternLM

[第二十份补表](reading/self-internlm-20261214.md)累计覆盖 557 个路径，余 1,549。下一处 479。

## 2026-12-14 混元 3D

[两份补充记录](reading/self-hunyuan3d-20261214.md)累计覆盖 515 个路径，余 1,591。下一处 423。

## 2026-12-14 混元 A13B 专家参数预算

[例题与两版本地检查](first-edition-review/adapters-review.md)对应站点输入 b04728264。下次按 adapters 预期延续，基线 graph-paths 未变。补图继续 407–422，完整首版尚未验收。

## 2026-12-14 混元 A13B

[第十七份补表](reading/self-hunyuan-a13b-20261214.md)累计覆盖 499 个路径，余 1,607。下一处 407。

## 2026-12-14 Gemma 3 与 4

[第十六份补表](reading/self-gemma34-20261214.md)含 38 个路径，累计 486，余 1,620。下一处 390。

## 2026-12-14 两代 Gemma

[第十五份补表](reading/self-gemma-masks-20261214.md)覆盖 24 处，累计 448 个路径，余 1,658 个。下一处 350。

## 2026-12-14 GLM-5.2 计时口径

[第十四份补表](reading/self-glm52-20261214.md)接到 331，累计覆盖 424 个路径，余 1,682 个。332 已映射，接续 333。

## 2026-12-14 GLM 三组部署材料

[吞吐复核](reading/self-glm-throughput-20261214.md)新增 32 条图像路径，十三份补表覆盖 409 条，余 1,697 条。继续 317，跳过 332。

## 2026-12-14 GLM-4.1V 视觉与视频

[视频和截图核对](reading/self-glm-vision-20261214.md)覆盖第 279–294 行。十二份补表之外余 1,729 个，上游视听资料未提交。

## 2026-12-14 旧版 7B 和 ERNIE 配图

[第十份补表](reading/self-deepseek-ernie-20261214.md)增加 15 个路径，余 1,745 个路径在补表外。复算配置和图示，不作训练实测。

## 2026-12-14 DeepSeek-V4-Flash

[配图与参数核对](reading/self-v4-flash-20261214.md)完成第 244–268 行。九份补表外余 1,760 个路径，下批从第 269 行开始。资料未随站点分发。

## 2026-12-14 DeepSeek 教程配图和保存表

[两组教程](reading/self-deepseek-pairs-20261214.md)新增 57 个路径，余 1,785 个在八份补表之外。保持原阅读状态，接续第 244 行。

## 2026-12-14 ChatGLM 角色编号

[五页预览与全书搜索](first-edition-review/roles.md)通过。下次完整构建预期 roles，保留 9,534 个标题与分包规则检查的实际范围。

## 2026-12-14 ChatGLM3 模板

[第七份目录补表](reading/self-chatglm-20261214.md)复核 28 个对象、两处发布源分词器与两种训练提示。补表外余 1,842 个路径，未将分词计入模型训练。

## 2026-12-14 训练输出与题库顺序

[第六份目录补表](reading/self-chat-outputs-20261213.md)复核三份对话微调课、185 行保存表与 32 个目录对象。原表余 1,870 个，151、152 遮挡处仍保持部分阅读。网站基线与候选预期见下。

## 2026-12-13 微批大小和正例集合

[第 1507 节复核](first-edition-review/candidates.md)已用 Lab89 原创资料说明累积与候选的区别。最新累计预期 candidates，保留全书 9,533 个标题索引与局部四页构建的边界。

## 2026-12-13 题库格式和批内候选

[第五份目录补表](reading/self-atom-bge-20261213.md)核 38 个路径，原表余 1,902 个。另核两版 MBPP 在两个来源的有效记录与执行分支，训练输出、正负例和 20 组 T2Retrieval 柱状图按可见范围记录。

## 2026-12-13 内嵌结果与复现

[Notebook 补核](reading/cookbook-embedded-20261213.md)已接上 53 处附件和一幅 HTML 内嵌图，目录图计数不变。远端图片、未听音频、动态组件没有算进静态画面。

## 2026-12-13 目录图的去重与补读

[第四份媒体补表](reading/cookbook-figures-20261213.md)把固定 Cookbook 的 166 个静态图片路径全部对回，原媒体表尚有 1,940 个待记路径在四表之外。另查 53 个附件和 HTML 输出。

## 2026-12-13 回答标签的起点

[第 1002 节](first-edition-review/boundaries.md)与 1509、1510 同批局部预览。两版全书检索各 746 组。后续完整构建按 boundaries 核对新增两个标题及前次公式变化。

## 2026-12-13 微调数据和标签

[第三份媒体补表](reading/cookbook-finetuning-20261213.md)核到 24 条，连前两批共 65 条。另核数据划分、重复项、分词边界与错误评测循环。原媒体表余 2,041 项按补表继续。

## 2026-12-13 配套检索题与两份同名汇总

[第二份媒体补表](reading/cookbook-retrieval-20261213.md)覆盖 21 个路径及九幅 Notebook 输出。前两份补表累计覆盖第 221 批原表中 41 条，余 2,065 条待合并其他来源和补读。保留 33 个缺失评分、不同应用及上游留存运行的区别。整站仍按下方第 1510 节的预期继续。

## 2026-12-13 平均精度的分母

[第 1510 节交互验证](first-edition-review/precision.md)覆盖两种构建的局部页面、全书检索和 128 次交互组合。保留 660 项测试与新增公式的预期。整站实测仍为前一次版本，后续需用同一候选提交重建并验证分包。

## 2026-12-13 语义检索媒体补表

[第一份补表](reading/cookbook-semantic-20261213.md)覆盖 20 个原先未逐项分类的路径。原 2,106 个路径按本补表扣除后余 2,086。保留上游缺少的绘图与中文重排函数、非顺序执行状态。其余固定资料、权利、整站及发布条件仍按各自记录。

## 2026-12-13 系统资料的媒体和出处

[补核早期 78 个路径](reading/systems-media-map-20261213.md)后，原系统资料表 473 条已有媒体记录均有上下文分类。保留历史局部阅读与未看范围。尚有 2,106 个路径在这张表上没有逐项记录，九项与旧件对象号相同，另有 1,786 组。后续按引用关系与各专题的既有补查对照，不能把同图当成独立部署或训练结果。

## 2026-12-13 两种语言里的缓存练习

[Zero to SGLang 逐项核查](reading/sglang-routes-20261213.md)将原有 139 条记录与另五个路径对到同一提交。补看两段动画的自然播放，核对 31 对题。以两套 CPU 小模型区分生成结束和最后一个词元已经写入缓存的时刻，另实测不等长批次。其他仓库的阅读、外链和发行权利仍需各自核清。

## 2026-12-13 普通站与分包站完整重建

[完整站点与传输记录](first-edition-review/joined-book.md)覆盖此前十六个改动页及全部目录输入，实际核对 556 个目录页、557 个网址、9,530 个标题、20,750 处公式和 198 个现用包。真实压缩、回环传输、物理还原及 6,257 项 HTTP 回读完成。浏览器检查覆盖十六个改动页和重点交互，外链仅作本轮增量复查。仍需补核未确认入口和剩余阅读，核清权利后按冻结输入执行正式发布与线上验证。

## 2026-12-13 图检索和同名对象

[RAG 三张图的原始范围](reading/rag-svg-20261213.md)已补记 24 个 HTML 标签、三段动画和逐线几何核对。[第十五编和 Lab202](first-edition-review/graph-paths.md)区分节点误接、终点排名和交付后复核。现有 115 个实验页。全书搜索、局部站和完整重建预期分开记录，不将旧的实验编号、封包和页面总数当作本轮分母。

## 2026-12-13 Transformer 对读、交互和小数检索

[第六编与原文带读](first-edition-review/attention-paper.md)增加一篇，含两种生产模式的局部页面、CPU 张量、下载代码、收藏和返回位置检查。检索覆盖当前全部页面输入，核过 739 个用例。网页、公式、分包与线上验证仍按完整站点单独复核。[原论文三版](reading/attention-versions-20261213.md)的实际阅读未计入 Datawhale 教程进度。

## 2026-12-13 实验包与再分发材料的实际边界

[下载包与声明定位](first-edition-review/zip-notices.md)逐件核对本轮全部 ZIP 路径与部分嵌套内容，保留外层原包、内层文件和专属许可的区别。四份另存来源说明、八份查来源记录及 Lab114 听核后的权利问题均按实列明。全站下次冻结需要纳入新增资源页小节和三个下载文件。

## 2026-12-13 示例复制和协议边界

[当前双站](first-edition-review/code-review.md)含前一批七页及本次五页改动。分包站逐项 GET 与摘要通过，复制、编译、实际执行按记录分开。正式冻结仍需整站归档、传输、物理解包和发布后复验。本次没有改变 Datawhale 的阅读范围或 Lab114 的分发权状态。

## 2026-12-13 外部引用和网页传输复查

[正文入口](first-edition-review/reader-links.md)和[定位记录](first-edition-review/reader-fragments.md)共修订十二页二十一处。首次修订后的整站传输经本地重读，后七页修订核目录、测试和逐页渲染。保留八个未确认访问的原文入口、预览器跳页和 GitHub 带前缀锚点的实际滚动边界。完整首版冻结、来源与许可复核及发布后访问仍待处理。

## 2026-12-13 LeeDL 固定资料按文件收口

[汇合表](reading/leedl-coverage-20261213.md)合并各批固定输入和范围，覆盖 18 份讲义的 525 个物理页、17 份 Notebook 的源单元及勘误表，核对应的既有文字记录。本轮补看 142 页和四项小例。外部数据与登录题面仍按实际缺口保留。其他仓库与整书验收需独立处理。

## 2026-12-13 入门讲义与保存目录

[入门课两份 Notebook 与讲义](reading/leedl-warmup-20261213.md)核固定课堂版本、临时路径、输出与错误示例。重复的挂载故障只算一份原记录。原图、执行顺序和平台范围保留。

## 2026-12-13 两份视觉作业

[课程讲义与保存输出](reading/leedl-vision-20261213.md)对回第六、十份作业，实核公开目录、同内容的小包和 CPU 算例。第十份课堂 Notebook、登录区与原始课程运行结果保留边界。

## 2026-12-13 纸书勘误和作业配图

[固定原件检查](reading/leedl-figures-20261213.md)覆盖 11 张替换图、14 张作业相对路径图片，并索引 47 幅输出。原备注数量和三处路径差异已注明。上游图片不随书发布。

## 2026-12-13 异常检测的报告题与排序

[第八份作业两版对照](reading/leedl-hw8-20261213.md)核两题、样本拼图、模型图和第 11 页的四行错配。CPU 复核潜变量坐标、损失归约和随机重建，保留合成输入边界。未取得上游竞赛数据，不重复计固定文本。

## 2026-12-13 领域适应作业版本

[第十一份作业](reading/leedl-hw11-20261213.md)复核三版 Notebook 和两版讲义，核到两道报告题。旧版输出十幅手绘图在现包中全部换号。两种结构各做 CPU 单步核对。未取到旧数据包，五幅英文原域配图仍留边界。本批不改网页，不新增固定文件已读数。

## 2026-12-13 分包预览的整站传输

[新版传输记录](first-edition-review/lab58-version-transport.md)覆盖 168 个站内包、29 个预定附件和 6,241 个站点文件。现有预览站点地址全部对回临时归档。正式分包、公开授权范围与最终线上复查保留。

## 2026-12-13 第 1102 节版本入口修订

[Lab58 双版本检查](first-edition-review/lab58-version.md)区分自建与原存档路径，并实测 12 个错误输入。新版站点按 554 页、9,517 个标题和 731 组搜索核对。新版 ZIP 只修改两份说明，与此前第十一编 26 条命令核到的程序及数据相同。独立附件采用本地模拟访问，不替代后续完整归档和公开验收。

## 2026-12-13 强化学习作业与整包复查

[两版第十二份作业](reading/leedl-hw12-20261213.md)补核课堂 Notebook、英文讲义、旧环境与梯度。已取得报告题的讲义文字，原域名两幅图与登录区仍按实际范围保留。第 1102、1103、1112 节接入练习。[第十一编复查](first-edition-review/episode-stop.md)重跑 58–65 并按两种构建对照新内容。门户、附件下载与双站核对均为本地验证。正式发布仍需统一版本复核。

## 2026-12-13 朗读分组与三份作业复核

[Lab10 和第 312、1608 节](first-edition-review/speaker-split.md)增加了分组例子和第 197 个现用下载包。[第二份作业](reading/leedl-hw2-20261213.md)据原表核实 4,286 条有标签语句及两种划分。[第三份](reading/leedl-hw3-20261213.md)对照权重、文件与标签，[第九份](reading/leedl-hw9-20261213.md)对照解释目标、输入变化、分词位置和图中数值。沿用原清单路径计数，三份外部 Colab 及需登录的题面未计为通读。

本地预览页面输入 `995f67a7d`，两版均经 Chromium 实际操作。下载和资源均在本地 HTTP 核对。两棵预览目录不包含所有实体文件，没有向 GitHub 上传附件、开放仓库或部署 Pages。原先 196 包版本的传输验证仍只适用于当时的版本。正式冻结后需要重新完整分包、归档、传输与上线验证。

## 2026-12-13 两版作业与第四编的可执行对照

[音频作业](reading/leedl-hw4-20261213.md)和[回归作业](reading/leedl-hw1-20261213.md)各核了固定版本、课堂代码和讲义。两个新练习分别进入第 411、1608 节，第 410 节连到补齐实验。对应[结业项目复查](first-edition-review/topic-storage.md)包含重放训练、故障输入、公式复算、页面交互与本地归档。正式发布前仍要在最终输入核权利、来源、整书与站点交付。

## 2026-12-13 数学章末导航与安装入口

- [数学教材第八、十章末页](reading/math-chapter-ends-20261213.md)核过中文 7 页及英文 10 页。两处 404 未取得题面。第 465 页关于正交矩阵的旧读法已更正。其余图页、外部作业和版本身份继续沿用各条阅读范围。
- [七处 CPU 安装问题](first-edition-review/numpy-cpu-setup.md)已有修订前后对照。网页输入 `611b021a6`，Lab122 保留原包，其他六包换用新摘要。两版本地复查和组件测试已通过。仍需在最终输入上验收内容、权利与线上交付。

## 2026-12-13 按批准范围核当前证据

| 批准项 | 本次可定位的证据 | 仍需单独验收的范围 |
| --- | --- | --- |
| 相关教程、配套练习与来源 | [翻译课 111 格与两个留存版本](reading/leedl-hw5-split-20261213.md)实查 394,066 对的清洗划分、4,000 个测试输入的顺序。另查[原站九处登录落点](reading/foundations-hydro-20261213.json)，仍无原题。[LeeDL 第 15 份作业与 MAML](reading/leedl-hw15-20261212.md)已按两版 Notebook、21 页讲义和十页会刊核读，另做 20 组梯度对照。[第 5 页的历史时间轴](reading/history-eliza-20261212.md)以缩略图查看 1,632 帧，另查十二张代表画面、ELIZA 论文和早期程序。[第 31 页对应的词向量动画](reading/lsa-example-20261212.md)已解码 1,050 帧，按 576 种画面的缩略图和十个原尺寸帧核读方向。已找回[台大 HW7 当年发布的数据与 Notebook](reading/leedl-hw7-windows-20261212.md)。逐格核完原版 23 格，核 34 页讲义文字、其中十页渲染，以及 4,131 道验证题在四档步长下的标注覆盖。原 Datawhale 阅读计数沿用既有记录。固定 4,206 个 Markdown、MDX、RST 路径待处置为零。[29 棵完整树](manifests/datawhale-gitlinks-20261211.json)中 15,434 个 blob 对齐；唯一子模块的[两份历史 Notebook 与外链字符画题](reading/python-textbook-submodule-20261211.md)已另行补读。原清单 544 个 Notebook 的台账有 517 个带范围和笔记的全文记录、11 个重复映射、16 个非教程处置；55 个 PDF 路径中有 32 个全文、7 个重复、15 个非教程、1 个部分阅读记录。[600 页测试版正文和图像范围](reading/language-base-pdf-final-scope.md)。补核[九页及七幅原图](reading/base-image-evidence-20261212.md)与[两万条记录的标注和解码](reading/base-ner-spans-20261212.md)，保留原有部分阅读状态。独立作业另查了文件名和目录名提示词，211 个候选的用途与阅读记录分开登记，211 个均可精确回连，含[数学对齐作业 42 张图](reading/math-grpo-figures-20261210.md)及[余下 34 份配套文件](reading/companion-files-20261210.md)。[评测作业 22 个配套文件](reading/evalscope-denominators-20261210.md)与[分词作业四份数据](reading/bpe-artifacts-20261210.md)另有逐文件范围。[等算力合成练习与三张图](reading/isoflops-20261210.md)已核。另核[缩放作业的 3,556 条记录和两张图](reading/scaling-trace-20261210.md)。[分类及限定](reading-audit-20261108/README.md) | 以实际采用的 Notebook、外链作业与源码入口为单位核剩余差异。机器翻译作业已核到两份固定损失类、训练和验证日志的分母及实际 BLEU 选模条件。[两版 Notebook 的 CPU 反例](reading/leedl-hw5-reductions-20261210.md)。[第 216 页流程图和第 531 页 OCR 原始图](reading/base-llm-classification-ocr-20261210.md)已补核。另查[第八章归一化和分词区间](reading/r1-offsets-20261211.md)及[两份解码方法和 861 对构造标记](reading/bmes-order-20261211.md)。另核[调试窗和请求响应窗的原图](reading/base-llm-ner-offsets-20261210.md)。第十九章 CLIP 示例配套源码已用[重复类名与三档对数尺度](reading/base-llm-clip-duplicates-20261210.md)对回损失和导数。另将[第 06、07 份 MoE 作业与共学问答](reading/algo-moe-gradients-20261210.md)对回参考函数的梯度与负载下界反例。第 547 页的 LLaVA 图例已对回[附录表 14](reading/base-llm-llava-table-20261211.md)。GRPO 长度归一化作业的两版数字已按[第 72 页和原图](reading/diy-grpo-length-labels-20261211.md)核清归属。LeeDL 的 [HW13、HW14 三份课程原件](reading/leedl-hw13-14-public-20261211.md)已补读 81 格；[通信、算子与反传 23 张图](reading/algo-systems-figures-20261211.md)已按 Git 文件和图册实际对照。另核[四幅张量与存储图](reading/algo-tensor-ledgers-20261211.md)、[三幅剖析与分片图及 14 个代码格](reading/algo-profile-ledgers-20261211.md)。另补核[两幅缓存原图及九个参考代码格](reading/algo-cache-decisions-20261211.md)。[旋转配对与可见窗口](reading/algo-index-positions-20261211.md)已补看四图并复算 Lab43、44。另核[后训练十一张图和十个代码格](reading/algo-alignment-20261211.md)。微调另补看[四张原图与两份练习](reading/algo-sft-20261211.md)，对应六个代码格及 Lab53、54 的合并和目标对照。llm-algo-leetcode 已逐件对回[专题目录 101 幅 SVG](reading/algo-topic-gallery-20261211.md)，另查[量化 12 格](reading/algo-quant-20261211.md)和[编译 6 格](reading/algo-compiler-20261211.md)。[旧站 Vijos 十五个题面入口](reading/python-vijos-20261211.md)已按版本补读。另对照 [base-llm 七个 PDF 页与同版材料](reading/base-figures-20261211.md)。[Happy-LLM 第五章四处损失计算与两份数据集](reading/happy-window-20261211.md)已用指定编号执行。[首期公告与课程课表](reading/p2s-announcement-20261211.md)已对齐六项作业，含本书断点命令及作业断言的实际检查。另核[第 20 章同版代码的占位、缓存和截断](reading/seeker-omni-20261211.md)，补看[调试笔记的六幅图](reading/p2s-debug-images-20261211.md)。[两份笔记的六章作业与结业题](reading/p2s-assignment-witnesses-20261212.md)已核样例、方法限制和十四幅配图。另对齐[组队学习的五幅图与字符串题名](reading/p2s-assignment-figures-20261212.md)。[Talk 2 的讲者原稿](reading/p2s-talk2-20261213.md)已核 600 行正文及十六幅图。[第一版八张图与六份讲者教材](reading/p2s-first-edition-20261213.md)另核过二项分布、列表、字典与读写练习。仍缺[六组 Hydro 原题和 CSDN 同版确认](reading/foundations-external-access.md)。其余外链身份与图页缺口按原记录继续。 |
| 零基础到深入的 17 编 | [第 802 节](first-edition-review/parallel-pairs.md)新增双语配对，含六卡穷举、两个测试文件的排序差异和[按原行号复查的标点影响](reading/leedl-hw5-overlap-20261213.md)。[第 1502 节](../docs/zh-cn/course/15-applications/organizing-prompts.md)已接入[两套判分与配对实验](first-edition-review/mod7-pairing.md)。[第 105 节](../docs/zh-cn/course/01-understanding-models/model-and-product.md#same-input)用回复序号区分规则状态与训练。第 1510 节已接入[两份榜单逐题复查](../docs/zh-cn/labs/latent-index.md#same-count)，覆盖 65 题与 2,600 组设置。180 个课程入口、369 条声明的先修。[第一编八项结业任务](first-edition-review/part01-exit-tasks.md)已在两个本地分包视口走通。[第二编十三个设计问题](first-edition-review/part02-foundation-tasks.md)已对照十节课和两个实验。第 204、206 节有[函数说明、纯函数与日志实跑](first-edition-review/function-log.md)，第 205、210 节有[两种缺标和独立实验包](first-edition-review/reader-inputs.md)。 | [第三编十七项对照](first-edition-review/part03-foundation-tasks.md)已连到课文与六实验包、深入练习包、分类器保存后复算。[第四编十六项](first-edition-review/part04-foundation-tasks.md)已核，精度、归一化到残差、可独立评测的结业项目均已接入[正式页面与离线包](first-edition-review/topic-project.md)。第五编的[可逆分词与满块练习](first-edition-review/shifted-windows.md)已接入正式课文、离线包并通过[本地分包预演](first-edition-review/shifted-windows-rehearsal.md)。[第六编六节课](first-edition-review/part06-dependencies.md)已回查 24 个目标、18 条先修，复跑三个实验，并核忽略标签对前后位置的不同影响。[第七编独立实验包](first-edition-review/part07-first-training.md)已核数据隔离、选模与续训。[第八至十三编](first-edition-review/parts08-13-inputs.md)的 65 篇正文已对回此前运行与后来改动；[第十四编](first-edition-review/part14-scope.md)已核十二页、两种答卷分母与阈值。[第十五至十七编](first-edition-review/parts15-17.md)的 42 个课程入口、12 个配套实验页和 54 个链接包已按三档视口核对，部分实验另有本次实跑。第十四编已接入[同一结构的真实任务和控制任务](first-edition-review/probe-storage.md)，第十二编补充一次更新的存储账单。第十编[师生同分布和两题梯度抵消](first-edition-review/teacher-guard.md)已在新网页及 CPU 上复核。[四类正文的折叠标题与第十六编六题实跑](first-edition-review/exercise-entries.md)已核，折叠框总数不能代替习题数。[本次练习清单](first-edition-review/han-titles-entries.json)已核四类 538 页均有手写折叠项，仍将题数与折叠项数分开。第 1403 节另核[八种标注写入顺序](first-edition-review/span-marks.md)和两种参考下的 F1。第十六编末课的六个原题与解答已按原顺序核过，另有[分组与缺分操作](first-edition-review/record-weights.md)。[早先的 23 页交付检查](first-edition-review/lab-deliverables.md)保留原时点范围。本轮另核[Lab116 七项人工判断](reading/lab116-source-check-20261211.md)及[Lab117 近零方向](reading/lab117-precision-20261211.md)。Lab119 的下一项检查已有[24 对新回答](reading/room-budget-20261212/README.md)，另记生成前实际运行的八条控制与[生成后 384 项评分检查](first-edition-review/room-budgets.md)。各编证据仍保留原有运行范围。 |
| 模型家族、论文与博客 | 当前有 103 个模型专题、150 个原文带读入口。[Transformer](../docs/zh-cn/papers/attention-all-you-need.md)沿短句对照三种注意力、前馈层与表 3。[MAML](../docs/zh-cn/papers/maml.md)从两张收据讲到内外层更新和一阶近似。[ELIZA](../docs/zh-cn/papers/eliza.md)与早期 GPT 专题互链，另核[两种演示长度下的错位](reading/mod7-alternatives-20261212.md)，将[45 组双边留出题](../docs/zh-cn/labs/gpt-early.md#mod7-paired)连到 GPT-3 带读。[潜在语义索引](../docs/zh-cn/papers/latent-index.md)连到 BGE 与第十五编，另对照[两套集合和 65 个查询](reading/lsi-collections-20261212.md)。[BERT 抽取式问答](reading/bert-primary-20261212.md)已与 BGE 的整段重排和 Lab198 的双端点预测互链。[附录训练配置与遮词源码](reading/bert-mask-counts-20261212.md)另核五组替换输入和两种分组方式。TinyStories 已核到[两份 1M 文件的掩码字节](reading/tinystories-storage-20261211.md)和[两对重复权重](reading/tinystories-pairs-20261211.md)，其余八个仍按发布者元数据。[GPT-6.2 两份系统卡的选择性复核](reading/gpt62-factuality-20261211.md)和[历史两份卡的图例](reading/gpt6-comparison-20261211.md)已接入家族专题及系统卡带读。[本版目录与文章内原文入口](first-edition-review/han-titles-sources.json)逐张核过 145 张带读卡和 143 个原文地址。此前[词性探针论文的 ACL 标题与 139 个沿用地址](first-edition-review/probe-storage-sources.json)有独立记录。[Tülu 后训练与 IFEval](first-edition-review/tulu-reader.md)已连入第十编和 OLMo 专题。[Molmo 三代与初代计数消融](first-edition-review/molmo-points.md)已有正式专题与实验。[Ultra-Scale Playbook 流水线带读与第十二编](first-edition-review/microbatch.md)已接入正式课文。[Claude 3 至 3.5 与 ChartQA 正式读者页](first-edition-review/shelf-chart.md)已核图、计分与逐题来源。[DeepSeek-R1 家族与初版论文](first-edition-review/r1-family.md)已进入普通生产预览；[两份发布表和 ChartQA 实例](reading/claude-chartqa-20261210.md)以及[仓库实际比较入口](reading/chartqa-evaluator-20261210.md)另有原件记录。[o1/o3、o1 带读和 GPT-5 首发路由](first-edition-review/reasoning-budgets.md)均已完成本地网页与随页练习核验。另有 [R1 六个蒸馏版本与最小版文件头对照](reading/r1-distill-geometry-20261210.md)。新增[从 GPT-4 到 GPT-4o](../docs/zh-cn/models/gpt4-to-omni.md)与[GPT-4 外推图带读](../docs/zh-cn/papers/gpt4-scaling.md)，来源、版本与两份教学算术见[核读笔记](reading/gpt4-gpt4o-20261210.md)。此前 131 组主资料题名、来源地址和相关版本有已验清单。[书目核对](first-edition-review/paper-titles.md)。另有[MiMo‑V2.5 分片头与卡片差异](reading/mimo-25-geometry-20261210.md)及[V2.6 五份发布件与损失 token 分母](reading/mimo-26-stages-20261210.md) | [MiMo 三个正式入口](first-edition-review/mimo-evidence.md)已在普通生产构建走通。[Nemotron 3 至 3.5 五个发布版本](first-edition-review/nemotron-width.md)已接入第九编。[DeepSeek V4/V4.1 与 Qwen3.5–3.8 两个家族页](first-edition-review/history-state.md)已接第九、十三编。缓存候选池可交互操作，两个读者包分别核过选块和真实门参数的续算。另有 V3.2 的[索引修正及掩码](reading/dsa-history-20261211.md)、[KL 梯度及消息模板](reading/dsa-posttraining-20261211.md)两份核读，已接入[正式带读与三项实验](first-edition-review/dsa-reader.md)。Claude [四份提交与评测条件](reading/claude-swe-20261211.md)、[两道原题与测试范围](reading/swe-test-scope-20261211.md)已接入[家族页、带读和 Lab165](first-edition-review/claude-repairs.md)。另有[八对历史记录](reading/swe-output-20261211.md)与[排除题号的 42 份评分报告](reading/swe-omissions-20261211.md)已进入[读者练习和日志下载程序](first-edition-review/scoring-evidence.md)。[两版 Llama 分词代码](reading/llama-token-fields-20261211.md)已固定同一词表逐项核对并[接入第五、十编和家族页](first-edition-review/token-fields.md)。三处[OpenAI 页末练习与五组训练预测](first-edition-review/study-controls.md)已接入正文。o1、R1 及 ChartQA 的[分母、编号和原表](reading/answer-units-20261211.md)已另核并接入读者页。[两种词性计分](reading/probe-types-20261211.md)已接入探针带读，[评分器、梯度与取块](reading/three-exercises-20261211.md)已接入 Tülu、Lab129 和 MiniMax M4。各家族仍须按明确的历史演进、公开架构/数据/训练信息、资源、实验与未知项核技术深度；书目身份核对不能替代发布前的时效与事实审校。[Pythia 的 69 个发布仓库、30 个检查点取样及十种子终点结果](reading/pythia-release-20261211.md)已对回原件，并完成三页修订。97 篇模型专题的[390 个来源地址及两处修复](first-edition-review/model-source-links-20261211.md)已核。十二月的 [M4 与 MFlashKV 原报告](reading/minimax-m4-pages-20261211.md)已接入[家族、原文和 Lab196](first-edition-review/m4-cache.md)。第五、七编已接入 [nanochat 与 CS336 字节例子](first-edition-review/byte-scores.json)。21 组模型方向已抽核 [45 个代表入口](first-edition-review/named-family-paths-smol.json)。从 180 个课程起点出发，[正文、先修和相关阅读](first-edition-review/meta-step-routes.json)可直达 103 个模型专题、149 篇带读、114 篇实验和资源指南。另核[双向入口和四道算例](first-edition-review/study-routes.md)。SmolVLM 已有[独立家族页](../docs/zh-cn/models/smolvlm.md)、[原文带读](../docs/zh-cn/papers/smolvlm.md)与四张原创图上的[首轮八次生成](reading/smolvlm-tiles-20261210.md)。新增[四种缩放切块组合与等长对照](reading/smolvlm-cross-20261211.md)，20 次中含重跑首轮八次。 |
| CPU 至多 GPU 实验与资源指南 | [当前包表](../docs/public/labs/archive-checksums.txt)含 198 个现用 ZIP，Lab202 离线复查见[实验验收](first-edition-review/graph-paths.md)。此前资源页加入[下载后核对文件](../docs/zh-cn/resources/index.md#check-lab-zip)的操作并提供 [196 个现用 ZIP 的校验值](first-edition-review/gate-restart-verified.json)。[Lab125–135 从下载件复跑](first-edition-review/reader-125-135.md)，另在 [Lab133](first-edition-review/gate-restart.md) 检查从第 512 步恢复、重启后的候选选择以及第 411、1210 节入口。[Lab201](first-edition-review/meta-step.md)实测 20 组梯度和两种起点在两家留出店的表现。[Lab29 从下载包重训](first-edition-review/mod7-pairing-refit.json)核对 5 次各 2,000 步和 900 次补充预测。[Lab200](first-edition-review/script-state.md)在 CPU 枚举 26 种结构，另核排序与分组分母。[Lab199](first-edition-review/latent-index.md)用两种算法核对九档余弦，并实际复算两片、四片的结果。三种命令在同一 Windows 环境对原件和同尺寸改单字节副本分别核过。[Lab198 滑窗与端点](first-edition-review/answer-windows.md)有六组从头训练、6,000 次留出预测和批次不等大时的 CPU 梯度对照。[Lab113 十个检查点](first-edition-review/selection-steps.md)独立重做 2,000 次 CPU 更新、6,720 条验证预测，并复核原十二组全部 120 个候选。112 个实验读者页。[查号实验的两档预算](first-edition-review/room-budgets.md)冻结输入后实跑 48 次。[Lab04 达标判断](first-edition-review/one-short.md)改用分数比较。两版下载包均核 12 项测试与 110 种拆分。[Lab197](first-edition-review/factuality-units-guard.json)核过 6561 种计数组合和 270 对可行长度。[第十六编的三份读者包](reading/multimodal-units-20261211.md)已复算，另按读者页的[四条命令](first-edition-review/factuality-units-drills.json)核对。[Lab04 与 Lab125 的两种平均](reading/record-units-20261211.md)分别覆盖 110 种有序拆分和 64 种缺分情形，已从网页重做并对回[独立读者包](first-edition-review/record-weights-cases.json)。[LoRA 保存与读回](reading/adapter-reload-20261211.md)有 192 份实际保存和 960 次观察，已由浏览器下载包独立重跑。[查号实测与 18 次未交付](reading/room-study-20261211/README.md)按原定分母保留。[Lab121 至 124](first-edition-review/project-sources.md)八个包、九个原件及四个旧检查点已核。[配套离线包](first-edition-review/project-walk.md)重判 1120 份存档，复算结果在两种解释器上相同。[五篇扩展实验及三个修订版](first-edition-review/glm-outputs.md)已实取并重跑。[Lab126 至 128 短程记录](reading/glm-windows-20261211.md)含四层补空模型、词嵌入梯度与分组缓存对照。[Lab194、195 补充包](first-edition-review/view-controls.md)已核 101 个横向位置及 80 份模型输入张量。[Lab193 的 255 种非空掩码](reading/microbatch-angle-20261211.md)已接入[交互和更新实验](first-edition-review/gradient-steps.md)。[上游数据并行桶的 60 组 Gloo 结果](reading/picotron-buckets-20261211.md)已与[双副本实验](reading/rank-shares-20261211.md)对照，接入第十二编、Lab193 与手册带读。[Lab180 的补充包](first-edition-review/answer-units.md)已从三处下载重放，另实取五份固定输入。[Lab41、104、191 的复算包](first-edition-review/study-controls.md)已核重放和资料绑定。[Lab20、69、77 的两个补充包](first-edition-review/token-fields.md)已核 24 种分词、16 种读写、4 种量化状态。[Lab165](../docs/zh-cn/labs/repair-submissions.md#verified)的补充包可从四份公开提交重建 24 组比较。[评分清单与标签、恢复实验](first-edition-review/scoring-evidence.md)另有两个浏览器实下载、重算及错误输入检查。[Lab196](../docs/zh-cn/labs/lookahead-kv.md)以临时文件实测三种缓存容量的读取，并单独推算可重叠时间。[Lab195](../docs/zh-cn/labs/smolvlm-views.md)展示原图和处理后的 16 个视图。[Lab194 三张卡的指点实验](first-edition-review/molmo-points.md)已从实下载包重算。[Lab193](first-edition-review/microbatch.md)从网页实下载的两个包复跑两进程梯度与四条时间线。[Lab192](../docs/zh-cn/labs/shelf-chart.md)的 20 张原创 PNG、60 份读数和取证点已从实下载包重跑。[Lab191](../docs/zh-cn/labs/answer-routing.md)由实际下载的两个包在 CPU 从检查点重新前向，两份逐目标文件字节相同。[Lab190](../docs/zh-cn/labs/mimo-evidence-ledger.md)三个离线入口已从独立下载包执行，另有独立资源指南和各实验的运行条件。第 901 节现有按参数形状核算的边界例子；单进程满批目标位置数与多设备实测有明确区分。[缩放配置原件与核算](reading/diy-llm-scaling-counts-20261210.md)。第 902 节还用[实存字段与拟合输入](first-edition-review/budget-replay.md)解释一个规模的训练点能支持哪些结论 | 三个结业项目的[张量与资源计算器对照](memory-estimator-review.md)已用一次 CPU 更新及八种配置核算。[308 处源码链接](first-edition-review/meta-step-code.json)含 114 个实验页的入口，已逐页对回 Git。此前的 [16 个直接提供源码的例子](first-edition-review/source-lab-replay.md)已在独立目录重跑两轮，18 份新产物逐字节相同。[Lab72 的 Windows 2.7.1 双进程对照](first-edition-review/lab72-cross-runtime.md)已逐项核对原 Linux 2.8 报告的 54 个梯度和 54 个更新值。另有[12 次 CPU、双进程和单 GPU 更新](first-edition-review/update-memory-measured.md)，分开记录张量字节、分配块与分配器保留量。按各编实验合同继续核输入、资源和可复现步骤。完整设计可以交付，多 GPU 只列设计的项目继续保留该范围。 |
| 网站阅读、图表、许可与正式发布 | [续训练习所在两版网页](first-edition-review/gate-restart.md)各核 9,511 个标题、20,717 个公式节点、725 组搜索和 13,090 处站内链接，另核 748 个本地分包地址。此前[发布流程本地预演](first-edition-review/pages-transport.md)按先前验收摘要回读网页包和 29 个单独附件，另核对分包版 745 个实际地址。[主线前后翻页及跨屏续读](first-edition-review/course-pass.md)在同一批输入上检查 724 次跳转、18 次段落返回和两版各 20,714 个公式节点。[配对课双版检查](first-edition-review/parallel-pairs.md)核 554 页、9,509 个标题、723 组检索、308 个源码入口及归档中 6,238 个文件。此前[搜索与分包复核](first-edition-review/search-headings.md)核 554 个目录页面、9,505 个小节、719 组检索和本地归档的 6,240 个文件。[两套打印店实验网页](first-edition-review/meta-step.md)核 554 页、699 组检索、120 组交互与两份下载。[模 7 双版检查](first-edition-review/mod7-pairing.md)核 552 页、695 组检索与 5,400 个配对预测单元格。[选词交互和对比度复核](first-edition-review/script-state.md)查两版 552 页和 691 组搜索、288 次回复，以及恢复后的历史署名文件。[展开答案后续读](first-edition-review/answer-return.md)逐一重开 61 个长答案，双版各核 550 页和 687 次搜索，另测键盘收藏、快速离页与延迟载入。[榜单交付复查](first-edition-review/ranked-documents.md)核两版 550 页和 684 次搜索，普通版实取 191 个 ZIP。[检索实验与网页复核](first-edition-review/latent-index.md)覆盖两版 550 页、三档视口与 680 条搜索查询。[现用 ZIP 总表与分包下载](first-edition-review/zip-checksums.md)已核 548 页的 402 处 ZIP 链接，验证 50 页的客户端跳转和 29 个附件逐个下载。619 项测试通过，676 个查询前 16 名一致。[Lab198 两版网页](first-edition-review/answer-windows-verified.json)已核 548 页、12,976 处正文链接和三档视口。普通预览实取 189 个 ZIP；[搜索对照](first-edition-review/answer-windows-search.json)的 674 条命中集合相同，674 条前 16 名次序相同。[选点练习交付](first-edition-review/selection-steps-verified.json)已在两版下载并重算；普通预览已实取 188 包，672 个搜索查询前 16 位一致。[实验下载与许可复查](first-edition-review/family-downloads.md)覆盖全部 110 个实验页。普通站实取 186 个 ZIP，新包在两版各解压实跑 16 项；671 个查询前 16 名一致。随后[七个多模态扩展程序](first-edition-review/multimodal-plans.md)已补齐，普通站实取 187 包。两版各核 546 个目录页，365 组正文程序关系在对应包中均找到相同字节。[查号练习的两版复查](first-edition-review/room-budgets.md)覆盖 546 个目录页、12,947 条本地正文链接、20,582 个公式、185 个下载包及 670 次检索。此前[入门题修订后的两版核对](first-edition-review/rate-lines.md)覆盖 546 个目录页、12,945 条本地正文链接、20,581 个公式和两篇共 16 次返回。普通构建和分包各跑 668 次检索，各次命中集合相同，前 16 位次序逐项相同的有 668 次，含三条无结果对照。新题两种写法都排首位。此前[普通构建与本地分包对照](first-edition-review/han-titles.md)通过 618 项测试，核过 546 个目录页、12,942 条本地正文链接、20,580 处公式和 666 条搜索查询。本轮前 16 名逐位一致的查询共 666 个。另核 4437 个省标点题名和[549 页的 9457 个搜索落点](first-edition-review/han-titles-staged-targets.json)。旧版[208 条小节链接](first-edition-review/heading-return-jumps.json)已在普通版逐条用键盘打开。本版另核[窄屏的 3046 个折叠区块和 6818 个行内数学段落](first-edition-review/han-titles-staged-width.json)。本版分包含 155 个站内 ZIP 和 29 个附件，184 个现用 ZIP 从普通预览逐个取到原件，含三个历史版本。[计数和多模态六页](first-edition-review/factuality-units.md)、[三份读回练习](first-edition-review/adapter-reload.md)、[四个项目](first-edition-review/project-walk.md)与[查号案例](first-edition-review/room-study.md)各核三种宽度与三档字号。此前的[补空、更新和缓存](first-edition-review/glm-windows.md)、[分布式平均与词性计分](first-edition-review/rank-shares.md)、[八个位置](first-edition-review/gradient-steps.md)和[图表选择器](first-edition-review/view-controls.md)均保留原检查范围。[最后三编走读](first-edition-review/parts15-17.md)另含手机上实下载后重跑的四个实验。此前的[第五编全站核验](first-edition-review/shifted-windows.md)保留当时的 20,210 处公式与 152 个现用包。[此前 523 页版本的本地分包](first-edition-review/shelf-chart-stage-files.json)核 126 个站内包和 29 个附件，[515 条分包查询](first-edition-review/shelf-chart-pages.json)的前 16 名均与普通构建一致。[本地分包](first-edition-review/topic-project-rehearsal.md)复查下载链接与选模练习，小屏和桌面收藏后均返回评测原段落。[全程翻页](first-edition-review/batch-curvature-rehearsal.md)对应此前分包的 179 对课程连接。 | 普通网页和本地分包内的 [74 件字体](first-edition-review/site-font-assets.md)已逐字节核对，并保留 Inter 与 KaTeX 字体原许可。资源页已提供[两套字体和本次客户端构建的依赖许可](first-edition-review/site-notices.md)。最终冻结输入仍需统一核分包、导航、进度、书签、图文、移动阅读、来源许可和实际访问。Lab114 两段的用户听核已归档，原声再分发依据仍待解决。[分发清单](first-edition-review/huihui-distribution.md) |

目前仍是原私有仓库的生产备份。以下保留以前各次检查对应的版本和覆盖范围。

> 2026-11-14 Leanstral、Pixtral 六页完成本地生产复核。437 篇正文与 7 个导航页均已生成，507 项测试通过。全站逐页检查 19694 处公式，其中 4150 处为显示公式。六页共核 52 组布局、6 个搜索结果、6 次收藏与进度恢复、14 条互链、18 道自测题及两份实际下载包。Lab166 十种模式的三十份展示内容与文件相符；Lab167 全部 24 组交互与 CPU 输出相符。详见 research/proof-pages-v1/acceptance.json 和 research/pixtral-pages-v1/acceptance.json。

> Datawhale 仍有 1538 个固定文本路径待核。下一批接 Mistral OCR 家族与发布材料带读、Lab168 预约牌读者页。Lab168 已完成八组结构对照，两次实际调用 Windows 英文 OCR 的行、词和词框相同，十块参考区域中六块转写完全相符。其他家族、多模态分支、17 编全书审校及公开首版验收继续。

> 2026-11-08 Devstral 家族、报告带读及 Lab165 补丁实验已连入第十四、十五编并完成本地生产检查。431 篇正文、7 个导航页；506 项测试通过。浏览器按六道题、四种规则核对 24 个结果，展开 18 份候选对照 72 项测试返回值。28 组布局、3 页书签恢复、搜索、键盘、代码复制和实验包下载均通过。见 research/repair-pages-v1/acceptance.json。

> Leanstral 报告已逐页读完 12 页、5 幅图和 3 张表。公开 FLTEval 样例 162 个题号与预测、结果对齐；49 成功、111 未成功、2 错误。Lab166 用真实 Lean 4.29.1 与固定 SafeVerify 完成票夹定理的十组比较，两次完整运行的 result.json 相同。下一批制作 Leanstral 家族、报告带读与 Lab166 读者页。原 1631 个 Datawhale 文本路径仍待对账，其他家族、多模态、17 编全书审校、完整首版与线上验收继续。

> 2026-11-08 代码补全三页已完成本地生产复核。全站 428 篇正文和 7 个导航页。506 项测试通过，三个读者页面完成 28 组布局检查，库存实验 48 个选择全部与 CPU 记录相符。原先 22px 字号下会截短的选项已修正，三项选择在六个宽度、两种主题下均能显示完整文字。见 research/stock-pages-v1/acceptance.json。全站 80 个 ZIP 的成员 CRC、源码与构建文件及本地 HTTP 下载字节均已核对，见 research/reader-download-audit-20261108。

> Devstral 技术报告已读全 10 页，四份公开提交已按 500 个题号复算，并核到 xarray 一题的补丁和逐测结果。Lab165 在 CPU 实际运行 6 道原创题的 18 份预设候选，另做两组改动并重放。下一批接入 Devstral 家族、技术报告带读和 Lab165 正式读者页，再继续其他家族与编目。固定 Datawhale 清单的 55 个 PDF 路径均已对到账，600 页材料仍保留图像范围；4206 个文本路径尚有 1631 个待对账。17 编的全书审校、完整首版及 GitHub Pages 线上验收仍待推进。

> 2026-11-08 数学候选选择三页完成本地生产复核。Mathstral、NuminaMath 和 Lab64 已连入第十一编。504 项测试、24 组布局、7 条互链、3 页书签恢复及网页 ZIP 核对通过。上一批 31 页的 48 个目录字段已从生产页实际核回。见 research/math-selection-pages-v1/acceptance.json。

> 代码补全分支已读 FIM 论文 30 页与两份模型卡，实核 8652 条公开缺口、8 个真实分词输入。Lab164 有 72 个父函数、四个 CPU 计数模型和 1152 条验证/测试预测，复算一致；神经网络及 CPU 至多卡扩展另有设计。下一步接入 Codestral 家族、FIM 带读和 Lab164 正式页，继续其余家族、17 编覆盖、Datawhale 阅读及全书公开终验。

> 2026-11-08 Magistral 家族、报告带读及工序卡实验完成本地生产复核。窄屏奖励表已修正，24 组布局、3 页书签恢复、搜索、下载和键盘操作通过。三页验收见 magistral-pages-v1/acceptance.json。全站 31 页补上 48 个目录字段，正文原字节保留，目录校验和 501 项测试通过。仓库仍为私有，完整首版与线上验收待续。

> 下一批从 Mathstral 数学分支及 NuminaMath 博客接入第十一编，复用 Lab64 的候选选择实验与已核对的 21 项检查。继续其他模型家族、逐编覆盖核查、Datawhale 外链习题与版本处置。在下次完整站点构建核对目录修订，再做发布前验收。

> 2026-11-08 核对目录的 429 个入口，含 422 篇正文和 7 个导航页。180 篇主线分布在 17 编。736 条声明的先修关系及 1927 条相关入口都能找到相应 ID。按 EDITORIAL.md 逐类型检查仍有 31 页缺字段，包括 7 个模型页缺家族与版本、9 个带读页缺原文标题与链接、15 个实验页缺硬件字段，其中 OLMo 实验还缺代码路径。位置与各主线文件校验值见 catalog-editorial-20261108.json；各编的知识覆盖与教学顺序还需逐章审。

> **最新续作（工序卡Lab163）**：2026-10-29，父ff32149f，Goal active。完整CPU A包23文件与B/C/D完整设计落地；256配置×4目标、1024世界/2048输入、24576构造候选/8192组，非模型采样。实际复用已有Magistral阅读，新论文/源码/Datawhale信用0。

> **实际检查与修正**：最终10测试含37632排列/18非法输出，七机制28裁剪格、48/16统计行及四CLI负控通过。已改整配置分组，所有目标和语言不跨分割；早期草稿保留但被替代。最终package-v2为24成员，隔离重跑八产物逐字节相同；伪造指标并同步改manifest/anchor仍被语义重算拒绝。旧749源/33正式文件/426MD及67218旧Lab索引保全，新增23后67241。

> **直接下一步**：按operation-order-cpu-v1/adoption-next.md制作Magistral家族、原文带读、工序卡实验三正式页与聚焦交互/真实ZIP下载验收；复用已读报告/版本及Lab163最终package-v2，继续其余家族、17方向、Datawhale和全书终验。 本批0完整模型/训练/GPU/安装/新代理/云费/构建；419正文+7导航不变，B/C/D训练入口未实现。旧hydration/大chunk性能及全书公开门继续，私有push不等于首版验收。详reading/operation-order-cpu-v1.md与operation-order-cpu-acceptance-v1.json。


> **最新版本与采用核查（Magistral）**：2026-10-29，父d39ff14f，Goal active。六HF仓库固定，54条记录；28去重新文本3384行含4源码572行，另新源码局部487行。六卡文字/折叠示例全读，三远程示例原图未看，旧报告与底层实现复用；新论文/Datawhale信用0。

> **实际检查与保全**：11组有限核查、24基准格和6合成流循环案例通过。2506/2507纯文本40960、2509视觉131072，官方2509 GGUF不附视觉；专用THINK34/35、133反例与日期/接口字段差异已存。旧685+新64快照累计749；正式33文件、426MD/67218Lab索引保全，419正文+7导航不变。0完整模型/训练/GPU/安装/新代理/云费。

> **直接下一步**：按magistral-adopted-v1/adoption-next.md，制作原创Lab163完整A/B/C/D设计与独立可核CPU部分，再接Magistral家族/原文带读/实验正式页；复用已核版本和实现，保留论文与后续版本、原生与GGUF、专用token与普通文字及生命周期差异。 完整tokenizer/parser服务未运行；旧hydration与大chunk性能、其余家族/17方向/Datawhale和最终公开验收继续。详reading/magistral-adopted-v1.md与magistral-adopted-acceptance-v1.json。


> **最新原文续作（Magistral v1）**：2026-10-29，父c4b66f7a，Goal active。23页文字及18材料原页完整实读看，16图6表另补图1细节；博客正文/1静态图已读看，3视频未看。45条具体记录，新增完整报告信用1，Datawhale/采用源码信用0。

> **实际检查与保全**：9组标准库有限检查通过，84表格数值/13缺失格、36图标注值、28裁剪算例；无模型/训练/GPU/安装/新代理/云费。图表43.3/43.4、Small3/3.1及指标下降等边界保留。初次51快照保全，新增2共53，既有632加本批累计685；通用三页33正式文件/67218Lab索引保全，419正文+7导航不变。

> **直接下一步**：固定并核读Magistral Small/Medium的2506、2507、2509等具体公开版本、许可/模板/必要采用实现；先排重已有Small3.1/Pixtral来源，再把奖励、归一化、异步与评测边界转成完整原创实验设计和正式家族/带读/实验页。 实施/正式接入仍待，旧hydration和大chunk性能、其余家族/17方向/Datawhale/最终公开验收继续。详reading/magistral-primary-v1.md与magistral-primary-acceptance-v1.json。


> **最新正式接入（Mistral通用三页）**：2026-10-29，父b705f82b，Goal active。三页37节18答案7公式、两交互与Lab162真实下载完成局部正式验收；419正文+7导航。最终版本为build-v3/production-v3，原生滑块同步与输出不拆词均已核。

> **实际检查**：499测试，最终构建1276.64秒；32页面/16交互/24数值表、96对比度最低5.208、10滑块状态、4答案宽度、2公式键盘宽度、5搜索6互链2锚点、四页收藏进度及复制/移动导航通过。83截图实际看12，五份ZIP与21成员一致。13源码/20Lab/17采用证据重核；423旧目录对象和67218Lab索引保全。预览4234及开发4235、专用浏览器已关闭。

> **直接下一步**：继续Magistral：v1的23页文字、18材料原页及博客静态图已实际读看，先封存有限数值/方法检查与差异，再核1.1/1.2等版本及必要采用实现、设计原创实验和正式页；续其余家族、17方向、Datawhale与全书终验。 本正式接入批阅读信用0，并行Magistral另记。0模型/训练/GPU/安装/新代理/云费，旧hydration与大chunk性能门继续；私有备份不等于首版验收。详reading/mistral-general-formal-v1.md与mistral-general-formal-acceptance-v1.json。


> **并行原文续作（Magistral局部阅读）**：2026-10-29，父e2f94c49，23页文字已读、3原页（2/3/4）实际看图，26条具体记录、51份新快照/派生文件有SHA；其余图像/图1细字/博客原图未完，完整报告信用仍0，三个视频未看。

> **接续位置**：Magistral23页文字已读，先补5–16/21–23原页、图1细字与博客静态图；再核1.1/1.2版本和必要采用实现，不重计已读文字。通用三页build-v3仍须独立完成最终验收。 本批0模型/训练/GPU/安装/新代理/Datawhale；raw快照不提交。见reading/magistral-primary-v1-partial.md与manifests/magistral-primary-v1-partial.json。Goal active，公开首版尚未验收。


> **最新续作定位（通用三页控件修正）**：2026-10-29，Goal active，父eef1faca。build-v2成功，32页面/16交互/96对比度/24数值表布局通过；实看三图后仍发现UNKNOWN拆行和原生range值落后文字，未标正式验收。

> **修正与实测**：只改RevisionLedgerLab.vue及局部CSS，按事件数重建range并保持输出单元格整行。开发预览10状态/4宽度及22px实际截图通过，499测试和内容v3通过；原预览4234与开发4235均关闭。前三页合计37节18答案7公式，目录419正文+7导航，旧632来源/67218Lab索引范围保全。

> **直接下一步**：启动并等待build-v3（若已存在活句柄则续等），用production-v3脚本补最终生产范围、10原生滑块状态、四宽度答案不拆词、96对比度与下载/阅读检查；实际看图、关闭预览后再封存三页。并行Magistral文字已读23页，原图只看2/3/4页，继续其余图文及整书。 最新本批证据为mistral-general-formal-v1/controls-checkpoint.json；旧hydration/大chunk性能门继续，私有备份不等于首版验收。


> **最新续作定位（Mistral通用三页写作与初验）**：2026-10-29，Goal active，父81dbb914。家族/原文带读/修订单实验三页37节18答案7公式、两交互与网站ZIP已接入；目录419正文+7导航，本批三页尚未最终正式验收。沿用已有阅读，新论文/Datawhale/上游代码信用0。

> **实际检查与待修正验收**：499测试、两次内容检查、初次build-v1成功（1095.49秒）；32页面/24数值表布局、四页收藏进度、5检索6互链2锚点、复制和真实下载通过，五份ZIP/21成员一致。初验发现暗色已读标签对比度4.425，已仅改局部CSS；build-v2及最终浏览器尚待，不能把初验当修正后通过。首轮过渡测量、错误URL及ZIP校验器路径失败均保留。

> **保全与直接下一步**：旧632来源、67218Lab索引、423目录对象及原正式锁保全，三处旧正文仅追加。启动并等待build-v2（不得重复启动已有活进程），沿prepare-production-v2.py已生成脚本做最终浏览器、96对比度、数值表与真实下载检查，实际看图并关闭预览后再封存三页正式验收；随后续Magistral及整书剩余范围。 本批0模型/训练/GPU/安装/新代理/云费；旧hydration/大chunk性能门继续。详mistral-general-authoring-checkpoint-v1.json与mistral-general-formal-v1/amendments.md。


> **最新续作定位（修订单CPU包）**：2026-10-29，Goal active，父2cb43944。Lab162完整A包落地：1024世界/32768案例，131072规则输出、288统计行与16四视图汇总独立重算；13源/说明+冻结expected+6参考产物共20文件，新论文/Datawhale/上游代码阅读信用0。

> **实际检查与保全**：9测试含19显式非法子例、3CLI负控通过；同步伪造统计manifest与anchor仍被语义重算拒绝。21成员ZIP隔离解压/重生成/严格核验，六产物逐字节相同。B/C/D原设计后缀字节保留，训练入口未实现。旧632来源、423MD/67198旧Lab索引与正式锁保全，新增20Lab文件后索引67218；416正文+7导航不变。

> **直接下一步**：按revision-ledger-cpu-v1/adoption-next.md接通用Mistral家族、原文带读、修订单实验三正式页及聚焦交互和真实ZIP下载验收，再续Magistral及整书其余方向/阅读/终验。 本批0模型前向/训练/GPU/安装/新代理/云费/新试听/构建，尚未接正式网页。私有备份不等于首版验收，旧hydration/大chunk性能门继续。详reading/revision-ledger-cpu-v1.md与revision-ledger-cpu-acceptance-v1.json。


> **最新续作定位（Mistral通用后台路径）**：2026-10-29，Goal active，父041516f5。16源码3794行全读、9源码3625行局部读，含上批6待读快照；common v1.13.0固定df71fdd0，vLLM v0.32.0沿用5df63a72。原生词表只核配置/三个标记，130072普通词条未读；新论文/Datawhale信用0。

> **实际检查与保全**：8机制+4协议组通过；成功版1次小patch merge根前向，计首轮日志字段冲突失败累计2次。Medium图像10/12/13来源、EAGLE架构/共享IO/长度路径已核；Small4固定HF/native score比2.205828保留为范围限制，不称预训练输出不等价。旧608源+新24累计632校验，旧423MD/67198Lab索引及正式锁保全，416正文+7导航不变。

> **直接下一步**：按mistral-general-backends-v1/adoption-next.md实现Lab162修订单完整CPU自足包与独立核验，再接通用Mistral家族/原文带读/实验正式页；续Magistral及整书剩余范围。 本批0完整框架服务/模型/完整tokenizer/训练/GPU/安装/代理/云费/新试听/构建；私有push不等于首版验收，旧hydration/大chunk性能门继续。详reading/mistral-general-backends-v1.md与mistral-general-backends-acceptance-v1.json。


> **最新续作定位（Mistral通用采用第一阶段）**：2026-10-29，Goal active，父6223ef00。18模型卡固定；56文本4871行全读（含7源码2111行），18映射7499行另读2559变化，3内嵌模板完整读、23token配置局部读；12卡片原图实看。4旧processor/15当前别名去重，新论文/Datawhale信用0。

> **实际检查与保全**：10组CPU/9小模块根前向/11成功模板渲染通过；修订单完整A/B/C/D设计与256世界1024微案例核查完成，完整Lab162及训练入口待做。旧445源+新163源累计608校验，423MD/67198Lab索引与正式锁保全，416正文+7导航不变；0完整模型/训练/GPU/依赖安装/代理/云费/新试听/构建。

> **未完成与直接下一步**：6份vLLM已下载未读完，Medium图像原生-1分隔符与EAGLE融合待核；Large2407配置401后尊重门禁，Large4集合空，不作权重已发布证明。按mistral-general-adopted-v1/adoption-next.md核vLLM必要实现、Medium原生图像序列化与EAGLE，再落地Lab162修订单CPU包并接正式家族/带读/实验；继续Magistral及全书剩余范围。 私有备份不等于首版验收；旧hydration/大chunk性能门继续。详reading/mistral-general-adopted-v1-phase1.md与mistral-general-adopted-phase1-acceptance-v1.json。


> **最新续作定位（Mistral通用分支原文）**：2026-10-29封存，快照2026-10-28，Goal active，父acecbe9f。26份可见文本2301行全读、更新日志185行局部读，旧联合博客123行字节映射；58原图实看/62位置/4同URL别名，90逐项记录、16版本矩阵。不是90篇报告；四动态演示未看，未展开面板与链接源码不算已读。

> **实际检查与保全**：12有限组/127打印数值核算通过，保留Small4激活参数、日期/接口状态、空缺图表和宣传概括边界；142新快照与旧303源校验，累计445。423MD、67198Lab索引、现代35正式文件及旧研究/专题锁保全；416正文+7导航不变。本批0模型/训练/GPU/安装/新代理/云费/试听/构建，新报告/Datawhale/采用源码信用0。

> **直接下一步**：按mistral-general-primary-v1/adoption-next.md固定Small/Medium/Large采用卡片、配置、协议、许可和必要实现，核参数/路由/视觉与推理档位，再制正式内容并续Magistral及其他分支和整书。 上游快照不提交，私有备份不等于首版验收；旧hydration原因、大chunk性能门与完整公开验收继续。详reading/mistral-general-primary-v1.md与mistral-general-primary-acceptance-v1.json。


> **最新续作定位（Ministral3正式接入）**：2026-10-28，Goal active，父7ddfaa3f。现代小模型家族、Ministral3带读、两区门店实验三正式页与两交互、两张局部滚动数值表验收。416正文+7导航，37节18答案6公式；三旧页仅追加，原420目录对象保全。沿用已读资料与Lab161，新通读信用0。

> **实际检查与保全**：最终495测试与build-v3通过（917.63秒），32页面/16交互/16数值表布局、104对比度、5搜索、6互链2锚点、四页收藏/进度及复制/真实下载通过。最终78截图实际看12，初版60看10，修正与中间构建状态均留证。23成员ZIP五份字节一致；303来源与67198 Lab索引保全。完整神经训练仍设计，0完整模型/训练/GPU/安装/新代理/云费/新试听。

> **直接下一步**：按ministral3-formal-v1/adoption-next.md继续Small/Medium/Large与Magistral的一手原文和采用实现，再续其他分支、17方向、Datawhale和全书终验。 本批浏览器与预览已关闭；旧hydration原因及大chunk性能门未关闭，私有push不等于首版验收。详reading/ministral3-formal-v1.md与ministral3-formal-acceptance-v1.json。


> **最新续作定位（两区门店CPU包）**：2026-10-28，Goal active，父dc30e9a7。Lab161自足A包落地：2816世界/5632问题，2822尝试拒6重复，22528条规则输出和260统计行独立核对。14源/说明+8参考产物；原报告/采用源码沿用已有阅读，新论文/Datawhale信用0。

> **实际检查与保全**：11有限机制、9行为测试、28错误拒绝通过；23成员ZIP隔离解压/新运行/核验，8产物含manifest逐字节一致。B/C/D完整设计原文保留，训练入口未实现。旧303源/47研究锁、早期35含Lab160的22份、空间35/字体41及catalog、420MD/67176旧Lab索引保全；新增22Lab文件，413正文+7导航不变。0完整模型/训练/GPU/安装/代理/云费/新试听/构建。

> **直接下一步**：按shop-count-cpu-v1/adoption-next.md接现代小模型家族、Ministral3带读、两区门店实验三正式页与聚焦交互，补早期后续版本及真实ZIP下载验收，再续其他分支与整书。 本批尚未接正式网页或网站下载，旧hydration/性能与最终公开门继续。详reading/shop-count-cpu-v1.md与shop-count-cpu-acceptance-v1.json。


> **最新续作定位（Ministral3采用实现）**：2026-10-28，Goal active，父574bb586。九变体固定卡片/配置/模板完整覆盖；20不同文本2644行直接读，7映射文件2912行中另读337行，29别名继承原范围。Transformers v5.21固定dded62b5，10源码/许可2392行全读、3通用文件915行局部读；80条记录，新论文/Datawhale信用0。

> **实际检查与保全**：13组CPU通过，28采用定义，14小神经块根前向、1轴向RoPE、12模板渲染；未加载完整框架/模型/权重。参数/YaRN/图像分隔符及位置温度核对，保留Reasoning128K/256K、外层tied默认与原生字段边界。两区门店计数完整A/B/C/D设计、60构造对/资源账核验；计划2816世界/5632样本，完整数据与训练入口待实现。80新源、旧223源/38研究锁、早期35含Lab160的22份、空间35/字体41及catalog、420MD/67176Lab索引保全；413正文+7导航不变。

> **直接下一步**：按ministral3-adopted-v1/teaching-design.md先实现两区门店计数自足CPU包、独立验证与隔离重跑，再接现代小模型家族、Ministral3带读和实验页；其余分支与整书继续。 本批0训练/GPU/安装/新代理/云费/新试听/构建；旧hydration/性能及完整公开验收继续。详reading/ministral3-adopted-v1.md与ministral3-adopted-acceptance-v1.json。


> **最新续作定位（Mistral后续原文）**：2026-10-28，Goal active，父8951e45f。Ministral3 v1十四页全文、7原页覆盖6图5表2算法；四博客/三目录460行、17网页原图；八HF仓库29映射文本2120行，去重23份2034行，六别名不重计。共76条记录，新论文信用1、Datawhale0。

> **实际检查与保全**：13组有限检查通过，452数字格、14表内比较、366080布尔注意力单元与参数/KV账；3次手写SwiGLU公式，不是模型训练。保留NeMo头宽/FFN、Ministral2410两配置长度、博客/卡片四格与报告概括反例。101新来源、旧122源、早期35正式文件含Lab160的22份、空间35/字体41及现catalog、420MD/67176Lab索引保全；413正文+7导航不变。0完整模型/训练/GPU/安装/代理/云费/新试听/构建。

> **直接下一步**：按mistral-successors-primary-v1/adoption-next.md固定并核读Ministral3九变体采用配置及必要实现，解决头宽/变体长度/视觉与缩放字段，再接后续家族、论文和原创实验；其余分支与整书继续。 当前仅原文与有限算术验收，现代采用代码/正式接入待办；旧hydration/大chunk性能及最终公开门继续。详reading/mistral-successors-primary-v1.md与mistral-successors-primary-acceptance-v1.json。


> **最新续作定位（Mistral早期正式接入）**：2026-10-27，Goal active，父33cc53f7。早期家族、7B带读、Mixtral带读、抽屉标签实验四正式页与两交互局部验收。413正文+7导航，41节24答案6公式；复用已读两报告22页、3030行采用文本和Lab160包，新增论文/Datawhale信用0。

> **实际检查与保全**：491测试、生产构建、512窗口/76路由跨语言、32页面及16交互布局、120文字对比度、4搜索/收藏/进度、7互链2锚点、复制和真实下载通过。23成员CPU包五份SHA一致，旧122来源与67176 Lab索引保全，三课程仅追加。完整神经训练/GPU仍设计；0模型/训练/GPU/安装/代理/云费/新试听。

> **直接下一步**：按mistral-early-formal-v1/adoption-next.md继续7B后续/8x22B及NeMo、Ministral3必要原文与采用配置，再续现代分支；全书17方向、Datawhale与公开终验继续。 当前批浏览器无运行错误，旧hydration原因及大chunk性能门继续；早期专题不等于整个家族完成，私有push不等于首版验收。详reading/mistral-early-formal-v1.md与mistral-early-formal-acceptance-v1.json。


> **最新续作定位（抽屉标签CPU包）**：2026-10-27，Goal active，父3a59e4d7。Lab160数据与独立标准库A包已落地：2112世界/4224样本，16896条规则输出、52组统计独立核对。14源/文档+8参考产物；两报告和早期源码沿用已有阅读，新增论文/Datawhale信用0。

> **实际检查与保全**：10组有限机制、7行为测试、25错误拒绝通过；23成员ZIP隔离解压/新生成/核验，8产物含manifest逐字节一致。原B/C/D完整设计全文保留并加实施状态，新增神经训练入口仍未实现。旧78+44来源、两批研究锁、36空间/41字体文件、416MD/67154旧Lab索引保全；409正文+7导航不变。0模型/训练/GPU/安装/代理/云费/新试听/新构建。

> **直接下一步**：按label-window-cpu-v1/adoption-next.md接早期Mistral家族、7B/Mixtral带读、抽屉标签实验页及两交互，完成网站与真实下载验收，再续Ministral3等现代分支。 本批尚未接正式网页或网站下载，不把隔离重跑当浏览器验收；旧hydration/性能、其余家族/17方向/Datawhale及公开首版验收继续。详reading/label-window-cpu-v1.md与label-window-cpu-acceptance-v1.json。


> **最新续作定位（Mistral早期实现）**：2026-10-27，Goal active，父1c20bac5。固定7B发布日85448190与Mixtral初始支持eb3d6c27；22文件映射去重为18份/2800行，加HF六文本230行，共24份3030行全读，8原图实际看、38记录。四内容别名不重复计读，两报告22页沿用，新增论文/Datawhale信用0。

> **实际检查与保全**：18组CPU核查通过，10源文件36 AST定义，8小块根前向；3捕获层/1零后端spy/受控生成另外记账，无完整模型/xformers/GPU/训练。meta参数46702792704及激活约定12879925248；抽屉标签A/B/C/D完整设计及384构造对/资源与分母核查完成，完整数据与训练入口未实现。44来源、旧78源/42研究文件、36空间/41字体文件及416MD/67154Lab索引保全；409正文+7导航不变。

> **直接下一步**：按mistral-early-code-v1/adoption-next.md制作早期家族与两报告三正式页、聚焦交互及自足CPU伴随包，接抽屉标签完整实验设计；再继续Ministral3等现代分支。 保留历史mask、无cache、签名、长度预算与依赖边界，不把替身或设计当完整验证。其余家族、17方向、Datawhale、hydration/性能与最终公开验收继续；私有push不等于首版验收。详reading/mistral-early-code-v1.md与mistral-early-code-acceptance-v1.json。


> **最新续作定位（Mistral早期原文与家族入口）**：2026-10-27，Goal active，父d77704ae。Seed系统既有采用已对账，未读线索如实保留；转Mistral/Ministral，7B v1与Mixtral v1两报告22页全文/附录已读，实际看15原页，覆盖16图10表。两历史博客147行、三目录948行只按文字/发现记账，README仅1–32行；28观察、10分支队列，Datawhale新增0。

> **实际检查与保全**：17组有限核查及217选定数值通过，含714窗口档、155cache前缀、100分块对照和3136路由对。保留窗口下界、NQ反例、BOLD与统计分母差异；早期仓库入口现为归档mistral-inference，历史实现未固定。78源/派生记录、旧238源、36空间正式/41字体文件及416MD/67154Lab索引保全。0模型/训练/GPU/云费/代理/新构建，409正文+7导航不变。

> **直接下一步**：按mistral-intake-v1/adoption-next.md固定早期参考实现与模型配置，核滑窗/cache/路由后制作历史专题和实验设计；继续Ministral3及其余关键分支。 其余家族、17方向、Datawhale、旧hydration/性能与公开终验继续；本批未正式整合，私有push不等于首版验收。详reading/mistral-intake-v1.md与mistral-intake-acceptance-v1.json。


> **最新续作定位（Seed空间正式接入）**：2026-10-27，Goal active，父b360a956。空间家族、Seed3D1.0、Seed3D2.0、Depth Anything 3四正式页、两个交互、独立CPU包及Lab154/155完整增量设计局部验收。409正文+7导航，46节24答案10公式；复用三报告74页与9255行去重源码，新增论文/Datawhale信用0。

> **实际检查与保全**：483测试、最终build-v2、32最终明暗/四宽度/22px布局、82对比度、4搜索/收藏/进度、9跨链和2锚点、复制与实际下载通过。18组有限核查、498所选数值、147跨语言算术、13篡改拒绝、17成员ZIP隔离重跑；199+39来源及6381旧Lab索引保全，43根文件精确、2README只追加。跨页锚点以页面内直接导入修复，重叠浏览器失败轮排除。新训练入口仍设计，0模型/训练/GPU/云费/代理。

> **直接下一步**：按seed-spatial-formal-v1/adoption-next.md先核Seed系统分支既有阅读与采用需要，再接Mistral/Ministral等尚缺家族；继续17方向、Datawhale逐篇阅读及整书终验。 当前批无页面运行错误，旧hydration原因与大chunk性能门继续；私有push不是完整首版验收。详reading/seed-spatial-formal-v1.md与seed-spatial-formal-acceptance-v1.json。


> **最新续作定位（Seed空间采用源码）**：2026-10-27，Goal active，父cdd6763f。固定DA3的3d835ec1提交，29全文文件+5部分文件实际读9283行；metric/mono配置别名去重后33份内容/9255行，34观察。复用三报告74页，新增论文/Datawhale信用0。详reading/seed-spatial-code-v1.md与seed-spatial-code-acceptance-v1.json。

> **实际检查与保全**：11组CPU检查通过，13源文件56定义在限定AST环境核查，含2次随机微型DualDPT头前向。记录偏心主点QL差异、AUC整度分箱、NaN掩码反例和输出shape；未加载权重/主干/训练/GPU/真实数据集。39源/连接器记录校验，旧199源与60原核查、41字体/40声音正式文件及412MD/6381Lab索引保全，0安装/云费/代理/试听/预览。

> **直接下一步**：按seed-spatial-code-v1/adoption-next.md制作Seed空间家族、两代Seed3D与DA3四正式页、两个聚焦交互及独立CPU包，闭合Lab154/155增量设计；已读原文与采用源码不重复计信用。 405正文+7导航不变。本批仅采用核查，不代表当前检查点或全包验收；其余家族/17方向/Datawhale、旧hydration/性能与公开终验继续，私有备份，未complete。


> **最新续作定位（Seed空间原文）**：2026-10-27，Goal active，父2b2fede6。Seed3D1.0 v1、2.0 v1及DA3 v1三报告74页全文/附录已读，实际看44原页，覆盖36编号图14编号表所在页。3博客280行，DA3项目页及固定仓库README/LICENSE另记；49条观察，Datawhale新增0。详reading/seed-spatial-primary-v1.md与seed-spatial-primary-acceptance-v1.json。

> **实际核查与保全**：14组标准库有限核查、498所选数值通过；DA3逐项相对改善复算44.3/25.1，家族18/20与Giant17/20分开，摘要/坐标/表格差异保留未知。199源及派生文件有校验值，镜像不重复计信用；两Lab README四处旧集成状态纠正，6379其他Lab索引记录、412MD、41字体正式文件及40声音正式文件保全。0模型/训练/GPU/云费/上游代码执行/代理/试听/动态观看/安装/构建/预览。

> **直接下一步**：按seed-spatial-primary-v1/adoption-next.md核读固定DA3坐标/尺度/评估及输入输出源码，再制作空间家族、两代Seed3D和DA3四正式页、聚焦交互及Lab154/155增量设计；三报告不重复记阅读信用。 405正文+7导航不变，正式整合未完成。其余家族/17方向/Datawhale、旧hydration原因/大chunk性能与公开终验继续；私有push不是首版验收。


> **最新续作定位（全站表格字号）**：2026-10-27，Goal active，父49ffe5cd。39个字体样式文件、70条既有固定字号改为随正文缩放；共享单元格、说明块、表内控件和small继承补齐。模板/脚本及非字号CSS语义不变，405正文+7导航保持。详reading/table-reader-font-v1.md与table-reader-font-acceptance-v1.json。

> **实际检查与保全**：412生产路由×两屏宽×三字号共2472档，当前DOM的1637表/29300格缩放与边界通过；16代表页384组合，7横滚容器鼠标/键盘通过。69PNG实际看21；475测试与构建通过，控制台无错误/告警，专属预览均关闭。412MD/67138Lab索引及40旧声音正式文件保持；新增阅读/模型/GPU/试听/代理0。失败脚本、误定位及修正均保留。

> **直接下一步**：按table-reader-font-v1/adoption-next.md接Seed3D/DepthAnything3必要原文和Lab154/155既有工作，再续其余家族/17方向/Datawhale与整书终验。本批只关闭当前DOM表格字号门；未穷尽交互分支，旧hydration原因及大chunk性能门仍开放，私有push不是完整首版验收。


> **最新续作定位（Seed声音正式接入）**：2026-10-27，Goal active，父29df40cd。语音家族、TTS、ASR、CLASI、LiveInterpret2、全双工、场景声音7正式页，3交互、独立CPU包及四音频Lab完整增量设计局部验收。405正文+7导航，68节42答案5公式；复用4报告83页、4博客413行和8静态图，新增论文/Datawhale/动态媒体/试听信用0。

> **实际检查与保全**：475测试、最终build-v3、56最终明暗/四宽度/22px布局（累计80）、新交互表格单元格19.8px、42答案、7搜索/收藏/进度恢复、3锚点、52对比度、复制与实际下载。14有限组242个所选数值，13篡改拒绝、16成员ZIP隔离重跑；230来源/46原核查、33旧正式与9764旧Lab索引记录保全，120根文件精确、4README只追加。新B/C/D入口未实现，0模型/训练/GPU/云费/代理。容器及表格字号两次修正、B2设计原件均保留。

> **直接下一步**：按seed-audio-formal-v1/adoption-next.md先审全站表格字号继承（VitePress默认单元格14px已定位），再接Seed3D/DepthAnything3必要原文；继续其余家族/17方向/Datawhale及整书终验。 当前批无页面运行错误，旧hydration与大chunk性能门继续；私有push不是完整首版验收。详reading/seed-audio-formal-v1.md与seed-audio-formal-acceptance-v1.json。


> **最新续作定位（Seed语音原文）**：2026-10-27，Goal active，父5100f28a。Seed-TTS v1、Seed-ASR v2、CLASI v2、LiveInterpret2 v3四报告83页（27图40表）全文及附录已读；4官方博客413行、8静态图，实际看52原页。55条阅读观察，Datawhale新增0。详reading/seed-audio-primary-v1.md与seed-audio-primary-acceptance-v1.json。

> **实际核查与保全**：14组有限核查最终v4通过，171个PDF选定数值、71个图表数值及公式/分母/奖励反例；7处页码与基线名修复、舍入边界失败日志保留。230来源/派生摘要；旧192视频来源与38正式文件保全。原文图表/百分比/SVIP边界疑点保持未知；产品JS壳不计通读。0模型/训练/GPU/云费/代理/试听/动态视频/新依赖/构建/预览。

> **直接下一步**：按seed-audio-primary-v1/adoption-next.md制作语音家族/四报告/全双工/场景音频7正式页、3聚焦交互及独立CPU附件，闭合既有音频实验增量设计；之后Seed3D等必要分支。 398正文+7导航不变，本批未改docs/labs。其余家族/17方向/Datawhale、旧hydration/性能门与公开终验继续；私有push不是首版验收，未complete。


> **最新续作定位（Seed视频正式接入）**：2026-10-27，Goal active，父c54e44af。四正式页（Seed视频、Seedance1.0、联合音画、评价）、三交互、独立CPU伴随包及Lab152/153完整B/C/D增量设计完成局部验收。398正文+7导航，45节24答案5公式；复用三报告63页及两摘要12页，新增论文/Datawhale/动态视频/试听信用均0。

> **实际检查**：467测试、32明暗/四宽度/22px布局、24答案、4搜索/收藏/进度恢复、3锚点、53对比度；11组有限核查、13篡改拒绝、隔离解压重跑和实际下载一致。192源/派生摘要、35旧正式文件及旧Lab28,975索引记录保全；72根文件精确、两README只追加。新B/C/D入口未实现，0模型/训练/GPU/云费/代理。原表0.56、20/22口径等保持来源问题。

> **下一步**：按seed-video-formal-v1/adoption-next.md接Seed实时语音/LiveInterpret/Seed Audio/SeedRealtime及Seed3D必要分支；本批前端无运行错误，但旧hydration和大chunk性能门仍未闭合。其余家族/17方向/Datawhale与最终公开验收继续；私有push不是全书完成。详reading/seed-video-formal-v1.md和seed-video-formal-acceptance-v1.json。


> **最新续作定位（Seedance原文与评价核查）**：2026-10-27，Goal active，父e7c09e5a。1.0 v2/1.5Pro v3/2.0 v1三报告63页、26图28表及附录全部已读；另2.0/2.5数据摘要各6页、六官方网页文字363行。实际看54原页，46条范围与观察，Datawhale新增0。详reading/seed-video-primary-v1.md与seed-video-primary-acceptance-v1.json。

> **实际核查与边界**：11组有限核查通过：2008原表数值、163独立手工校验值、80支持标记与10数据区间边界；VAE首帧、时空/条件mask、时间身份错配、门槛联合界与分阶段耗时反例。最终表格tables-extracted-v3；原文0.56量表异常、20可见行/22项口径等保持未解，不擅自修正。192来源/派生摘要；旧1004源与38正式文件保全。0模型/训练/GPU/云费/代理/试听/动态观看/新依赖/预览。

> **直接下一步**：按seed-video-primary-v1/adoption-next.md制作Seed视频4正式页、3聚焦交互及独立CPU附件，闭合Lab152/153完整增量设计；已读不重计。394正文+7导航不变，本批未改docs/labs。其余Seed/家族17方向/Datawhale、旧hydration/性能门与公开终验继续；持续私有备份，未complete。


> **最新续作定位（Seed图像正式接入）**：2026-10-27，Goal active，父1a8489b3。五正式页（Seed图像总览、Seedream、SeedEdit、RewardDance、Hyper-BAGEL）、两原创交互、独立CPU附件及Lab151/113的B/C/D完整增量设计已局部验收。394正文+7导航，新增51节30答案；复用既有7报告130页及5Pro披露7页，新增论文/Datawhale/媒体阅读信用为0。详reading/seed-image-formal-v1.md和seed-image-formal-acceptance-v1.json。

> **实际核验与边界**：460测试通过、生产构建通过；20有限组199公开数值、13篡改拒绝、ZIP隔离重跑与网站/浏览器/HTTP下载一致。40布局、34对比度、5搜索/收藏/书签、3锚点、代码复制通过；52截图实际看10。1004来源摘要、5710旧Lab原样/2README仅追加、20旧正式文件保全。新模型/训练/GPU/云费/代理/试听均0；B/C/D新入口尚未实现或执行。专属预览及浏览器已关闭。

> **直接下一步**：按seed-image-formal-v1/adoption-next.md进入Seedance关键报告固定与逐页阅读，动态媒体另记真实观看/听核；不重复本批或旧阅读。全书既有hydration/性能门、其余Seed/全部家族17方向/Datawhale及公开终验仍继续。仓库保持私有，尚未complete。


> **最新续作定位（Seed图像支撑报告）**：2026-10-27，Goal active，父2d4b7e50。Seedream2 v1/RewardDance v1/Hyper-BAGEL v1三报告67页全文、43图14表已读，实际看44原页；另项目页44行仅文字。新增44条具体观察、0 Datawhale信用。与上批合计7报告130页，5Pro披露另7页。详reading/seed-image-support-v1.md与seed-image-support-acceptance-v1.json。

> **实际核查与保全**：10组原创标准库检查最终finite-checks-v2通过，94公开数值转录与范围/差值、概率归一、冻结裁判梯度、GSB、方差、KL+CE、元查询、ODE及缓存边界反例；0模型/训练/上游代码/GPU/云费/新代理/试听/预览。新153来源/派生摘要，旧851源/26正式/105旧数学Lab/252旧Lab113/5旧核查证据保持；README由当前正式锁保护。PDF非法UTF8原始字节保留，受影响原页已核。

> **直接下一步**：按seed-image-support-v1/adoption-next.md进入5正式页、2原创交互与独立CPU附件；本批已有采用证据，不再把全部参考文献扩成前置阅读。Lab151/113增量合同仍须闭合，模型未公开loss/shape保留未知。389正文+7导航不变；旧hydration/性能门、其余Seed分支/全部家族17方向/Datawhale及公开终验继续，私有备份，未complete。


> **最新续作定位（Seed图像四核心报告）**：2026-10-27，Goal active，父7d8ad623。SeedEdit2024v1/Seedream3v3/SeedEdit3v2/Seedream4v3（含4.5节）4篇63页全文已读；5.0 Pro数据披露另7页，实际看48原页。8官方正文页仅文字、2索引与1旧tech壳范围另记；61观察、0新增Datawhale信用。正式389正文+7导航不变。详reading/seed-image-primary-v1.md与seed-image-primary-acceptance-v1.json。

> **实际检查**：10组原创标准库有限核查，105公开数值单元与分母/挑优、文字距离、mask梯度、flow/奖励符号、方程等反例通过。新215源/派生摘要；旧636源、26正式文件、105旧数学Lab及252旧Lab113文件保持，README/新附件由当前锁保护。原始资料不提交，0模型/训练/上游代码/GPU/权重/安装/云费/新代理/试听/预览。

> **直接下一与边界**：按seed-image-primary-v1/adoption-next.md补Seedream2历史、RewardDance及Hyper-BAGEL采用机制，再接专题/带读与Lab151/113增量合同。四报告和数据披露不可重复计信用；5.0架构/配方未知，网页展示媒体未看。1.8/1.4秒等原文差异保留，B/C/D候选尚未闭合完整执行方案；上批hydration与大chunk门仍在。其余Seed/家族17方向/Datawhale及公开终验继续，私有备份，未complete。


> **最新续作定位（Seed视觉三正式页与原创附件）**：2026-10-27，Goal active，父98b4ce5d。models/seed-vision、papers/seed-vl与bagel已集成，32节18答案、两交互、Lab113独立包。正式389正文+7导航（180课程/57模型/81原文/70实验/1资源）。新增论文/Datawhale信用0，继承已读两报告114页及13采用文件。详reading/seed-vision-formal-v1.md与seed-vision-formal-acceptance-v1.json。

> **实际检查**：453测试、5严格公式/10本地链接；Python648预算、4掩码784格、48时间表1908点，浏览器48预算/全部掩码与时间表一致。24明暗/屏宽22px布局、18答案、3搜索/收藏/进度、复制下载与4锚点通过；85截图实际看17。最终12成员包42818B，bac05aa7…eeee5，四份文件与HTTP同SHA且独立解压运行通过；设计澄清同种子内配对，结果同字节。636源记录/105旧数学Lab/252旧Lab113文件保持，README仅追加。

> **未关闭与下一步**：一次hydration不一致警告原因未知；7路由、完整reader、9次追加加载及新浏览器3页未复现，不能写已修复；与既有大chunk一起留全书发布门。三次构建通过，最终ZIP仅静态刷新再下载核验。按seed-vision-formal-v1/adoption-next.md接Seedream/SeedEdit，其余Seed/家族17方向/Datawhale继续；两次seedvision与4225预览已关。0模型训练/GPU/权重/安装/云费/新代理/试听，持续私有备份，未公开/complete。


> **最新续作定位（Seed视觉采用源码已核）**：2026-10-27，Goal active，父30e9713f。BAGEL固定2026-05-04提交13文件已全读：12普通文件5228行、Notebook35cell/268行，无保存输出；26观察，论文/Datawhale新增0信用（继承两报告114页）。采用机制来源已够，直接接正式家族专题/两篇带读与原创附件，详reading/seed-vision-code-v1.md、seed-vision-code-acceptance-v1.json。正式386正文+7导航保持。

> **实际检查**：9组CPU核查、18个原AST定义执行；324掩码配置与builder/packer、49次积分、shift1/3的30/41次CFG、7引导组合及文本预算通过。首轮round半偶舍入的本项目错误预期已改并保留日志。神经模型forward/训练/optimizer/GPU/分布式/上游checkpoint均0；不能写0上游代码执行。273旧视觉源、349数学源、14正式文件、105个Lab63/64文件及Lab113 README摘要保持。

> **直接下一与边界**：按seed-vision-code-v1/adoption-next.md正式写作，复用1617/Lab113而不重做旧实验。报告2025与代码2026版本分开；config覆盖、图像双resize、CFG/恢复限制已核，SigLIP初始化来源仍未知。根Apache与modeling_utils文件CC BY-NC声明分别记录，上游源码不入发布包。0权重/安装/云费/新代理/试听/预览；其余Seed/家族17方向/Datawhale和全书性能/公开终验继续，私有备份，未complete。


> **最新续作定位（Seed视觉两报告读齐）**：2026-10-26，Goal active，父ae74154e。本批补SeedVL33–66及BAGEL37页共71页；两报告累计114页全文、63原页（本批43）。90观察、2篇报告全文完成、9份文字/JSON全文与1重复许可映射；0Datawhale新增。正式386正文+7导航、docs/labs保持。详reading/seed-vision-reports-v1.md与seed-vision-reports-acceptance-v1.json。

> **实际检查**：13组原创CPU有限核查与2原创图查看通过；质数题唯一775×33=25575。数方块按手工转录两算法均17，分项6/6/3/2不同于模型10/4/2/1，保留与失败图注的差异；首次错误断言及修复日志保留。BAGEL两14槽mask按图392格一致，未冒充生产实现。273视觉源/派生、349旧数学源、14正式文件、105个Lab63/64文件及Lab113 README摘要保持。

> **直接下一与边界**：按seed-vision-reports-v1/adoption-next.md接固定BAGEL采用源码/Notebook、配置覆盖与评分范围，再做专题/带读并复用1617/Lab113；不能再按旧缺页重复计信用。微小收据字段/静态分镜等阅读边界保留，0上游代码运行/模型/训练/权重/安装/GPU/云费/新代理/试听/预览。其余Seed/家族17方向/Datawhale和全书性能/公开终验继续，私有备份，未complete。


> **最新续作定位（Seed视觉来源部分阅读）**：2026-10-26，Goal active，父31e5de1b。Seed1.5-VL v1已读1–32及67–77共43页，实际看20原页；33–66未读。BAGEL v3固定37页与Git/HF身份，正文0页。57观察、0全文论文/0Datawhale新增信用。正式386正文+7导航不变。详reading/seed-vision-primary-v1.md与seed-vision-primary-acceptance-v1.json。

> **实际检查**：12组原创有限复算通过，历史60行按两模式择优含并列得38、严格领先37；五项内部加权总分吻合舍入。273源/派生摘要固定，旧349源/14正式文件/105Lab文件保持。Lab113 README仅修一段旧集成状态，其他字节不动；正文/表格差异已留记录，未冒充模型实测。

> **直接下一与边界**：先接SeedVL33–66含定性失败图，再BAGEL全文/固定文档与采用代码；两报告未全文完成，114页渲染不是通读。按seed-vision-primary-v1/adoption-next.md继续，复用1617/Lab113既有范围。0模型/训练/权重/安装/GPU/云费/新代理/试听/预览；其余Seed/家族17方向/Datawhale和全书性能/公开终验保持，继续私有备份，未complete。


> **最新续作定位（Seed形式数学三正式页）**：2026-10-26，Goal active，父5aa95f35。models/seed-formal-math与papers/seed-prover、seed-prover-15、两原创交互及Lab63独立包下载完成本地局部验收。正式386正文+7导航（180课程/56模型/79原文/70实验/1资源），不新增阅读信用。详reading/seed-prover-formal-v1.md与seed-prover-formal-acceptance-v1.json。

> **实际检查**：448测试、5严格公式/13本地链接；7证据26状态、48预算412前缀与Python参照及浏览器一致。24明暗/屏宽22px布局、18答案、3搜索/收藏/进度、复制下载与4真实锚点跳转通过；97截图实际看26。假值标签、字号与异步组件锚点已修，3次构建/失败证据保留；37成员包533350B与HTTP/浏览器同SHA，105旧Lab文件/349源摘要保持。

> **直接下一与边界**：按seed-prover-formal-v1/adoption-next.md进入Seed1.5-VL/BAGEL；1617有界对账已做，BAGEL仍摘要/入口范围，不重做整章。其余Seed/家族17方向/Datawhale与全书终验继续。大chunk留性能门，proofformal浏览器与4224预览已关；0Lean/模型/训练/权重/安装/GPU/云费/新代理/试听。持续私有备份，未公开/complete。


> **最新续作定位（Seed形式数学三候选与独立实验）**：2026-10-26，Goal active，父10d52aad。模型路线与1.0/1.5两带读候选共34节18答案、5公式9本地互链；Lab63/proof-search-v1已实现有限证明/反模型/缓存/根预算与保存续作。正式383正文+7导航保持，无新增论文或Datawhale信用。详reading/seed-prover-companion-v1.md与seed-prover-companion-acceptance-v1.json。

> **实际检查**：1024不同构世界640/128/256，2048目标×256赋值参照；默认512测试目标×4策略全核通过，4收紧预算8192结果；12测试含5376小域对照。项目外全跑及3项后故障续作各6文件同字节。正式包package-v2/proof-search-v1.zip为37成员533350字节，首包缺独立许可已被替代；459旧文件/349源摘要保持，0Lean/神经/训练。

> **直接下一与边界**：按seed-prover-companion-v1/adoption-next.md做证明依赖与根预算两交互、三页正式集成/下载/站点局部验收；候选目前不计正式，异步并发/Lean/GPU训练仍为完整设计。继续其余Seed/全家族17方向/Datawhale与终验，0安装/权重/GPU/云费/新代理/试听/预览，持续私有备份，未complete。


> **最新续作定位（Seed逐步证明历史与源码）**：2026-10-26，Goal active，父61681316。BFS v3/Delta v1/BFS-V2 v2全74页已读，46原页/21图3表3算法，104观察、3篇去重全文；两核心报告沿用上批。正式383正文+7导航保持。详reading/seed-prover-search-v1.md与seed-prover-search-acceptance-v1.json。

> **实际检查**：206源/派生摘要，BFS-V2选定21文件全文+2同字节init去重、README与许可范围核对；11组原创检查通过，唯一上游执行为隔离parse_have七例，0Lean/模型/完整管线。demo7题60条计划的split/缺have/占位版本已记。旧核心143源摘要与docs/labs保持；原创三角式录错的v1失败及v2修正保留。

> **直接下一与边界**：按seed-prover-search-v1/adoption-next.md做形式数学模型专题、两核心带读候选与Lab63/64独立伴随包；根预算/完整重放/缓存身份设计已补。三历史报告不再待读；其他证明/完整题库/依赖未全读，0训练/GPU/安装/云费/新代理/试听/预览。继续其余Seed/全家族17方向/Datawhale与终验公开，私有备份，未complete。


> **最新续作定位（Seed-Prover两核心报告）**：2026-10-26，Goal active，父253561ff。1.0/1.5全12+21页已读，24原页/11图7表，另核仓库变体p9；公开验证入口与A2全490行静态核读，61条观察、2篇去重全文。正式383正文+7导航保持。详reading/seed-prover-primary-v1.md与seed-prover-primary-acceptance-v1.json。

> **实际检查**：143源/派生摘要，11组原创解析/静态核查通过，84表格行交叉核对；45合并/50子题界与29共同题各19、预算/分母/奖励/依赖边界记录。固定4.22核默认值与native信任；仓库PDF删Erdos330及误形式化措辞变化保留。旧docs/labs未改、Cola293源摘要保持；0Lean编译/模型调用。

> **直接下一与边界**：按seed-prover-primary-v1/adoption-next.md补BFS/Delta关键原文，再模型/两报告教学候选、Lab63/64独立伴随包和正式整合。CPU至多GPU完整设计已写，尚未实现/训练；其他10证明仅库存。PDF首次编码失败与v2修复保留。继续其余Seed/全家族17方向/Datawhale与终验公开；0安装/权重/GPU/云费/新代理/试听/预览，私有备份，未complete。


> **最新续作定位（Cola两正式页）**：2026-10-26，Goal active，父d42fc06f。models/seed-continuous与papers/cola、两原创交互及Lab52独立包下载完成本地局部验收。正式383正文+7导航（180课程/55模型/77原文/70实验/1资源），不新增阅读信用。详reading/cola-formal-v1.md与cola-formal-acceptance-v1.json。

> **实际检查**：441测试、18严格公式/6本地链接；48概率与12流程Python参照、1248闭式条件通过。16明暗22px正文布局、12答案、11浏览器流程/17逐步状态、3搜索、2收藏/进度/互链、复制与下载通过；12成员包27454字节与源包/HTTP/浏览器同SHA。旧61实验文件、另三Lab643文件及293源摘要保持。

> **直接下一与边界**：按cola-formal-v1/adoption-next.md先对账Seed-Prover/形式数学既有材料，再固定关键报告与证明/预算协议真实阅读；其余Seed/全家族17方向/Datawhale及全书终验继续。大chunk留性能门；colaformal浏览器与4223预览已关，0新模型/权重/安装/GPU/代理/试听/云费。私有备份，未公开/complete。


> **最新续作定位（Cola两候选与独立包）**：2026-10-26，Goal active，父ac6a4525。一模型/一原文完整候选16节12答案与Lab52标准库伴随包局部检查完成。正式381正文+7导航不变，不新增阅读信用。详reading/cola-companion-v1.md与cola-companion-acceptance-v1.json。

> **实际检查**：7测试方法、625概率组合、1800预算/EOS/patch轨迹、125mask/20000格、19坏参数/8评分条件通过；复用11组49解析核对。18严格公式/4正文互链；12成员包项目外6产物同字节，5变体及中文CRLF输入通过，10种重算摘要后的语义篡改拒绝。旧718实验文件、388正式页及293来源保持，0神经调用。

> **直接下一与边界**：按cola-companion-v1/adoption-next.md接两个交互、两正式页、独立包下载与站点局部验收；不重复原文/源码阅读、不混同解析与模型成绩。其余Seed/全家族17方向/Datawhale及最终公开验收继续。0权重/安装/GPU/新代理/听核/云费，无新预览；私有备份，未公开/complete。


> **最新续作定位（Cola公开实现与评测）**：2026-10-26，Goal active，父5a8f19f4。固定源码24文件与HF3配置已读，39条观察；论文全文沿用上一批不重计。正式381正文+7导航不变。详reading/cola-code-v1.md与cola-code-acceptance-v1.json。

> **实际检查**：293源/派生摘要；48NA/1596格、24双副本/5040格、2520flex闭包格，27固定输出流程、8模板/7采样、64+8评分fixture通过。9800参数随机VAE的6编码/4解码共20block前向核因果/缓存；0预训Cola调用。6968条公开既有输出复算26.64615%=26.65，OBQA500/Story468，其余各1000；原始快照不改。

> **直接下一与边界**：按cola-code-v1/adoption-next.md制作完整候选、Lab52独立伴随包及正式整合；预算/EOS/评分/文档差异、内部配方未知保留。未跑DiT神经或FlexGPU/完整训练；einops只缓存官方小wheel，未改venv，0权重/GPU/云费/新代理/听核。旧718实验文件与五批来源保持。继续其余Seed/全家族17方向/Datawhale及最终公开验收；私有备份，未公开/complete。


> **最新续作定位（Cola全文与理论核读）**：2026-10-26，Goal active，父aef01f14。99页文本、52原页/31图10表、6局部图及仓库中英README/许可/包配置已读，113条观察，新增1篇去重全文。正式381正文+7导航不变。详reading/cola-primary-v1.md与cola-primary-acceptance-v1.json。

> **实际检查**：215源/派生摘要，11组原创解析检查/49数值核对通过；覆盖CNF符号、ELBO/条件估计、联合最小值、logloss率失真、异质shift与时间换元。原文理论条件、评测模板/评分、图表与多模态描述错配已记录；旧三Lab643文件、Lab34伴随26、Lab52旧38与Stable11及四批源记录保持。0神经运行。

> **直接下一与边界**：按cola-primary-v1/adoption-next.md核固定提交的架构/配置/评分/推理及必要训练入口，再教学候选、Lab52独立包和正式整合。公开实现尚未读，不能从目录记代码审查；CPU至多GPU设计齐，默认无云费用。继续其余Seed/全家族17方向/Datawhale及最终公开验收。无新代理/听核/预览；私有备份，未公开/complete。


> **最新续作定位（Stable-DiffCoder正式组）**：2026-10-26，Goal active，父6c9ed902。一原文正式页/模型专题增量、两交互与Lab52独立包完成局部验收。正式381正文+7导航（180课程/54模型/76原文/70实验/1资源），不增加全文信用。详reading/stable-diffcoder-formal-v1.md与stable-diffcoder-formal-acceptance-v1.json。

> **实际检查**：436测试、9严格公式/11正文链接、16明暗22px布局、12答案、3搜索、2收藏/进度/互链、1复制/1下载通过。45概率条件/4140布局，27缓存轨迹/275事件、12交互逐步状态；8成员包项目外4输出同字节。旧38实验文件及209来源摘要保持。所有新实验为解析/符号流程，0神经模型。

> **直接下一与边界**：Cola v1已读p1–4提取文本，原页未核，见reading/cola-initial-v1.md；先看p4原式再从p5继续，不重复计算全文信用。再其余Seed/全家族17方向/Datawhale逐篇与最终公开验收。大chunk留最终性能门；stableblock浏览器与4222预览已关；0权重/安装/GPU/代理/新听核/云费。私有备份，未公开/complete。


> **最新续作定位（Stable-DiffCoder原文与公开推理）**：2026-10-26，Goal active，父ef1c3987。报告v2全22页文本、15页原图/4图9表已读，仓库PDF去重；两代HF实现/配置与必要库路径已核。39条观察、1篇去重全文，正式380正文+7导航不变。详reading/stable-diffcoder-primary-v1.md与stable-diffcoder-primary-acceptance-v1.json。

> **实际检查**：209源/派生摘要；10有限分布/5积分/121可见格、27普通+3阈值+1EOS流程与9边界，均为固定logits/缓存替身的CPU检查，0神经模型。四格clip后仍有81/640空块、兜底后才为0；评测退步项、旧代码缺陷、新代码边界与p13最高语言数更正保留。旧三Lab643/伴随26文件及320/163/207源记录保持。

> **直接下一与边界**：按stable-diffcoder-primary-v1/adoption-next.md的八节/六答案/CPU至多GPU完整设计做教学增量与伴随包，再读已缓存但未读的Cola99页；其后继续Seed其余分支/全家族17方向/Datawhale逐篇及最终公开验收。完整训练不强制；0权重/安装/GPU/代理/新听核/云费。无预览，私有备份，未公开/complete。


> **最新续作定位（Seed代码三正式页）**：2026-10-26，Goal active，父4f047011。models/seed-code、papers/seed-coder与seed-diffusion及三原创交互/独立包下载完成局部验收。正式380正文+7导航（180课程/54模型/75原文/70实验/1资源），不增加阅读信用。详reading/seed-code-formal-v1.md与seed-code-formal-acceptance-v1.json。

> **实际检查**：432测试、6严格公式/16正文链接、24种22px明暗布局、18答案、6搜索、3收藏/进度/互链、2复制/1下载通过。四策略16分区结果、门槛/FIM/编辑/成本边界与三重载已核；13成员ZIP字节复用，浏览器/HTTP下载一致。旧伴随26文件、三Lab643文件、207源记录保持。

> **直接下一与边界**：按seed-code-formal-v1/adoption-next.md接已锁Stable-DiffCoder/Cola-DLM原文与采用增量，再其余Seed/全家族17方向/Datawhale逐篇及最终公开验收。不强制完整训练，未知扩散实现/来源差异保持；大chunk留全书性能门。浏览器seedcode与4221预览已关，0新全文/Datawhale/模型/安装/GPU/代理/听核/云费；私有备份，未公开/complete。


> **最新续作定位（Seed代码候选与独立包）**：2026-10-26，Goal active，父b377ad5b。一模型/两原文完整候选24节18答案、Lab34独立704程序/88语义组/四策略伴随包已完成局部核验，正式377正文+7导航保持。详reading/seed-code-companion-v1.md与seed-code-companion-acceptance-v1.json。

> **实际检查**：5测试方法、704逐条独立评分、6严格公式/13候选链接/5包内链接；13成员包外12摘要与7输出同字节，8篡改重算摘要后仍拒绝，拒绝覆盖。风格筛选88/176正确覆盖88组，抽样93/176覆盖62组，均解析对照；当前reference-v2。旧207源与三Lab643文件保持。

> **直接下一与边界**：按seed-code-companion-v1/adoption-next.md接三正式页、共享交互和下载/站点验收，再代码余支及Seed其余分支/全家族17方向/Datawhale逐篇与最终公开验收。训练/多GPU仍完整设计，不强制大训练；0新全文/Datawhale/模型/权重/安装/API/GPU/代理/听核/云费。无预览；私有备份，未公开/complete。


> **最新续作定位（Seed代码原文与采用边界）**：2026-10-26，Goal active，父4ae33647。Coder v2全46页/26原图、Diffusion v1全11页/6原图已读，仓库PDF去重；两发布文正文、四HF配置与必要CRUX定义已核。77条观察、2篇去重全文，正式377正文+7导航不变。详reading/seed-code-primary-v1.md与seed-code-primary-acceptance-v1.json。

> **实际检查**：207源/派生摘要；十组机制含506字符切分、961距离对、80精确mask转移与当前6模板成功/8预期拒绝。公开32层/8250462208参数与索引一致，报告36层差异保留；CRUX定义/汇总/3.8百分点及未公开扩散实现不补编。旧三Lab643文件及320/163源记录保持。

> **直接下一与边界**：按seed-code-primary-v1/adoption-next.md做一模型/两原文候选、复用Lab34/52的原创伴随包及正式整合，再代码余支与其余Seed/全家族17方向/Datawhale逐篇和最终公开验收。实验设计含CPU至多GPU，不强制大训练；0模型/权重/安装/API/GPU/代理/新听核/云费。私有备份，未公开/complete。


> **最新续作定位（Seed2.x两正式专题）**：2026-10-26，Goal active，父cae2de5b。models/seed-2x-agents与papers/seed-2x-evidence、两原创交互和Lab124独立计分伴随包完成局部验收。正式377正文+7导航（180课程/53模型/73原文/70实验/1资源），不增加论文阅读信用。详reading/seed-2x-formal-v1.md与seed-2x-formal-acceptance-v1.json。

> **实际检查**：426测试、21严格公式/12本地链接、16种明暗22px正文布局、12答案、4搜索、2收藏/进度/互链、1复制/1下载通过。标准库伴随包512安排/12坏输入/7阈值、7成员6摘要项目外运行一致且拒绝覆盖；0模型训练。旧Lab124的27文件及Lab159/158/157的643文件保持。

> **直接下一与边界**：按seed-2x-formal-v1/adoption-next.md接Seed-Coder/Seed Diffusion原文与采用路径，再其余Seed分支/全家族17方向/Datawhale逐篇和最终公开验收。未知训练配方/微型附件/完整外部代码与专业结论不因正式化而变成已验证。大chunk留全书性能门；专用浏览器与4220预览已关。0新全文/Datawhale/安装/GPU/代理/听核/云费；私有备份，未公开/complete。


> **最新续作定位（Seed2.1阅读与指标核查）**：2026-10-26，Goal active，父c889cafb。2.1模型卡73页正文/附录、52页原图（38图11表）及1局部裁切已读；Workspace/ProgramBench/ClawEval仅指标选读。78条观察见reading/seed-21-primary-v1.md与seed-21-primary-acceptance-v1.json；正式375正文+7导航不变。

> **实际检查**：155复用+8新缓存共163摘要核验；6原创反例/512三题三次二元安排与源算术通过。ProgramBench前两项是百分比，Workspace的@是评分项门槛，ClawEval三次皆过与至少一次分开。源图表/GUI比例/验证精度/Err:502差异保留；旧三Lab643文件、45源97派生与上批320摘要保持。

> **直接下一与边界**：按seed-21-primary-v1/adoption-next.md写2.x模型/原始资料两篇完整候选与复用实验伴随材料，再正式页、其余Seed分支/全家族17方向/Datawhale逐篇和最终公开验收。不再从2.1第一页重读；微型附件/全代码/专业结论/视频未全核，0新论文全文/Datawhale/模型/训练/安装/GPU/代理/听核/云费。私有备份，未公开/complete。



> **最新续作定位（Seed2.0阅读检查点）**：2026-10-26，Goal active，父b6f20e8f。2.0模型卡78页正文/附录、54页原图（19图20表）已读；两代发布文正文/落地页文字已读。2.1卡73页仍未读。详reading/seed-2x-primary-v1.md与seed-2x-primary-acceptance-v1.json；正式375正文+7导航不变。

> **实际检查**：95条逐项观察，6主源/314派生共320摘要核验；两PDF与旧缓存同版。3原创确定性反例和源算术完成，图文/进制/计分差异照实保留。旧Lab159/158/157共128/287/228文件及45旧源/97派生保持；0新模型或上游案例执行。

> **直接下一与边界**：按seed-2x-primary-v1/adoption-next.md从2.1第一页继续，再2.x教学候选/必要原创设计、其余Seed分支与全家族17方向/Datawhale逐篇和最终公开验收。图11细代码未逐行核、视频未播、专业案例未认证、Lean未核；0新论文全文/Datawhale/安装/GPU/代理/听核/云费。私有备份，未公开/complete。

> **最新续作定位（Seed1.6／1.8三正式页）**：2026-10-26，Goal active，父72009513。models/seed-adaptive、papers/seed-adaptive、labs/belief-query及三原创交互/7资源完成本地核验。正式375正文+7导航（180课程/52模型/72原文带读/70实验/1资源）；不新增论文阅读信用。详reading/seed-adaptive-formal-v1.md与seed-adaptive-formal-acceptance-v1.json。

> **实际检查**：422测试、25严格公式/15本地链接、24种明暗22px布局、18答案、6搜索、3收藏/进度/互链、1复制/1下载；112截图实际看20。24解析条件逐项核对，三盒子84672状态核验。127成员原包字节复用并核126摘要，复用上批35重建及80原/80改ID包外证据；0新神经。

> **直接下一与边界**：按seed-adaptive-formal-v1/adoption-next.md实际读Seed2.0/2.1（78/73页仍仅缓存），再余下Seed分支/全家族17方向/Datawhale逐篇与最终公开验收。Lab159/158/157及旧源/候选/设计/依赖保持，五旧页仅加7related。神经/持久恢复/多GPU仍设计；大chunk留全书性能门。浏览器seedadaptive与4219预览已关，0新全文/Datawhale/权重/安装/模型API/GPU/代理/听核/云费；私有备份，未公开/complete。


> **最新续作定位（Lab159信息查询参照）**：2026-10-26，Goal active，父e47ffcbd。原创5632题/80诊断子集/24对干预、64编号动作/两预算/环境与独立评分及四解析策略已实现。详Lab159 README/CONTRACT/TRAINING_DESIGN、reading/belief-query-data-v1.md与belief-query-data-acceptance-v1.json；正式372正文+7导航不变。

> **实际检查**：19测试（3600状态/81预算组合）、5632全量参照及四类各5632负对照、24条件1920诊断响应通过。猜测真值40/80但有依据10/80；minimax查询0/1/2/3/6为20/38/56/72/80。127成员2241147B包外126摘要/35数据重建、80原ID和80改ID响应/评分一致；均解析脚本，0神经调用。

> **直接下一与边界**：按belief-query-data-v1/adoption-next.md直接做Seed1.6/1.8模型/原文/实验三正式页与交互下载/本地验收，再2.0/2.1（仍未读）、其余家族/分支/17方向/Datawhale逐篇与最终公开验收。完整神经/持久恢复/CPU至多GPU仅设计，遵从PROJECT不加全量训练门槛；静态改ID不冒称中断恢复。旧Lab158/157、源/候选/设计/正式页保持，0新增全文/Datawhale/权重/安装/API/GPU/代理/听核/云费。私有备份，未公开/complete。


> **最新续作定位（Seed1.6／1.8资料与候选）**：2026-10-26，Goal active，父22fb6b6a。1.6技术文中英/13张不同图、1.8模型卡48页文字/23页原图及发布文正文已核；LCB Pro仅指标选段。两篇八节六答案候选、信息查询八节实验设计与数学参照落盘，正式372正文+7导航不变。详reading/seed-modern-primary-v1.md及seed-modern-primary-acceptance-v1.json。

> **实际检查**：当前checks-v2的20组检查通过，84672状态/392000世界判定及独立查询树一致、4455条五预算参照轨迹、十类坏输入；10严格公式/7本地链接/1原文锚点通过。45源文件记录+97派生锁、63阅读观察。PDF提取两次失败、汇总状态遗漏及首版Claude列名误抄均保留修订，不把脚本轨迹当模型成绩。

> **直接下一与边界**：按seed-modern-primary-v1/adoption-next.md做有界标准库Lab159数据/动作合同/独立评分/包外，再三正式页；神经/CPU至多GPU完整设计保留，按PROJECT不强制每个家族跑全量训练。2.0/2.1仍未读，再其余分支/全家族17方向/Datawhale逐篇与最终公开验收。旧Lab158/157、125源锁和正式页保持；本批0神经/权重/安装/API/GPU/代理/听核/云费。私有备份，未公开/complete。


> **最新续作定位（Seed-OSS三正式页）**：2026-10-26，Goal active，父07cc8210。models/seed-oss、papers/seed-oss、labs/two-counter及三交互/8下载资源完成本地核验；正式372正文+7导航（180课程/51模型/71原文带读/69实验/1资源）。第二篇是原始资料带读，不新增论文信用。详reading/seed-oss-formal-v1.md与seed-oss-formal-acceptance-v1.json。

> **实际检查**：417测试、19严格公式/20本地链接、24种明暗22px布局、18答案、6搜索、3收藏/进度/互链、1复制/4下载；64截图实际看19。74成员源码包项目外73摘要、24数据重建、41计划锁/解析8/8通过，三个专用包字节同。首构建因JSONL链接被当页面而失败，改为源码包内路径后build-v2通过，保留失败日志。

> **直接下一与边界**：按seed-oss-formal-v1/adoption-next.md接Seed1.6/1.8/2.0/2.1现代卡与其余分支，再全书完整范围。1.8/2.0/2.1仍只是缓存，需实际正文/图表阅读。Lab158全部287文件、Lab157全部228文件、125源记录与候选/设计/依赖保持；五旧页仅加7related。真实模型13条件仍0/16，三seed/GPU仍设计；本轮0新神经/训练/全文论文/Datawhale/上游权重/安装/API/GPU/代理/听核/云费。大chunk留整书性能门；浏览器seedossformal与4218预览已关。仅私有备份，未公开/complete。


> **最新续作定位（Lab158计划/报告与真实队列）**：2026-10-26，Goal active，父cbceeca3。三seed11命令完整计划、240注册请求分项/配对报告、真实贪心前缀队列/终止恢复与包外迁移完成。详Lab158 RUN_GUIDE/AMENDMENTS_03、reading/two-counter-run-v1.md及two-counter-run-acceptance-v1.json；正式369正文+7导航不变。

> **实际检查**：13测试、18状态/来源/迁移/锁拒绝；六请求528生成/3强制/2预填，连续/7事务续跑/worker259→86终止恢复事件同，概率最大差2.384e-7。保留孤立响应，分段/终止重算26/146位置，另1未提交生成实证。14成员117972B包外272事务部分队列原/改ID恢复及复开0计算通过。32新干预均失败，成对完整0/16，语义变化null。

> **直接下一与边界**：按two-counter-run-v1/adoption-next.md正式制作Seed-OSS模型/原始资料带读/Lab158三页及交互/下载/站点验收，再现代卡与其余分支和全书。完整7072请求/seed仅计划，三seed未跑/均值null；诊断报告208旧+32新，额外384干预条件未跑。本轮6431前向/生成（含1未提交）、7934输入位置、248重算，0反向/更新。178旧Lab158文件/旧Lab157/候选/设计/源锁保持，2说明有快照。无新论文/Datawhale信用/上游权重/安装/API/GPU/代理/听核/云费；私有备份，未公开/complete。


> **最新续作定位（Lab158神经核心与恢复）**：2026-10-26，Goal active，父afa07760。原创25312参数decoder、四条件SFT配对、CPU诊断/恢复、13条件真实生成与输入专用包完成；详Lab158 NEURAL_GUIDE/AMENDMENTS_02、reading/two-counter-core-v1.md及two-counter-core-acceptance-v1.json。正式369正文+7导航不变。

> **实际检查**：17机制、16坏checkpoint拒绝；连续12与新进程5+7的137张量/961普通叶及四验证文件同，完成复开0新计算。验证0/8、13条件均0/16；19559生成logprob全重算最大误差2.384e-7。12成员112352B包项目外416输入原/改ID及CLI16条同、16篡改条件拒绝。两对照24更新/96反向，机制另7反向含1纯张量；单模型最长12步。

> **直接下一与边界**：按two-counter-core-v1/adoption-next.md补完整运行计划/分项与配对报告、真实可恢复输出队列/终止恢复/包外，再Seed-OSS三正式页。训练预算U/0/64，16/32未见；三seed2000步/GPU/DDP未跑。101旧Lab158文件保持、README有快照；旧Lab157/候选/设计/源锁保持。0新论文/Datawhale信用/上游权重/安装/API/GPU/代理/听核/云费，全部家族/17方向/逐篇与最终公开验收继续；私有备份，未公开/complete。


> **最新续作定位（Lab158双计数器数据与预算事件）**：2026-10-26，Goal active，父12277238。原创2816题/40诊断子集、16对干预、38-token协议、独立100状态评分与预算控制已实现。当前data-v1、references/controls/fixtures-v2、评分包v2，正式369正文+7导航不变。详reading/two-counter-data-v1.md与two-counter-data-acceptance-v1.json。

> **实际检查**：29测试（600单步/21600三操作）、2816直接/轨迹正对照、四类各2816负对照和24文件重建通过。输入/目标最长40/103；13条件208脚本响应6587token、82强制/32预填，0神经调用。6成员7666B评分包项目外26正对照同、另16篡改policy拒绝。首版policy未绑定缺口与8旧源码/全部v1保留，已修为调用方expected_policy。

> **直接下一与边界**：按two-counter-data-v1/adoption-next.md锁训练预算分布与足够联合上下文，实现小decoder/SFT诊断12与5+7恢复、真实输出/报告/队列/神经包，再Seed-OSS三正式页。F脚本知道真值，不冒充能力收益；H0/16/32/64仅脚本0/0/2/12（分母16）。旧Lab157/候选/设计/源锁保持，0新论文/Datawhale信用/权重/安装/API/GPU/代理/听核/云费；全部家族/17方向/逐篇与最终公开验收继续，私有备份，未公开/complete。


> **最新续作定位（Seed-OSS原始资料与候选）**：2026-10-26，Goal active，父ac880faf。固定README余段、模型卡/许可/推理例程、三HF配置模板及Transformers采用路径已读；45源锁含43新缓存。两篇八节六答案候选与双计数器八节实验设计完成，正式369正文+7导航不变。详reading/seed-oss-primary-v1.md/jsonl与seed-oss-primary-acceptance-v1.json。

> **实际检查**：43机制检查、11严格公式/9本地链接通过。36B仅meta形状：36151104512参数/771名称与索引一致、0大模型计算。26976参数随机小结构实际13CPU前向/63输入位置/8生成token/1反向/0更新；缓存误差3.725e-8。19预算输入含异常、0预填/标签/贪心与工具首项边界已核；生成配置警告保留。

> **直接下一与边界**：按seed-oss-primary-v1/adoption-next.md实现Lab158独立数据/评分/逐token计数、小神经恢复与包外，再Seed-OSS三正式页/交互/本地验收；随后现代卡与其余11分支、全部家族/17方向/Datawhale逐篇及最终公开验收。当前Lab158未创建；旧Lab157/正式页/依赖与旧源锁保持，0新论文/Datawhale信用/上游权重/安装/API/GPU/代理/听核/云费。会话终态，无预览；仅私有备份，未公开/complete。


> **最新续作定位（Seed早期推理三正式页完成）**：2026-10-26，Goal active，父8db965ba。models/seed-thinking、papers/seed-thinking、labs/warehouse-route及三交互/14下载资源完成本地验收。正式369正文+7导航（180课程/50模型/70带读/68实验/1资源）。详reading/seed-formal-v1.md与seed-formal-acceptance-v1.json。

> **实际检查**：409测试、1构建、38严格公式/28本地链接、24种明暗22px布局、18答案、6搜索、3收藏/进度恢复/互链、1复制/4下载通过。48截图实际看15；宽表与长公式可有界横向滚动，键盘核通过。122成员源码包项目外121摘要/21数据重建/计划锁/解析8/8通过，原3专用包字节同。0新神经调用/反向/更新。

> **直接下一与边界**：按seed-formal-v1/adoption-next.md接Seed-OSS README余段/固定配置模板和预算代码，再1.6/1.8/2.x及其余11分支、全部家族/17方向/Datawhale逐篇与最终公开验收。旧Lab228文件/2候选/设计/源锁保持，5旧主线仅加7related；三神经0/16、队列0/8、分组0/64和漏检9正例照实。大chunk留整书性能门；Chrome会话与4217预览已关。0新全文/Datawhale/权重/安装/API/GPU/代理/听核/云费；私有备份，未公开/complete。


> **最新续作定位（Lab157计划/报告与版本队列）**：2026-10-26，Goal active，父cb3012bb。21配置147命令计划、固定分母报告、3虚拟调度案例、真实0/2/4版本前缀队列与有限分组采样完成。详Lab157 QUEUE_GUIDE/AMENDMENTS_03、reading/warehouse-route-queue-v1.md及warehouse-route-queue-acceptance-v1.json。

> **实际检查**：11控制、10状态/来源拒绝；连续/7事件续跑/实际worker259→86终止后恢复全状态同，完成复开0加载/推理。56生成token含8旧前缀重采，保留48，评分0/8；逐token概率重算误差0、3条最终建议混用2/4。15成员包外移动部分队列/改ID/独立评分/跨进程锁通过。64真实分组输出296token，严格0/64/0保留组，漏检9正例/7保留组，0该条件优化更新。

> **直接下一与边界**：按warehouse-route-queue-v1/adoption-next.md直接制作Seed家族/Thinking带读/Lab157三正式页与交互、下载和站点验收，再Seed其余分支及全书。完整CPU0seed完成、均值null，GPU/DDP为设计；新快照额外4actor/6critic更新、40反向，队列全部尝试含包外/未提交累计400token，概率审计另56次。首轮控制文件读失败保留、不冒称强制终止，修复后通过。158旧Lab文件仅两说明更新有快照；正式366+7与源锁保持，0新全文/Datawhale/上游权重/安装/API/GPU/代理/听核/云费；私有备份，未公开/complete。


> **最新续作定位（Lab157神经核心与恢复）**：2026-10-26，Goal active，父b3c03373。actor261003/critic260353参数、SFT/完整奖励PPO/漏检奖励PPO、CPU断点恢复与项目外推理已实现。见Lab157 NEURAL_GUIDE/AMENDMENTS_02、reading/warehouse-route-core-v1.md及warehouse-route-core-acceptance-v1.json。

> **实际检查**：12机制、4原子写故障注入、12坏checkpoint拒绝通过；三组连续12与5+7全状态同（353/633/633张量叶），PPO步5保留第三批第一遍；3组完成复开0新推理/更新。12成员包三模型各16题原ID/改ID输出同，包外评分同。三组验证0/8、测试/OOD0/16；漏检组32实际采样含warmup有2错误正例，不声称学会利用漏洞或能力收益。

> **直接下一与边界**：按warehouse-route-core-v1/adoption-next.md补完整计划/报告、事件模拟、实际版本续生成队列与组过滤成本，再Seed两候选和实验正式整合。完整CPU三seed21配置/GPU/DDP仍设计。旧数据/源锁/正式366+7保持。两次WinError32/5失败与完整临时状态保留，有限重试后core-v3通过；训练累计含重试302优化器更新/1208反向，另机制7反向（含1纯张量）/1critic更新。0新全文/Datawhale/上游权重/安装/API/GPU/代理/听核/云费；全书范围继续，私有备份，未公开/complete。


> **最新续作定位（Seed方法采用与Lab157数据层）**：2026-10-26，Goal active，父8ba0552d。VAPO v3全部13页文字、6页原图（2图/1表）已核；复用DAPO旧103源/21产物并扩读一个历史verl文件选段。Lab157原创2816题、诊断40题子集、环境/独立评分、精确规划/均匀策略DP已落盘。详reading/seed-rl-adoption-v1.md/jsonl与seed-rl-adoption-acceptance-v1.json。

> **实际检查**：11测试方法（含19608序列与16807定长枚举）、25方法算术；2816条参考/最短长度独立核对通过，同构族无跨划分重复。全部目标直报攻击在漏检奖励得1/严格评分得0；解析规划2816/2816不是模型成绩。6成员评分包项目外8题原ID/改ID完整结果一致，21数据文件重新生成逐字一致。0神经前向/反向/更新。

> **直接下一与边界**：按seed-rl-adoption-v1/adoption-next.md锁输入与神经配置、SFT/PPO小规模真实采样及12与5+7恢复、队列/包外，再Seed两候选和Lab157正式整合。原43源锁/两候选/设计/旧Lab与正式366+7保持；完整CPU三seed/多GPU仍设计。portable-v1误找LICENSE失败已保留并修正为LICENSE.md，v2通过。0新Datawhale信用/权重/安装/API/GPU/代理/听核/云费；其余Seed分支、全部家族/17方向/逐篇与最终公开验收继续，私有备份，未公开/complete。


> **最新续作定位（Seed入口与早期推理研究）**：2026-10-26，Goal active，父bfecee0a。Seed1.5-Thinking v3全部19页文字、9页原图（2图/8表）已核；仓库PDF另看第16页并做版本映射，不重复全文信用。两篇八节六答案候选及原创仓库取件路线八节实验设计已落盘，尚未正式整合。详reading/seed-intake-v1.md/jsonl与seed-intake-acceptance-v1.json。

> **实际检查**：42项裁剪/GAE/token分母/二元采样/整数递推与评测算术通过，30严格公式、9本地链接通过；0神经前向/反向/更新。43快照/派生文件核SHA，固定两个仓库；现代三模型卡仅缓存未读，1.6/1.8落地页仅导航壳。既有6记录/正文对账：BAGEL只曾发现、Seedream为他家对照图，0新增Datawhale信用；全文新增仅1篇。人评8%与图2标签各合97%、456特选难例/多响应预算、150B限步消融与SRS未知保留。

> **直接下一与边界**：按seed-intake-v1/adoption-next.md先对账并核实际采用的VAPO/DAPO/优势和系统定义/代码，再Lab157独立评分/精确基线/神经诊断恢复/包与正式整合；不用全框架审计替代教学。随后按11分支family-queue接Seed-OSS、1.6/1.8/2.x、代码/证明及多模态。正式366+7不变，旧正文/Lab/依赖未改。GitHub连接器凭据错误用现有CLI，web超时/体积限制用同一官方URL下载解决；无权重/安装/API/GPU/代理/试听/云费。其余家族/17方向/Datawhale逐篇/最终公开验收继续，私有备份，未公开/complete。


> **最新续作定位（混元翻译/Lab156五正式页完成）**：2026-10-26，Goal active，父c222d26b。翻译家族专题、Hunyuan-MT/HY-MT1.5/Hy-MT2带读、预约通知实验页与三交互/18下载资源完成本地验收。正式366正文+7导航（180课程/49模型/69带读/67实验/1资源）。详reading/hunyuan-mt-formal-v1.md与hunyuan-mt-formal-acceptance-v1.json。

> **实际检查**：402测试、1构建、40种22px明暗布局、30答案/7公式/60本地链接、6搜索、5收藏/进度恢复/互链、2复制/3下载通过。355成员源码数据包项目外354文件摘要、三计划源码/数据一致，标准库对照评分6/8；原25成员PTQ包与评分包字节不变。合同/KL/packed均为明确教学算例，0新神经调用/反向/更新。下载HTTP18资源摘要一致；完整CPU三seed/GPU仍设计，六条件0/16不作无损或能力收益结论。

> **直接下一与边界**：按hunyuan-mt-formal-v1/adoption-next.md转Seed既有阅读对账与官方历史/现代关键分支，再其余必需家族、专用模型、17方向、Datawhale逐篇/Notebook/练习/去重与最终公开验收。原Lab757文件、266源锁、4候选/原协议、5旧正文保持；只增加9条related连接。首轮包校验脚本误读summary层级，原评分成功，失败已保留修正；大chunk提示留整书性能门。浏览器与4216预览已关闭，包外目录与下载保留。0新全文/Datawhale信用/上游权重/安装/模型API/GPU/代理/云费/听核。私有备份，未公开/complete。


> **最新续作定位（Lab156 PTQ与F/PTQ恢复队列）**：2026-10-26，Goal active，父fabce9d0。SFT/F真实int4/int8打包、独立回读、训练子集校准、六后端队列/报告及项目外恢复已完成；见PTQ_GUIDE/AMENDMENTS_05、reading/reservation-translation-ptq-v1.md和reservation-translation-ptq-acceptance-v1.json。

> **实际检查**：31格式、42队列/评价、8报告路由检查通过；25成员包外六后端各16条逐字一致，完成复开0推理。训练前8条校准，两模型int4选0.99、int8选1.0；SFT/F int4包632913/767296字节，回读仍FP32。六条件全0/16，原始输出变化12/4/11/3条，不作无损或加速结论。实际校准112+生成288=400模型输入行，0反向/更新；计时为单次整个驱动/进程观测。

> **直接下一与边界**：按reservation-translation-ptq-v1/adoption-next.md进入翻译专题、三篇带读、Lab156共5正式页及合同/KL/packed开销交互与站点验收，不继续无边界扩张实验审计。完整CPU三seed/GPU为设计，PTQ计划90命令/训练前64条未执行；用户只要求完整实验设计，不强制采购GPU或跑完整训练。504个旧Lab156文件保持，5修改有原样快照；266源锁/4263个Lab155文件/4候选/设计保持。正式361+7未变，新增4份一手API片段，0全文/Datawhale信用/上游权重/安装/模型API/GPU/代理/云费/听核/浏览器。全家族17方向/逐篇/最终公开验收继续；私有备份，未公开/complete。


> **最新续作定位（Lab156四候选融合核心）**：2026-10-25，Goal active，父929e6add。四个冻结提供者、合同规则选择、独立F模型、CPU诊断恢复/项目外全链路及F三seed计划已实现。见FUSION_GUIDE/AMENDMENTS_04、reading/reservation-translation-fusion-v1.md和reservation-translation-fusion-acceptance-v1.json。

> **实际检查**：19机制/11审计计划通过；F12与5+7全状态同，342张量叶，24重复更新/48反向。共同初始化同SFT，额外237568位置参数，总1247232；输入最长531/536、上限2048，词表不扩。四比较均0/16、验证0/8，不声称收益；删否定扰动0/40、改数字1/40实际改变。20成员包外新生成64提供者行、16候选/F响应一致，复开0新生成、改ID另16F内容同。

> **直接下一与边界**：按reservation-translation-fusion-v1/adoption-next.md做教学PTQ真实打包/回读/开销与误差，并将F/PTQ推理接可恢复队列，再四候选/实验正式页和交互。F完整计划v2锁源码/数据，3seed各1000步、33命令未执行；F批量推理仍一次性，PTQ未实现。旧Lab315文件保持/2说明有快照，262源锁/4263个Lab155文件/4候选/设计保持；候选生产原源码映射留证。正式361+7不变，0新外部源/全文/Datawhale信用/上游权重/安装/模型API/GPU/代理/云费/听核/浏览器。全家族17方向/逐篇/最终公开验收继续，私有备份，未公开/complete。


> **最新续作定位（Lab156完整运行层与队列）**：2026-10-25，Goal active，父e6c4ba3e。分块验证、CPU完整预算计划、可恢复输入队列、方向/合同/OOD/成对与三seed报告已实现。见RUN_GUIDE/AMENDMENTS_03、reading/reservation-translation-run-v1.md和reservation-translation-run-acceptance-v1.json。

> **实际检查**：15验证计划/17报告/18队列检查通过；新SFT/Don6步与2+4全状态同，各343张量叶，24重复更新/48反向。队列真实强制终止恢复、游标/篡改/重入/编码失败分母通过；11成员包外一批→复制目录→续跑→完成复开，16行同字节，复开0加载/推理。测试8+条件OOD8为0/16，干预0/16对；缺seed29/43，均值null。首轮过早复开被锁拒绝留证，未提交中断计算未知不补编。

> **直接下一与边界**：按reservation-translation-run-v1/adoption-next.md实现F源文+4候选融合、教学PTQ/实际packed开销，再四候选/实验正式页与交互验收。CPU计划teacher2000、SFT/Doff/Don1000、三seed、global32/micro2/eval8/rollout127，仅计划未执行；F/GPU/DDP未实现。旧Lab156有155文件保持、4文件有快照；260旧源+2新部分锁文档/4263个Lab155文件/4候选/设计保持。正式361+7不变。0论文全文/新Datawhale信用/上游权重/安装/模型API/GPU/代理/云费/听核/浏览器。全家族17方向/逐篇/最终公开验收继续，私有备份，未公开/complete。


> **最新续作定位（Lab156神经核心与恢复）**：2026-10-25，Goal active，父331c5e76。teacher7540736/student1009664参数，SFT/教师前缀Doff/学生前缀Don与CPU训练恢复、输入专用包已完成。详reading/reservation-translation-core-v1.md、NEURAL_GUIDE/AMENDMENTS_02及reservation-translation-core-acceptance-v1.json。

> **实际检查**：29机制/11坏checkpoint与弱教师门槛拒绝通过；四组12与新进程5+7全部状态同，teacher643/三student各343张量叶，三学生初始化同。96重复诊断更新/192神经反向，最长仍12；四组验证均0/8，教师90%前提未满足。13成员包外四模型16输入及改ID内容一致，共192实际输入行；四组测试8+条件OOD8均0/16，不冒称能力或完整测试。

> **直接下一与边界**：按reservation-translation-core-v1/adoption-next.md做分块验证/完整预算、可恢复全输入队列/分项与配对汇总、F四候选融合、教学PTQ和成本，再四候选及实验页正式整合。旧Lab156有82文件保持、README有快照，257旧源+3新选段源/4263个Lab155文件/4候选/设计保持。首轮step0接口失败0更新、详细前向未落盘，不补编。完整训练/三seed/GPU/DDP/融合/量化未完成；正式361+7不变。0论文全文/新Datawhale信用/上游权重/安装/API/GPU/代理/费用/听核/浏览器。全家族17方向/逐篇/最终公开验收继续，私有备份，未公开/complete。


> **最新续作定位（Lab156预约通知数据与独立评分）**：2026-10-25，Goal active，父05914484。原创data-v2完整5632条、诊断40条，prepared-v2词表/输入处理、独立语义与结构评分、16对数字/编号干预和项目外评分包已完成。详reading/reservation-translation-data-v1.md及reservation-translation-data-acceptance-v1.json。

> **实际检查**：65项数据评分检查、3072解析往返、5632参考正对照/16类负对照，12项输入检查和已知片段逐字往返；干预32正/16旧译文负例通过。9成员包外8行完整结果一致，准备入口4文件一致。均为生成/评分对照，0模型前向/反向/更新。完整OOD未知输入/目标片段2004/928，诊断词表亦有UNK，未声称模型质量。

> **直接下一与边界**：按reservation-translation-data-v1/adoption-next.md继续teacher/student、SFT/蒸馏/融合、12步与5+7恢复及包外推理，再四翻译候选正式整合。基本输入上限修为192/目标128，融合须另测。正式361+7、旧257源锁/4263个Lab155文件/4候选/设计/依赖保持。v1语法/空白与tuple-list比对失败留证，当前v2通过。0新阅读信用/权重/安装/API/GPU/代理/费用/听核/浏览器；全家族17方向/Datawhale/最终公开验收继续，私有备份，未公开/complete。


> **最新续作定位（混元翻译代码采用与评分合同）**：2026-10-25，Goal active，父d1ac704e。55新缓存/40全文文件11部分1仅数据结构扫描3身份；无新论文/Datawhale信用。三HF配置/模板与固定评测/SFT入口已采用，详reading/hunyuan-mt-code-v1.md及对应acceptance。

> **实际检查**：30评分路径+26模板mask/loss+25原创合同，共81组；9模拟裁判、0真实API，2纯logits loss/1tensor backward、0神经模型/更新。7344行结构扫描对应1081个md5，未冒称逐条语义通读。skip、缺失分母、None合成与模板版本边界已复现；合同保留评分未知上下界。三篇修订/一代保持的四候选v2共24答案7公式15链接通过。

> **直接下一与边界**：按hunyuan-mt-code-v1/adoption-next.md直接实施原创预约通知数据/独立语义评分/教师学生和恢复；协议v2已有身份/JSON/得分界限原型，尚无语义AST/新Lab/训练。正式361+7、旧202源锁/Lab4263文件/4候选/旧设计/依赖保持。完整BPE、LF/DeepSpeed/GPU未跑，无权重/安装/费用/代理/试听/浏览器。全家族17方向/Datawhale逐篇与整书公开验收继续，私有备份，未公开/complete。


> **最新续作定位（混元翻译三代原文与首批候选）**：2026-10-25，Goal active，父5c26de35。Hunyuan-MT/1.5/2与WMT提交论文4篇全文，WMT官方总结16/59页部分；共69文字/36原图。三仓库固定，26缓存文件含6元数据。详reading/hunyuan-mt-primary-v1.md与对应acceptance。

> **写作与核查**：4候选32节24答案/7公式14本地链接通过；15组原创纯算术，含32稀疏块全回读。预约通知实验协议明确语义/约束双评分、划分/教师学生/候选成本/恢复与包外、CPU至多GPU设计；尚无新Lab/模型运行。自动榜30/31、人评/受限组、双KL与量化表口径分别保留。

> **直接下一与边界**：按hunyuan-mt-primary-v1/adoption-next.md先核IFMTBench实际代码/数据及训练入口/HF配置，再原创实验与正式整合。正式361+7、Lab4263文件、旧5候选/176源锁/依赖保持。1.5/2的WMT13/12方向与主表/量化表差异未知不补。0新权重/安装/神经/API/GPU/代理/费用/Datawhale/听核，无浏览器或预览；私有备份，全部家族/17方向/逐篇与公开验收继续，未公开/complete。


> **最新续作定位（混元世界/Lab155六正式页完成）**：2026-10-25，Goal active，父9ca118c9。models/hunyuan-world、papers/hunyuan-world1/worldmirror/worldplay/hunyuan-world2、labs/doorway-world与两交互/186资源本地验收完成；正式361正文+7导航（180课程/48模型/66带读/66实验/1资源）。详reading/hunyuan-world-formal-v1.md与hunyuan-world-formal-acceptance-v1.json。

> **实际检查**：397测试、1生产构建，14观测视角/126资产视角/5算例/16固定取点、48种22px明暗布局、36答案/17公式/83本地链接、7搜索、6收藏进度/6互链/3复制/2下载通过。185资源HTTP摘要+SHA清单、96成员评估包与原80成员资产包下载一致；项目外4encoder/84query/48三角渲染/六世界评分同原结果，0训练/反传/更新。M双图仍0/2，完整训练/GPU/三seed未跑，DDP/BF16运行时未实现。

> **直接下一与边界**：按hunyuan-world-formal-v1/adoption-next.md进入尚registered_not_read的混元翻译与专用模型一手调查/实际阅读，再其余家族/17方向/Datawhale逐篇与整书公开验收。原Lab4263文件、5候选、6旧正文及176源锁保持；0新全文信用/依赖/上游权重/API/GPU/代理/云费/听核。维护收尾编码名笔误已修并留失败记录；故障重试与下载中断单列。浏览器与4215预览已关闭且终态，包外目录/下载保留。私有备份，未公开/complete。


> **最新续作定位（Lab155全对象工作流与成对汇总）**：2026-10-25，Goal active，父555ae85c。新增doorway_run/run_cli：固定验证选点、按权重/输入hash复用推理、稳定分支/资产/回读评分、失败分母、布局bootstrap/三seed汇总和多卡执行合同。详reading/doorway-world-run-v1.md、RUN_GUIDE/AMENDMENTS_03与对应acceptance。

> **实际验证**：58协议/算术/进程检查通过；五配置共10诊断世界+sample0两世界，7encoder/252query/80三角渲染，M双图仍0/2。五完成队列复开0新推理，游标回退复用阶段；真实exit9夹具保留两失败行，篡改拒绝。另16公共样本只导出、不冒称已评分。本批0更新、64标量autograd（含失败首轮），0神经反传。原3663 Lab文件与176源锁保持，README路由改。

> **直接下一与边界**：按doorway-world-run-v1/adoption-next.md将世界五候选与Lab155正式整合，补观测/不确定性/回访交互、资源、搜索导航/公式/进度/书签/移动验收。当前1诊断布局对，CPU test/OOD仅全清单规划，完整训练/GPU未跑，DDP/BF16运行时未实现。正式355+7保持，全家族/17方向/Datawhale/公开验收继续。首轮Windows启动器与工作进程锁检查失败已修；官方缓存403未重试。0新权重/安装/API/代理/费用/听核；私有备份，未公开/complete。


> **最新续作定位（Lab155持久资产与独立评分）**：2026-10-25，Goal active，父93f420f8。新增doorway_assets/asset_cli：预测参数导出PLY/碰撞盒，独立三角形渲染、目标物几何、两路连续碰撞与固定真值分母评分。详reading/doorway-world-assets-v1.md、ASSET_GUIDE/AMENDMENTS_02及对应acceptance。

> **实际验证**：23机制+12评分边界通过，2解析正对照/6负对照符合预期；16PLY经临时外部读取器核对。真实诊断M双图0/2联合成功，单图与V缺项分开。最终80成员包外116文件同字节，入口infer/export另4文件一致；本批1次已选M前向、0更新，56解析/362三角形渲染。共面外表面双删错误已修且保留失败；旧2877 Lab文件保持，仅README路由改。3新缓存来源+旧173锁通过。

> **直接下一与边界**：按doorway-world-assets-v1/adoption-next.md接全对象测试/OOD可恢复队列、选点hash去重、完整失败分母、布局bootstrap/三seed汇总及多卡执行约定，再世界五候选与Lab155正式集成。当前仅1诊断布局对；完整训练/GPU/多卡未跑，正式355+7不变。完整家族/17方向/Datawhale/公开验收继续。0依赖安装/上游权重/GPU/API/代理/云费/新听核；私有备份，未公开/complete。


> **最新续作定位（Lab155原创门后书架核心）**：2026-10-25，Goal active，父b0c75f9d。labs/155-doorway-world已实现数据/M/S/V/CPU训练恢复/参数与像素推理。CPU264对528世界、诊断4对8世界，入口完全一致；诊断43文件重建同字节。详reading/doorway-world-core-v1.md及对应acceptance。

> **实际验证**：38核心+10坏checkpoint拒绝通过。三配置12步与5+7恢复全状态同，M/S85张量叶、V91；共72重复诊断更新、最长12。M/S选step0，V选12，未冒充完整学习。25成员包外34输出逐字节同，改名输入一致；13encoder/336像素decoder。2878提交候选Lab文件/172016147B，12原创小权重，完整checkpoint本地忽略；旧173源锁保持。

> **直接下一与边界**：按doorway-world-core-v1/adoption-next.md接参数解码PLY/碰撞盒、独立BVH与全分母评分正负对照、测试/OOD队列/多seed/多卡约定，再世界五候选正式集成。当前无mesh/资产评分，完整CPU/GPU未跑、DDP/BF16仍设计；正式355+7不变。全部家族/17方向/Datawhale/公开验收继续。无上游权重/安装/GPU/API/代理/云费/新听核；私有备份，未公开/complete。


> **最新续作定位（世界后修订与系统报告采用）**：2026-10-25，Goal active，父9db347d6。Mirror v2读15页/12原图、Play v2读12页/10原图均部分；World1.5技术报告20页全文/13原图。共47文字35原图；三PDF复用、WorldCompass摘要身份新增1HTML，旧172源锁通过。详reading/hunyuan-world-revisions-v1.md及对应acceptance。

> **写作与核查**：世界/Mirror/Play三候选修订，World1/2保持；五候选40节30答案/13公式19链接通过。12纯算术组，0神经/反传/更新；补错误先验、任务容量与计时、动作尺度归一、MEt3R/WorldScore/FPS和WorldCompass有界概要；纠正双向老师称呼。Unicode成对代理、手填小数、笔记字符门槛三次失败均留证后修复。

> **直接下一与边界**：按hunyuan-world-revisions-v1/adoption-next.md直接实施既定原创门后书架的数据/模型/独立资产评分/CPU诊断恢复，再世界正式集成；完整家族/17方向/Datawhale/公开验收继续。两修订余19页及WorldCompass独立正文未读；不为未采用内容扩大审计。正式355+7和旧docs/labs/依赖保持，无新Lab/权重/安装/GPU/API/代理/费用/试听。私有备份，未公开/complete。


> **最新续作定位（世界历史三原文与五候选）**：2026-10-25，Goal active，父0ecdbd94。World1 v2、WorldMirror v1、WorldPlay v1实际全文61文字页/40原图页；三README部分，五摘要只核身份；Mirror/Play后修订与另列World1.5技术报告共三PDF正文未读。14源+6元数据锁、旧158源锁通过。详reading/hunyuan-world-history-v1.md及对应acceptance。

> **写作与核查**：新增三历史带读，更新世界专题，World2候选保持；五候选40节30答案/13公式19本地链接通过。18原创算术/反例组，0神经前向/反传/更新；区分分层资产、重建、动作视频与World2组合流程，保留长程自生成回访和短程真值、法线正反不分、表格百分比/来源差异。

> **直接下一与边界**：按hunyuan-world-history-v1/adoption-next.md核两后修订与并列技术报告的采用范围，再落实既定原创门后书架数据/模型/独立资产评分/CPU诊断恢复并正式集成；完整家族/17方向/Datawhale/公开验收继续。正式355+7和旧docs/labs/依赖保持；无新Lab、权重/安装/GPU/API/代理/云费/新试听。私有备份，未公开/complete。


> **最新续作定位（世界几何采用与原创实验设计）**：2026-10-25，Goal active，父9e271deb。13源码锁中6全文/7部分，另1官方相机文档选段；旧145源锁保持。21CPU组件组通过：1次288参数随机Attention前向、6次RoPE，0反传/更新/预训练运行。详reading/hunyuan-world-geometry-v1.md与对应acceptance。

> **写作与实验**：两候选v2各8节6答案/共8公式5本地链接；修正RoPE调用偏移、先验编码、孔洞mask与PNG/NPY。原创门后书架11节完整协议/合同完成，尚无学习实现或新Lab。40对/80世界/160解析视图与5120碰撞查询通过，入口两真值相同，侧视最小可见24.21875%；4碰撞哨兵、8图8数值夹具保留。

> **直接下一与边界**：按hunyuan-world-geometry-v1/adoption-next.md补World1/1.5/WorldMirror必要历史原文，并落实原创数据/独立资产评分/CPU诊断恢复，再世界正式集成；翻译/专用、其余家族/17方向/Datawhale/全书公开验收继续。正式355+7与旧docs/labs/依赖保持；未读/未运行不补写。0上游权重下载/安装/GPU/模型API/新代理/云费，无browser/preview。官网直接缓存403已记录未绕过；私有备份，未公开/complete。


> **最新续作定位（World2原文与首批采用完成）**：2026-10-25，Goal active，父57dfa23a。World2 v1实际读44文字页/33原图页，4英文文档全文；3源码全文/3部分。12源锁与旧133源锁核验通过。详reading/hunyuan-world-primary-v1.md和hunyuan-world-primary-acceptance-v1.json。

> **写作与核查**：世界专题/World2带读两候选各8节6答案，共7公式5本地链接；26组原创算术通过。倒数深度、异常检测绝对值/变动锚点、1−SSIM与门控均值平方已核源码；表5两行F1、低分辨率差异仍留疑。0模型前向/反传/更新，非完整模型复现。

> **直接下一与边界**：按hunyuan-world-primary-v1/adoption-next.md补采用坐标/先验链与必要历史原文，具体化原创遮挡场景实验，再正式集成；然后翻译/专用、其余家族/17方向/Datawhale逐篇/整书公开验收。正式355+7、旧docs/labs/依赖不变；无新Lab或完整世界实验设计。0权重/安装/GPU/模型API/代理/云费/新Datawhale信用，无browser/preview。旧审阅试听不扩；私有备份，未公开/complete。


> **最新续作定位（混元三维/Lab154六正式页完成）**：2026-10-25，Goal active，父650d2ba0。models/hunyuan-3d、papers/hunyuan3d1/2/21/25、labs/star-surface，两交互与441资源本地验收完成；正式355正文+7导航（180课程/47模型/62带读/65实验/1资源）。详reading/hunyuan-3d-formal-v1.md与hunyuan-3d-formal-acceptance-v1.json。

> **实际检查**：391测试、2次生产构建，200渲染+200材质层状态、15手算状态、48种22px布局、36答案/13公式/72本地链接、7搜索、6页收藏进度/6互链/3代码复制通过。440资源HTTP摘要、浏览器下载2014成员包一致；项目外6encoder/64query复验，0训练/反传/更新。原Lab2118文件保持，短训练0/4与无零面结论不变，完整学习/GPU仍设计。

> **直接下一与边界**：进入World2正文身份/版本与实际阅读，再世界表示、混元翻译/专用、其余家族/17方向/Datawhale逐篇/整书公开验收。133旧源锁复核不新增全文信用；5候选、6旧正文与依赖保持。搜索v1与reader-v1重叠作废，v2串行复验通过；截图偏移保留并只修捕获方式。自有浏览器与4214预览已关闭且终态，包外目录保留。0新权重/依赖/API/GPU/代理/云费；私有备份，未公开/complete。


> **最新续作定位（Lab154运行、C与队列完成）**：2026-10-25，Goal active，父a6ee43c0。新增run_cli/star3d_run：完整CPU/GPU预算入口、全局有效点梯度累积、验证集选点/状态恢复、C逐视图与共同像素评分、对象队列/失败分母/Wilson/三seed汇总。见hunyuan-3d-lab-run-v1/adoption-next.md及Lab RUN_GUIDE/AMENDMENTS_03。

> **实际检查**：四配置6步和共享修订重跑、三组3→6恢复；各111张量叶与全状态/后续日志一致。当前20协议、32推理/队列检查通过。共39次重复诊断更新、78训练前向/反传，另120encoder/532query及9纯张量autograd；0完整训练。双CPU进程Gloo初始化失败，0更新；GPU未运行。初版及当前源码快照并存，旧检查点恢复须匹配签名。

> **结果与直接下一**：共享/A/B验证均无零面，C验证和测试共同像素率0/4、三维联合率null；缺seed29/43，均值为空。下一正式集成五篇混元3D候选及Lab154读者页/交互，验资源包/导航/公式/搜索/移动阅读。正式349+7仍不变。World正文仍未读，其余家族/17方向/Datawhale逐篇与公开验收继续；本批0新全文信用/依赖/权重/API/GPU/费用/代理/浏览器。私有备份，未公开/complete。


> **最新续作定位（Lab154资产链与分项评分）**：2026-10-25，Goal active，父e10740c3。新增star3d_assets、asset_cli/view_asset：真实网格/UV/glTF、回读BVH几何与材质/新灯评分。原训练源码及500项旧文件保持；本批0神经/反传/更新。见hunyuan-3d-lab-assets-v1/adoption-next.md及Lab的AMENDMENTS_02。

> **实际检查**：当前30项mechanics（历史28另存）、10项场文件合同通过；五对解析资产中正对照通过、复制背星/薄片/灰材质/烘焙明暗均被相应门拒绝。官方glTF Validator 2.0.0-dev.3.10对12资产报0错0警告，教学star贴图UNUSED_OBJECT信息保留；坏偏移负例报4错。最新asset-package-v2在包外无truth/生成器/Torch，40组重渲染数组逐位一致，Python socket限制非OS沙箱。

> **仍须继续**：12步小模型场仍无零面，只记failure.json，不造资产。下一步逐视图C推理/共同指标、全对象分母/Wilson/多seed汇总、完整CPU验证选点与恢复/GPU合同、推理生产器队列，再五篇/实验页交互正式集成。正式349+7不变，World正文未读。新读glTF有限段与官方工具README/API包装，不计标准/论文全文或新Datawhale信用。临时取得校验器仅缓存，项目依赖未改；无代理/权重下载/API/GPU/费用/浏览器。全书/家族/公开验收继续，私有备份未公开/complete。


> **最新续作定位（Lab154原创三维实验核心）**：2026-10-25，Goal active，父0e7543ae。labs/154-star-surface已建立解析数据、两网络四配置、CPU诊断/恢复及包外场推理。见hunyuan-3d-lab-core-v1/adoption-next.md、Lab的README/AMENDMENTS_01；五候选仍在hunyuan-3d25-adoption-v1/candidates。

> **实际证据**：20对象/40输入包/140真值视图检查通过；当前core23检查（历史22另保留）。四配置各12步并从5步新进程续7步，四组89张量叶及后续采样/loss/lr逐位一致，checkpoint容器hash不同。实际168顶层前向、另5encoder/16query、84反传、76更新，0完整训练。推理改名/包外/分块恢复一致，坏块拒绝；仅Python socket阻止/输入hash检查，不称OS沙箱。

> **未完成与下一**：16³诊断场全为内部、没有零面，未生成合格资产。先实现marching tetrahedra、UV/glTF和真正文件回读分项评分/正负对照，再完整训练入口/验证选点与多GPU配置执行约定、包外资产重建、五篇/实验页交互正式集成。正式349+7不变。glTF本批只新增3.8文字阅读，buffer未读；0论文全文/新Datawhale信用。无代理/安装/权重下载/API/GPU/费用/浏览器，旧审阅试听不扩。全部家族/17方向/逐篇与公开验收继续，保持私有备份，未公开/complete。


> **最新续作定位（混元2.5带读与原创三维实验协议）**：2026-10-25，Goal active，父ec6be4ec。RomanTex v1/MaterialMVP v2/FlashVDM v2采用范围实际读23文本页、19图页，三篇均部分阅读；glTF新读坐标/单位段与B.3，0全文/新Datawhale信用。见reading/hunyuan-3d25-adoption-v1.md与hunyuan-3d25-adoption-acceptance-v1.json。

> **写作与检查**：补2.5独立带读，五候选40节30题/10显示公式/14本地链接通过；15原创NumPy算术/反例检查，0神经/梯度/更新。实验完整协议v1已写定两视图条件、厚牌环把与星标签、材质/照明、划分、两模型及对照、CPU到多GPU预算、恢复、隔离、回读评分与包外重建；尚无实验代码/数据/新Lab，设计不等于实验验收。

> **直接下一**：按hunyuan-3d25-adoption-v1/adoption-next.md与experiment-design.md实现原创实验，先解析/评分正负对照，再12步诊断/恢复/文件与包外验证，五篇与实验共同正式集成。正式349+7不变，World正文仍未读。MaterialMVP后修订不倒填2.5；LATTICE与第三embedding未公开处不补写。无权重/安装/代理/API/GPU/费用/浏览器；旧审阅试听不扩用。全部家族/17方向/逐篇/公开验收继续，保持私有备份，未公开/complete。


> **最新续作定位（混元2.1 PBR与独立带读）**：2026-10-25，Goal active，父ad16bf61。25源锁：19全文/4部分/1未读/规范1部分段落。见reading/hunyuan-3d-pbr-v1.md与hunyuan-3d-pbr-acceptance-v1.json。

> **检查与写作**：30CPU检查，2Ref/3Pose/1ImageProj真实数值前向、2autograd、0更新；原创小投影载体/reshape适配/选角记录器单列。两头V布局与逐材质计算不等价，half位置图跨层污染已给小例；未推断预训练质量。新增2.1带读、四候选32节24题/7公式/9本地链接通过，正式349+7不变。

> **直接下一与保持**：按hunyuan-3d-pbr-v1/adoption-next.md核2.5必要RomanTex/MaterialMVP/FlashVDM一手范围、写2.5带读，再完整原创实验。暂无完整设计/新Lab；主GLB/完整PBR训练未运行，4夹具不当模型媒体。World正文未读、2.5未知不补写。docs/labs与旧候选保持；0权重/安装/API/GPU/代理/费用/新Datawhale信用，无browser/preview。旧审阅试听不扩；全部家族/17方向/逐篇/公开验收继续，私有备份未公开/complete。


> **最新续作定位（混元三平面查询与2.0 Paint）**：2026-10-25，Goal active，父ceba7e15。13新源锁中11全文/1部分/1未读，旧OSG源复用不增信用。见reading/hunyuan-3d-paint-v1.md与hunyuan-3d-paint-acceptance-v1.json。

> **检查与写作**：36CPU检查通过，59参数场解码器2顶层前向/6内部SDF/8内部MLP、1autograd、0更新；注意力/UNet记录器单列。三候选各8节6题、5公式/5本地链接通过，正式349+7不变。实际六相机、12潜通道、参考t0、Turbo10点、未启神经超分、UV顺序与平方倒数补洞已写清。

> **直接下一与保持**：按hunyuan-3d-paint-v1/adoption-next.md进2.1 PBR共享参考/3D RoPE/通道与导出，补2.5必要来源和两独立带读，再完整原创实验。暂无完整设计/新Lab；World正文未读、2.5未知不补写。docs/labs与旧三候选保持；0权重/安装/API/GPU/代理/费用/新Datawhale信用，无browser/preview。旧审阅试听不扩；全部家族/17方向/逐篇/公开验收继续，私有备份未公开/complete。


> **最新续作定位（混元三维形状源码与三候选）**：2026-10-25，Goal active，父1c893ba3。56新源锁中36直接全文/2映射全文、10直接部分/2映射部分、4未读/2仅身份；另3旧许可完成范围映射。见reading/hunyuan-3d-code-v1.md与hunyuan-3d-code-acceptance-v1.json。

> **检查与写作**：54CPU检查通过，5真实小组件顶层前向、3autograd、0优化更新；参考/MC记录器单列，没有完整模型/网格生成。家族与2.0候选v2、新1.0带读各8节6题，5公式/5本地链接通过；正式349+7不变。Lite/Std、三种归一化、4096/DINOLarge、MoE与Flow正向/终点零步长、MC端点差异已记录。

> **直接下一与保持**：按hunyuan-3d-code-v1/adoption-next.md补1.0三平面查询、2.0 Paint及2.1 PBR/RoPE/UV必要链，再2.1/2.5独立带读与完整原创实验。当前无完整实验设计/新Lab；World正文未读、2.5未知不补写。docs/labs和旧候选保持；0权重/安装/API/GPU/代理/费用/新Datawhale信用，无browser/preview。旧审阅试听不扩；其余家族/17方向/逐篇阅读/公开验收继续，私有备份未公开/complete。


> **最新续作定位（混元三维四报告首批已读）**：2026-10-25，Goal active，父42599c1e。1.0v5/2.0v5/2.1v1/2.5v1共67文字页、34原页图表及3英文README全文完成；4旧Datawhale记录映射不增信用。详reading/hunyuan-3d-primary-v1.md与hunyuan-3d-primary-acceptance-v1.json。

> **产物与下一**：家族专题/2.0带读两候选各8节6答案，3公式/3本地链接与14组原创算术通过；正式349+7不变。按hunyuan-3d-primary-v1/adoption-contract.md核必要源码与采样/归一化/SDF/Flow/PBR/RoPE疑点，补1.0/2.1/2.5独立带读、完整原创实验，再世界表示。当前无新Lab编号或完整实验设计，不把笔记/算术当模型运行。

> **边界与保持**：World2固定仓库/摘要身份，正文未读；2.5架构未知不从2.1补写；下载的许可/翻译/世界文档未读。docs/labs不变，0神经/训练/GPU/API/权重/依赖/代理/费用，无browser/preview。旧试听/审阅不扩。其余家族/17方向/Datawhale/整书公开验收继续，私有备份，未公开/complete。


> **最新续作定位（混元声音/Lab153四正式页完成）**：2026-10-25，Goal active，父d789a3c3。models/hunyuan-audio、papers/hunyuan-foley/hunyuan-auk、labs/beat-preservation，两交互与198资源本地验收完成；正式349内容+7导航（180课程/46模型/58带读/64实验/1资源）。详reading/hunyuan-audio-formal-v1.md与hunyuan-audio-formal-acceptance-v1.json。

> **实际检查**：385测试、1次成功构建，288时间状态/72声音状态/504指标、32种22px布局、24答案/9公式、5搜索/4进度收藏/4复制/4互链通过；197资源HTTP摘要和浏览器下载9593成员包一致。56新规则例+16既有神经WAV，不新增推理；原64主输出协议64/64、严格成功0/64保持，完整学习/GPU仍设计。72WAV元数据与一次静音播放时钟核验，不冒充人工听核。

> **直接下一与保持**：按hunyuan-audio-formal-v1/adoption-next.md进入已登记“三维与世界表示”关键原文，继而翻译/专用、其余家族/17方向/Datawhale/整书公开验收。53源锁/3候选/8旧正文/9593 Lab包成员保持；0新神经/优化/GPU/API/权重/依赖/代理/费用/通读信用。自有浏览器与4213预览已关且终态，旧Chrome空白页状态仍未知。旧B试听/旧审阅不扩；私有备份，未公开/complete。


> **最新续作定位（Lab153完整CPU流程完成）**：2026-10-25，Goal active，父3560a127。两组连续6与2+4的187张量及全部状态一致；20采样续跑、37训练坏状态、46生成坏状态/文件改变、13评分反例与8读取/结构检查通过。详reading/beat-preservation-recovery-v1.md与beat-preservation-recovery-acceptance-v1.json。
>
> **结果与包外**：64主要输出协议全过，事件/时刻/顺序/峰值/背景/波形/严格成功全0，E保留0/56。9593成员34921519B包外20命令（19成功+1预期覆盖拒绝），6953数据/八视图重建、150实际产物逐字节同。最长仍6步，2000步三seed/GPU仍设计；本地38与包外24次更新均为重复诊断，不能相加当完整学习。
>
> **直接下一**：按beat-preservation-recovery-v1/adoption-next.md接混元声音专题、Foley/AuK两带读、Lab153正式页与两交互。正式345+7未增；完整首版其他家族/17方向/Datawhale逐篇/公开验收继续。
>
> **边界与保持**：余弦末次应用值和评分自报分母已修正，旧源/运行保留；135本地/130包外pt仅本地，6212运行视图可重建。旧7204核心文件及旧正式页/其他Lab的Git内容保持，四核心说明/读取校验有before。无新上游通读、Datawhale信用、权重下载/安装/推理API/GPU/代理/费用/听核。旧试听审阅不扩，无新browser/preview，旧Chrome空白页关闭未知。私有备份，未公开/complete。
>


> **最新续作定位（Lab153设计v2与核心完成）**：2026-10-25，Goal active，父2b926662。768世界/6144请求独立核验；79524参数两组模型、26模型/51协议/29评分夹具通过，96事件时间对齐表完成。详reading/beat-preservation-core-v1.md与beat-preservation-core-acceptance-v1.json。
>
> **包外与范围**：7208成员核心包逐项核验，6953数据文件包外重建同字节；本地11forward入口/5完成/1autograd，包外另1次batch8前向，0更新。8规则正确与21负例不代表神经质量；1展开图192帧静态目检，无新听核。首次列表/元组比较错误保留，原数据未改。
>
> **直接下一**：按beat-preservation-core-v1/adoption-next.md接连续6与2+4训练状态、32步Euler采样恢复、64有限请求文件评分与实际读取审计，再声音专题/两带读/Lab正式页交互。完整2000步三seed与GPU仍设计，正式345+7不变；G/E物理根分开、G说明已补幅度。
>
> **保持**：旧正式页/Lab/候选Git内容不改；无新上游通读/Datawhale信用、权重/安装/API/GPU/代理/费用。旧试听审阅不扩，无新browser/preview，旧Chrome空白页关闭未知。全部家族/17方向/逐篇阅读/整书公开验收继续，私有备份，未complete。
>


> **最新续作定位（混元声音采用源码与完整设计完成）**：2026-10-25，Goal active，父ee354be8。41固定源（37全文/4部分），63CPU检查、41设计预检；三候选v2各8节6题/共5公式。详reading/hunyuan-audio-code-v1.md与hunyuan-audio-code-acceptance-v1.json。
>
> **直接下一**：按hunyuan-audio-code-v1/adoption-next.md实施拟用Lab153“敲对拍点，保留背景”。768世界/6144请求、模板隔离、两组完整2000步三seed、训练采样恢复与文件联合评分已有设计；当前尚无Lab153实现目录。正式仍345+7，再接声音专题/两带读/Lab正式页及交互。
>
> **证据与边界**：两轮合计12真实小组件顶层前向/8autograd/0更新；CFM/视频读者/ODE替身另记，8规则PCM只内存回读，无新听核。Foley插值/同步/时间、AuK softmax/语义音频/CFG等价/分流默认已核；v1精确浮点比较失败保留，v2容差修正通过。旧正文/Lab与primary候选未改；无新GPU/API/权重/安装/代理/费用。旧试听审阅不扩，无新browser/preview，旧Chrome空白页关闭未知。全部家族/17方向/Datawhale/公开验收继续，私有备份，未complete。
>


> **最新续作定位（混元声音原文批次完成）**：2026-10-25，Goal active，父fcf60ac4。Foley v1/AuK v1共43页文字、27原页图，另7静态图/裁图；24说明配置许可（17直接/7映射）已读。三候选各8节6题，49算术通过；见reading/hunyuan-audio-primary-v1.md与hunyuan-audio-primary-acceptance-v1.json。
>
> **直接下一**：按hunyuan-audio-primary-v1/adoption-next.md核同步注入/交错RoPE/时间符号、AuK两路条件/分流/少步覆盖，再原创“敲对拍点，保留背景”完整设计与实现、正式页交互。Foley是视频配声、AuK是语音生成编辑；正式仍345+7，尚未新增Lab编号或完成实验设计。
>
> **边界**：0模型前向/反向/更新、0新权重/安装/API/GPU/代理/费用/听核/Datawhale信用。首次LFS指针图片失败及错误PNG假定保留，实际3对象OID核准，pan_chart为WEBP。未改旧正文/Lab、未重跑旧实验；只对本批源核哈希。旧试听审阅不扩；无新browser/preview，旧Chrome空白页关闭未知。所有家族/17方向/阅读/整书公开验收继续，私有备份，未complete。
>


> **最新续作定位（混元视频/Lab152四正式页完成）**：2026-10-25，Goal active，父5af88202。models/hunyuan-video、papers/hunyuan-video/video15、labs/turning-boat，两交互与64资源完成本地验收；正式345内容+7导航（180课程/45模型/56带读/63实验/1资源）。见reading/hunyuan-video-formal-v1.md与hunyuan-video-formal-acceptance-v1.json。
>
> **验证与边界**：379测试/两构建，192交互状态，32种22px明暗/宽度布局，24答案/9设计节/46公式，搜索/收藏/阅读进度/复制/互链/导航及实际19382成员下载通过。首轮长行内公式在320px溢出已修复复验；首次STA装饰器适配失败也保留。Lab代码与48条质量全0不变；完整2000步/三种子/GPU仍设计。本批3次真实STA函数调用/27行，不是GPU核或神经运行。
>
> **直接下一与保持**：按hunyuan-video-formal-v1/adoption-next.md进入Foley/AuK声音关键一手资料，再混元其余多模态/专用、全部家族/17方向/Datawhale/整书公开验收。65旧源锁、8可逆互链、所有Lab Git内容保持；本批仅重哈希采用STA源，不新增全文/媒体信用或宣称重读全部缓存。自有Playwright与4212预览已关闭且终态，旧Chrome空白页关闭状态仍未知。旧试听/审阅授权不扩，0新权重/依赖/API/GPU/代理/费用；私有备份，未公开/complete。
>

> **最新续作定位（Lab152完整CPU流程完成）**：2026-10-25，Goal active，父67acb293。三组6与2+4完整训练状态各179张量一致；30暂停点/6完整续跑、40训练坏状态、42生成坏状态/7文件变更、26评分文件反例及实际读取审计完成。详reading/turning-boat-recovery-v1.md与turning-boat-recovery-acceptance-v1.json。
>
> **实际结果与包外证据**：48主要输出协议/复制首帧通过，外观/背景/顺序/路径/严格成功全0；text两条件同，其他两组有数值响应。包外35步骤（34成功+1预期覆盖拒绝），624PNG/58文件同，当前19382成员34997874B包已逐成员核验。原核心重建16394数据本批重哈希复用；本地2064前向/144反向/36更新，包外同量，最长6步，完整2000步/三种子/GPU仍设计。
>
> **直接下一与保持**：按turning-boat-recovery-v1/adoption-next.md接视频模型/两带读/Lab四正式页和交互。正式341+7不变；3124旧缓存/65历史/31锁/旧Lab含5223 Lab151与16484核心Lab152/324正式源/303旧张量保持，3说明有before，新增.pt精确排除。新2本地框架快照仅部分读；508本地/508包外pt只本地。首次容器根名比较失败保留，原数值/PNG无分歧，未改生产代码。无新GPU/推理API/下载权重/安装/代理/费用/Datawhale信用，无新browser/preview，旧Chrome空白页关闭未知；旧试听/审阅不扩。所有既定范围继续，私有备份，未complete。
>


> **最新续作定位（Lab152完整设计与核心完成）**：2026-10-25，Goal active，父e64ff307。原创“让纸船按序转弯”：256世界/2048任务、26624帧引用独立像素审计、74256参数，39模型/23协议/46评分/25设计检查通过；详reading/turning-boat-core-v1.md与turning-boat-core-acceptance-v1.json。
>
> **实际范围与直接下一**：0优化器更新、0神经视频评分。本地27模型入口/22完成/5拒绝/7autograd，包外另1默认形状前向；16484成员核心包已解压核验，16394数据文件包外重建同字节。按turning-boat-core-v1/adoption-next.md接真实6与2+4训练恢复、48请求生成恢复/文件评分/实际读取审计，再混元视频三正文和Lab正式页交互。完整2000步三种子/GPU仍设计，正式341+7不变。
>
> **保持与边界**：3124旧缓存/65历史/30候选锁/旧Lab与5223当前Lab151/324正式源/303张量保持。0新权重/依赖/API/GPU/代理/费用/Datawhale信用，无新browser/preview，旧Chrome空白页关闭未知。8规则GIF仅解码104帧、1展开图目视，不称播放或模型生成。旧试听审阅不扩；全部家族/17方向/阅读/公开验收继续，私有备份，未complete。
>


> **最新续作定位（混元视频必要源码批次完成）**：2026-10-24，Goal active，父65d697be。50固定源，23直接全文/2去重全文/11部分，14未读；78CPU检查，真实小PatchEmbed6入口/5完成、1autograd、0更新，另2解析回调。三候选v2各8节6题。详reading/hunyuan-video-code-v1.md与hunyuan-video-code-acceptance-v1.json。
>
> **直接下一**：按hunyuan-video-code-v1/adoption-contract.md完成“纸船按序转弯”原创完整设计/实现/恢复/文件评分，再三正文、实验和交互。已闭合时间方向/Q+1、首潜帧替换、基础65/SR98、SSTA代码并集与论文交集、5秒topk32、SR条件撤除/随机源；正式341+7不变。没有完整生成器/GPU/媒体质量证据。
>
> **保持与边界**：3074旧缓存/65历史/29候选锁/旧Lab与5223当前Lab151/324正式源/303张量保持。新增50缓存仅本地，无新权重/安装/API/代理/费用/Datawhale信用；diffusers/einops未安装，以明示AST/环境适配限定检查。旧试听审阅不扩，无新browser/preview，旧Chrome空白页关闭未知。所有家族/17方向/阅读/公开验收继续，私有备份，未complete。
>


> **最新续作定位（混元视频原文批次完成）**：2026-10-24，Goal active，父7613ebc5。原版v6与1.5v2共49页文字/34页原页图，43文件（31直接全文/12去重全文），三候选各8节6题；9组58算术与43公式语法通过。详reading/hunyuan-video-primary-v1.md和hunyuan-video-primary-acceptance-v1.json。
>
> **直接下一与边界**：按hunyuan-video-primary-v1/adoption-next.md核时间方向/首帧条件/SSTA掩码与SR98通道等采用源码，再原创“纸船按序转弯”完整实验及正式页交互。正式341+7不变；Foley/AuK仅身份发现、README未读，新音视频均未播放/听核，0神经/GPU/API/权重/安装/代理/费用/Datawhale信用。旧试听审阅不扩。
>
> **保持**：2923旧缓存/65历史/28候选锁/旧Lab与5223当前Lab151/324当前正式源/303张量通过；新151缓存仅本地。时间记法、SSTA N/B与AND、计时口径、根JSON尾逗号、许可文本差异保留。无新browser/preview，旧Chrome空白页关闭未知。全部家族/17方向/多模态/阅读/公开验收继续，私有备份，未complete。
>


> **最新续作定位（混元图像/Lab151四正式页完成）**：2026-10-24，Goal active，父399c4ff7。models/hunyuan-image、papers/hunyuan-dit/image30、labs/preserve-edits，两原创交互与67资源完成本地验收；正式341内容+7导航（180课程/44模型/54带读/62实验/1资源）。见reading/hunyuan-image-formal-v1.md和hunyuan-image-formal-acceptance-v1.json。
>
> **验证与边界**：374测试/两构建、395实际交互状态、32明暗22px布局、24答案/9设计节/6公式、搜索/四收藏进度/3复制/4互链/移动导航/实际下载5223成员通过。768px旧顶部导航溢出经6px间距修复并新构建验收。Lab151仅README澄清18条组成，运行源与其余5222包成员不变；当前18输出质量全0，完整学习与GPU仍设计，本批0神经。
>
> **直接下一**：按hunyuan-image-formal-v1/adoption-next.md进入混元视频与声音关键一手资料，继续其余多模态/专用/全部家族/Datawhale/17方向/整书验收公开。2923缓存/65历史/28候选锁/旧Lab与5223当前Lab151文件/303张量保持，11可逆互链；首次错误记录保留。旧试听与审阅授权不扩。自有Playwright与预览已关且终态，旧Chrome隔离空白页仍未知。私有备份，未公开/complete。
>


> 2026-10-24续更：Lab151三组真实6步/完整恢复、神经生成与链式条件、15文件评分/读隔离/完整包外通过；18请求质量全0，正式337+7。下一preserve-edits-recovery-v1/adoption-next.md接图像四正式页两交互与本地验收，再所有既定家族/多模态/Datawhale/17方向/整书验收公开。完整学习/GPU仍设计，Goal active、私有备份。


> 2026-10-24续更：原创Lab151完整设计/512世界4096图3584请求/155744参数核心、51模型22协议11评分与包外通过；0更新，正式337+7。下一preserve-edits-core-v1/adoption-next.md接训练/生成完整恢复、文件评分/实际读审计，再图像四正式页两交互；全部其他家族、多模态、Datawhale、17方向与验收公开保留。Goal active、私有备份。


> 2026-10-24续更：混元图像必要源码33全文/1部分，另1可选容器未读；131检查、15真实组件前向、9autograd，三候选v2各8节6题完成。正式337+7不变。直接按hunyuan-image-code-v1/adoption-contract.md完成原创条件编辑实验完整设计/实现/恢复及正式集成；其他家族、多模态、Datawhale与整书验收公开全部继续。Goal active、私有备份。


> 2026-10-24续更：混元图像生成原文42页文字/22页图表、20直接+5去重全文/2部分、6图，三候选各8节6题与54算术检查完成；正式337+7不变。按hunyuan-image-primary-v1/adoption-next.md继续必要采用源码、原创实验完整设计/实现与正式集成，再所有既定多模态/家族/Datawhale/整书公开。Goal active，持续私有备份。


> 2026-10-24续更：混元OCR四正式页、两交互/82资源本地验收；正式337+7，369测试/三构建。下一按hunyuan-ocr-formal-v1/adoption-next.md进入关键图像生成，再其余多模态/家族/Datawhale/整书验收公开。Goal active，私有备份。


> 2026-10-24续更：Lab150完整CPU训练/生成恢复/独立评分/读隔离/包外通过，实际最长6步，24请求质量全0；正式333+7未变。下一按faithful-cells-recovery-v1/adoption-next.md接模型/两带读/Lab四正式页、两交互与下载阅读验收，再其余已批准多模态/家族/Datawhale/整书公开。Goal active、私有备份，不把CPU流程等同完整学习或全书完成。


> 2026-10-24续更：Lab150原创核心/3856图7712任务、41模型/8目标/全部协议与3891成员核心包外完成；0更新/质量成绩，完整训练生成恢复与四正式页待续。正式333+7；按faithful-cells-core-v1/adoption-next.md直接接完整CPU流程，再所有既定多模态/家族/Datawhale/整书验收公开。Goal active、私有备份。


> 2026-10-24续更：OCR评分/后处理采用核查和三候选、Lab150完整设计v2完成；10完整/3部分、32规则/12损失/19设计预检，1求导/0神经更新。正式333+7不变，直接按hunyuan-ocr-integration-v1/adoption-next.md实现原创Lab150核心与完整CPU流程，再四正式页。所有既定家族/阅读/验收公开范围不缩，Goal active、私有备份。


> 2026-10-24续更：OCR19完整源码/配置与1部分、30几何/3RoPE/8草稿CPU合同完成，4顶层小组件/6求导/0更新；评分/后处理、候选正文与Lab150完整设计/实现待续。正式333+7保持，按hunyuan-ocr-code-v1/adoption-next.md；全部既定家族/阅读/验收公开范围不缩，Goal active、私有备份。


> 2026-10-24续更：混元视觉/OCR两版原文77页与31页图表、15完整文件/1部分已读；必要采用源码与Lab150完整设计/实现待续，正式333+7保持。HY2有界重查仍验证页。下一hunyuan-vision-ocr-primary-v1/adoption-next.md，全部既定多模态/家族/Datawhale/验收公开范围保留；Goal active，持续私有备份。


> 2026-10-24续更：Hy4模型/带读/Lab149三正式页、两交互/129资源本地验收；正式333+7，360测试/两构建。下一按hunyuan-hy4-formal-v1/adoption-next.md补HY2来源与混元关键多模态，再其他家族/Datawhale/整书验收公开；Goal active，私有备份。


> 2026-10-24续更：Lab149完整CPU流程与包外验收已成，6与2+4完整状态、生成恢复和评分/实际隔离通过；短训练12请求正确0/合法协议0，完整学习/GPU仍设计。正式330+7不变。下一index-reuse-recovery-v1/adoption-next.md接Hy4三正式页/两交互/本地验收，再其余既定范围。Goal active，私有备份。


> 2026-10-24续更：Lab149原创核心与包外验收已成，默认311365参数、162模型合同；完整训练/生成恢复/评分尚未接，正式330+7不变。下一按index-reuse-core-v1/adoption-next.md完整流程→Hy4正式集成；其他混元/家族/多模态/Datawhale/整书验收公开保持，Goal active。


> 2026-10-24续更：Hy4采用源码/真实词表与CPU算子合同已成，Lab149设计v3改为iHC式读写/signed索引/sink；正式330+7不变。下一直接Lab149实现→完整流程→正式集成，其他家族/多模态/Datawhale/整书验收公开保持。见reading/hunyuan-hy4-code-v1.md；Goal active。


> 2026-10-24续更：Hy4原文/模板检查、两候选与Lab149完整设计已成，正式330+7未变。下一采用源码/CPU合同→Lab149→正式集成，iHC文章与HY2缺口、其他混元多模态/家族/Datawhale/整书公开保持。见reading/hunyuan-hy4-primary-v1.md；Goal active，私有持续备份。


> 2026-10-24续更：Hy3模型/带读/Lab148三正式页、两交互/124资源本地验收；正式330+7，355测试/两构建。下一HY2完整原文缺口、Hy4/相关多模态，再其他家族/Datawhale/整书验收公开；详reading/hunyuan-hy3-formal-v1.md，Goal active。


> 2026-10-24续更：Lab148完整CPU流程与包外已成，6与2+4/待核恢复精确，三路径18请求均0正确。下一Hy3模型/带读/Lab148三正式页、交互下载/本地验收；完整学习/多GPU仍设计，正式327+7，其他家族/阅读/整书验收公开保持。见rule-drafts-recovery-v1/adoption-next.md，Goal active。


> 2026-10-24续更：Lab148原创核心data-v2/model-v4已成，395632参数、284模型/18目标检查；MTP位置缺口与缺失任务名泄漏已修。下一训练/推测恢复/读隔离/评分/完整包外和Hy3正式集成；正式327+7，全部家族/阅读/整书验收公开保持。见rule-drafts-core-v1/adoption-next.md，Goal active。


> 2026-10-24续更：Hy3当前采用训练/服务边界已核，62合同/24求导、四新完整指南；直接实现Lab148，再正式集成，未采用框架不扩大前置审计。正式327+7及全部家族/阅读/整书验收公开范围保持。见hunyuan-hy3-integration-v1/adoption-next.md，Goal active。


> 2026-10-24续更：Hy3采用骨干/分词合同与训练数据反例完成，88CPU检查/19数据案例，完整模型/服务和Lab148仍未实现；下一按hunyuan-hy3-code-v1/adoption-next.md。正式327+7，全部家族/阅读/整书验收公开范围保持，Goal active。


> 2026-10-24续更：Hy3预览/正式原文、模板有限检查及两候选/Lab148完整设计已成，正式327+7未变。下一采用源码/CPU合同与Lab148实现，HY2缺口、Hy4和其他既定家族/多模态/Datawhale/整书继续；见reading/hunyuan-hy3-primary-v1.md。Goal active，持续私有备份。


> 2026-10-24续更：TurboS/T1/带读/Lab147四正式页与两交互/119资源本地验收，正式327+7，349测试/一构建。下一混元后续语言与多模态及原家族/Datawhale/整书范围不缩，HY2原文仍缺；详reading/hunyuan-turbos-formal-v1.md。Goal active、持续私有备份、未公开。


> 2026-10-24续更：Lab147训练/生成恢复/独立评分/读隔离及完整CPU包外验收完成，采用runtime-source-v2；见reading/state-budget-recovery-v1.md。下一TurboS/T1/带读/Lab147四正式页、交互和下载验收；完整学习/RL/多GPU仍设计，其他整书范围保持。正式323+7，Goal active，未公开。


> 2026-10-24续更：Lab147核心数据/协议/混合模型及有限CPU/包外验收完成；采用data-v2/bytes147-v2，见reading/state-budget-core-v1.md。下一训练/生成落盘恢复、读隔离/独立评分与完整Lab包，后正式集成。其余整书范围保持，正式323+7，Goal active，未公开。


> 2026-10-24续更：TurboS采用Mamba2构造源码/CPU合同完成，48核心/6整块及缓存边界已核，最终cpu-contracts-v3；详reading/hunyuan-turbos-code-v1.md。直接Lab147实现与正式集成；HY2原文及其余整书范围保留。正式323+7，Goal active，持续私有备份，未公开。


> 2026-10-24续更：TurboS/T1原文首批、版本映射与三候选/Lab147完整设计完成，详reading/hunyuan-turbos-primary-v1.md。下一Mamba2采用算法/源码/CPU合同和Lab147；HY2原文缺口仍在，其他家族/多模态/Datawhale/整书公开范围保留。正式323+7、Goal active、未公开。


> 2026-10-24续更：Dense/A13B/带读/Lab146四正式页与两交互/74资源本地验收；正式323+7、343测试/一构建。下一混元其余语言/多模态及原家族/Datawhale/整书范围不缩，详reading/hunyuan-dense-a13b-formal-v1.md；Goal active、持续私有备份、未公开。


> **2026-10-24 Lab146续作**：v2数据去重、原创模型/模式协议、短训练与生成恢复、评分/读隔离、便携包完成；旧v1初值重叠已保留并替代，详reading/mode-boundaries-lab-v1.md。下一Dense/A13B/带读/Lab146四正式页与本地验收。正式319+7，完整训练与多GPU仍完整设计；其他混元/家族/多模态/Datawhale/整书公开范围不缩，Goal active。


> **2026-10-24代码合同续作**：Dense/A13B采用语言源码、词表及CPU合同完成本批；见reading/hunyuan-dense-a13b-code-v1.md。直接Lab146实现及正式集成，其他混元/家族/多模态/Datawhale与整书公开范围保持；正式319+7，Goal active。


> **2026-10-24续作**：Dense/A13B原文、模板与三候选/Lab146完整设计完成研究批，见reading/hunyuan-dense-a13b-intake-v1.md。正式仍319+7；完整采用源码/小配置合同、Lab146实现及正式集成待续。其他混元语言/多模态、其他家族、Datawhale与整书公开验收范围不缩，Goal active。


> 2026-10-23续更：Large模型/带读/Lab145三正式页、两交互与69资源本地验收完成；正式319+7，337测试/一构建、576交互状态与搜索/书签/下载通过。下一继续早期7B/A13B及既定混元语言/多模态分支、其余家族/Datawhale和整书公开。详reading/hunyuan-large-formal-v1.md；完整训练/GPU仍按批准设计，不新增云费。

> 2026-10-23续更：Lab145原创便携实现/有限CPU验收完成；512世界/3072题、训练6与2+4及44token生成恢复、26坏checkpoint、62成员包外验证通过，6实际测试题0正确。正式仍316+7；直接下一Large三正式页/交互下载与本地验收。三seed完整训练/多GPU仍设计，其余整书范围不缩减。详reading/expert-cache-lab-v1.md。

> 2026-10-23续更：Large采用源码累计完整与有限CPU合同完成，最终8模型/1键归一化/5分词组通过；新版两候选与Lab145完整设计已保存，直接下一Lab145便携实现与正式集成。全批31前向尝试/29完成、1反向、0更新，不代表原模型能力；0GPU/费用，正式316+7不变。详reading/hunyuan-large-code-v1.md，其余家族/多模态/Datawhale与整书公开范围保留。

> 2026-10-23续更：MiniMax22页/623最新源锁对账，转混元Large：18文本/10原页、候选与Lab145完整设计和有限算术完成，正式316+7未变。下一固定源码/缓存/词表/损失合同、Lab145实现及正式集成；后续家族/多模态/Datawhale与整书公开不缩小。详reading/hunyuan-large-primary-v1.md。

> 2026-10-23续更：MaxProof/Lab144两正式页、两交互与128资产本地验收完成；正式316+7，331测试/一构建、675DOM状态、搜索/书签/下载通过。下一核MiniMax既定范围与缺口，再其他家族/多模态/Datawhale和整书验收公开。在线/P/R GPU保持扩展设计，完整训练/GPU可选；详reading/maxproof-formal-v1.md。


> 2026-10-23续更：Lab144在线CPU搜索/PATCH/排序/token预算/恢复/回放完成本批；两题16候选均无有效证明，16token仅接口诊断。121成员包外10命令0、五模型SHA一致、9JSON同字节。下一MaxProof/Lab144正式集成，再整书其余范围；正式314+7不变，GPU/完整训练仍可选设计。详reading/proof-population-online-v1.md。



> 2026-10-23续更：Lab144神经训练入口及G/V/F各3更新、G1+2恢复、八组有限检查完成本批；RL全零奖励正确0更新。81成员训练包外8命令0/8产物同，v2仅2文档修订。下一在线神经搜索/PATCH/排名/实际token预算与全Lab正式集成；正式314+7不变，整书其余范围继续。详reading/proof-population-neural-v1.md。



> 2026-10-23续更：Lab144标准库核心已完成本批；640题/6400配方、11组检查、51成员包外9命令0/21输出同字节。神经G/V/F/RL、真实分词器与训练恢复、全Lab包/正式集成仍下一。正式314+7不变，其余整书范围继续；完整训练/GPU可选，详reading/proof-population-core-v1.md。


> 2026-10-23续更：MaxProof补34–71页，累计71文本/37原页；12解答读完但未比赛重评，10题有限精确核验与两个独立失败见证。v2补单点直线类别，原证据保留。新版候选/完整设计在maxproof-outputs-v1，下一直接Lab144内核/数据/搜索/恢复/必要模型与正式集成。正式314+7不变，其他家族/多模态/Datawhale/整书验收公开继续。

> 2026-10-23续更：MaxProof已读报告1–33/71文字、15原页与博客155行/6图；八节候选/设计、231原创算术完成本批。34–71完整解答未读，Lab144与正式页未制作；正式仍314+7。来源算术、图表和协议差异保留，详reading/maxproof-methods-v1.md；下一续读D，再实验/正式集成与其余整书范围。

> 2026-10-23续更：Speech/Lab143两正式页、两交互、64下载资产完成最终v2本地验收，正式314+7；326测试/两构建、完整浏览器/搜索/书签/下载通过。修复混合换行插入与320矩阵表头越界，保留失败/旧图。下一MaxProof实读及其他家族/多模态/Datawhale和整书验收公开；程序信号未听，完整训练/GPU不新增强制实跑。详reading/minimax-speech-formal-v1.md。

> 2026-10-23续更：Lab143原创1024+64数据、八模型变体有限检查、完整训练入口/设计与57成员便携包完成；外部8命令0、14输出同字节，正式仍312+7。下一Speech/Lab143正式集成，再MaxProof/其他家族/多模态/Datawhale与整书验收公开；程序声音未听，完整训练/GPU不新增强制实跑。详reading/reference-voice-lab-v1.md。

> 2026-10-23续更：Speech报告20文本页/9原页与指定发布/演示文字阅读、135密度积分/32离线合同、8节候选及完整实验设计完成；正式仍312+7。公开集粤语62/38、葡语70/71重复已记录，未听音频。下一Lab143便携实现与Speech正式集成，再MaxProof/其他家族/多模态/Datawhale和整书公开。详reading/minimax-speech-primary-v1.md，完整训练/GPU不新增强制实跑。

> 2026-10-23续更：Music3/Lab142两正式页、两个交互和59下载资产完成本批本地验收，正式312+7；321测试/构建/浏览器/搜索/书签/移动/下载通过。首次音频请求取消汇总失败保留，阶段复现证明元数据重载取消，完整字节/播放/跳转通过；未实际听辨。下一Speech/MaxProof、其他家族/多模态/Datawhale与整书验收公开，完整训练/GPU不新增强制实跑。详reading/minimax-music3-formal-v1.md。

> 2026-10-23续更：Lab142原创192世界/RVQ/层次AR+Flow有限诊断/完整设计/52成员便携包完成本批，包外9命令0/17输出一致；正式310+7。下一Music3/Lab142正式页交互下载验收，再Speech/MaxProof、其他家族/多模态/Datawhale和整书公开。新WAV未听，完整神经训练/GPU不新增强制实跑。详reading/music-hierarchy-lab-v1.md。

> 2026-10-23续更：Music3固定一手/采用源码、574隔离检查、8节6答案候选及完整8节实验设计完成本批；正式310+7。下一Lab142原创RVQ/音乐素材与便携实现，再Music3正式集成；Speech/MaxProof、其他家族/多模态/Datawhale和整书公开继续。新音频未试听，完整训练/GPU仍设计不新增强制实跑。详reading/minimax-music3-primary-v1.md。

> 2026-10-23续更：H3/Lab141两正式页、两个交互、171下载和本批本地验收完成，正式310+7；317测试/构建、浏览器/搜索/书签/移动与下载通过，工具参数失败和1张无效截图保留。下一Music3原文/配置/源码/音频，再Speech/MaxProof、其他家族/多模态/Datawhale和整书验收公开；完整训练/GPU不新增强制实跑。详reading/minimax-h3-formal-v1.md。

> 2026-10-23续更：H3采用Ref2VA阅读、Lab141原创192世界/768请求/74820参数有限诊断、完整8节设计及165成员便携包完成本批，包外7命令0/140输出同字节；正式仍308+7。下一H3/Lab141正式页与交互/下载/本地验收，再Music3/Speech/MaxProof、其他家族/Datawhale和整书公开。完整训练/GPU仍设计不新增强制实跑。详reading/av-layout-lab-v1.md。

> 2026-10-23续更：H3固定一手与历史正文/5图、采用实现行段、最终621项隔离CPU检查、8节6答案候选及8节完整实验设计完成本批；正式仍308+7。H3下一Ref2VA/预处理和Lab141/正式集成；Music3局部/Speech演示/MaxProof未读及其他家族/Datawhale全范围继续，完整训练/GPU不新增强制实跑。详reading/minimax-h3-primary-v1.md。

> 2026-10-23续更：M3/M3.1、MSA、Lab140三正式页/两交互/37下载完成本批本地验收，正式308+7。313测试及一次构建、移动/深色/搜索/书签/下载通过；首集成锚点和截图/搜索验收脚本问题均留记录。下一其余MiniMax多模态/相关研究的原文与既有阅读对账，再其他家族/Datawhale、整书验收与公开。完整训练保留设计，不新增强制实跑。详reading/minimax-m3-formal-v1.md。

> 2026-10-23续更：Lab140原创512世界/严格CSR/97280参数CPU梯度与三步恢复、31成员包已完成本批；包外六命令0、15输出同字节。MSA接口文档差异已定点澄清，正式305+7。下一M3/MSA/Lab140三正式页、交互/下载/浏览器验收，再全家族/多模态/Datawhale与整书验收公开。完整训练/GPU为设计。详reading/sparse-block-lab-v1.md。

> 2026-10-23续更：M3/M3.1/MSAv2一手研究80源、30文本页/21原页、12静态图/两动画各5帧，253CPU检查及两候选/8节设计完成本批；正式305+7。M31公开权重索引已核。下一定点接口合同、Lab140便携实现与M3/MSA正式集成，再其余MiniMax/多模态/家族/Datawhale和全书验收公开。训练/GPU仍设计不新增强制实跑。详reading/minimax-m3-primary-v1.md。

> 2026-10-23续更：M2.1/2.5/2.7对照与Lab139两正式页、两交互、59下载完成本批本地验收，正式305+7；308测试、浏览器/移动端/搜索/书签/下载通过，范围与失败保留。下一M3/M3.1原文/采用源码媒体，再其余MiniMax/多模态/其他家族/Datawhale及整书验收公开。大训练仍设计不新增强制实跑。详reading/minimax-followups-formal-v1.md。

> 2026-10-23续更：Lab139原创256世界/程序选择/有界CPU诊断及56成员便携包完成，包外7命令通过；正式仍303+7。下一M2.1/2.5/2.7与Lab139正式内容/交互/下载/浏览器验收，再M3/M3.1/多模态/其他家族/Datawhale与完整首版公开。100步三seed/多GPU为完整设计，不新增强制实跑门槛。详reading/selection-lab-v1.md。

> 2026-10-23续更：M2.1/2.5/2.7独立来源/35张静态图（2部分）/版本合同/精确选择算例及8节候选设计完成本批，正式仍303+7。下一可运行原创世界与选择实验、后续版本正式集成，再M3/M3.1/多模态/其他家族/Datawhale与整书完整验收公开。未采用演示及中译正文不计通读。详reading/minimax-m2-followups-v1.md。

> 2026-10-23续更：M2/Forge/Lab138三正式页、两交互、29资产与本批浏览器/下载验收完成，正式303+7；完整设计在实验正文。下一M2.1/2.5/2.7及之后独立发布物/源码/媒体，系列报告不替代独立审阅。所有其他家族/多模态/Datawhale/整书最终验收公开不变。详reading/minimax-m2-formal-v1.md。

> 2026-10-23续更：Lab138已实现512请求合同、祖先前缀三路径、全梯度/五步诊断恢复、虚拟队列恢复与27成员便携包；外部五命令通过，失败保留。新版候选在prefix-lab-v1，直接下一正式M2/Forge/实验三页和交互/下载/浏览器验收。正式300+7，其余版本/家族/多模态/Datawhale/整书公开范围不变。完整计时、在线训练与DDP仍设计。

> 2026-10-23续更：M2固定源码/模板/5英文指南及23媒体已读；原版本失败保留，一处兼容小配置8前向1反向0更新、16模板/14解析核查完成。新版候选与完整实验设计在minimax-m2-code-v1；下一便携Lab138与正式M2/Forge集成，共享前缀张量仍待做。正式300+7；其他版本/多模态/家族/Datawhale/整书公开全范围不变。详reading/minimax-m2-code-v1.md。

> 2026-10-23续更：M2系列v2原报告35文本页/18PNG（10图4表10式）与发布正文/配置研究完成此范围；1215调度/45lag/16前缀算术通过，两候选和完整后续实验设计落盘。正式仍300+7。下一固定M2源码/模板/采用指南、23博客媒体、便携实验与正式集成；其余版本/多模态/家族/Datawhale/整书公开不变。详reading/minimax-m2-primary-v1.md。

> 2026-10-23续更：MiniMax‑M1/CISPO/Lab137三正式页、两交互/25下载完成本批本地验收；300内容+7导航。300测试/一次构建、浏览器与44实看PNG、最终v2真实下载外部五命令同参考，新增20前向197反向3诊断调用不作完整训练。下一MiniMax‑M2固定一手/采用源码与原创实验，全部后续家族、多模态、Datawhale和整书公开保留。详reading/minimax-m1-formal-v1.md；以下旧定位为历史。

> 2026-10-23续更：Lab137数据/奖励/398976参数模型损失/固定batch恢复、完整训练设计与25成员便携包完成本批；真实解包五命令同参考，模型三诊断合59前向590反向9更新调用，不是完整RL。正式仍297+7，下一M1/CISPO/Lab137正式交互下载与网页验收，全部后续家族/多模态/Datawhale/整书范围保留。详reading/cispo-lab-v1.md。

> 2026-10-23续更：M1/CISPO v1的22文本页/8PNG、采用发布物与90场景270有限差分、两候选和完整CPU至8GPU训练设计完成研究批；正式仍297+7。下一Lab137便携练习及适当有界实现，再M1模型/CISPO带读/网页验收，后续所有家族/多模态/Datawhale与整书范围保留。详reading/minimax-m1-primary-v1.md。

> 2026-10-23续更：MiniMax01模型/带读/Lab136三正式页、两交互/13下载完成本批有界验收，现297内容+7导航。296测试、v1/v2/v3构建、真实浏览器与最终v2下载解包新算术/预算各1次；v3补长命令代码框/复制/三宽滚动，训练仍为设计。下一MiniMax‑M1/CISPO固定报告及采用源码实验，再其余家族/多模态/Datawhale与整书公开范围。详reading/minimax01-formal-v1.md；以下旧计数/下一步为历史。

> 2026-10-23续更：Lab136算术/ID响应适配/请求导出、完整CPU至多GPU训练与资源设计及12成员便携v2包完成本批；实际3算术run、180合成计分对照，不包含模型训练。新版模型/论文候选已衔接，正式仍294+7。下一MiniMax01正式导航/交互/下载/浏览器验收，再全家族、多模态、Datawhale与整书范围。详reading/lightning-lab-v1.md。

> 2026-10-23续更：MiniMax‑VL三核心文件/CLIP采用850行、41尺寸坐标/3合并参考、真实处理器与分词器完成有界检查；CPU视觉明确替代Flash且语言端仅捕获，已记录静默漏图等失败。新版模型与视觉伴读各8节6答案，正式仍294+7。下一MR-NIAH适配与完整Lab136设计/包/正式集成，再全家族、Datawhale与整书范围。详reading/minimax01-vision-v1.md。

> 2026-10-23续更：MiniMax旧Text源码累计1701行/原生模型889行、14范围账和两个8节6答案候选完成本批；真实小模型35入口33完成/1反向，缓存失败与显式诊断分开保留。正式仍294+7。下一VL处理链、MR-NIAH适配、完整Lab136/正式验收；所有家族、多模态、Datawhale与整书范围保留。详reading/minimax01-code-v1.md。

> 2026-10-23续更：MiniMax01 v1的68文本页/48页PNG/1细节、10固定文件范围/4许可重复映射、原创243组分块算术和MR-NIAH有界计分核查完成研究批；带读候选未正式集成，仍294内容+7导航。下一Text剩余缓存/解码与VL处理链、真实响应适配、模型专题和完整Lab136/正式验收，再全家族及其余整书范围。旧47记录对账不重复记新通读；详reading/minimax01-primary-v1.md。

> 2026-10-23续更：GLM53模型、SAO/mHC带读、Lab133/134/135六正式页/三交互/26下载完成本批有界验收，现294内容+7导航；293测试、30浏览器状态/220数值、41接受截图，v4读者命令与自测前提修正核实。下一MiniMax既有阅读对账与官方历史至现代来源；GLM媒体/其他家族/多模态/Datawhale/整书与最终公开范围继续。详reading/glm53-formal-v1.md，以下旧计数和下一步属历史。

> 2026-10-23续更：原创Lab133选择器432场景及三种子各1024步真实门训练完成，负结果/图表/便携包如实保留。下一GLM53/SAO/mHC与Lab133/134/135正式导航、交互、下载及浏览器验收；正式仍288内容+7导航，其余全书范围不变。详reading/indexpool-lab-v1.md。

> 2026-10-23续更：Flash固定配置4次实际加载及随机小模型缓存/图片/预解码视频链路已核，视频多束已知失败如实保留；正式仍288内容+7导航。下一原创IndexPool133及GLM53/SAO134/mHC135正式集成，其他全书范围不变。详reading/glm53-pipeline-v1.md。

> 2026-10-22续更：mHC v2共19页文字/14页PNG实际阅读，带读候选/Lab135及Flash两类12组前向梯度对照完成研究批；正式仍288内容+7导航。继续Flash配置迁移/缓存/视觉、IndexPool133和SAO134/mHC135/GLM53正式集成；其余全书范围保留，详reading/mhc-primary-v1.md。

> 2026-10-22续更：SAO14页文字/14图像全文核读、带读候选/Lab134原计算与设计完成研究批；正式仍288内容+7导航。下一mHC/Flash配置缓存视觉、IndexPool133及SAO134和GLM53正式集成；全书其余范围保留，详reading/sao-primary-v1.md。

> 2026-10-22续更：GLM5.3/Flash两博客/11图、四固定发布物与选定源码完成本批41条阅读核；8节候选与实验设计，正式仍288内容+7导航。下一SAO/mHC原文、Flash配置/缓存/视觉路径、原创池化实验与正式集成；全书其余范围保留，详reading/glm53-primary-v1.md。

> 2026-10-22续更：GLM5.1/5.2与Bebop三正式页、IndexCache18页全文、Lab132包完成本批有界验收；现288内容+7导航、287测试、39有效最终图。下一5.3/Flash及全家族/多模态/Datawhale正文Notebook练习媒体与整书验收，以下早期计数/下一步为历史，以reading/glm-next-formal-v1.md和本条为准。

> 2026-10-22续更：GLM5.1/5.2官方博客、Bebop30页、32文件范围与Lab132完成研究批；两个候选稿尚未正式集成。正式仍285内容+7导航。下一IndexCache全文（目前仅摘要），再两稿/Lab132三页/交互/包/网页验收，5.3等其余范围继续。当前证据以reading/glm-next-primary-v1.md及glm-next-primary-acceptance-v1.json为准，不把旧下步/计数当现状。


> 2026-10-22续更：GLM-5三正式页、两交互、Lab131包完成局部验收；现285内容+7导航，277测试与最终30图/56状态核。下一GLM5后续现代原文与全部其余范围；以下先前计数/下一步为历史，当前以本条及reading/glm5-formal-v1.md为准。

> 2026-10-22继续：GLM-5 v2原报告40页/26PNG及选定发布物、Lab131和两候选稿完成本批研究；正式仍282内容+7导航。下一三页/交互/便携包验收；5.1/5.2/5.3及全书其他范围继续。详reading/glm5-primary-v1.md。以下较早“下一GLM-5报告”是上一批定位，已由本条推进。

> 本表2026-10-22续更：GLM-V三正式页、两处课程采样交互与Lab130包完成有界验收；现282内容+7导航。271测试通过，取消无条件Inter Latin字体预加载并核六页字体/控制台，CSS与字体保留；大chunk及整书其余性能/许可门槛仍待。下一GLM-5原报告与其他现代分支。

2026-10-21，核对起点提交`356fa3c6354c2a28cafc90655c76d9b031c3dc04`。依据`PROJECT.md`与`EDITORIAL.md`，本表保持完整首版目标，不以已经存在的章节反推或缩小需求。它是当前制作顺序与证据缺口，不是发布批准。

## 当前入口及证据强度

现有目录元数据为180课程、24模型专题、36原文带读、41实验页、1资源页、7导航页，合282内容+7导航。17个课程编都有正式页面；这证明存在入口，不证明每项原计划都已经覆盖或审完。

第17编十课已完成两批全文复读，原文采用范围、数值、实验和网页检查仍分别以实际记录为准。本批进一步核对了资源页、三个综合项目的资源指南和指定跨编段落，补两处说明错误并完成资源页双向连接。不能把这些检查扩大成前16编重新全文审校、所有代码通用正确或所有设备实跑。

## 继续制作与收口顺序

| 批准要求 | 当前能证明的内容 | 还需要完成的工作 |
| --- | --- | --- |
| 零基础至深入的17方向主线 | 当前每编有正文；逐章有已保存的研究/实验/局部验收。第17编已完成本次两批全文复读。 | 逐编对原课程计划核知识覆盖与先修跳步，清掉真正的占位/断链/过期状态；不能只数180页。 |
| 模型家族关键演进与现代覆盖 | 当前24个model入口覆盖Pythia、TinyStories、SmolLM、DeepSeek-V3、MiMo、早期Claude、Qwen3、GPT/gpt-oss、Kimi、Gemma/Gemini、Llama、OLMo等指定版本。 | 现有入口不代表家族完整。已有GLM历史、4.5与GLM-V入口，其他现代演进待续；当前没有MiniMax、混元、Seed、Mistral/Ministral、Phi、Granite、Nemotron的专门model页；SmolVLM、Tülu/Molmo等分支及Meta Muse线索也须独立接续。先找既有阅读，避免把历史成果重列成全未读。 |
| 原文/博客精读及互链 | 36个paper入口，课程还有按章采用的原文来源；下载、局部读取、全文读取各有不同记录。 | 核已批准Playbook、模型报告、数据/系统/端侧/可解释性等范围。采用过数据卡或实验数据不等于写完原报告带读；TinyStories现有27页/24图原文记录与三正式入口，采用范围和本书算术仍与论文模型结果区分。 |
| 相关Datawhale教程逐篇读，含Notebook/练习及版本去重 | 先前盘点的962个JSONL台账文件可检查；旧Git文件记录格式下，当次汇总4495个唯一repository/commit/path键，均具有该格式要求的范围和笔记字段。 | 该数不是教程数或全语料覆盖率。另284条full_text_read记录不符合这个Git文件统计器格式，例如论文分页记录使用source/version/url；不能因此宣告未读或无效。需分别按格式、固定清单、相关性与重复映射对账，并核Notebook文字/代码/练习及视觉范围。 |
| CPU至多GPU完整实验设计与可检查产物 | 三综合项目的设计、有限CPU/状态证据及资源边界已存在；本批补齐适配器权重与NCCL平台条件。 | 继续逐实验核数据/环境/命令/恢复/评分/低资源替代的一致性。用户没有要求默认付费云GPU或全量大训练，未实跑部分保持设计与未知。 |
| 来源、许可与修改说明 | 当前Lab115—124十个包共2984成员均含与根目录一致的LICENSE和THIRD_PARTY_NOTICES；现有来源身份和排除上游资产边界可核。 | 这只是本批十包的文件/来源检查，不是整仓许可结论。全书其余包、复制配置/片段、字体、音频再分发和改编文件仍需按实际资产闭合。B音频完整听核已有用户确认，不重新询问。 |
| VitePress/Vue完整读者功能 | 已有搜索、导航、公式、交互、字号、收藏/书签、进度和移动端分批证据；本批目录关系及静态渲染有效，Inter强制预加载已移除且字体/样式保留。 | 最终整书构建、统一版本的桌面/手机/键盘/资源检查；大chunk及搜索体积/初始化性能、其他异步交互的跨页锚点总审；不能拿局部检查代替整站。 |
| 完整后公开仓库和GitHub Pages | 当前仍为私有持续备份，不创建公开半成品。 | 其余门槛闭合后再公开、部署并检查最终线上域名、资源路径、下载与读者功能。尚无本首版公开验收证据，Goal不能complete。 |

早期模型资料队列只覆盖过11组，容易漏掉批准范围。上一批已将缺少登记的八个家族、Meta Muse和专用模型方向加入`model-source-inbox.json`，不填造URL或已读状态，不改旧条目的实际阅读历史。空入口表示尚待接读，不表示没有官方资料。

下一项GLM-5报告2602.15763与后续现代来源；GLM-V三正式页/两互动/17成员Lab130包有界验收见reading/glmv-formal-v1.md。原42页/20图3表/47文件与3旧Datawhale对账范围沿用，不重复计全文；本批包仓库外CLI增加1390二元穷举，0模型运行。104UI状态/648数值、阅读/搜索/下载和字体按需加载已核，视觉训练仍仅设计；之后全部家族/多模态/通读与整书总验收。GLM-4.5三正式页/两交互/25成员v1包完成本批有界验收（reading/glm45-formal-v1.md）；原26页13图12表与19文件范围沿用，7旧Datawhale仅对账，不新增全文信用。纠正两种目标值混淆，科学程序原件无改；新增84标量反向/更新非语言模型训练。3SFT/6RL和49152四类主采样仍仅设计，博客JS壳/README不代替报告。ChatGLM/2024家族/Lab128三正式页与两互动、v1包已完成本批有界验收（reading/chatglm-formal-v1.md）；阅读范围沿primary台账，不重复计1篇全文或45旧记录。Lab128系统90格/90预热/270计量均仅设计。GLM-130B两正式页、梯度/更新互动与v3包已经完成本批有界验收（reading/glm130b-formal-v1.md），不重复计原论文全文；Lab127主9与可选9模型训练仍仅设计。原始GLM两正式页与Lab126已完成本批有界验收（reading/glm-formal-v1.md），不重复将旧全文记录计为新阅读。TinyStories本批有界验收见reading/tinystories-formal-v1.md，不重复当作待接读空白。随后按模型资料队列补具备独立教学价值的家族演进与多模态分支。各批仍保留完整目标与逐批私有提交。

本次元数据快照和统计在`part17-crosslinks-resources-v1/static-v1/report.json`与`reading-metadata-inventory.json`。它们没有将任何上游材料新标成已读，也没有更改旧实验结果。
