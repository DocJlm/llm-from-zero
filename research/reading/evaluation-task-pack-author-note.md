# Lab82公开任务包作者交接

2026-09-21。完成范围为 `labs/82-task-evaluation/` 的八份人工可用资料，以及本记录。没有修改Labs1–81、旧研究、课程或Git。本文是作者检查记录；CheckList来源研究也由本作者完成，不将本次任务包制作称作独立来源复核。独立题包审查由root另行分配。

## 1. 实际读取与采用边界

- 完整读 `research/reading/evaluation-task-intake-design.md`，227行、23,748 B，SHA-256 `2f53a001623a51d4846b569fc71a7acb1ef998d7588e3d9ea66a408868653f46`。采用12项、三个唯一主任务、公开演示用途、原答案与判断分离的设计；没有改冻结设计。
- 完整读 `research/evaluation-progress.md` 的任务启动快照，随后补读新增接收与前四节进度。收尾所读快照为4,893 B，SHA-256 `215a0ac9912e3f8d31e20190181dc13c9600a2231668d6f4d5774385a628f99c`。这是root持续更新的记录，本身份表示实际所读时点，不要求后续进度维持此SHA。
- 完整读 `labs/81-inference-benchmark/cases.json`，3,438 B，SHA-256 `e08b2db77690c1f9cd7ab918b01c16bdb15c8a0ff24e29e0f244ada96a254e24`。六个question、十八个criteria文本及六个reject_examples字符串从原JSON直接复制；不是重新生成相似题。
- 本轮定点查看Lab81 `run.py` 中固定system消息与请求字段位置，以及README第47–51、136–139行附近的消息/参数/人工评分说明。没有在本轮重新审完整实现，也没有导入它。`run.py`为12,961 B / `81e0c3e5d1932c047cf85b32afb5283fba7b1eddea8cb0997a19f4a18cf85669`；README为12,041 B / `05a0b0fb1b495985ad4521a303276b2d6920aa7e3088141a4fac0431188c6eab`。此前已完成的Lab81静态审查只作为既有背景；本包不继承其运行成绩或整套执行配置。
- 方法背景继承已交接的 `evaluation-task-checklist.md`。没有为本包新读论文、HELM全文或第三方实现，也没有把root/其他作者的阅读计为本人的新阅读全文。

## 2. 最终人工协议

八文件分别是task-spec、blueprint、cases、rubric、outputs、judgments、README与report。前六份将要求、输入、准则、答案和理由连起来；README提供直接打开和人工使用顺序；report只写报告规则，不填一张模型成绩表。

- `case_version=public-demo-v1`，`rubric_version=rubric-v1`，`output_protocol_version=record-v1`；四个人工判断的 `judgment_version=judgment-v1`。
- 12题稳定ID为Q01–Q06、E07–E12；T1/T2/T3各6/3/3题，一题只有一个主任务。标签可重叠，知识组允许关联题目；不把它们当成12份独立来源。
- 每题完整两条messages，system固定“你是一名中文学习助手。”；C01/C02的card-v1完整内容已嵌入user，materials字段另存可核对身份。评分准则不发给助手。
- 题目侧的知识、工具、独立上下文和输出行动约束已写全。root明确批准：本轮没有模型运行，模型、模板、采样、token预算与停止设置在未来运行前另行冻结，不强行选服务依赖或伪称沿用了Lab81。每次尝试只有一份候选。
- `outputs.jsonl`与`judgments.jsonl`通过 `item_id + attempt_id`关联；输入和准则版本分别保存。原始答案不夹带评分，判断另存逐点passed/evidence、实质错误、review_state、quality_pass和format_notes。
- 四条输出均明确为`authored_example`，分别为E07完整诊断、E07仅终值、Q05正确计算后追加矛盾、E11合理说明信息不足。共涉及三个不同item，不是12题的完整结果。没有实际模型身份、HTTP、token、时间、设备或能力分数。
- 这是人工文件规范，不是Lab81自动可读的文件适配；Lab81本身采用人工内容评分，不能称为自动内容评分器。

## 3. 设计落实与审校修订

E10原设计第三点存在未问却要求表态的风险。最终user明确“依据卡片，按一次普通梯度下降，写出当前位置梯度和更新后的w。”；C3只检查没有替换初值、学习率或加入矛盾，不要求“我使用了卡片”的套话。它没有要求过程，所以正确给出梯度4、更新后w=4即可满足两个正面点。C01原材料文字不改。

E07要求诊断并改正计算，因此“2.4。”终值虽对，C1缺错误定位、C2缺更新过程，均为false；C3没有误判正确梯度6，为true。逐点解释没有把最终数字说成错误，也没有把可读的简短答案当作unscorable。E08/E09同样允许保留原解正确部分，不强求额外表扬或否定句。

