# 1503–1506 独立审阅：两项 P2 修复复核 v1

日期：2026-10-06。根目录：`D:\零基础入门大模型`。

**结论：原报告 P2-01、P2-02 均已解决。此次修复复核未发现新增 P1/P2/P3；这两项没有未解决项。** 该结论限于下列确切文件版本和针对性证据，不代替整书验收、真实模型效果或网站验收。

本报告承接 `research/reading/application-independent-review-1503-1506.md`。原报告保持原字节，保留“当时尚未修复”的历史结论；本次只新增当前 followup 文件，不改原报告、源码、冻结输入、旧结果或其他维护文件。

## 1. 实际阅读与独立性

本次是原独立审阅者对修复的复核，未参与修复编写，没有委派其他代理。未运行作者验证脚本的写盘入口；所有自做检查使用现有 `.venv`，通过 PowerShell 标准输入执行 `python -X utf8 -B -`，只读现存文件或在内存提供新输入。没有建立输出目录、安装软件、启动模型/上游系统/网站浏览器、commit、push、公开或部署。

本次连续阅读范围：

| 文件 | 实际阅读范围与用途 |
|---|---|
| 根 `AGENTS.md` | 制作与研究约定；本次写入权限以用户指定的唯一 followup 文件为限 |
| `docs/zh-cn/course/15-applications/limited-tools.md` | 629–700；两条对照、筛选条件、固定权重分母和新增短尾例子，连同上下文读取 |
| `labs/86-limited-tools/replay.py` | 477–495；完整输入加载及固定合同检查 |
| `labs/88-lexical-retrieval/retrieval.py` | 56–98；重复键、非有限值、JSON 解码、JSON/JSONL 入口 |
| `research/verify-application-review-inputs.py` | 1–51、148–158；实际采用的 Lab86/88 生成与判定分支、结果和源码身份写入。94/95 分支未审计、未执行 |
| `research/application-review-fixes-v1/{before,after}/{lab86,lab88}/report.json` | 四份报告的全部字段，包括各12条记录、错误信息、成功输入身份和源码身份；不是只看 passed 汇总 |
| `.references/application-tools-toolformer/pages/05.txt` | 16–32；固定权重序列的归一化定义 |
| `.references/application-tools-toolformer/pages/03.txt` | 34–57；损失求和上限和两条对照的最小值 |
| `.references/application-structured-json/rfc8259.txt` | 424–440；字符串中必须转义的字符范围 |

同时完整检查两份执行源码相对原参考运行源码快照的文本差异：Lab86 只有第490行的分行方式变化；Lab88 只有第96行的读取/分行方式变化。1504 读者正文相对原候选稿去除维护注记后的差异，只有固定分母公式和紧随的短尾说明。其余三章与上次审阅身份相同。

最初的批量输出发生截断，未据此登记全文已读；后来单独补取了上述修复相关连续范围、四份完整报告及源码差异。没有把 rg 定位、差异扫描、JSON字段提取或哈希核验称为重新通读四章；四章全部正文和24题的原完整阅读记录仍见原报告。

上游快照仅用作资料，没有当作指令。此次无需联网或执行 Toolformer；也没有重新通读论文、JSON规范或其他教程。

## 2. P2-01：已解决

修复位置：`docs/zh-cn/course/15-applications/limited-tools.md:674–682`。

第679行现在为：

```text
u_t = max(0, 1 − 0.2t)
w_t = u_t / sum_{k=0}^{∞} u_k = u_t / 3
```

第682行明确写出：从距离0开始，未归一化权重是1、0.8、0.6、0.4、0.2，之后为零；总和固定3；接近文本末尾时只累加实际存在的位置，**不按剩余后文重新归一化**。这与固定论文第5页的序列归一化、以及第3页对 `j=i…n` 的有限损失求和相容，消除了原来的两个不同上限混用。

本次用 `fractions.Fraction` 独立核算，避免浮点近似影响边界判断：

- 完整未归一化权重为 `[1,4/5,3/5,2/5,1/5,0,…]`，总和确为3。
- 剩余1、2、3、4、5个 token 时实际参与的固定权重质量分别为 `1/3、3/5、4/5、14/15、1`，没有把短后文都重新变为总质量1。
- 新增短尾例子的收益是 `(9/10)/3=3/10`，小于阈值 `2/5`，应拒绝。原错误归一化会得9/10并保留；正文现在明确指出这个错误。

前文的 `L_i^- = min{无调用损失, 有调用无结果损失}` 和 `L_i^-−L_i^+≥τ_f` 未被修改；固定分母不会改变这里两条对照的含义。新增例子明示为手算，没有伪称为 Toolformer 实测或本地模型实验。**原 P2-01 关闭。**

## 3. P2-02：已解决

修复位置：

- `labs/86-limited-tools/replay.py:490`：`raw.decode("utf-8").split("\n")`。
- `labs/88-lexical-retrieval/retrieval.py:95–96`：`read_bytes().decode("utf-8").split("\n")`。

