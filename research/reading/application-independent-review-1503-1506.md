# 1503–1506 与 Lab85–88 独立审阅

审阅日期：2026-10-06。工作目录：`D:\零基础入门大模型`。状态：**独立审阅完成，发现 2 项 P2，尚未修复；不是章节修复验收或全书验收。**

## 1. 范围、独立性与结论

本次只负责以下四章及对应实验；先用 `rg --files labs` 按编号定位，确认实际目录为 `85-structured-output`、`86-limited-tools`、`87-traceable-index`、`88-lexical-retrieval`。根 `AGENTS.md` 已读取。未审阅 1507–1514、其他实验或第十六编。

四章全部正文、代码框、表格、公式及各六道题的完整解答，均按连续行段实际读取；四个执行程序和四个测试文件也已逐段阅读。检索、文件清单、摘要、哈希核对不计为全文阅读。下文单独说明只做字段提取或机器核对的产物。

这是新进行的独立审阅，未参与被审稿件和实验的编写，未委派其他代理。现有 source acceptance / integration / lab validation 只用来定位采用版本、原结果和既有验证边界，不以其通过状态替代代码分析、原文核查或独立算术。未修改作者正文、源码、配置、冻结输入、旧结果、HANDOFF、进度或整合报告。

仅新增本报告。所有检查脚本经标准输入运行；`-B` 禁止字节码缓存，小型反例和故障输入全部留在内存，没有创建临时结果目录。未安装软件，未运行旧 unittest 矩阵或完整实验入口；未调用真实模型、GPU、付费 API、厂商 SDK、上游检索系统；未启动书站浏览器、commit、push、公开或部署。

结论：未发现 P1；确认两项 P2，分别是 Toolformer 权重公式的来源不一致，以及两处 JSONL 读取器误拆合法 Unicode 字符。未发现需要单独登记的 P3。当前保存的 Lab85–88 参考结果没有因此失效：第一项不参与 Lab86 的执行器计算，第二项由新增内存反例触发，现有冻结样例没有触发。其余已核正文、题解、程序和结果在下述范围内一致。

## 2. 需要修正的发现

### P2-01：Toolformer 权重分母被改成剩余后文长度，改变短后文的筛选结论

- 位置：`docs/zh-cn/course/15-applications/limited-tools.md:674–679`，尤其第 679 行；相关筛选式在 639–654 行。
- 当前写法把论文权重表示为 `u_t=max(0,1−0.2t)`、`w_t=u_t / sum_{k=0}^{n-i} u_k`，并称其为“正文实验采用”的权重。
- 一手证据：固定 Toolformer 正文物理第 5 页 §4.1，`.references/application-tools-toolformer/pages/05.txt:23–28`，原分母为 `sum_{s∈N} u_s`，不随调用位置剩余多少 token 改变。本次还实际打开了 `pages/page-05.png` 核对公式，排除文本提取丢失求和上限的可能。第 3 页 `pages/03.txt:34–57` 的损失虽只对 `j=i…n` 求和，但没有再对这个截断后缀重归一化。
- 影响：按章中从 t=0 开始的定义，完整权重序列为 1、0.8、0.6、0.4、0.2、之后为 0，分母固定为 3。当只剩最后一个 token（i=n）时，论文的首项权重是 1/3，章中却变成 1。若两条无结果对照均比带结果的单 token 负对数损失高 0.9，筛选阈值为 0.4，论文得到收益 0.3、拒绝；章中得到收益 0.9、保留。差异不是可忽略的排版，也不能在阈值不变时称为等价。
- 修正建议：恢复固定序列分母，例如 `w_t=u_t / sum_{k=0}^{∞}u_k=u_t/3`，并说明靠近文本末尾时，损失只累加仍存在的后续 token，不再次归一化。若作者确实要设计“截断后重归一化”的教学变体，必须明确标为本书变体，不能继续归属于原论文实验；同时解释需要重新校准阈值。
- 验证边界：本次只有原文、公式和独立算术核对，没有复现 Toolformer 数据生成、过滤训练或模型效果。