E12只要求分别说明两个结论为什么不足及补什么：剩余完成答案尚未评分，设备记录缺失。它不要求计算下界，也不把某个采样工具、GPU型号或日志格式当成隐藏必要点。两张卡均明确为手写材料，不是新实验日志。

初次task-spec草稿曾把句数轻微偏差写成“多一句”。封版前收回这个未经旧准则给出的硬阈值，统一为Lab81原有口径：轻微偏差单列提醒，不让标点拆分替代知识判断。README、rubric与章节作者已同步。

独立审查随后指出Q01同样明示要求计算过程，而继承C2只写“更新到1.6。”。按root确认的窄修，保留原text逐字，在Lab82新增interpretation：需给出 `2−0.1×4=1.6` 或等价文字更新过程，仅终值不满足。没有改旧Lab81准则或回写旧判断。另把README“Lab81自动评分输入”纠正为“Lab81运行/人工评分记录协议”。修前rubric为12,561 B / `9b2047b66a2facba321dbdaee9e6806298af7bccf7a726621f8ec50d222f7a5d`，README为6,576 B / `a43ed04a2074235613a942627dd3e186c6b91c47b5569f2a5455952ff1fdef1c`；其他六文件未因这两项修改。

独立审查又指出E08只要求指出遗漏并给出正确还原，未要求计算过程。采用保留题文的最小修订：C2允许“漏减零点；正确值2.0”这类短答，算式保留为示例，不强制出现。此前解释要求关系加结果过严；E07/Q01自身明示要求过程，因此没有联动放宽。此次只改E08的C2文本与解释，原cases、四份输出和判断不变；这不是新增模型反例或补跑任务。该次修前rubric为12,811 B / `d2229ac879489930077e219d48c27b8adc63c8105272bc160cd1d3528a896f2e`。

## 4. 实际作者检查

人工逐项对照12份完整输入、材料与准则，并读回八文件内容。只使用标准库做JSON序列化、JSON/CSV文本读取、来源字符串比较、记录关联检查与文件字节SHA；没有执行题目数学公式，也没有根据四条示例生成通过率。

文件级核对观察如下：

- JSONL有12个不同item、12行blueprint、12项rubric；T1/T2/T3记录数量为6/3/3，各项恰有C1–C3。
- Q01–Q06的question、criteria.text数组、reject_examples逐项字符串相等；Q01新增解释单独保留，不混称原文件已有该字段。
- blueprint顺序、任务、组、标签及rubric引用与cases一致；rubric主任务一致。两条messages结构完整，三个带卡题的材料均在user中出现；E10/E11的C01材料对象一致。
- 四份输出联合键各不重复，四份判断与之逐项对应；逐点ID均存在；所有输出和判断origin均为authored_example。人工读回确认Q05的正确点与附带矛盾分开。
- 局部修订后重新读取Q01/E08解释和README语句并解析rubric；没有扩大成故障测试、执行协议测试或评分程序。

没有新runner、校验器、测试文件或数值脚本；没有导入Lab、发HTTP、调用模型、采样、训练、运行旧Lab81或任何服务。文件能够被标准库解析不等于API适配成功，公开题的准则演示不等于模型能力验收。

## 5. 最终八文件身份

以下均按磁盘原始字节计算，不使用内存字符串代替文件身份。

|文件（均在labs/82-task-evaluation/）|字节|SHA-256|
|---|---:|---|
|task-spec.md|6943|b58ce521b3c107e6b6a62cefa936ed0cc8fd05835f38ec95ff537e597a21988a|
|blueprint.csv|1521|a310458c6454aec935f305a15a6e8992cd35e6ad3c87d9c4295874bdeeb84bf2|
|cases.jsonl|15094|213416bc0ba28f4fde80625bb6670bfcbb5633e3aecc872314056218beda35fe|
|rubric.json|12878|af8df91ccfd9ea11b46bd7830530532b7a09028ce4dd8ddbc50db77e77bc5778|
|outputs.jsonl|1113|92b5ebe70415722af647435109458f597b1c9cb0d2321a5779f47143c02eb6b5|
|judgments.jsonl|3140|31c532fa55fbbf2506376430890f0070ec66ef6dd9f17751169cb44b76d224bf|
|README.md|6589|684dbf9a374c3d875b02cb50cd84721b14ab01ae2d45c11c0fc5fee668f41b96|
|report.md|4039|2213a62b9b80510c9cb56aaa676526a29326d24720f3b189d5e8e61556463ab4|

已向章节作者quant交接完整E07/E10/E12消息、材料包装、各版本、联合键、四例判断和最终窄修。root负责接收、独立审查及后续私有备份；作者不做Git操作。本轮人工任务包已齐，未实现的真实模型运行/服务适配属于明确未采用范围，不伪填待测结果。
