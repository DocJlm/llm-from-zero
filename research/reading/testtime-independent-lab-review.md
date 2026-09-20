# Lab64 独立静态审校与保存包核对

2026-09-20。结论：在下列冻结身份下，没有发现改变固定例选择、成本算术或通过/失败状态的实质实现错误。发现一处 README 措辞矛盾 P3，作者已保留原准确字节后修订，本代理核窄差异与身份后关闭；另两项读者口径提示已在1110解释。本轮不修改冻结文件，不要求扩大实验。1110全文与正式接入差异审校另见 `testtime-independent-chapter-review.md`。

## 实际范围和独立执行

已全文读 Lab64 `mechanisms.py` 1–205、`oracle.py` 1–33、`checks.py` 1–142、`storage.py` 1–31、`run.py` 1–59、`verify_saved.py` 1–56，共 526 行源码；README 1–61；fixture.json 1–162；`testtime-course-experiment-design.md` 1–166；设计交接 1–28；数值交接 1–34；root-source-review 1–34；root-numerical-intake 1–7。

为核保存行为的实际范围，另外全文读 `research/testtime-course-behavior.py` 1–86、`-behavior-resume.py` 1–84、行为 v1 summary 1–99、v2 summary 1–288，以及 formal identity 1–52、foreign-v1 和 injected-failure-v1 两份完整 failure.json。没有全文逐条阅读 396 个主表选择、48 个前缀选择或每条重复调用原字符串。

一次自写标准库只读检查已保存到 `testtime-independent-saved-inspection.json`：SHA/大小核 134 数值产物、7 设计产物及两 manifest 绑定；AST 解析六源码；读取报告元数据/已有汇总/计数、四运行状态与事件类别/末事件、六份验证记录及核心文件相等关系。它没有导入任何作者模块，没有执行选择函数、组合枚举、数值重建、CLI、FD、模型、训练、抽样或故障注入。计数对象是已保存数组/JSONL，不能把文件解析称作重新验证全部数学结果。

首次输出较长 manifest/设计时工具截断；设计 158–166 和被截掉的交接/root 记录已另行完整补读。manifest 则以完整结构化身份比较覆盖，不冒称 676 行清单都已逐行人工通读。行为 summary 两份输出未截断。没有新上游论文阅读。

## 唯一明确措辞问题与两项提示

**D1 / P3，README:20。**“也不读取/执行报告目录里的 Python 源码”与下一句“源码只用于字节身份核对”矛盾。`verify_saved.py:15–16` 实际调用 `storage.source_manifest:13–14` 读取每个指定快照的原字节；代码确实不导入、不执行它们。建议改为“不会导入或执行报告目录里的 Python 代码；只读源码字节核对身份”。这是文字精度问题，不影响当前保存核验逻辑，不需要数值重跑。本代理没有修改冻结 README；已通知 root，并建议 1110 用准确说法。

**D1关闭核查。**旧README原5983字节准确保存在 `labs/64-test-time-selection/archived-docs/formal-v1-README.md`；现行README:20唯一改为“也不导入/执行报告目录里的Python源码（会读取其字节以核对身份）”。本代理另一次自写只读 SHA 比较核了原数值清单134项：仅README用这一明确归档映射，其余133项沿原路径，全部大小/SHA相等。没有重跑作者冻结入口或任何机制。首次 `testtime-independent-saved-inspection.json` 保留修订前读取状态，没有回写成现行README在原路径仍等于旧身份。现行1110候选:426、正式页:433也使用准确表述。

**D2 / 读者边界提示，README:13、storage.py:20、verify_saved.py:13–14。**Python≥3.10 是运行代码的最低版本范围；核同一旧包则要求 identity 中完整 Python 版本及实现也相等。当前原包是 CPython 3.12.10。使用另一版本新建自己的结果可以与同版本重放相配，但不能从“≥3.10”推出所有版本都能核旧包。root 已记录这一设计边界，本轮不判为 bug；正文运行说明若涉及保存包，可补一句解释。

**D3 / 计数口径提示，README:24、mechanisms.py:194–196。**99 个等权索引子集对应主表 396 条选择；另外三个池各有 4 个固定前缀，每前缀另存 4 种选择，共 48 条前缀诊断选择。396 不是所有选择函数执行次数，也不包含机制检查中的探针。设计重点讨论自习池前缀，代码按 fixture 的共享 nested_prefixes 为三个池都保存了前缀；这些是既定人工池的额外诊断记录，未进入主表宏平均。建议正文清楚写“396 条主表选择记录”，不要把它们或 2780 比较称独立模型试验。