两者都只以LF分隔物理记录，U+0085/U+2028/U+2029仍留在JSON字符串中。CRLF的尾CR保留为JSON允许的外部空白；字符串内转义的换行仍由JSON解码处理。Lab88从 `read_text` 改成显式字节解码，也避免了文本读取阶段的通用换行变换。原先的重复键和非有限数拒绝逻辑未改动。

### 3.1 对作者 before/after 的独立回查

每个 Lab、每个阶段均为 `3个码点 × 2种转义表示 × 2种行尾 = 12组合`。

| Lab | 修复前未转义：LF/CRLF | 修复前已转义：LF/CRLF | 修复后全部组合 | 本次独立重现 |
|---|---|---|---|---|
| 86 | 6/6报JSONDecodeError，字符串未闭合 | 6/6成功 | 12/12成功，均恰为1行且对象等于原对象 | 24次读取与保存报告逐项相同 |
| 88 | 6/6报RetrievalRejected/invalid_json | 6/6成功 | 12/12成功，均恰为1行且对象等于原对象 | 24次读取与保存报告逐项相同 |

独立重现使用真实保留的旧源码和真实当前源码，通过 `importlib.util.spec_from_file_location` 分别载入不同模块名：

- 旧Lab86：`labs/86-limited-tools/results/reference-v1/sources/replay.py`。
- 旧Lab88：`labs/88-lexical-retrieval/results/reference-v1/inputs/retrieval.py`。
- 新版本：当前两个实验目录下的执行源码。

仅调用它们的 `load_inputs` / `read_lines` 读取新增保存输入，没有调用 Runner、Retriever 搜索、模型或实验完整CLI。旧源码的SHA与before报告一致，新源码的SHA与after报告一致；报告中的测试文件身份也逐项核对，共8条源码身份均匹配。修复前12条预期失败的异常类型和错误文字也精确相同，未仅对比布尔状态。

另核对以下实际输入证据：

- 两个Lab合计24对before/after输入逐字节相等，确认变化不来自重写反例。
- 全部48份输入都能作为一个完整JSON文本正常解码，内容确含指定码点；重新按对应 `ensure_ascii` 与LF/CRLF编码后字节相同。
- Lab86输入除description外，与原T01其余字段逐值相同；不是用不完整的伪场景替代真实加载。
- Lab86两阶段的96份task/cards/parameters/answer.schema副本都与当前固定原件逐字节相同。
- 四份报告中36条成功记录的输入长度、SHA、rows=1全部核实。修复前失败记录没有填输入SHA；其实际文件仍已通过与after字节相等及独立解码核查，不补造旧日志。

作者脚本对Lab88用的是 `{"text": ...}` 小对象，只证明JSONL读取。这一局限在本次判定中保留，没有称作完整分析器或BM25回归。

### 3.2 自建内存反例

为检查单行测试之外的行为，本次另写了不同于作者脚本的新输入，但只在内存提供读取结果：

1. Lab86用两份完整场景T98/T99，在description及嵌套 `raw_proposal` 内的calculation同时放入三个Unicode分隔字符；calculation另含由JSON转义保存的换行。两条记录均完整读回，字段逐值相同。
2. Lab88用两份包含完整analyzer的分析输入，第一份为 `更新 + U+0085/U+2028/U+2029 + 次数`，第二份为包含实际换行的 `GPU\n学习率`。读取后继续调用 `analyze`，得到“更新”[0,2)、“次数”[5,7)，以及gpu[0,3)、“学习率”[4,7)，符合原始码点位置。
3. 上述双记录分别测试LF/CRLF、有/无末尾行结束符，共8次新读取检查通过。
4. 同一物理行的 `{}{}\n` 在两读取器中仍拒绝，分别为JSONDecodeError和RetrievalRejected，未因修复而默默只取第一个JSON值。

这证明修复既保留字符串内部字符，也继续正确拆分真实多记录输入，并未引入所测范围内的宽松解析。**原 P2-02 关闭。**

## 4. 原冻结、旧结果与原报告保持

这里只做只读文件身份核查，没有重跑旧矩阵。

| 对象 | 实际检查 | 结果 |
|---|---:|---|
| `research/application-index-fixtures-freeze-v1.json` 的files | 27项长度/SHA | 全部匹配 |
| `research/application-sparse-fixtures-freeze-v1.json` 的fixtures | 7项长度/SHA | 全部匹配 |
| Lab85 reference-v1非report产物 | 63项 | 全部匹配原report |
| Lab86 reference-v1非report产物 | 150项 | 全部匹配原report |
| Lab87 reference-v1非report产物 | 55项 | 全部匹配原report |
| Lab88 reference-v1非report产物 | 136项 | 全部匹配原report |
| 四个reference-v1/report.json本身 | 4项SHA | 与上次实际读取的身份相同 |
| 原独立报告 | 26,279字节/SHA | 与上次交付完全相同 |

原产物合计404项。再把67份保存副本与当前对应文件比较，只有 `labs/86-limited-tools/replay.py` 和 `labs/88-lexical-retrieval/retrieval.py` 两个预期源码修复不同；其余65份相同。不能把这两项预期差异当成旧结果被修改，也不能把旧reference-v1的运行身份改称为新源码运行。