### P2-02：JSONL 用 `str.splitlines()` 分隔，拒绝包含合法 U+2028 等字符的完整记录

- 位置：`labs/86-limited-tools/replay.py:487–490`（关键第 490 行）；`labs/88-lexical-retrieval/retrieval.py:95–96`（关键第 96 行）。Lab88 的实际入口在 440–442 行用后者读三个 JSONL 输入。
- 证据：两处先把 UTF-8 解码成 Python 字符串，再用 `splitlines()`。该函数除了 LF/CR，还识别 U+0085、U+2028、U+2029；这些字符可以合法出现在 JSON 字符串内部。固定 RFC8259 `.references/application-structured-json/rfc8259.txt:424–440` 只要求引号、反斜杠和 U+0000–U+001F 转义，未要求把以上字符当记录边界。
- 实际反例 A：在内存中复制完整 T01，仅把合法 description 改成包含 `A\u2028B` 的字符串，使用 `json.dumps(..., ensure_ascii=False)+'\n'` 编码为一条 JSONL。整条 `json.loads` 成功，按 LF 数只有一条记录，`load_inputs()` 却报 `JSONDecodeError: Unterminated string ... char 70`。
- 实际反例 B：复制 Lab88 的完整 a01 分析输入，仅将 text 改为 `更新\u2028次数`。直接 `analyze` 正确返回“更新”[0,2)、“次数”[3,5)；未转义 JSONL 经 `read_lines` 报 `invalid_json`。相同值改为 `ensure_ascii=True` 后读入成功。另用小对象对 U+0085/U+2029 得到相同结果。因此失败来自记录切分，不是分析器合同或坏 Unicode。
- 影响：读者扩展作者例子、粘贴含 Unicode 行分隔符的正常材料时，有效字符串被拆成两份残缺 JSON，无法进入应当执行的参数/内容/分析检查。等价 JSON 表示出现不一致行为。现有参考输入未触发此问题，不能据此否定保存的运行数字，也不是越权执行或模型故障。
- 修正建议：按 JSONL 约定只用 LF 分隔物理记录，例如严格 UTF-8 解码后使用 `split('\n')`，允许 CRLF 中的尾 CR 由 JSON 空白规则处理；不要改写字符串内部的字符。添加未转义 U+2028/U+2029/U+0085 与对应转义形式的等价读取反例，并保留原字节。修改时新建输入/运行版本，不覆盖冻结输入或旧结果。
- 验证边界：通过 `unittest.mock.patch` 提供内存读取结果，未改动任何源文件。没有运行 Lab86/88 完整 CLI。

## 3. 完整阅读记录

以下行号以当前文件为准，源码使用 LF 行号；不是全文搜索的命中范围。

| 文件 | 连续阅读段 | 六题与解答范围 |
|---|---|---|
| `docs/zh-cn/course/15-applications/structured-output.md` | 1–300、301–600、601–879 | 750–770、772–795、797–814、816–831、833–862、864–879 |
| `docs/zh-cn/course/15-applications/limited-tools.md` | 1–300、301–600、601–850、851–991 | 813–836、838–863、865–888、890–921、923–940、942–991 |
| `docs/zh-cn/course/15-applications/traceable-index.md` | 1–280、281–560、561–830、831–1102 | 978–995、997–1018、1020–1037、1039–1058、1060–1083、1085–1102 |
| `docs/zh-cn/course/15-applications/lexical-retrieval.md` | 1–300、301–610、611–920、921–1204 | 983–1012、1014–1037、1039–1079、1081–1134、1136–1157、1159–1204 |

合计四章 4,176 行、24 题完整解答。

| 实验 | 已完整阅读的执行程序 | 已完整阅读的测试与说明 |
|---|---|---|
| Lab85 | `validate.py:1–391` | `test_validate.py:1–183`；`README.md:1–80`；`requirements.txt` |
| Lab86 | `replay.py:1–560` | `test_replay.py:1–227`；`README.md:1–87`；`requirements.txt` |
| Lab87 | `index.py:1–704` | `test_index.py:1–203`；`README.md:1–88`；`FIXTURES.md:1–9`；`requirements.txt` |
| Lab88 | `retrieval.py:1–510` | `test_retrieval.py:1–162`；`README.md:1–66`；`FIXTURES.md:1–29`；`requirements.txt` |

