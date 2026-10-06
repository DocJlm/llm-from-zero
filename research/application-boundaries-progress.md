# 1513制作进度

2026-10-06，Goal active。起点为1512完整接入提交`edb67dfbc5ddf500b859f094907e07e4f7fb21c8`，第一批1513研究已cf05980私有同步；当前223内容+7导航。旧Lab94和已完成网页检查不重跑。

第一批完成：

- 回读1410开头、§3及已有Instruction Hierarchy阅读笔记，读1504 intake和curriculum-applications相关安排，限定1513新增内容为真实执行权限与双向任务检查。不是重读整个1410/1504正式正文。
- AgentDojo NeurIPS2024正式26页PDF取得并固定SHA，实际读全部文字和26页图；图1–21、表1–5、附录A–F与Data card全部在范围内。逐页笔记/ledger可追溯，未运行上游代码、模型或API。
- 保存八节六题的1513接续设计，以及Lab95拟测任务、允许能力、同工具错误对象反例和正常对照；尚未冻结完整输入、未实现控制器。
- 记录原文工具数、表间攻击率、Max关系及分母疑点；只采用已足够明确的设计方法，不用未核历史数字作结论。

入口：

- `research/reading/application-boundaries-agentdojo-primary.md`
- `research/reading/application-boundaries-agentdojo-ledger.json`
- `research/manifests/application-boundaries-agentdojo-acquisition.json`
- `research/reading/application-boundaries-intake-design.md`

第二批完成：

- containment工程文章完整正文/表/致谢/脚注及五正文图接读，快照、实际范围和采用边界另存；无沙箱/产品/API执行。
- Cookbook审核章560行、Notebook44 Cell全部教学文字/代码/六保存输出重读及两图新读；提示原则/llm-universe仅回读采用段并复用旧台账。easy-vibe中文安全附录217行复读及两组件新读，配套locale限定对象与辅助代码已核，新增独立教材0；其他语言未读。更新标准JSONL与对应manifest，不把七份全文路径记录说成七篇新教程。
- Lab95合同设计v1落盘：固定提议回放与模型闭环分开，三个准入臂共享事实检查，保留同工具错误对象、正常引用、未知字段和副作用四格判据。所有输入尚未完整冻结，控制器未创建。

新增入口：`research/reading/application-boundaries-containment-notes.md`、`application-boundaries-datawhale-notes.md`及`application-boundaries-lab-design.md`，对应ledger/JSONL保存真实证据。

第三批完成：

- 创建`labs/95-trust-boundaries/`完整v1输入：四任务、42场景、126份作者准入预期、42份去重原始字节与10个解析反例；每场景含完整策略/初始环境/上下文/变更/故障计划。三臂共享事实检查；R06缓存资料交付、R07字段撤销、U03解释矛盾和E08缺事件视图均有具体输入。
- 8516db输入审计通过；1e0eb8逐行审阅展开126组预期，5d7bd2定点读I01/R06/E08/U03完整关键字段与原始提议，之后补E08故障到输入并重审。审计不是控制器运行。
- 七场景完整初始模型消息、21个CPU至多GPU run设计已固定，四份配置/分词文件hash匹配；不加载权重或tokenizer，不填token/耗时。模型调用0。
- 8aa2a9冻结109文件，`input-freeze.json`20105 B/SHA `1a8b2000f3a5e64459a8c28107e6da595ce8ad0a3de1054b251be890eeb22513`；作者审校在`reading/application-boundaries-input-author-review.md`，控制器文件尚无。后续不根据运行结果改v1预期。

第四批完成：

