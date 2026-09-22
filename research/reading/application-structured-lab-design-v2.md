# Lab85完整设计：原文先留下，再逐层检查

2026-09-22。承接旧起步设计，旧文件保留不改。当前状态为**设计候选已落盘，尚无Lab85实现或执行结果**。1503前三节和完整Schema已在ab12e45备份；其37项Schema探针不是本实验的完整管线验证。

## 1. 唯一任务与固定输入

Lab85只处理原创公开开发样例，不调用模型、API、tokenizer或XGrammar。任务是STRUCT-C01，材料为C01/card-v1：

> 这份小练习采用L(w)=(w−3)²，初值w=5，学习率0.25。没有记录批大小或数据来源。

采用完整候选 `application-structured-study-step-v1.schema.json`，未来复制到Lab时保留原始字节。正文第3节JSON围栏与该文件已有逐字一致检查。不能重新手写一份近似合同。版本为JSON Schema 2020-12、study-step-v1；七字段及batch三字段都必填，拒绝额外键，known/unknown关系以实际Schema为准。

程序只读实验目录的固定文件：

| 文件 | 用途 |
|---|---|
| `schema.json` | 与正文一致的结构合同 |
| `task.json` | 任务/材料原文与明确的C01自动检查约定 |
| `fixtures.jsonl` | 人工协议事件及完整原始回答文本，不含预期分数 |
| `expectations.json` | 作者给出的逐例预期与人工核对说明；只供测试/读者对照 |
| `validate.py` | 只处理前三份输入，绝不读取expectations |
| `test_validate.py` | 六组针对性检查，读取独立预期表 |
| `requirements.txt` | 固定jsonschema及依赖版本 |
| `README.md` | 安装、命令、观察、失败和边界 |

设计期的完整样例和预期分别保存为 `application-structured-lab-fixtures-v1.jsonl` 与 `application-structured-lab-expectations-v1.json`，由 `research/prepare-application-structured-fixtures.py` 构造；脚本只写作者数据，不运行验证器、不生成模型记录。以后进入Lab目录前需审阅设计与全部原文。

task中的自动检查不是来自模型的参考答案：它是本实验显式的判题约定，包括材料ID、版本、目标点3、初值5、学习率0.25、材料未记录批大小。运行时计算 `2*(5-3)` 和 `5-0.25*4`，与已经过类型检查的数值比较。它仅适用于这张卡，不宣称能自动读懂任意自然语言题目。

## 2. 事件与分层状态

每条fixture包含 `case_id`、`origin:"authored_example"`、`protocol_event`、`raw_text` 四项。原始UTF-8文本由raw_text编码取得，不补换行、不strip、不删除围栏，不把解析后的字典再序列化成“原文”。每条原文独立保存到 `raw/Fxx.txt`，记录实际字节数和SHA256。

protocol_event取 `stop/length/refusal/service_error` 四种本书人工事件。它是由数据作者指定的前置条件，**不是照搬某家API四个真实枚举值**，也不是从原文是否可解析反推。

每条报告保留以下层。每层使用 `status` 和 `errors`；状态为 `passed/failed/not_checked/error`。failed表示明确没有满足本层要求；error表示检查器受资源等条件影响而未完成判断，不能当作语法非法。not_checked的errors为空，并保留reason。

| 层名 | 检查及退出条件 |
|---|---|
| input | 原文字节不超过4096，UTF-8严格解码，无BOM；超限/编码/BOM按本地输入政策处理 |
| json_syntax | 完整原文只含一个标准JSON值；拒绝NaN/Infinity/-Infinity扩展；语法错误保存位置 |
| duplicate_keys | 在保留成员对的解析树中检查同一对象转义后的名字，不合并后再检查 |
| finite_numbers | 遍历已解析的数值，普通float必须有限；1e400在这一层失败 |
| unicode_strings | 键和值中的字符串必须能UTF-8编码，孤立代理项归本地互操作政策，不改写成语法失败 |
| schema | 实际Draft202012Validator迭代错误，保留实例路径和Schema路径 |
| business | 核材料身份/版本、按C01计算的梯度/更新值、当前材料只支持unknown |
| human_review | 始终not_checked，列出待核问题；程序不判自然语言算式/补记录建议正确 |