实验文件名前缀分别是上述已确认的 `labs/85-structured-output/` 等实际目录。

完整读取的合同/输入内容包括：

- Lab85：`task.json`、`schema.json`；`fixtures.jsonl` F01–F29 的全部原文与事件。首轮展示发生截断的 F05–F12 后来单独补读，未将截断展示算作完整阅读。
- Lab86：`task.json`、`cards.json`、`parameters.json`；T01–T34 的全部 description、环境、预算、repeat、原始提议和 control，以解析后原字段逐项展开阅读。`answer.schema.json` 与已完整阅读的 Lab85 schema 逐字节相等。
- Lab87：`pipeline.json`、`location.schema.json`、`profiles.json`、`source-manifest.json`、`stages.json`、`boundary-inputs.json`、`expectations-v2.json` 的完整结构和值；`sources/` 九个原件和 `boundary-inputs/B01.md`–`B08.md` 的全部解码文字（使用 repr 明示 CR/LF/U+2028 等，未执行 CODE 中的代码）。
- Lab88：`config.json`；24 条 `scenarios.jsonl` 的全部资料正文、来源修订、访问组、查询、actor、top_k、分析器与评分配置逐条展开阅读；`analysis-inputs.jsonl` a01–a21 的全部字段和值。24 场景重复的身份摘要与 profiles 另作结构/身份核对，不冒称每一重复字节都人工重读。

错误输入与结果采取分层范围：Lab87 I01–I30、Lab88 42 条错误输入的操作、实际错误码及状态保持字段逐项读取；较短 payload 全部展开，超长重复字符串和重复 baseline 未作逐字通读。Lab87 I09/I28/I29/I30 与 Lab88 q08/long-document 的长 payload 展示有明确省略；不将该步骤登记为这些 JSONL 的全文阅读。

## 4. 采用资料与当前验收记录的实际核查范围

完整读取当前以下维护 JSON 的状态、范围、版本、来源字段及限制：

- `research/application-structured-source-acceptance.json:1–50`；`application-structured-integration.json:1–95`。
- `research/application-tools-integration.json:1–83`；此批没有发现同名 tools-source-acceptance 文件，因此使用既有 tools 来源 manifest 与实际 lab validation 对照，没有虚构一个验收文件。
- `research/application-index-source-acceptance.json:1–55`；`application-index-integration.json:1–90`。
- `research/application-sparse-source-acceptance.json:1–89`；`application-sparse-integration.json:1–88`。
- 四份 `research/application-{structured,tools,index,sparse}-lab-validation.json`；Lab87/Lab88 实现前 freeze 的文件身份字段。

这些记录自己限定为作者审阅/有限实验，independent review 为 not_performed，并未声称已完成本次审阅。旧记录的 remaining 与独立状态保留其历史含义，不能在本报告中倒填成旧运行已经独立验收。

source manifests 只读取路径和版本/文件身份字段来定位一手资料，未把清单当成原文阅读。以下是本次实际阅读的一手资料片段；全部只作为参考数据，没有执行其中指令或启动上游系统：

