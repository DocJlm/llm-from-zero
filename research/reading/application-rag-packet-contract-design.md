# Lab91材料包与引用检查的具体设计

2026-10-06。依据当前1509前两节和已读模型模板；本页不是已实现/已运行说明。上一回合7f95d71为progress，546147核当前工作区干净。

## 模型与输入计数

沿用前面课程Qwen/Qwen3-0.6B@c1899de289a04d12100db370d81485cdf75e47ca，不作当前模型推荐。5ebc05现查只有配置/分词文件和模型卡，没有model.safetensors。已有权重metadata不等于已下载或已加载。

本次可执行部分先固定Transformers4.57.3/tokenizers0.22.1/Jinja3.1.6的本地fast tokenizer，local_files_only=true、trust_remote_code=false；不执行模型、不调用API。完整读config/generation_config与tokenizer_config及提取Jinja（5ebc05/57c544），特定模型原生限制与本实验操作上限分开。

模型输入合同：两条纯字符串system/user消息，不用tool/assistant历史，不让server隐式换模板；add_generation_prompt=true、enable_thinking=false、truncation=false、padding=false。先渲染完整提示，再以add_special_tokens=false分词，与apply_chat_template直接tokenize的IDs核对。保存渲染文本、全部ID、attention mask及实际操作参数。禁止按“每条消息单独计token再相加”认定完整请求长度；那项只作教学对照。

设计操作预算2048，其中预留输出512，实际输入上限1536。不是把tokenizer_config里的131072当服务可用长度，也不把model config40960当性能保证。真正模型调用另需核固定引擎、权重与运行参数；本次分词探查不能冒充推理。

## 材料包

回读指定Lab90产物，先核报告SHA及query/actor/index/policy/view等身份，再从最终列表生成有序材料。原始候选、实际入包、因预算未入包各存清楚。来源保持原record ID、revision、文字SHA、原件parts、上游request/report身份，不覆盖旧文件。

提供给模型的资料项只有局部id、record_id、source_revision与text；冗长字节SHA与权限证明保存在程序侧registry。局部E01的含义由packet_id绑定，不能跨包复用。问题、全部source keys、模板及tokenizer身份、入包顺序与操作预算参与packet身份。配置身份与执行代码SHA分别保存。

按既定顺序尝试整条加入并重新对**完整消息**计token；若超过1536，记录这条排除理由并继续尝试后续较短条目，不用“第一条放不下就终止全部打包”。最终再次分词核限额，不悄悄截断原文。基底规则和问题已经超限则拒绝整个包；没有材料可以进入时明确empty_after_budget，不能返回一个分隔串就算非空证据。

原始资料里的分隔符、特殊token字面和Unicode分别诊断。模板提示不改变真实权限；必要的结构token处理政策要看实际探查结果后冻结，不能擅自strip或改原件使检查通过。

## 输出对象与引用定位

对最初intake中的“模型输出answer及码点span”作具体化：不要求模型数准字符索引。模型返回status、claims、limitations三个字段，程序根据claims和limitations渲染供阅读答案，并计算渲染后各claim的位置；原始响应字节仍完整保留。

- status：answered、partial、insufficient、conflict之一；它是模型/fixture声明，不能自动变成审核结论。
- claims：每项含text与citations。citation含evidence_id、quote、occurrence（整数且从1开始）。quote必须是该实际入包text的原样非空子串；重复出现时用occurrence明确指第几次。
- limitations：字符串数组，写缺失条件或冲突说明。结构能检查是否存在/类型，不能因此认定说明充分。

程序枚举原文所有精确匹配起点，以码点位置从左到右排序（重叠匹配也计入），按occurrence选唯一范围，再得到UTF-8字节范围。保存quote、码点/字节、原文SHA与来源parts交叉映射；合成分隔不能捏造成原件文字。

这个策略比让小模型直接输出几十个位置整数更容易说明与排错，仍不保证引用语义支持claim。原样引文、ID存在、位置精确、schema有效是机械层；支持、反驳、条件缺失与推导正确性保留独立审核记录。参考判断不能进入prompt或打包选择。

## 必须覆盖的有限行为

使用真实Q01/Q04/Q03/Q08/visitor结果及S3来源作为回读输入；其原query保持不变。单独authored资料用于版本冲突、部分支持、重复引文与长首条例，不把它们称实际召回。

冻结矩阵应包含：正常引用、计划当实际、相关但不支持、已知但未入包ID、无权限ID、跨包ID、错误quote/occurrence、双引文联合支持、仅部分支持、缺失、冲突、schema类型/额外字段/重复键/非有限数/Unicode、超限、length/拒答/服务错误/缺终态、缓存或索引版本不符。所有响应fixture保留完整字符串并标authored；测试通过不是模型正确率。

生成路径与审核路径分开设计。当前先完成真实分词和确定性包/引用检查；若实施有限CPU生成，须另外先冻结完整权重身份、输入、seed/采样/停止和原始响应保存规则，再运行，不从模板或fixture预测模型成绩。单GPU/多GPU也分别给运行条件与预算，不产生默认云费用。

下一步：九条完整模板探查输入先提交，再执行限定tokenizer；根据实际结果闭合特殊符号与预算合同，冻结Lab91全部输入/响应/schema/异常矩阵后实现。不先写通过计数。
