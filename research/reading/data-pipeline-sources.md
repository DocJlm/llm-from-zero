# 801–802 / Lab34：来源、实际阅读与验证

2026-09-20。本批仅创建data-pipeline研究/草稿与Lab34；不改docs、旧实验、共享环境或网站。

## 既有资料复用

先检索并重新查看已有 `smollm-playbook-notes.md`、`smollm-paper2-notes.md`、`smollm-blog-config-notes.md` 的相关内容。本人此前完整通读的SmolLM2报告、SmolLM/3博客、Smol Training Playbook已在原台账记录；本次仅复用数据选择应依目标评测、不同配方不能直接跨条件比较等认识，没有增加这些来源的全文计数。

首次批量读取既有笔记与web返回合在一起被工具截断，未将截断输出冒称新全文。随后单独读取SmolLM2前27行、博客/配置前55行作为索引复核。当前检索未找到本人的独立OLMo/FineWeb原报告全文记录，Datawhale或Smol转述不计作原文通读；本批不扩大到OLMo家族研究。

## 新增一手材料：精确范围

### FineWeb数据卡

仓库 `HuggingFaceFW/fineweb`，HF数据集提交 `9bb295ddab0e05d785b879661af7260fed5140fc`。

- 固定文件：[README.md](https://huggingface.co/datasets/HuggingFaceFW/fineweb/blob/9bb295ddab0e05d785b879661af7260fed5140fc/README.md)。获取44,256 bytes，SHA256 `2fb3e49e8aa62a7429b07b557cc49d578292174843fb6aa561b5fbe6afbff01c`。
- 首次整份打印被截断，不算完整阅读。随后明确打印并读完743–895行，重点768–882：结构字段、实例、来源、处理步骤、自动标签、PII/偏差/限制及许可；目录行只是定位。未读完所有frontmatter与crawl统计表，不声称整卡全文。
- 采用事实：原ID/URL/crawl/date/WARC路径不同用途，语言分数与token数为派生字段；卡标ODC-By并链接CommonCrawl使用条款。没有读取CommonCrawl全条款，因此正文只转述卡的关联要求，不作具体合法性判断。
- 卡正文仍写96个2013–2024快照，而frontmatter含2025文件；不混用成当前精确数据规模。本章不依这些数量讲训练资源。
- 方法/限制复核：语言filter/行与文档启发式/逐crawl MinHash；明确可能残留PII、偏差及代码稀少。本书仅引用字段和方法范围，不复制原始样本、不下载语料、不运行上游库。

### FineWeb官方技术博客

Space `HuggingFaceFW/blogpost-fineweb-v1`，提交 `1b55b511817f80d5ceaa822a58070ed3685831c5`，`src/index.html`获取62,896 bytes，SHA256 `3a405903e0017b0b0e7ef45dfd0e05e96e638005922441fb973bc1b468e3d12a`。

实际读官方渲染页 <https://huggingfacefw-blogpost-fineweb-v1.static.hf.space/index.html> 返回的正文13–269行，包括原始数据、质量/消融定义、文本提取、基础过滤、去重全部小节、附加过滤和FineWeb-Edu开头；重点完整读93–175的去重/全局与逐crawl对照。后来材料没有读完，原图/互动曲线未视觉核验；不声称整篇或其论文已读。

正文采用其按词5-gram/MinHash候选方法，并说明与Lab34精确Jaccard阈值不同。不搬用其训练得分、图上数值或改善幅度。作者关于大规模全局更强去重未必更好的观察用于研究背景，不作为我们这22条材料能验证的结论。

### ODC-By 1.0 原文

<https://opendatacommons.org/licenses/by/1-0/>。读取页面0–143行，含preamble、定义、2.0覆盖范围、3.0授权、4.0条件以及5–7开头；实际采用preamble与§2.4数据库和单项内容权利范围差别。没有把未读后续终止/一般条款或其他来源法律文件标成全文。版本本身1.0，读取日期2026-09-20，不是Git提交。

本章教来源/证据/用途/状态分栏，不断言某特定外部训练或再分发行为在任何地区都合法。Lab34素材原创，`scenario_review`仅模拟记录缺口，和真实素材身份分开。

### Python Unicode接口

<https://docs.python.org/3.12/library/unicodedata.html>，当前3.12维护文档页面标3.12.14、更新时间2026-09-16。实际读取返回0–114行，包括normalize/is_normalized/unidata_version与其余API简述；使用范围仅NFC/NFKC和数据库版本，不把链接的Unicode附录计为此次全文阅读。实际运行解释器3.12.10，数据库15.0.0；文档小版本与运行解释器分别记录。沿用501已读规范化前置，独立例子实际运行确认。

## 原创输入与设计时序

先保存 `data-pipeline-design.md`，再编写并运行 `data-pipeline-create-fixtures.py` 生成22条原创字节、manifest、参照题、配置和独立人工oracle；最后生成输入指纹清单。它们均在生产程序的第一次运行前存在。第一次运行只打印真实统计，规则/语料/阈值/salt没有据结果改变。后续程序输入检查补source_group格式约束后保存正式run；正式程序SHA见报告。

oracle只由审查程序读取，生产pipeline不读取。标签是构造材料时已知的意图，并非盲审的人类评测，也不是独立随机抽取的网页总体。r14来源未知是合成情境，r13无效UTF-8是人工字节，没有实际外部未知版权或私密材料。

## 实际结果与检查

- 正式程序SHA `daa40093d10ba6e017842a3c7adf7efd9871bbb6519f79bcff38136c1b33c2e4`。
- 正式报告SHA `8c94f1902cc623763ed0b4f1aa56ae31cc896a5043450c6cb1410320838e5889`。
- 原始22→清理合格17→精确代表15；近重复实际比较105对。最终keep13/exact2/near1/short3/encoding1/provenance1/overlap1，合计22。
- train7/validation6/test0，没有更换salt补测试样本。全部产物仅流程审计候选，不构成完整训练/泛化划分。
- r07/r08：43/48≈.895833，误合并；r01/r09：31/39≈.794872，漏；r05/r06：1/75，漏。人工重复关系TP2/FP1/FN3，precision2/3、recall2/5。
- 必留内容误删r08/r10；应排除内容漏留r16/r21。已知参照命中r15，改写r16漏。原错误完整保留，未写ID例外凑满分。
- 19组标准库行为检查通过，覆盖源hash/UTF8/NFC/缩进/完整行、Jaccard空集/手算、连通传递、真实边、source组不交叉、oracle隔离、重跑/输入重排、坏配置/路径/字节/ID与拒覆盖。
- `verify_saved.py`不导入pipeline/oracle_review：独立重新读原字节、normalize/行处理、集合数、BFS连通组、污染片段、决定、split/hash和oracle算术；从foreign cwd运行CLI后，五份内容文件字节与正式文件完全相同，再运行拒覆盖。
- 两章共5个Python块逐块写临时文件/独立进程运行，结果通过；链接与related ID检查通过。作者已逐篇读完正文及12解答，Jaccard、组件关系、分母、hash角色、许可范围、空test解释逐项核对。脚本只计details容器，不把12个容器当答案正确性证明。
- 作者末检修正文措辞为“15个精确代表、105对”，避免原句让人误以为22条原始记录全部直接比较；加入实际43/48、31/39、1/75以便复核。不影响实验文件或正式输出。

## 本批未覆盖

没有读取完整FineWeb论文/所有博客图表/OLMo一手报告，也没有下载原始预训练数据、训练模型或安装依赖。没有实现HTML提取、MinHash大规模索引、PII通用检测、法律审查、数据混合/打包和训练稳定性。数据与oracle全部是开发材料，未声称无污染或改善模型性能。root接手网页、公式、导航与全站构建；本批不运行共享网站。
