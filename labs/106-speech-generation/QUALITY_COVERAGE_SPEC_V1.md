# Lab106 C：质量覆盖与汇总合同v1

2026-10-16，执行前规格。配套quality-coverage-inputs-v1.json含原创材料、作者构造记录与独立expected；actual_results为null。没有真人评分、ASR输出、真实音频/模型运行或硬件时刻。程序尚未实现/执行，不能把材料算术检查称C01—C12已通过。

## 范围与入口

计划实现quality_coverage.py的analyze(payload)与独立quality_coverage_probe.py。analyze只接payload，不接顶层expected、checks或无关字段；不从不存在的记录推断实测。纯标准库/CPU，不导入旧A1/A2/B或上游库。所有ID非空字符串，要求精确类型；Python bool不能充当整数。浮点NaN/Inf、未知字段/状态、非法引用、重复主键须抛ValueError，不能自动修复。

顶层材料文件只允许schema_version、kind、actual_results、payload、checks、invalid_cases。kind固定author_constructed_records_not_measurements；actual_results固定null。probe先保存源文件原字节和SHA；独立读取手给expected，对照结果/闭式/小循环，不将expected传入analyze。

## payload各表

| 表 | 精确字段和关系 |
|---|---|
| materials | id/language/task/stratum/text/acceptable_readings/conditions。task为tts或interrupt；language为zh/en/mixed。readings与conditions为字符串列表，允许空；它们是作者测试说明，不是自动合格判定。 |
| systems | 不重复的非空字符串列表；当前A、B仅符号，不指真实模型。 |
| policy | primary_attempt=1、max_attempts=2；只有这两个正整数，max不小于primary。 |
| runs | material_id/system/attempt/status/produced_audio。主键前三项，引用存在，attempt在1…max。status仅complete/truncated/error/not_started/cancelled_expected。前两者与cancelled_expected的produced_audio为true，error/not_started为false；本例该bool只陈述作者构造的是否有音频，不是实际文件。cancelled_expected仅用于interrupt任务。 |
| rating_plan | slot_id/material_id/system/attempt/listener_id/question_id，均字符串但attempt为正整数。slot_id和完整语义键各自唯一。语义键为材料/系统/尝试/听者/问题，条件由所指运行固定；必须引用已有run。question_id本版仅naturalness-v1。 |
| ratings | slot_id/score；每槽最多一条。score为1…5的严格整数。实际评分只允许指向complete且produced_audio=true的run；不接收null/0充当缺失。 |
| preferences | id/material_id/listener_id/order/choice；id及材料/听者组合唯一。order恰为A、B各一次；choice为A/B/tie/unavailable。材料的A/B首轮须都有完整产出；本表独立问题是自然度偏好，不混入ratings。 |
| word_error_counts | id/reference_tokens/hypothesis_tokens/S/D/I；id唯一，token为字符串列表，计数非负严格整数。N由reference_tokens长度确定，S+D≤N，N−D+I必须等于hypothesis长度。本模块仅汇总计数，不假装运行识别器或验证编辑路径最优；probe可独立检查三份手给简单编辑。 |
| latency_cases | id/status/ttfa_ms；id唯一，status同runs。ttfa是非负严格整数或null。complete/truncated/cancelled_expected须有首音，error/not_started须为null。这是本作者材料的有限合同，不声明所有真实error都无音频。 |
| annotation_case | duration_ms/reviewed_word_ids/annotations。duration正整数；reviewed词ID唯一字符串。annotation有id/word_id/category/severity/start_ms/end_ms；id唯一，word必须在reviewed内；category为pronunciation/duration/content，severity严格整数1…3，0≤start<end≤duration。 |

禁止把表外ID临时加入注册表。重复提交即使字节相同也拒绝，合并/去重策略须在其他版本明确，不在此处默默改变分母。除systems外各数据表可空；空材料与空run可用于空集边界。空annotation仍保留duration_ms。

## 完整清单与尝试政策