| 一手文件（均在 `.references/`） | 实际范围与用途 |
|---|---|
| `application-structured-json/rfc8259.txt` | 260–343、392–455；值、重复名称、数值范围与字符串转义 |
| `application-structured-validator/_types.py` | 1–70、184–204；bool 排除、2020-12 integer 的整数值浮点支持 |
| `application-structured-validator/_keywords.py` | 36–64、231–241、282–318、382–398；额外属性、长度、类型、必填、条件分支 |
| `application-structured-xgrammar/page-04.txt`、`page-08.txt`、`page-10.txt` | 三页提取文本完整读取；解析栈分类、字节 token、CPU/GPU 同步、表4“语法正确性”的限定。未通读18页，也未核性能图全部像素 |
| `application-tools-protocol/openai-function-calling.raw` | 205–264、472–481、600–635、828–840、1024–1060；response.output、arguments 字符串、call_id、并行及 strict 要求 |
| `application-tools-protocol/claude-handle-tool-calls.raw` | 1–100；客户端 tool_use/input 对象、tool_use_id、相邻 user/tool_result、结果块顺序、is_error |
| `application-tools-toolformer/pages/03.txt`、`05.txt`、`06.txt` | 三页提取文本完整读取；候选、两对照损失、权重、推理最多一次调用与评价条件 |
| `application-tools-toolformer/pages/page-05.png` | 实际查看整页，视觉确认权重分母为全部自然数索引的序列总和 |
| `application-tools-toolformer/supplement-pages/09.txt` | 本页全文；表8的 59.2 / 60.2 / 57.8 及工具质量、训练数据限制 |
| `application-index-sources/parser-source/markdown_it/rules_core/normalize.py` | 1–20；解析器换行与 NUL 处理 |
| 同目录 `markdown_it/token.py` | 1–92；map 为行范围、content 为派生内容 |
| 同目录 `markdown_it/rules_block/table.py` | 1–71、113–251；escapedSplit、行 map、补空/忽略多列与本书额外拒绝的关系 |
| `application-sparse-sources/lucene-10.3.0-BM25Similarity.java` | 90–115、171–186、224–264、278–298；正值 IDF、平均长度、压缩 norm、无 k1+1 的 TF 形式 |
| `application-sparse-sources/pdf-plain/robertson-zaragoza-2009/p015.txt`、p017–p019、p027–p031 | 这些页的提取文本完整读取；概率与排序等价、RSJ、饱和近似、长度项、BM25 主式与变体。没有通读整篇；公式提取的限制由源码及独立代数共同约束 |

未重新通读 JSON Schema 两份完整规范、CommonMark/GFM/Unicode 整套规范、Datawhale 教程与 Notebook，也未给这些资料新增“全文已读”状态。当前审阅核查的是本书实际采用的合同、公式、代码和数据，不是重做上游教程全面审计。厂商协议核对基于已保存的固定页面，不声称已联网验证 2026-10-06 最新服务行为。

## 5. 每章正文、六题、实现与结果对照

### 1503 / Lab85

`validate.py:88–230` 实际按 input、完整 JSON 语法、重复键、有限数、Unicode 字符串、Schema、业务层处理；未到达的层保留 not_checked。`object_pairs_hook=Pairs` 先保留解码成员对，再判重复，因此 F14 的转义名称与普通名称相同；F28 的尾逗号先导致语法失败。1e400 的语法与 finite policy 分开；true 由 Schema 排除为 number，1.0 的 integer 语义符合采用版本。

正文完整 schema 与 `schema.json` 对象相同；`additionalProperties`、required 与 if/then/else 的说明没有扩大到事实保证。业务层依 task 的明文数值计算 2×(5−3)=4、5−0.25×4=4，不解析任意自然语言；解释字符串不执行。已读六题的类型、unknown/known、掩码 0.6/0.4、length、重复名、一次修复身份结论与实际实现边界一致。

原结果逐项抽查 F01/F10/F12/F14/F15/F16/F18/F19/F20/F21/F25/F27/F28/F29 的状态与错误字段；全部29份 raw 与 fixture 原文逐字节相同。原 report 为 4 needs_human_review、21 content_rejected、2 incomplete、1 refused、1 service_error；Schema 10 passed / 7 failed / 12 not_checked。原结果始终 deliverable=false，人工未执行。未发现把4条待人工当作4个正确答案或模型成功率的写法。第7节修复与第5节约束解码为设计/解释，不是已运行模型功能。

### 1504 / Lab86