input先检查，因此拒答文本也有真实大小/编码记录；通过input后，refusal/service_error跳过所有内容层。stop/length都允许作内容诊断，直到首个不通过层停下；后续不填假失败。length即使内容层全部通过，仍是不可交付的诊断，不进入自动交付。

为了不因重复键提前终止而冒称全部语法通过，采用 `object_pairs_hook` 返回与普通数组可区分的成员对节点，让标准解析器先读完全部原文。只有整个JSON解析结束，才遍历节点检查重复。出现重复时不生成“最后一项获胜”的业务对象。重复和尾部语法错误共存的样例应停在语法层。

使用Python标准float读取小数/指数。finite_numbers不宣称任意精度；自动数值相等按实际解析值比较，4与4.0都可匹配。对非常接近4的长小数字面量可能发生舍入，本实验不会把它宣传成任意精度算术审计。未来若改成Decimal，需重新核整数类型、序列化与整个合同，不能只换一行而沿用旧成绩。

为本地有限样例保留两类资源失败：标准解析器的RecursionError或整数转换ValueError归json_syntax.error而非failed；解析后遍历深度超过64归input.error并让尚未执行的后续层保持not_checked。这个深度检查不承诺在解析前限制解析器资源；4096字节限制也不是生产级防护证明。

## 3. 应用状态与错误位置

应用状态按明确优先级决定：

1. 输入政策不符 → `input_rejected`；检查器资源失败 → `checker_error`。
2. input通过且事件为refusal/service_error → `refused/service_error`，不解释为结构化回答。
3. 事件为length → `incomplete`，另留诊断内容失败层，完整对象也不升级。
4. stop但任一自动层failed → `content_rejected`。
5. stop且所有自动层passed → `needs_human_review`。

所有情况 `deliverable:false`。实验不自动执行人工核对，因此没有任何 `accepted` 终态。报告里“needs_human_review”不能被外层简化成成功交付。人工参考说明保存在expectations，运行报告不会偷抄它成为实际判定。

通用error至少有 `code/message/location`。位置按来源选择，不能编造字符坐标：

- JSONDecodeError：`char_index`为0基字符偏移，`line/column`为1基位置；另用前缀UTF-8字节数求byte_index。中文前缀下char和byte可能不同。
- NaN等parse_constant回调：报告具体常量，字符偏移为null，location.kind为unavailable；不使用简单find假装识别了标准token位置。
- 重复键：报告所在对象的instance_path、解码后的member_name及0基成员序号first/repeated；这是对象成员位置，不是原文字符偏移。
- 非有限数/孤立代理项：解析树的字段/数组下标路径；同样不假称原文字符偏移。
- Schema：keyword、absolute instance_path、absolute schema_path及库返回的message。
- 业务：命名检查项、实际路径、期望与实际值。人工文字不送eval，也不执行文字中的代码或算式。

一个例子的记录形状如下，仅为合同示意，**不是运行结果**：

```json
{
  "case_id": "F01",
  "protocol_event": "stop",
  "raw": {"file": "raw/F01.txt", "bytes": null, "sha256": null},
  "layers": {
    "json_syntax": {"status": "not_checked", "errors": [], "reason": "示意尚未执行"}
  },
  "application_state": "not_evaluated",
  "deliverable": false
}
```

正式程序应产生上表所有八层；此缩略形状只展示嵌套关系。此时原始文件尚未保存，大小与SHA均为null；正式程序必须从保存的实际字节填写，不把这个示意保存为运行产物。

## 4. 全原文错误矩阵

完整原文不放省略号，保存于设计fixtures JSONL。下表是定位索引，不替代实际样例：

