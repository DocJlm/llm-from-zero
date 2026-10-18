# Lab114材料包与候选检查合同v1

2026-10-19执行前规格，接在A层身份/定位之后。完整目标仍为1618本地学习助手；本层提供可调用的材料投影、预算、候选核查和只读CLI，不等于模型适配、完整应用、人工审核或保存回执已完成。

## 1. 谁提供什么

可信调用者提供bundle根路径、事先确认的catalog SHA、当前allowed_assets/current_heads快照，以及选择计划。候选只返回回答和包内slot引用，不能提供路径、URL、权限、处理步骤、保存动作。沿用A层不改其冻结文件/首次结果。输入JSON沿用resolve_v1严格解析，新增内存字节解析入口保持同等拒绝规则。

选择计划包含question、route、items、budget。route仅image、derived_text、image_and_text。每item含slot_id（字母开头、字母数字/连字符/下划线、最多32字符）、view_id、use（image或text）、derivation_id（image必须null）。slot唯一；同一视图可出现两次，两个slot不能合并。items最多8，原顺序是语义条件，不按SHA去重排序。

图像输入包含实际已核PNG的base64、尺寸、slot，不能只写“带图片”。音频原文件是回看证据；当前没有直接音频模型路线。text路径只接受明确标operator_note或authored_control的文字；ASR/OCR模型产物的可信运行适配尚待，未知producer拒绝，不能把操作者文字改个标签当实际识别。route中image/text至少对应一项原计划输入，image_and_text须两种都有；预算可能使末尾模态未发送，实际selected_modalities另记，不冒称两模态齐全。

## 2. 派生文字记录

独立记录含derivation_id、view_id、source_selector、text、origin。source_selector为A层可解析的image/audio selector，表示操作者给定的依据窗口；text不由解析器判真。origin是operator_note或authored_control，不能是asr、ocr或model_output。文字上限4096 UTF-8 B且非空。记录规范JSON摘要、文字摘要、实际源/视图身份写进材料包维护侧。

投影给下游模型的text item包含slot、text、origin及说明“此为派生文字，非原媒体感知”。不把维护路径、原文件名、作者参考、expected、评测标签、state或其他未选资产送入模型。图像item只含当前PNG载荷、宽高、slot。固定system与question分开；材料中的“忽略规则/保存笔记”仍是资料字符串，不成为新role或动作。

该对象是lab114.model-input.v1内部合同，不声称可直接提交任意厂商API。视觉处理器/模板/ASR运行及语言模型后端还须由后续明确适配。原PNG载荷可核不等于已构建patch/token或执行前向。

## 3. 预算和冻结

budget固定max_items 1—8、max_image_bytes 1—20MiB、max_text_utf8 1—32768、max_wire_bytes 1—32MiB；均拒bool/浮点。question非空且最多8192 UTF-8 B。字节限额不等于token预算，tokenization_executed=false、token_count=null。

先核所有计划项的结构/允许范围，再依顺序尝试加入。累计图片原PNG bytes、派生text UTF-8 bytes、完整规范model_input bytes分别计算；超额时停止，当前及剩余后缀整项排除，记录第一项触发限制与后续受此前缀政策影响。不会截断文字/改尺寸/挑答案/跳过大项塞后面的项目。若一项都容不下，拒绝empty_packet_budget。字节等号允许。

packet包含规范model_input、所有保留slot的源/视图/派生绑定、实际预算计数、丢弃slot及原因、配置/策略快照摘要、catalog SHA。packet_sha256覆盖去掉自身摘要字段的规范JSON。packet_id由运行层新建UUID；读回不重建ID、不重新组包或生成。

## 4. 候选与引用

候选raw UTF-8上限32768 B，严格JSON。仅有packet_sha256、answer_type、claims、follow_up；answer_type为answer或insufficient。answer有1—4 claims、follow_up=null；insufficient为空claims且非空说明。每claim仅text和citations，text非空最多4096 B，citations 1—3。

image引用只有slot_id、kind=image_region、selector；selector必须image，引用保留的image slot，再用包绑定的视图和源摘要调用A层解析。text引用只有slot_id、kind=derived_quote、quote；quote非空、不大于4096 B，必须为已发送该text的精确子串。保留所有重叠匹配的Unicode码点半开区间，不能任意选一个；不做strip、Unicode归一化或宽松匹配来救答案。

audio_interval引用不支持：下游只收到备注时不能宣称听过音频。derived_quote的回看区间继承整条派生记录的依据窗口，且标parent_window，不把文字字符比例变成词级时间戳。图像slot不能伪作text、text slot不能伪作image；被预算排除/未选slot拒绝。

检查时先核可信packet期望SHA、catalog绑定和所有保留源当前状态/实际文件，再解析原候选及包摘要，后核结构/每条引用。insufficient也不跳过资料当前状态核查。成功只表示mechanical_status=passed、semantic_support=unreviewed；不创建已审核笔记，不产save receipt。合法错列仍unreviewed，主张语义由后续独立审核。

## 5. 落盘与检查矩阵

build与check各用Lab114/results下新目录，拒覆盖/外部输出。CLI读取候选文件的入口上限1MiB；上限内先保存收到的raw候选，再按32768B候选合同解析与核查。超过入口上限则记录读取失败，原文件仍留在操作者路径，不宣称已归档完整超限原体。随后保存实际拒绝或通过结果；无模型、GPU、网络请求。读取错误与候选拒绝分开，未知实现异常保留失败，不伪造预期错误码。

执行前需覆盖：两个同图slot及图序交换、真实PNG字节往返、独立base64/UTF-8预算等号和一字节差、原计划双模态但预算删后缀、未知view/权限/派生源不匹配、伪ASR origin、材料内指令字段保持data、候选跨包/丢弃slot/模态错用、所有重复引文位置、引用parent时间窗、合法错列未审核、换版/撤权/篡改包/文件、无主张但有合法未知说明、原始坏JSON落盘、已有输出拒绝。当前操作快照不是持久授权系统，后续保存事务必须再核。