首轮槽位是materials×systems，不由runs反推。分别保留六类状态（含absent记录产生的missing）、有记录槽位与实际开始槽位；实际开始仅排除not_started/missing。complete不等音质合格或已播完。interrupt的cancelled_expected不当完整TTS，也不单凭名字当行为通过。

TTS覆盖分母为task=tts的材料数×系统数，首轮分子为首轮complete。同时输出每系统及每个stratum的planned/complete/其他状态。stratum为互斥主分层，不能把条件列表的多标签重复相加为总数。

另算预先约定的“至多两次、取第一次完整产出”政策：对每个TTS槽位在attempt≤max的记录中选择最小complete尝试；无complete则未完成。保留chosen_attempt、所有原尝试和重试数。不以最终成功替换首次失败，不把额外attempt当新材料，不重试缺失输入。

## 评分、配对和未知值

评分只描述评分表所覆盖的完整产出，另给总材料/完整产出覆盖。按行均值=sum(score)/行数；按材料均值先每个系统的各材料取均值再等权。没有评价的材料不参与后式，必须另计数量，不能补零。输出每个等级数量；没有评价时均值为null。

配对以相同material_id/listener_id/question_id及本合同指定同attempt为键，比较B−A。仅保留两侧均有合法评分者，返回逐对差、独特材料/听者数量、按对均值与按材料平均差。缺一侧不补零，不按排序zip。这里只是有限表描述，没有p值/置信区间，也没有重采样或独立性推断。

rating_plan中指向complete的槽位为eligible；其他为unavailable，不能进入1…5未知评分边界。eligible未填评分是missing。对每系统预定eligible槽位数n、已知和s、未知m，边界[(s+m)/n,(s+5m)/n]；n=0时null。A/B均有边界才给差[B低−A高,B高−A低]。它是未知值范围，不是置信区间，不替代生成失败统计。当前16槽均eligible，9已填/7缺失。

偏好同时报告planned/available/decisive/tie/unavailable，以及A/B胜、B/available、B/decisive、(B+0.5tie)/available；零分母为null。order只是呈现记录，choice已经解码到系统身份；交换order不改变现有choice的汇总。

## 自动指标、时间与错误

WER计数全部合并，包括空参考中已观察到的插入。若总N>0，pooled=(ΣS+ΣD+ΣI)/ΣN；总N=0则null并保留插入数。另给非空参考句等权比例、非空参考子集pooled、empty_reference_count。没有用这些值宣称TTS或ASR效果。

TTFA只对非null记录排序，n>0时最近秩q分位数为sorted[ceil(q*n)−1]，本版q=0.5/0.95；输出有首音/全部计划数、complete数及仅complete的同口径分位数。没有首音不记0，null不进排序。没有分布时null，不编成功时延。

错误同时给annotation事件数、带错误的不同word数/全部reviewed词数、每词最大severity后的分组计数、原始category计数、时间区间并集长度/duration。相交或相邻区间合并；重叠标注不能重复计算覆盖。空reviewed的有错词比例null，空annotations的区间覆盖0。severity值只作等级，本版不加权生成“总严重度分数”。

## 固定检查与实际证据

C01注册/首轮槽位与状态，C02每系统/分层TTS覆盖，C03重试政策与原失败保留，C04行/材料均值反转与等级分布，C05配对与两种差均值，C06计划缺失/范围，C07偏好分母与顺序，C08计数WER/空参考，C09首音覆盖/最近秩/完整子集，C10错误单位/严重度/区间并集，C11空数据，C12逐项非法输入。每项手给预期在checks中，不从实现回填。

实现后首次运行写全新results/quality-coverage-v1，必须拒绝已有目录、仓库外路径和Python -O。保留report.json、authored-inputs.json、normalized-records.json，含环境、源与输入SHA、实际值、选择的尝试、未填槽位、配对键、每层分母和全部失败。无需写假音频或人类日志。若规格/预期需要修正，先记录差异和原因，再新版本，禁止覆盖本v1和首次结果。