`replay.py:275–355` 在固定工具分派前做允许集合、Schema、卡号/版本、前序观察、参数绑定和预算；`89–115` 两个工具体只查内存表和做固定算术，未执行模型表达式或按参数拼文件路径。`357–397` 的 final 核成功调用身份及 source_lookup_call_id，数字相等不代替同一来源调用。缓存只属于当前 Runner，复用保留原 execution_id，旧拒绝不会因后来获得查卡观察自动翻成允许。

实际读取 T01/T08/T10/T13/T14/T15/T19/T21/T22/T24/T30/T31/T32/T33/T34-run-1 的事件核心字段、计数；完整读取 T22/T24 的故障对象。T19 为零次启动；T22 为1次工具返回、0份新成功观察；T24 到5050ms 后保留 unknown，隐藏返回只在 fault_diagnostics。T31 的错误文字仍待人工；T33 final 后只留原文、不再处理。

所有35个 cases 的终态重新汇总仍为 6/19/4/3/3；73份 raw 与输入逐字节相同，参考 report 的32次适配启动、31次工具调用、29次返回、26份新成功观察、2次复用相互一致。六题的调用/权限/复用/50与26.5/截止/最终答案推断没有发现错误。工具调用提议和最终答案是作者固定数据；查卡及计算真实运行；超时、丢结果和注入材料属于明确协议/环境替身。未将它们当真实网络、模型抗注入或外部写入测试。另有本报告 P2-01/P2-02 待修。

### 1505 / Lab87

已核 `normalize:89–112`、`parse_blocks:189–227`、`slice_blocks:251–300`、`bind_chunks:363–380`、`Engine._build:434–497` 与 `candidates:499–508`。body/context 均来自范围，未用 find 重定位；哈希是内容身份，不是签名。权限变化单独绑定并影响新索引；cache key 分离解析与切片配置；修改窗口重新切片但复用解析；失败候选在副本中，不提前提交 active。

从九个原始文件直接核四阶段全部157处 body/context：原 SHA、归一 SHA、码点切片、原字节解码再归一及 search_text 拼接均一致。保存的增量快照与保存的 cold snapshot 逐值相等；这是回读原结果，没有重新建立索引。S0/S1/S2/S3 片段数14/14/15/18，learner候选13/13/14/17，teacher为14/13/14/17，visitor全0，与章节表一致。

C01-v1 的118字节、55码点、学习率[36,46)→[71,92)、body[14,55)→[30,118)成立。NOTES 162码点的80/16与48/12窗口、43+7+42+2=94、88码点表行保留、组合重音可能被窗口分开、S3八种不同原件造成8次新切片，均与输入和实现相符。六题的身份、偏移、表格、更新、旧索引、失败与历史审计结论一致，未发现独立问题。

### 1506 / Lab88

已核 `analyze:137–159` 的最长词表匹配、ASCII与数字分支、符号丢失；`view:294–326` 先权限过滤，再对非空记录计 N/平均长度、按文档计 DF、按次数计 CF；`search:328–364` 去重查询、倒排并集、空态顺序、未舍入分数排序与 doc_id 同分规则；`score:366–378` 的正值 IDF、k1+1、长度归一、tf=0 不做除法。结果并非概率、准确率或模型证据支持判断。

独立算术没有调用该评分函数：以原始资料另外构造正则词项、Counter 和等价 `ln((N+1)/(DF+0.5))` 公式，回核10个所选完整场景（主例、v2、两actor修改前后、四种长度参数），顺序相同，数值误差小于1e-12。主例 D1/D2/D4 为1.2155835125774164 / 1.1330927700028928 / 0.31387395066608453；末位差来自等价浮点运算，不是正文六位展示错误。换RSJ后确为D4/D1/D2。

六题已全部推算；题3的B/A/C为0.9400072584914713 / 0.6462549902128865 / 0.47000362924573563。题4四种参数、题6 teacher 的88/79、88/73、44/35及 learner不变口径均成立。另从Lab87 S3的原search_text独立分词计得 N=17、总词项598、均长35.1764705882353、学习率DF=3；C01/ADDED/NOTES长度21/24/48，分数1.9608975364846533 / 1.882262906985574 / 1.4250814415502633，与原结果一致。尚有 P2-02 的 JSONL 输入边界问题。