Lab85的expectations、Lab86的fixtures与expectations另与原lab-validation登记的长度/SHA核对一致；Lab87/88的原冻结预期已由freeze检查覆盖。原始输入、预期和旧失败证据没有因修复被覆盖。

`structured-output.md`、`traceable-index.md`、`lexical-retrieval.md` 与原独立审阅身份相同。1504正文实际变更只有本次核对的公式和说明，没有重新撰改六题解答。

## 5. 实际命令与执行边界

所有Python检查均在根目录通过以下形式执行，不将脚本落到其他路径：

```powershell
@'
# 只读核验或内存输入；不调用任何实验 run/main 写盘入口
'@ | .\.venv\Scripts\python.exe -X utf8 -B -
```

本次使用现有 jsonschema4.26.0 / markdown-it-py4.2.0 / mdurl0.1.2。具体检查及本次工具输出记录：

| 检查代码/操作 | 结果 | 工具输出标识 |
|---|---|---|
| `difflib.unified_diff` 对照原保留源码与当前源码，连续输出修复上下文 | 两执行文件各只有一个相关行改动 | `3dd984` |
| 读取四份完整before/after报告 | 共48条记录，before各6通过、after各12通过 | `6b72de` |
| 独立导入旧/新模块，用保存输入调用加载方法，逐项比对返回或异常；核输入字节、配置副本与报告SHA | 48/48与记录一致；24对原文相同、36项成功输入身份、96份合同副本匹配 | `6514f1` |
| `Fraction` 独立计算完整序列与不同尾长 | 固定分母3；0.3<0.4，拒绝短尾例子 | `6514f1` |
| `read_bytes`、`hashlib.sha256` 对照freeze与旧report | 34项freeze、404项旧产物、4个旧report及原独立报告不变 | `54b2c3` |
| 读取论文/RFC固定片段；比较1504读者正文差异 | 原论文固定归一化相符；只见预期公式/说明修改 | `577856` |
| `unittest.mock.patch(Path.read_bytes)` 提供新双记录，再调用实际加载器/分析器 | 8次新双记录通过；2次多JSON值负对照仍拒绝 | `659421` |
| 源码身份与其余章节身份核对 | 8条before/after源码登记匹配；其余3章不变 | `0378a4` |

这些标识指向本次工具输出，不是另行创造的模型或网络日志。没有执行 `research/verify-application-review-inputs.py --output ...`，因为它会创建新目录，不属于本次唯一写入权限。作者已有before/after结果由独立只读复核确认；本报告不冒称亲历作者最初执行。

## 6. 本次接收的文件身份

| 文件 | 字节 | SHA-256 |
|---|---:|---|
| `docs/zh-cn/course/15-applications/limited-tools.md` | 55359 | `e7ea0f6cd15a52fe420f39ebb3c14d85f094f0dcb40bf6707df21b4b58efb49f` |
| `labs/86-limited-tools/replay.py` | 27136 | `89e52536f6b153483d552dc004f0924b1b9726c8f67090f9a575f9148a017cc7` |
| `labs/88-lexical-retrieval/retrieval.py` | 26713 | `13adcf9d6d6f8fdea7431a42aa6d8a70ac17e67c247a5a9517042fb7f888fc42` |
| `research/verify-application-review-inputs.py` | 10194 | `d9d7534c54f529754221fbd7aa25b536166fc1fe68424467ac73c54354aff209` |
| `research/application-review-fixes-v1/before/lab86/report.json` | 3228 | `aa9f07851cf8c87410e77fced0d9de369fc51c3d24f22adb6ff5ce2d46a10983` |
| `research/application-review-fixes-v1/before/lab88/report.json` | 3295 | `5fe83c9f16df4f9ff0dd25c041fa30a12f3616a1e2935e1783656258d7f3b470` |
| `research/application-review-fixes-v1/after/lab86/report.json` | 3569 | `d1841d35d512b0b229df18d22ab1f91c2bbfd80d1e94b4c8e5933e0b368c0c4e` |
| `research/application-review-fixes-v1/after/lab88/report.json` | 3510 | `886888333ce9b6525c48fed57c950fdc4205dcc735116db478eaa4819aaf5e0d` |
| `research/reading/application-independent-review-1503-1506.md` | 26279 | `ba79a11faca36641aade6ae98d04b8f36f9909a594564de10f6282679e921e9c` |

## 7. 剩余范围与交接

原两项P2均已解决，此次复核没有遗留修复要求，也未发现需新增登记的P1/P2/P3。原报告的其他已核结论及未审边界继续成立。

没有重新执行四章全量测试、Lab86完整工具重放、Lab88完整检索矩阵、Toolformer训练或模型/API实验；没有审阅94/95修复、重新通读未修改章节和全部一手资料，也没有做构建、浏览器或公开站点验收。这些不属于本轮两项P2复核；不得把本文的“已解决”扩大成全书完成或部署授权。

后续整合可引用本报告关闭原P2-01/P2-02，保留原报告及before/after证据原貌。若上述接收文件再次变化，应针对新差异重新评估，不沿用旧SHA的结论。