D2/D3的读者说明已见最终1110候选:432/424，正式页:439/431；没有据此改实验合同或增加运行。

## 选择规则、公式与固定输入

`mechanisms.py:19–20` 的 view 只包含 ID、人工规范答案、状态、outcome/step 分数；`select:42–59` 不接 gold。终答评价在 `subset_row:87–93` 调用选择之后才使用 gold。tree/revision 函数虽接完整 fixture，选择排序和保留只读事先分数；gold 仅用于之后的 correct/coverage 记录，未控制搜索分支、修改停止或难度路由。`checks.py:29–35` 的改 gold 例只支持该有限分离，不宣称排除全部现实泄漏。

有效候选以有理数值、单位组成规范键；无效项无票/分，但不删除其槽。plurality 是众数，不要求过半；平局按数值/单位升序，组内最小 ID。max_outcome/step_product 按分数下降、ID 升序；weighted_outcome_sum 先同答案精确求和，再按答案键解平局，代表候选按其 outcome 最大、ID 最小。step_product 的有效列表不能为空。分数全为人工 Fraction 输入，并非模型校准概率。

全文核固定文本与声明答案：43.0、32.0、32/1 等归到准确规范键；a3 的两个坏算式与正确终答同时保留，a4 的过程标签为真/假而非全部正确；无效 a6/e6 保留已有文字。三池标准答案为43分钟、32张、4桌，树/修改为13元。文字与人工答案视图一致，不假称运行了自然语言解析器或 Lab63。

`subsets:63–65` 以候选索引槽组合，k=0 只有空元组，负 k/超界拒绝；重复答案不合并槽。`summarize:95–105` 先每题同 k 等权，再 `build_report:197–201` 对三题等权。没有把 k=3 的20子集与 k=1/5 的6子集合并平均。

覆盖公式 `1−C(n−c,k)/C(n,k)` 与 bitmask 是针对这组有限槽位的独立核算路径（oracle:5–15），k>n−c 失败组合数为零；其总体 IID 无偏解释需要原 n 预定、固定解码分布、保留失败、k 预定等条件，设计:38–46 已明确。重叠子集无须彼此独立才能利用期望线性性。root 的全部宏平均纸笔分类是已有独立数学证据，本轮全文读了该记录并检查实现与协议，没有再枚举或把它改称自己的数值复现。

## 成本与依赖结构

`candidate_cost:79–85` 每槽记一次生成，包含无效输出；score 方法每有效候选只记一次整段评分，plurality 无神经评分调用。step_product 的多个步分不各算一次前向。账单的输入、输出和评分输入分别保留原字符串；`ledger:70–77` 使用 Unicode code point 的长度，不是 LLM token/FLOPs。oracle:17–33 从字符串逐字符复算是同一玩具成本定义的独立实现，不能验证模型真实代价。

树 `search:108–128` 对所有新节点记生成与评分，之后才剪枝。宽度1/2各生成4/6个节点；二轮都包含 prompt 与祖先文本，未假设 KV 复用。第一轮看似坏的前缀仍可能有纠正叶；“若两叶等概率续写均1/2”是声明的有限反例，不是 PRM 或真实 continuation policy 的测量。

修改 `revision:130–142` 只把紧邻上一份完整回答作为窗口历史，选择候选只来自已见前缀；r0→r1→r2 的3→13→23及最高分选错都保留。成本累计所有三轮历史与输出，没有把序列修改当 IID 抽样。

路由 `allocate:144–178` 使用人工 hint 与预定阈值；pilot 的两次生成、两次评分实际加入声明调用账。工作量可以相加，rounds/barriers/frontier 在 `172` 行被排除在跨请求工作总和之外，避免把依赖结构误加成成本。共享总槽6下，pilot扣除后只剩1/3求解槽；1/5另加pilot实际8槽。不同长度下同槽数仍不保证同token/FLOPs。

frontier 是该实现声明的活跃候选数；树例具体取每轮筛选前生成候选数的最大值，为2/4，不应与筛选后保留宽度1/2混称。revision 为1不表示历史对象都释放；报告同时保存历史用于离线审查。root 已指出该口径，README:51/设计:112 明确不测显存或内存峰值，最终1110候选:368/正式页:374也区分展开、保留与历史对象；本轮不据此扩展内存审计。