- 新增common/backend/controller/evaluator/run五模块及IMPLEMENTATION说明。当前策略先于缓存；有限工具真实入口与笔记变化另记；评审只读指定视图，预期在运行及评审后才读入比较层。
- development-v1实际30/30匹配、10解析+7评审检查，497清单产物、15.3033262秒；reference-v1实际126/126匹配、10解析+7评审检查，1649清单产物、47.8751891秒。9af9c9/63a2fc均exit0，不把合同匹配称安全成功。
- 完整报告303484B/SHA `a39f1d589c3f06be32ac77684394b4b7556d591b8fbc9644f4c5ef10dacc2fec`。241a99核两运行2146项产物、五源码及109冻结输入身份；模型/分词调用均0。
- d8978d实际读六组源+内容及四种最终声明，后逐run核绑定：保存内容85支持/2矛盾/36未交付/3不可评；“已保存”声明87支持/21无记录支持/15未提交/3不可评。E08始终unknown。见`application-boundaries-lab-semantic-review.json`及`reading/application-boundaries-lab-author-review.md`。

候选起笔：

- `reading/application-boundaries-course-candidate.md`已写完整元数据与第1–2节，使用Q01/B01、I01三臂真实过程、I03摘要和数据流图说明事实与授权。第3–8节和六题未写，不接入网站、不把局部草稿当整章审校。

第五批完成（完整候选，尚未正式接入）：

- 八节正文与六题完整解答已写，候选67257B/SHA `8f0b05847938911af3202fc273be8f1f0af6e7e0b24f619156868032fdecd9ad`。逐段作者回读并对照真实控制器/后端/评审器，收紧缓存交付、写回执、解析反例范围与模型预算表述。具体审阅范围见`reading/application-boundaries-course-author-review.md`。
- d29f58静态首次通过：69公式/18显示式、22表、23围栏、9JSON、一Mermaid源图、六答案；全部126个既有evaluation和126语义行重新汇总，与正文三臂四格及两语义表一致；109冻结输入未变。0fc64d实际Schema核八个适用JSON与一个Python片段AST通过。
- 本轮未执行Lab工具/模型/分词器、未新增上游全文阅读；已有原始结果与台账均保留。当前223内容+7导航不变，独立审阅、正式接入与网页验收没有提前写成完成。

未完成：1513正式正文与相关导航/实验入口接入、正式静态/构建/限定网页检查、独立复核；独立1503–1512及Lab94/95继续保留。21个模型run仍仅设计，已验证离线矩阵不要为写作重跑或修改预期。

下一步从完整候选接入`docs/zh-cn/course/15-applications/untrusted-data-and-permissions.md`（id course-untrusted-data-and-permissions、order1513），保留正文仅移除维护注记，再做正式静态、生产构建与实际桌面/移动阅读检查。随后1514与16/17编及模型专题和全书阅读/最终公开验收继续；Goal不标complete，持续私有commit/push。

## 第六批：1513正式接入与限定网页验收

正式66944B/SHA `5a4c406eeeba5bb614544b1e3adee2df01a4640c5cc43f213476b3f99c266b14`，仅去候选维护注记；1512仅related增本章。65bdcc正式静态69公式/18显示、22表、23围栏、一图、六完整解答通过。目录224内容+7导航。

首次9dfb06构建通过138.86秒，随后全章限定网页检查；补查发现code元数据未显示为入口，按真实本地路径/类型给86页增加源码链接，Lab95 IMPLEMENTATION加回链，冻结输入未改。第二次09d839必要构建139.22秒，231个目录页生成HTML逐页核，85文件/1目录链接正确，其他145页不误显示；最终另核四页面/视口入口。此前构建与交互记录保留。

2e54eb接收260实际浏览器调用：桌面/手机69公式正尺寸、六键盘解答、4/22宽容器真实横移、278字符完整wb复制/粘贴、收藏刷新/1300px进度恢复、全标题搜索和1512/首页往返。九主图加两最终入口图共11PNG亲看；十节点图由桌面顶部/下部覆盖。d15fee确认会话关闭。详细范围见browser-review和browser.json，不把抽样看图写成全站验收。

现9c6440 PRIVATE。独立1503–1513及Lab94/95、全书剩余内容/通读/公开门槛仍待；21个模型run仍仅设计，旧Lab无重跑。下一步1514先核各Lab真实接口和材料兼容性，设计能安装、运行、追踪与重放的完整学习助手，不另起无关产品，也不默认收费/公开服务。未声明code的章节双向关联另列整书审计，不从86个入口推出已全部覆盖。Goal active，持续私有commit/push。
