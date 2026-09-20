# Gemini 3 系列模型卡及评测方法阅读

root，2026-09-20。历史报告在独立笔记；本批是版本增量的原文阅读，不把“基于上一代”展开成未公开训练配方。缓存及SHA见`research/manifests/gemini-primary.json`与`gemini-current-cards-supplement.json`；前者是获取时状态，实际阅读状态以本记录为准。

## Gemini 3 Pro

来源：https://deepmind.google/models/model-cards/gemini-3-pro/ 。地址实际返回PDF，缓存虽名`web-20260920/gemini-3-pro-card.html`但开头为`%PDF`；按PDF读，未改冻结文件。10页文字全部读过，原图5、8、10页已看。2025年11月发布、卡在2026年5月更新。独立安全框架报告和评测方法链接暂未通读。

- 新基座而非上一模型的微调；稀疏MoE，多模态输入、文字输出，1M输入64K输出；参数/专家数不公开。JAX+Pathways/TPU，不补具体pod、GPU等价成本。模型卡的“most advanced”属于发布时描述，不能当截至今天排行榜结论。
- 训练类别包含网页/代码/多模态、授权资料、受政策及用户控制约束的用户数据、企业内部获得/产生的数据、合成数据。这里只知道类别，不能据此断言所有用户产品交互都用于训练，也不能据此复制其许可处理。
- RL使用多步推理/解题/证明数据；没有公布足够细节识别PPO/GRPO。数据去重、过滤、条件预训练和后训练被列举，没有各步具体比例和阈值。
- 第5页表混合Elo、编辑距离、任务成功率与Vending净值。Terminal2.0在这份卡为54.2，3.1卡的同一3 Pro列为56.9，不能默默统一。SimpleQA Verified与旧SimpleQA F1不是同一基准；FACTS suite与旧Grounding不同。1M MRCR26.3而≤128K77.0，不说明长输入任务都可靠。
- 自动安全表文本违规降低，图像违规/多语违规/不当拒答增加，人工复核称非严重；保留两层证据。多轮性能退化与越狱仍是明确限制。关键网络技能v1难题11/12与v2端到端0/13是不同测试，不可凭后者说相关能力为零。

## Gemini 3.1 Pro

来源：https://deepmind.google/models/model-cards/gemini-3-1-pro/ 。网页完整正文122—292行及全部表已读（2月19日2026）；评测方法`https://deepmind.google/models/evals-methodology/gemini-3-1-pro`返回3页PDF，全部文字及第3页成绩图已读。

- 继承3 Pro架构/数据/硬件说明，不意味着公开了新训练算法。评测API ID为`gemini-3.1-pro-preview`；默认pass@1，小基准多次平均，非多数票。HLE无工具与搜索+代码分列，搜索域黑名单不证明绝无答案泄漏。
- SWE使用各家自己的运行环境；Gemini Verified10次平均、Pro5次平均。作者修了3道测试环境问题后把3.1分数提高0.6个百分点；这是比较条件的一部分，需注明，不能当原封不动的统一测试执行。相关issue未在本批阅读全文。
- τ2排除airline，并修改各环境提示；BrowseComp是Deep Research+搜索/Python/浏览系统；MMMU-Pro平均Standard与Vision；1M MRCR仍26.3，没有随128K改善一起上升。
- 安全表表头对3 Pro，脚注却提2.5 Pro/Flash-Lite旧卡，存在沿用文字；以表头记录并保留不一致。Deep Think下网络任务计入推理费用反而逊于不用Deep Think，说明更多思考不保证同成本更好。
- RE-Bench人类标准化1.27与1.04不等于正确率；卡的Foundry300→47秒对人类94秒是特定脚本改进，不代表端到端研发加速2倍。其他关键阈值尚未达到是本框架内判断。

## Gemini 3.7 Flash