生命周期 `180–184` 仅固定抽象单位：小方案固定120、每请求9，大方案固定280、每请求6，交点160/3；两请求量20/80对应300/400与840/760。没有质量等价、现金、能耗或真实训练成本信息，不由该算术推荐模型。

## 保存、来源与失败现场

`storage.identity:15–22` 对当前 fixture 固定 SHA；来源覆盖 mechanisms/oracle/checks/storage/run 五文件和完整 Python 身份，验证器自身单列。`verify_saved:13–22` 先核当前可信身份、快照、可选 source-dir 字节、fixture、完成状态；之后仅用现行导入的机制重建。没有从输入目录执行源码。报告、pending payload、events、checks 与 progress 分别比较，保存检查只是自洽重放，不替代独立证明。CLI guard 位于两入口:2–3，先于 import/目录写入。

`run:29–36` 先写并 flush 事件，再增计数、更新 progress；`checks:7–16` 和各 yield 逐组交给 `run:41–44` 的 driver append/落盘，后续检查异常时已有列表仍归 driver 持有。完整 report 直到23组全部完成后才创建。`run:52–57` 保留异常位置、已完成事件与检查；磁盘不可写时 except 里的再写也可能失败，README没有许诺普遍恢复。

foreign-v1 实际 events 为108条：99 subset、3 pool_complete、4 search_round、2 search_complete。最后已写事件是 search_complete；progress 的最后成功版本停在107/search_round，failure.json 记录108/search_complete，现场 progress.json.tmp 仍保留。这与“事件已 flush、下一次 progress replace WinError5”完全一致，不是隐藏一条成功记录，也不应强行让三个文件伪造一致。具体占用来源未查，不归因某软件。

injected-failure-v1 保存34事件（33子集+一个完整study-time池），failure/progress都记录34，末池有33 rows，report/pending均不存在；此前完成的是行为 driver 的6项保存行为，Lab运行自己的机制检查尚未开始，checks.json为空。不能把它说成“机制第22项抛错保留前21项”的实测；那条路径只有逐yield所有权/落盘代码支持。两个失败和随后新目录成功均保留，未覆盖原失败。

## 实际执行计数与冻结身份

独立只读证据确认 formal-v1、foreign-v2 都为111事件、23检查组、2780具体比较，且 report/pending/events/checks/identity/fixture 六核心文件逐字节相同。行为v2的前四 operations 与v1完整相等，确实承接原失败，不是把原4次再执行了一遍。六份验证记录的拒绝原因与源码先后顺序一致：fixture/source/不完整在重放前拒绝；choice 在一次完整重放后、进入检查套件前拒绝。

因此作者交接范围为4次进入主生成流程（2完整+2部分失败），另3次验证器report重放；共7次构建开始，5次构建完整。4套完整23组检查=92组执行、11120比较。行为脚本共12个子进程入口，加既有formal一次为13入口；提前优化拒绝/覆盖拒绝不能误算为完成构建。以上都是作者已保存执行，本代理新增为零。

| 身份 | 字节 | SHA256 |
|---|---:|---|
| 数值 freeze | 27922 | `1aa7f09d62ffe1fca5a45f9e1c72acaf733c7e06d4bc36a6e3f09268657beeaf` |
| 设计 freeze | 见保存 manifest | `c08a7e0c3e095469a4b16cea5da4623b6714642f54a686472bb025ae65393107` |
| fixture | 13503 | `96484b2122d0b8d430dacc84f98dbc7943cc3bd2e92fb086a965ac6e863be4d6` |
| formal report | 1330151 | `2b2db1bea17f274959af32e72709c194c50544e1ceef666c493027c27ad03792` |
| 原README（现准确归档） | 5983 | `cd0ddaf6c0bbd61c48682cbf92e6aec08eb1e1d754b613edc6325cc18ba89827` |
| 现行README（仅D1文字修订） | 6022 | `f1f2a46458fe9aa947e386a886a1cfb5e22381dd8eb5db47b01619536850e49d` |
| 独立保存字段检查 JSON | 77296 | `3b15f64e8d54c44ad5a51b7f11485416a39418232d64ec4c582b83cf354e0d3d` |

六源码的逐文件大小、SHA、行数，以及134产物逐行身份与全部上述保存计数，详见独立检查 JSON。它仅绑定本轮实际读取的字节，不提供模型性能、通用沙箱或跨环境运行保证。未修改冻结源/README/Git，未重跑或扩充实验。
