# Lab106 D前置：保留完整音素串的分块合同

2026-10-16，v1。此合同只检查给定音素串能否完整交给固定Kokoro接口；不实现G2P、模型推理、发音评价或文字对齐。先冻结本文件和frontend-plan-inputs-v1.json，再实现和运行。输入中的音素均为作者构造，不冒充Misaki实际输出。

## 为什么在生成前检查

固定KModel逐字符查词表，不存在的字符会被过滤；KPipeline若收到过长的某些文本/token路径结果，会截到510。音频文件存在因此不能证明读完原文。本合同检查原串的每个Unicode码点，用完整词边界拆块；不删除空格、标点、组合附标或未知字符。长度单位是Python字符串码点数，与该固定实现一致，不是汉字数、字节数或人感知的单个音素数。

来源为resource-candidates-v1.json固定的Kokoro/Misaki与中文模型。KModel给每块前后各补一个ID0，故510加2才是512。模型词表来自固定config；声音pack的第一轴由实际加载时取得，当前作者材料给定voice_rows只用于索引合同，不证明真实张量形状。

## 输入与失败

plan_phonemes(payload)只接六字段：text、phonemes、vocab、max_phones、voice_rows、frontend_issues。text须为非空白字符串，phonemes允许空字符串以记录失败；vocab是单码点到互不重复正整数ID的非空字典，ID0留给边界。max_phones为1…510整数，voice_rows为正整数；bool不当整数。frontend_issues为非空字符串组成的列表，空列表表示调用者没有报告问题，不等于已证明前端没有问题。拒绝额外字段，expected只供检查器使用。

结构错误抛ValueError；内容无法进入模型时返回blocked，完整原文/原音素仍在返回值中，chunks必须为空，不留下可误用的成功前缀。依次报告：frontend_issues非空、空音素、词表外字符、全为分隔符、不能完整分块、声音索引超界。词表外字符保留所有位置及字符，重复出现不能只记一种。

## 明确的分块政策

分隔符集合为ASCII空格、斜线、逗号、句点、分号、冒号、问号、叹号、省略号、长横线、双引号、左右括号、左右中文双引号。这是作者有限政策，不声称所有标点均适合作声学停顿。

一个不可拆单元由连续非分隔符及其后完整的分隔符串组成；开头分隔符附在第一个单元上。末尾分隔符不另生成纯标点块。没有分隔符的非空字符串自身是一单元。按顺序贪心装入max_phones，满后换块；不切单元、不重新调用G2P、不裁尾、不规范化Unicode。某一单元本身超限时整项blocked，即使前面单元可用。比如510个a再加空格和b，本政策拒绝长达511的第一个单元；不会为了提高通过率擅自删掉空格。变更边界政策需要另立版本。

每块给出[start,end)码点区间、原样音素、前后ID0的token_ids、voice_row=len(phonemes)-1；要求每块长度≤voice_rows。所有块严格首尾相接，拼接必须逐码点等于输入。voice_rows不足时拒绝，不自动换声音或缩小上限。原文只保存在请求层，每块text_span=null，不臆造中文规范化、英文混排后的文字对应区间。

通过状态名为ready_for_model；phoneme_partition_complete=true只表示给定音素串全部进入计划。text_coverage_verified=false、audio_complete=null始终保留。真正D运行还要核对G2P漏字/语言/数字/多音字、加载的vocab与声音shape、逐块实际返回、拼接音频和评价覆盖。即使全部音素已保留，也不能据此声称原文发音正确或完整。

## 18项作者材料与必要拒绝

F01中文形状、F02英文形状、F03混排形状、F04恰510、F05第510位为边界的511总长、F06不可拆511、F07内容510加边界超限、F08两处未知字符、F09空音素、F10纯分隔符、F11保留首尾及重复空格、F12组合附标和重音符号、F13声音索引超界、F14前端主动报告缺失、F15后段超限整项拒绝、F16单码点最小块、F17贪心合并三个单元、F18单个未知字符。精确输入及期望区间/错误名在JSON中，actual_results保持null。

检查器另外改变有效输入的结构，覆盖额外expected、缺字段、bool、超限/零上限、空白text、非字符串音素、词表多码点键、零/重复/bool ID、无效问题列表、非字典输入等，确实捕获ValueError。有效输出再独立核区间、拼接、边界ID、每码点ID和声音索引，不只检查状态。无模型调用、网络、随机数或音频。

## 执行与证据

实现frontend_plan.py和frontend_plan_probe.py后，命令为python -X utf8 labs/106-speech-generation/frontend_plan_probe.py --out labs/106-speech-generation/results/frontend-plan-v1。输出必须为本Lab results下新目录；已有目录、外部目录和python -O均在运行前拒绝。保留原输入副本、逐项计划、报告、Python版本与源/输入SHA。失败也写报告并以非零退出；不得修改冻结期望掩盖失败。旧A1/A2/B/C不重跑。

本规格不宣称CPU前端环境已可离线复现；资产入口和待补依赖闭包见frontend-assets-v1.json与FRONTEND_ASSETS_V1.md。完整D规格、真实模型桥接和端到端验证仍待。