来源：https://storage.googleapis.com/deepmind-media/Model-Cards/Gemini-3-7-Flash-Model-Card.pdf ，9页全文已读，原图4、5、7、8、9已看。2026年8月；3.6依赖卡已读，3.7独立评测方法与详细安全报告未在本记录通读。

- 基于3.6，描述推理算法改进与Agent视频理解，但没有公开足以实现该改动的方程。1M/64K文字输出；知识截止部分领域2026-03、其他仍2025-01，不能把单一截止日理解成所有事实都已覆盖。
- 成绩图有无工具CharXiv分开，MRCR为128K累计，OSWorld在此47.9、3.8对照表同模型为50.6，口径需查方法。GDPElo同理是动态排行榜，不应跨日期做绝对差值因果解释。促销输入/输出价0.75/3.75到2026年末，2027年计划1.50/7.50；是模型卡历史承诺，发布教程前还须核对价格页。
- 安全明确百分点、好坏方向：文本+1.17pp变差，多语−.48改善，语气−.47变差，拒答+.84变差；“整体相似”不能变成逐项改善。
- 4月2026 FSF同时区分TCL/CCL/预警。CBRN及网络达到CCL预警但未达到CCL；平均分、专家帮助及具体情境影响结论。详细安全报告只是链接入口，不假装已读。

## Gemini 3.8 Flash 与评测方法

来源：https://deepmind.google/models/model-cards/gemini-3-8-flash/ ，2026-09-02发布；网页全部正文及表已读。方法：https://deepmind.com/models/evals-methodology/gemini-3-8-flash ，4页全文及第4页表图已读，SHA `6c9a1793455330efece88254fd0342d8d0680c560f506f67f982bbabc3eed07a`。

- 3.8基于3.7，性能、可调思考预算、1M/64K和部分领域截止更新。未公开专家/分词器/训练超参数。FSF是先判断相对3.7无实质相关能力增量，再依据3.7评估推断，不是表明每项对3.8完整重跑。
- 方法默认单次，OSWorld是例外：3次运行取最大partial score，500步，1080p，加入batch tool，使用8月8日补丁前版本。不能把59.0当标准单次全任务成功率。不同厂商部分分数自报，部分Google重算。
- LVBench方法写无工具、Gemini/GPT1024帧、Claude300帧，表却同时列3.8 agentic87.8/static87.1；前者完整agentic协议未在4页内交代，引用时注明缺口，不把两者合并。HLE-Verified为1811题（668原验证+1143修订），排除689不确定题；与老HLE不是原封同集，部分对手有安全过滤拒绝。
- DeepSWE方法说曾误报Opus为74因四舍五入，而当次PDF表和HTML仍74.0；按固定版本记录这种内部差异，不擅自替换正确分数。3.7的Elo等对照与8月卡不同，只能带日期/来源报告。
- 多语安全+5.4pp、拒答+1.1pp是退步，不能被整体相似概述掩盖；这些为自动评测，人工红队是另一段证据。

## 阅读范围边界

补充依赖卡也逐页阅读：

- **3.6 Flash**：https://storage.googleapis.com/deepmind-media/Model-Cards/Gemini-3-6-Flash-Model-Card.pdf ，7页全文，物理页4、6、7原图（印刷页3、5、6）；SHA `2c54f031b6fdee883e562eaa1a9f5e3d43bee4e81f5dd55edc6b965fba03b4a2`。7月2026、基于3.5，1M MRCR54.0对3.5的26.6、128K91.8对77.3，具体评测方法仍待读。价格表1.50/7.50与后续促销表不同，带日期处理。安全表标题明确percentage point，虽单元格仍用%，因此按百分点理解。文本、多语改善，语气−3.31及拒答+.25退步。人工红队明确属于Google Trust & Safety、在建模团队外；不能误译成公司外。FSF主要据3.1能力界限推断并追加网络评估，不是所有项完整重跑。
- **3.5 Flash**：https://storage.googleapis.com/deepmind-media/Model-Cards/Gemini-3-5-Flash-Model-Card.pdf ，7页全文，原图4、6；SHA `eed86d38a5f69732eea4ef3dd5662e526496a77d1cdf61679319d45461a2c195`。5月2026，基于3 Flash，可调thinking。表中软件/任务能力与3.1互有高低，MRCR1M26.6对26.3几乎相同，128K77.3低于3.1的84.9；不能一句“新一代全面超过Pro”。“多周企业流程”是推荐应用类型，卡本身没有多周完成率实验。安全文本/多语和语气提升，拒答+.8非严重退步。正文图色说明blue/orange与脚注green/yellow不一致，不影响方向但提示模板残留。