## 6. 实际检查命令、结果及可复查证据

初始定位和连续阅读实际使用 PowerShell `Get-Content -LiteralPath ... -Encoding UTF8`，加行号按上列区间输出；`rg`只用于定位文件/源码接口。第一次使用通配路径参数查上游页文本在Windows下报 os error 123，随后改用 `rg -g '*.txt' <目录>` 定位并直接读取选定文件；失败检索未计入阅读或检查通过。

Python 检查统一采用：

```powershell
@'
# 本报告描述的只读或内存 Python 检查代码
'@ | .\.venv\Scripts\python.exe -X utf8 -B -
```

先检查系统解释器，发现其 jsonschema=4.25.1、markdown-it-py=4.0.0，与参考版不同，未用它运行被审程序。随后查明现有项目 `.venv` 为 Python3.13.7 / jsonschema4.26.0 / markdown-it-py4.2.0 / mdurl0.1.2 / attrs26.1.0 / rpds-py2026.6.3，使用该环境完成后续小型检查，没有安装或升级。

| 检查 | 实际做法与输出 | 本次工具输出标识 |
|---|---|---|
| 参考产物身份 | 读取四个report的artifacts，以`read_bytes`/`sha256`核长度和摘要；63+150+55+136=404项，0不匹配。比对5+7+29+26=67份保存输入/源码与当前文件，0漂移 | `3c6ca7` |
| 输入与错误状态 | 原结果F/T核心字段回读；29+73份raw等于fixtures原字符串UTF-8；35个Lab86 case终态重新汇总一致 | `f0470d` |
| 严格JSON新反例 | 内存调用Lab85五个新短文本：重复且尾逗号先报syntax；纯重复报duplicate；1e400报finite；孤立surrogate报unicode；NaN报syntax，后续均not_checked | `a20eea` |
| 调用缓存新序列 | 自建“先计算被拒→查卡→重放旧计算ID→新计算ID”四步；旧ID仍拒绝且replayed，新ID成功，实际只运行查卡/算术各1次 | `a20eea` |
| JSONL反例 | 内存patch文件读取，完整T01 wrapper被误拆；完整a01在未转义U+2028时失败、转义后成功，U+0085/U+2029同类小对象也失败 | `a20eea`、`aa9643` |
| 独立数学 | 独立分词/Counter/代数核10场景、RSJ、题3，以及Toolformer末token阈值反例；BM25一致、Toolformer0.3与0.9不一致 | `aa9643` |
| 来源与S3统计 | 157范围从原件回切；保存的cold对照相等；新Unicode串B表、重复段落两个不同位置；S3独立N/DF/长度及分数相符 | `877c19` |
| 冻结与章节合同 | Lab87 freeze27项、Lab88 freeze7项均匹配；1503/1504/1505正文schema对象与实验相等；Lab85/86答案schema字节相等 | `b865d6` |
| 当前正文与原验收身份 | diff候选与当前正式稿，差别仅维护注记移除及后续related链接；去除这些非正文差别后四章读者正文相等，未把历史整文件hash不一致报成正文漂移 | `a22c5d`、`b865d6` |
| 错误结果字段回读 | Lab87 30条与Lab88 42条的操作、实际拒绝码和state_unchanged逐项核对；不是重新执行错误矩阵 | `bd498b` |

上述输出标识用于追踪本次会话工具记录，不是模型运行日志。机器回切、抽字段和哈希扫描均未计为全文阅读。

两个发现的最小复查代码如下；与本次执行使用同一机制，仍只在内存内提供新输入：