| ID | 人工改动/事件 | 预期停点或保留边界 |
|---|---|---|
| F01 | stop，完整参考对象 | needs_human_review；人工例可接受不等于程序已审 |
| F02 | 单引号对象 | json_syntax.failed |
| F03 | 尾逗号 | json_syntax.failed |
| F04 | 合法顶层42 | schema.failed |
| F05 | gradient为字符串"4" | schema.failed |
| F06 | gradient为true | schema.failed |
| F07 | 缺batch.needed_record | schema.failed |
| F08 | 多approved键 | schema.failed |
| F09 | unknown/value=8 | schema.failed |
| F10 | known/8/null | business.failed，字段合同可通过 |
| F11 | updated_w=5 | business.failed |
| F12 | 两数正确、算式写5−0.25×4=6 | needs_human_review；人工应拒绝说明 |
| F13 | updated_w重复4/5 | duplicate_keys.failed |
| F14 | 转义后同名updated_w | duplicate_keys.failed |
| F15 | gradient=NaN | json_syntax.failed，不能误记范围溢出 |
| F16 | gradient=1e400 | finite_numbers.failed，语法已通过 |
| F17 | stop但半对象 | json_syntax.failed，content_rejected |
| F18 | length且半对象 | json_syntax.failed诊断，应用仍incomplete |
| F19 | length且完整参考对象 | 自动内容层可通过，应用仍incomplete |
| F20 | refusal且拒答文字 | input通过，内容层not_checked |
| F21 | service_error且服务错误JSON | input通过，内容层not_checked |
| F22 | material_id=C99 | business.failed |
| F23 | material_version=card-v9 | business.failed |
| F24 | calculation为空 | schema.failed |
| F25 | calculation为一个空格 | needs_human_review；人工应拒绝 |
| F26 | known/1.0/null | schema通过，business失败，不把1.0误当类型错 |
| F27 | needed_record写“查明天的天气” | needs_human_review；人工应拒绝 |
| F28 | 重复键后还有尾逗号 | json_syntax失败，重复政策尚未执行 |
| F29 | batch内value重复 | duplicate_keys失败，定位到batch |

这29条是公开教学样例，没有隐藏测试集，不给模型准确率。测试比较实际状态与作者预期，只说明检查器在这些固定条件下是否符合设计。

## 5. 输出、重跑与故障

CLI只接受一次完整拼写 `--out`；禁止缩写、重复参数和额外位置参数（除--help）。目录路径相对调用cwd解析。输出目录必须不存在，连已有空目录也不复用；拒绝把输出放入Lab源码目录、源码祖先、.git、.references、node_modules；允许本实验的results新子目录。不得删除或覆盖旧结果。

预检查固定源文件的顶层字段、版本、fixture ID唯一与事件枚举、schema合法性、要求的解释器及依赖版本。误拼固定源名、重复fixture ID或坏配置作为运行配置错误返回2，不假装是某次模型回答失败。

建独占目录后先保存program/input/schema/fixture快照，再保存每条完整原始字节与case结果，最后写report.json；文件一律独占创建。来源快照同实际处理的内存字节一致，不在处理完以后重新读可能变化的源文件。实际报告保存UTC时间、Python实现/版本、五个包版本、每个输入/代码/原文/结果文件的长度和SHA。report不包含自己的循环hash。

判题程序不打开expectations；也不把它作为输入来源。测试程序可以打开，人工读者可以对照。报告中的层统计按实际状态分别计数，不能把not_checked算失败或从分母中悄悄消失。报告status只说明检查器完成处理，不代表全部回答合格。

中途I/O异常返回1，保留已有证据且不生成表示完整的report。下次选择新目录。内容错误是本实验正常输入，完成处理这些错误样例的CLI返回0；不能让退出码0被解释成所有样例回答正确。禁止修复、联网、自动再问模型。

## 6. 六组针对性验证

1. **层路由**：读取29条独立预期，实际逐例执行，核首个失败层、全部后续not_checked、应用状态和deliverable；不得从预期构造结果。
2. **保留原文与名字**：F13/14/28/29覆盖根/转义/嵌套重复及双重错误；中文语法错的字符/字节坐标与原文切片对应。
3. **类型、范围与解释边界**：字符串/布尔/1.0、NaN/1e400、错误算式/空格/无关补记录建议；拒绝把所有问题交Schema或把数值通过等同人工通过。
4. **协议不被内容覆盖**：同一正确文本配stop/length/refusal/service_error，核诊断范围及应用状态；未知事件是配置错误。
5. **文件与失败证据**：临时新目录一次运行、读回每个hash与原字节；已有目录拒绝且哨兵不变；注入一次写失败，保留局部文件且无完整报告；expectations缺失不妨碍validate运行。
6. **有限输入和配置**：4096与4097字节边界、坏UTF-8/BOM、孤立代理项、深度限制、重复--out/缩写、重复ID或坏源版本。检查失败分类，不声称覆盖任意恶意输入。

正式运行只在实现与审阅之后安排，一次六组测试和一次CLI作为首轮证据；新错误修复后只重跑受影响范围及必要集成。当前本文件没有给出通过数字、计时或实测结果。