3.5/3.6/3.7的各自评测方法与3 Pro/3.7的独立FSF长报告保留待核；3.8 Audio仍只是索引，不能把文字输出Flash的全部规格套给音频家族。

此批未调用API、未运行排行榜任务、未播放外链媒体。官方对其他公司的模型/价格描述仅是线索，写其他模型专题时必须回各家原文。方法文档引用的基准、独立FSF长报告、第三方榜单、服务条款未被本次正文阅读覆盖。图片式成绩表已实际打开核读，不把PDF提取不到文字的空白当没有内容。

## 补齐 Gemini 3 Flash 起点

root实际阅读全文模型卡6页（2025-12），并查看物理4页成绩表、5页安全表；方法PDF3页全文及第3页成绩表。获取清单`research/manifests/gemini-original-flash.json`固定字节：卡SHA `b2800104a47322d76d80a72bfb128ba7f0bacffc419ae9bb630eae289c761ba0`，方法SHA `58d0766bcecebcfc052b10d094aff0110ce542661f3b2f0900a497bc3c45a134`。方法1、2页PNG仅生成未另查看，文字已读。web截图工具只返回引用未显示像素，实际图像读取使用本地PDF渲染后view_image完成。

- 卡明确基于3Pro、1M输入64K文字输出、JAX/Pathways/TPU，但没有参数/专家数/完整训练配方。数据段误写“3Pro Image”而链接3Pro卡，不能据一个模板残留断言Flash由图像输出模型蒸馏而来。
- 表中Flash的SWE78.0高于3Pro76.2，Toolathlon49.4高于36.4，但GPQA90.4低于91.9、Terminal47.6低于54.2、FACTS61.9低于70.5。不能将安全段“Flash less capable”推广为每个任务更弱。MRCR≤128K累计67.2与1M点值22.1，分母条件不同，不能作为同一长度曲线端点。
- 安全表对2.5Flash，文字−3.1%、图文−2.3%、语气+3.8%、不当拒答−10.4%标绿，多语+0.1%标红非严重；原文称absolute percentage，未像后续卡明确写percentage point。采用方向与原单位，不把其与新版不同题集的数字相减。FSF仍依据3ProPreview已评估的能力界限推断3Flash，并非本卡证明所有风险项完整重跑。
- 方法API为`gemini-3-flash-preview`，默认采样；小基准多次均值，SWE五次独立单次运行平均，无多数票。Grok部分分数来自第三方、其他模型有厂商自报/Google重测混合，不是全部同harness。
- ScreenSpotPro Gemini3用ultra_high，GPT5.2用Python，文档直接说不可直接比较。VideoMMMU用HIGH 280tokens/frame及temperature0；OmniDocBench1.5为四子指标平均编辑距离，越低越好；GPT5.2xhigh因error rate高未得到，实际用high，不能称全表xhigh。
- τ2这里包括Retail、修复后Airline、Telecom三类平均，并用3Pro作用户模拟器。3.1方法后来排除Airline，因此90.2与新版列不可直接解读成同协议变化。旧数字随Airline修复更新，也是版本维度。
- 方法明确FACTS suite不可直接对旧FACTS Grounding；MRCRv2当时尚未公开，1M输入按Gemini分词时能放入不代表按其他模型分词也能放入。Terminal的Flash提交在发表时仍pending。原文链接基准与Airline修复原报告未计为全文阅读。