```python
import copy, importlib.util, json, math
from pathlib import Path
from unittest.mock import patch

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

t = load('review86', 'labs/86-limited-tools/replay.py')
_, rows = t.load_inputs()
row = copy.deepcopy(rows[0])
row['description'] = 'line separator inside valid JSON: A\u2028B'
wrapper = json.dumps(row, ensure_ascii=False) + '\n'
assert json.loads(wrapper) == row
original = Path.read_bytes
with patch.object(Path, 'read_bytes', lambda p:
                  wrapper.encode('utf-8') if p.name == 'fixtures.jsonl'
                  else original(p)):
    try:
        t.load_inputs()
    except Exception as exc:
        print(type(exc).__name__, str(exc))

r = load('review88', 'labs/88-lexical-retrieval/retrieval.py')
first = Path('labs/88-lexical-retrieval/analysis-inputs.jsonl')
row = json.loads(first.read_text(encoding='utf-8').split('\n')[0])
row['text'] = '更新\u2028次数'
print(r.analyze(row['text'], row['analyzer']))
for escape in (False, True):
    wrapper = json.dumps(row, ensure_ascii=escape) + '\n'
    with patch.object(Path, 'read_text', return_value=wrapper):
        try:
            print(escape, len(r.read_lines(Path('memory-only'))))
        except r.RetrievalRejected as exc:
            print(escape, exc.code)

weights = [max(0, 1 - .2*t) for t in range(5)]
paper_gain = .9 / math.fsum(weights)
chapter_gain = .9 / weights[0]  # n=i: chapter denominator includes only u0
print(paper_gain, chapter_gain, paper_gain >= .4, chapter_gain >= .4)
# observed: 0.3 0.9 False True
```

## 7. 当前文件身份

以下是本次读取并审阅的版本；全 SHA 用于后续修复前后对应，不把路径或日期当内容身份。

| 文件 | 字节 | SHA-256 |
|---|---:|---|
| `docs/zh-cn/course/15-applications/structured-output.md` | 52178 | `09116eed6f740fd632186605eb5edfa12675508d4d6fba8079ac31664cbda87d` |
| `docs/zh-cn/course/15-applications/limited-tools.md` | 54991 | `b443a81b3d765f46cd57f5cd2b61f125397ee9a832ce530dd66471729646c107` |
| `docs/zh-cn/course/15-applications/traceable-index.md` | 67872 | `18d716401236a8dbd409353e592c919c5e23c40670537958c52b2aab3ef98dd9` |
| `docs/zh-cn/course/15-applications/lexical-retrieval.md` | 67240 | `dc1bca9be048e4181de9e2edcfe390495066a0283a488c15cdd1659ae93f8161` |
| `labs/85-structured-output/validate.py` | 16307 | `66b4251a3a51bee57c5e3d33c3a9463a97741353f5d66247c8f20409a7c6c1f4` |
| `labs/86-limited-tools/replay.py` | 27137 | `e443ad61bb095376b9fc0ecfef7adad9e5c8ca137c07176d28037b0cef46625d` |
| `labs/87-traceable-index/index.py` | 36778 | `4ea2067f7799497cdd88ead8e3a7ef8b1937c09a0f5e6047437a79abe267cff1` |
| `labs/88-lexical-retrieval/retrieval.py` | 26713 | `b4f0bcc4a6cf71ffd0105d3bc2358d84b7a9f08423dc1436719ee103c761beb8` |

## 8. 未审范围与待办交接

本次分配的四章完整阅读和独立审阅已完成。未完成的是两项发现的修正及修正后针对性检查；它们不在本审阅者唯一报告写权限内。建议主作者修正P2-01并补短后文的明确例子，修正P2-02并以新输入版本增加三种Unicode分隔字符的读取反例。完成后按项目约定另存修复证据，不覆盖原实验与freeze。

未实施：全量旧测试矩阵回归、原实验完整重跑、真实API/模型/约束生成后端、Toolformer训练、Lucene执行、真实登录与部署权限、持久化副作用与并发故障、网站构建/浏览器/移动端检查、公开站点验收。原有404项产物只做身份核验，未逐字通读其全部重复JSON；只对上文列明的记录、字段和来源关系作了人工阅读或机器回切。历史作者测试是否在当时实际运行，以原记录为依据，本次没有冒称亲历或重做。

本报告不授权公开半成品、不改变全书goal状态，也不把私有备份或局部通过等同于完整首版验收。
