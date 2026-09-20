# 1402：Lab23与Lab54保存报告的定点实读

2026-09-21。状态：本轮指定字段与必要定义已读，供root和1402作者直接引用。只写本文件，没有改旧报告、源码、章节、先前设计或Git。数值表均抄自已有JSON；本轮没有重新运行Lab、模型前向、训练、采样、PPL/交叉熵计算程序或旧验证器。纸面关系说明与旧实测严格区分。

## 1. 两份材料分别回答什么

- **Lab23**：同一套原创手写条件规则，改变评分窗口。不是训练模型，也不是大模型性能测试。可以用来解释目标覆盖和上下文改变为何使分数不同。
- **Lab54**：一次已有的真实CPU小模型SFT，两个训练标签分支使用共同助手评测目标。可以解释总NLL、正文NLL、结束符NLL与回答质量的关系。不能凭这两个分支推出某种方法对所有模型都更好。

两份报告不能放在同一PPL排行榜里。模型、词表、文本、评分条件均不同；一个是规则表，一个是固定小模型实验。本章的实践是读懂比较条件，不是在它们之间选赢家。

## 2. Lab23：先读目标在哪里，再看分数

报告：`labs/23-language-generation/validation/default/report.json`。

`kind`明确为`authored_conditional_table_and_exact_probability_arithmetic_not_trained_model`。`limits`说明：无模型权重/API/tokenizer训练；本地词符为完整Unicode字符串；评分使用未施加采样过滤的原始条件规则。报告`reproduction.python`为3.12.10，`script_sha256`与本轮只读哈希吻合。

三个分支的序列相同：

```text
位置    0      1   2    3   4   5   6    7   8
序列  <BOS>   我   学   AI   。  你  用   AI   。
```

共同设置是`window_size=4`、`use_bos=true`、`include_eos=false`。这里的4是原序列窗口最多包含的项数，不意味着每个目标都有4个历史token；目标在窗口内还需要它自己的位置。BOS是上下文哨兵，不在正文计分字节中，也不是这些分支的目标。

### 2.1 完整汇总表

以下每项均来自`windows.<分支>.stats`，没有本轮重新求指数或对数。

| 字段 | `stride_1` | `stride_3` | `stride_4` |
|---|---:|---:|---:|
| `stride` | 1 | 3 | 4 |
| `nll_sum` | 7.431476190733861 | 8.24240640695019 | 6.409824943201879 |
| `valid_tokens` | 8 | 8 | 6 |
| `mean_nll` | 0.9289345238417326 | 1.0303008008687737 | 1.0683041572003131 |
| `perplexity` | 2.531810156642779 | 2.801908524470203 | 2.9104396644197523 |
| `utf8_bytes` | 22 | 22 | 字段不存在 |
| `bits_per_byte` | 0.48733426576618843 | 0.5405126749226572 | 字段不存在 |
| `scored_positions` | 1,2,3,4,5,6,7,8 | 1,2,3,4,5,6,7,8 | 1,2,3,5,6,7 |
| `missing_text_positions` | 空列表 | 空列表 | 4,8 |

前两项的`bpb_status`均为`complete_text_only`；第三项为`not_reported_incomplete_or_eos_protocol`。这段状态字符串包含两种可能原因，本次stride4的实际原因是覆盖不完整，因为它的`include_eos`仍为false。不能将不存在的字段抄成0，也不能说第三项“BPB为未知的某个数字”。

定义由只读源码`language_generation.py`的`metrics`（160–176）与`evaluate_windows`（205–230）核对：S是保存逐目标NLL的和，N是计分项数；mean=S/N，PPL=exp(mean)。完整正文且不含EOS评分时，字节B按`''.join(tokens).encode('utf-8')`计，BPB=S/(ln2×B)。空NLL列表或不为正的字节数被拒绝。

字节口径可纸面核对：原文`我学AI。你用AI。`有6个三字节中文/全角标点码点和4个ASCII字母字节，共22字节。不是9个序列位置的字节数，也不把重叠窗口反复输入的历史重复计字节。这里采用完整词符字符串，不应把这个便利条件默认为任意字节级tokenizer都成立。

### 2.2 目标4和8的上下文

`rows[].position`是上述完整序列中的目标位置；`context`记录实际给规则表的前文。窗口的`begin`含、`end`不含。

| 分支 | 目标位置 | 目标 | 负责该目标的窗口 | `context_start` | 实际`context` | 保存的NLL |
|---|---:|---|---|---:|---|---:|
| stride1 | 4 | 。 | [1,5) | 1 | 我，学，AI | 0.10536051565782635 |
| stride3 | 4 | 。 | [3,7) | 3 | AI | 0.9162907318741551 |
| stride4 | 4 | 。 | 无计分窗口 | 不存在 | 不存在 | 不存在 |
| stride1 | 8 | 。 | [5,9) | 5 | 你，用，AI | 0.9162907318741551 |
| stride3 | 8 | 。 | [6,9) | 6 | 用，AI | 0.9162907318741551 |
| stride4 | 8 | 。 | 无计分窗口 | 不存在 | 不存在 | 不存在 |

stride4仍有输入窗口[4,8)和[8,9)，但位置4和8分别在这些窗口的首位，没有窗内前驱用于预测它们。不能把“该符号作为输入出现”当成“该符号作为目标已评分”。末尾[8,9)的`targets=[]`。

stride1/3的计分位置相同，目标4的历史与NLL不同；目标8的历史也不同，NLL却相同。后者很适合提醒读者：**上下文改变不保证每个目标的损失都改变，更不保证一定变好。** 不能仅因总N同为8就把两个分数的差解释为模型参数改善。本轮只据保存值解释这些关系，不重新执行条件规则验证因果路径。

三个分支全部`windows`列表本轮已读：stride1的目标分配是[1,2,3]、[4]、[5]、[6]、[7]、[8]；stride3是[1,2,3]、[4,5,6]、[7,8]；stride4是[1,2,3]、[5,6,7]、[]。这是对保存列表的读取，不是再次调用planner。

## 3. Lab54：两种训练目标，使用同一种测试指标

报告：`labs/54-small-sft/outputs/comparison-v2/report.json`。`kind`为`actual fixed CPU SFT, two masks with unequal scored-token budgets`。

准确模型键是：

```text
new_task.selected_full_sequence
new_task.selected_assistant_only
```

不是`new_task.full_sequence`或`new_task.assistant_only`。本设计最终已使用正确键；检索报告时应保留`selected_`，避免读取空对象。各分支之下先选`test`，再看`assistant_NLL`或`generation`。

共同评测设置从已保存`config`与必要只读定义得到：325类原始softmax，context32，全部助手正文及各段助手EOT计分，保留UNK；用户内容、角色头、用户EOT不属于助手目标。输入按完整参考对话构造，右PAD、无跨对话packing、外部只移位一次。`protocol.evaluate`完整采用段149–181显式使用`assistant_only`，不随训练分支切换评测mask。

报告中的训练分支目标不同：full训练计分21,040次，assistant训练计分6,600次；不能拿两条训练loss曲线的值当共同测试指标。二者各240步、同初态和输入计划的声明在固定config中；本轮没有重走训练，也没有重新扫描每步训练日志证明声明。

### 3.1 两个test.assistant_NLL完整字段

| 字段 | `selected_full_sequence` | `selected_assistant_only` |
|---|---:|---:|
| 选中step | 100 | 40 |
| `nll_sum` | 151.39778014736896 | 164.93857651534165 |
| `targets` | 45 | 45 |
| `mean_nll` | 3.364395114385977 | 3.6653017003409256 |
| `perplexity` | 28.916001134893065 | 39.06792119037898 |
| `unknown_targets` | 7 | 7 |
| `content_nll_sum` | 147.92545271282643 | 145.84692831097723 |
| `content_targets` | 33 | 33 |
| `eot_nll_sum` | 3.4723274345425335 | 19.091648204364414 |
| `eot_targets` | 12 | 12 |

`unknown_targets=7`是包含在正文33个目标中的计数，不是在45之外额外加7。它们仍是UNK目标，不能把这份字符模型的NLL当作对7个原始未知字符的无损编码概率。45=33+12可以直接纸面核对。

`protocol.evaluate`分别保存loss总量、正文与EOT分项；因为总量按batch求和再累加，分项按位置转成标量后累加，展示十进制可能有末位舍入差。总量等于两分项之和是实数定义下的关系，不应要求保存字符串十进制相加逐位相同。

可供正文使用的纸面关系，不新增结果文件：

- 正文分母同为33，full的正文S更大，因此正文平均NLL更大。
- EOT分母同为12，full的EOT S更小，因此结束事件平均NLL更小。
- 粗略到三位小数，full正文多约2.079 nat，EOT少约15.619 nat，最后总量少约13.541 nat。它们只是对表中原数的纸面差额说明，不是新一轮评分。
- 全部45个目标平均后full更低，这与正文分项的相反排序并不矛盾。

本轮没有重新对logits求CE、对均值求exp或遍历原模型参数。已有PPL数字直接读表，足够用来解释单调变换不会改变这两份总NLL的排序。

### 3.2 两个test.generation完整汇总

这部分补齐上轮尚未完整读取的assistant汇总。两个`generation`对象都有6个顶层字段：下表5个汇总字段及`records`。各自`records`长度为12；本轮未重新逐条判定原文EM，也未重读全部180条跨模型/划分轨迹。

| 字段 | full | assistant | 正确解释 |
|---|---:|---:|---|
| `answer_turns` | 12 | 12 | 12个助手答案轮；不是12段两轮对话，也不是12个知识组。 |
| `raw_string_EM_count` | 0 | 0 | 严格原字符串匹配且正常EOT结束、无非法协议/UNK内容。 |
| `UNK_normalized_token_EM_count` | 0 | 0 | 生成编号连同EOT匹配映射后的参考编号；有损表示诊断，不等于原答案正确。 |
| `EOT_stop_count` | 12 | 12 | 这12次答案生成均以EOT停下；不证明答案正确。 |
| `invalid_protocol_or_UNK_count` | 5 | 0 | 内容中出现任一被标为非法协议类别或UNK的答案轮数，不是非法token总数。 |

`invalid_protocol_or_UNK_count=5`不能据字段名细分成“5次UNK”或“5次角色头”：本轮读取的是合并计数，没有逐条重新分类。`assistant=0`也不代表内容正确，其原文EM仍为0。

定义通过只读`reports.py`29–83核实：原文EM同时要求EOT停止、无非法内容、解码字符串严格相同；token EM要求EOT停止且完整新token列表等于参考映射ID列表。非法内容集合在该固定实现包含PAD、UNK、BOS、旧EOS、USER、ASSISTANT；终止EOT从正文中去掉后再判断。这里的规则是Lab54自己的固定规则，不是通用聊天评测规则。

### 3.3 12次生成为什么不等于整段自由对话

`config.generation.scoring_prompts`明确每个助手轮采用此前的参考消息。`scope`也写明`gold previous-turn history`。

本轮定点完整读`protocol.compile_example`77–112：按原始消息顺序构造`ids`，进入助手消息时先复制`prompt`，再把这条参考答案写入整段`ids`。后面的助手轮因而包含前一轮参考答案。`reports.generation_suite`逐个调用这些独立`answer['prompt']`，没有把上一轮生成结果接给下一轮。

在一次答案内部，`generate`确实把刚生成的token接到自身history，继续预测；但跨答案轮又使用下一份预先构造的参考prompt。因此可称**逐答案轮自回归生成，跨轮使用参考历史**。不要简称为“整段对话自由滚动成功率”。

实际生成约定是325类未经滤除的greedy argmax，最多`min(12,33-prefix_length)`个新token。EOT是唯一停止token，另有新token数和上下文长度上限，不能裁剪上下文或重置位置。文本中的角色/UNK/旧EOS不能先删掉再判分。表中12/12遇到EOT停下与0/12原文EM同时成立。

### 3.4 coverage完整表与分母

`coverage`三个划分本轮均已读；1402主文只需新测试一行，另外两行便于核查不要错取validation。

| 划分 | `answer_turns` | `answer_content_characters` | `known_content_characters` | `character_position_coverage` | `fully_encodable_answers` | `raw_string_EM_vocabulary_ceiling` |
|---|---:|---:|---:|---:|---:|---:|
| train | 36 | 129 | 129 | 1.0 | 36 | 1.0 |
| validation | 12 | 50 | 44 | 0.88 | 7 | 0.5833333333333334 |
| test | 12 | 33 | 26 | 0.7878787878787878 | 6 | 0.5 |

这是本实验字符编码下的字符位置，不是UTF-8字节。测试33−26=7与`unknown_targets`相合；完整可表示答案6/12给出0.5的严格原文EM词表上限，不等于模型已经答对6次。不要把78.79%的字符覆盖率误写成78.79%的答案正确率。

固定config的test有8条对话、4个知识组；其中单/双轮混合形成12个助手答案轮。NLL分母45、EM分母12、划分单位知识组4、对话数8分别承担不同作用，不可互换。现有scope只支持这份原创有限数据，不支持通用聊天、工具、GPU或广泛能力退化结论。

## 4. 选模与v1/v2历史：字段不能脱离时间顺序

本轮全文读两个小文件：

```text
labs/54-small-sft/outputs/comparison-v1/selection-before-heldout.json
labs/54-small-sft/outputs/comparison-v2/selection-before-heldout.json
```

两者的`rule`相同：每个分支在预先安排的验证时点中，按共同助手验证NLL选择最早的严格最低点，包含step0。报告`config.evaluation.scheduled_steps`为0、20、40……240；测试不在这些逐步选模划分中。最后评测的模型集合为扩表起点、full选中权重、assistant选中权重。

| 模型键 | 选中step | 选择文件中的`model_tensor_sha256` |
|---|---:|---|
| `shared_expanded_step0` | 0 | `f4dbf7d02e778f7a3560fe408677099e1b42c6fe690775ffd2caf57ed02405d7` |
| `selected_full_sequence` | 100 | `bf232d564b7d8aab3292df2c1694b07236790b03dcc7df37ae70f35c38e6883f` |
| `selected_assistant_only` | 40 | `92b240989227398fcc928c2b3c03e1a99ba117e504bcf141e7367324acbdffd4` |

这三组step/tensor身份在两个选择JSON中一致。本轮只是比较保存字符串，没有读取PT、反序列化tensor或重新计算tensor SHA。

为免误取训练loss，本轮还读了两个选中模型的`validation.assistant_NLL`：full为S276.4740648911189/N62，mean4.459259111147079；assistant为S280.77155579161456/N62，mean4.5285734805099125。N62由50个正文与12个EOT组成，不是测试N45。本轮没有重新扫全部历史证明所选点确为argmin；选模合法性继承已封实验审校，本次只核采用字段和所述规则。

v2最终报告`selection_file_sha256=058256dd5c38704671e50212a2a6a421c333d541f6df364cac1ada7cb2e3f834`，与本轮实际哈希的v2选择文件一致。报告自身`new_heldout_evaluated=true`、`new_heldout_model_set_fixed_before_scoring=true`，但**不能只看这两个布尔值就把v2叫首次盲测**。

`evaluation_history`保存的关键事实是：

- 原始测前选择在comparison-v1，SHA为`97b8a5762109b9d2912a3aa1dcd287b5a1ce495defb054305e2f2bd4066275dd`；本轮实际哈希吻合。
- v1报告身份在历史字段中为`71eb084ca2684a0a37b9439b06ddd174286dd698ef34d22957007aa103bc121c`。本轮未读取该完整报告，不宣称重新核验全部v1数值。
- 修复的是assistant推理产物的lineage元数据；v2在已知v1结果后实际重算同一固定模型，没有新训练、设置更改或重新选模。
- `v2_is_first_blind_heldout=false`；`all_numerical_report_fields_and_180_trajectories_equal=true`是既有审计结论，本轮读取并继承，没有重比180条轨迹。

两个选择文件里assistant的**文件**SHA不同：v1为`30801f3ceba24769bb54b09eba0c8d6a9e7330b1fc14957692bec018d561500d`，v2为`801e09d19948a54e34cadedd0dc73f281124172bc1633e78a3c8bfad0c8fb7fc`；tensor身份相同。这与元数据修复相符，但本轮没有打开二进制文件独立验证其内部内容。

选择文件的`new_heldout_evaluated=false`表示该选择记录自身所在的测前阶段，v2的历史部分又明确已知v1结果。不要删除这段历史，或将false断章取义为“至今无人见过测试集”。1402后续使用都是已知保存材料分析。

## 5. 读者可手工完成的一页分析

不需运行任何旧CLI。用文本编辑器打开以上两个report，搜索精确键后抄入两张表即可。

1. **写共同条件**：Lab23是手写规则、窗口4、BOS输入、无EOS目标；Lab54是共同325类助手目标、参考历史、正文/EOT/UNK口径。将两种材料放在不同表。
2. **先找计分项**：Lab23比对`scored_positions`和目标4/8的`context`；Lab54比对45与33+12。输入里出现不代表已被评分。
3. **再抄S/N/PPL**：使用报告原值，不从显示四舍五入的小数反推“更精确的”结果；第三种stride缺BPB就保留缺失原因。
4. **把总体拆开**：Lab54只需纸面比较两个相同分母的正文S和EOT S，就能知道排序为何不同，无需再次调用模型。
5. **把质量放在旁边**：同时列0/12、12/12停止、5/0非法或UNK、26/33字符覆盖；不能挑一个数字替代其余。
6. **写一句有边界的结论**：在这些固定目标和参考历史下，full整体NLL更低，主要来自EOT；正文NLL排序相反。逐答案轮生成的严格原文EM均0/12，这些记录未测整段自由滚动对话或通用能力。

输出可以是读者自己新建的`likelihood-comparison.md`，不改仓库原报告。若作者附短代码，只应解析JSON和展示已有字段；不能把Lab23含采样的检查脚本，或Lab54包含模型前向/恢复训练的`verify_saved.py`，写成“读取文件而已”。本轮不提供或执行新分析脚本。

## 6. 实际读取范围、来源身份与未证明内容

### 本轮真实范围

- Lab23 report：kind、BOS哨兵、limits、reproduction；三个windows的配置、全部window列表、scored/missing、stats/status及目标4/8行。未重读其他采样轨迹；上一轮完整windows rows阅读仅按原intake记录继承。
- Lab54 report：两个选中分支的test.assistant_NLL和generation全部汇总字段；只读取records的长度及首条键名，不重新判分或逐轨迹审计。另读coverage、scope、evaluation_history、selected_steps、选择SHA、状态布尔值、config全文、source_identities与两个选中validation.assistant_NLL。
- v1/v2选择JSON：全文，含模型身份、规则、训练运行来源和历史字段。没有打开任何PT文件。
- 为消除字段定义歧义，只读Lab23 `nll_from_logits`151–157、`metrics`160–176、`evaluate_windows`205–230；Lab54 `reports.py`的generate29–54、generation_suite57–73、coverage76–83；`protocol.py`的compile_example77–112、evaluate149–181。没有import或执行这些文件，不把片段阅读写成整Lab源码复审。
- README的含义沿用上一轮实际阅读，本轮只取文件字节身份，不冒称重复全文阅读。没有上网扩来源。

### 本轮实际哈希的文件

| 路径 | 字节数 | SHA256 |
|---|---:|---|
| `labs/23-language-generation/validation/default/report.json` | 52331 | `6203a0b2706b46f37becf980df5bfc8d2851591d5ab3e20f78a9d9c50148ee43` |
| `labs/23-language-generation/language_generation.py` | 13757 | `5c6979efd4c013b34427b675f075ae14ebd5182436c4f4284ddd9d692456d611` |
| `labs/23-language-generation/README.md` | 5445 | `444a81d5221eac121456edbbcce7cef4b941087d4bf83b6a6b30fe20db4756cc` |
| `labs/54-small-sft/outputs/comparison-v2/report.json` | 324179 | `d9bfe78f319382fae9ec5265bd2467e0db96051c0130825bb71992adc392bd9c` |
| `labs/54-small-sft/outputs/comparison-v2/selection-before-heldout.json` | 2645 | `058256dd5c38704671e50212a2a6a421c333d541f6df364cac1ada7cb2e3f834` |
| `labs/54-small-sft/outputs/comparison-v1/selection-before-heldout.json` | 1742 | `97b8a5762109b9d2912a3aa1dcd287b5a1ce495defb054305e2f2bd4066275dd` |
| `labs/54-small-sft/reports.py` | 10794 | `833f9a96eccc13c95605a7b376ff1a766b0ba680d1b9bc802160d794493549e6` |
| `labs/54-small-sft/protocol.py` | 9811 | `085db5062d332d258b38a9f13104571f3a82d2449b75e7061c70cde166d8163e` |
| `labs/54-small-sft/README.md` | 11080 | `baa0dd687fcd93bf4bc376e41d86e3522ef05cd31574483f5162094fcc0c931a` |

Lab23源码SHA与报告`reproduction.script_sha256`相符；Lab54当前`reports.py`SHA与v2选择的`reporting_source_sha256`相符，`protocol.py`SHA与报告两分支的来源字段相符。本轮以普通文件字节哈希核这些关系，没有重算tensor身份、数据集评分或全部历史状态。

### 未完成/不能外推

本轮补齐了1402采用字段，没有发现需要改旧结果的字段冲突。未做新数值复现、模型状态恢复、全轨迹比较或新的保留测试。不会用两个小分支判断所有SFT方法优劣，不会把手写规则PPL当作训练模型成绩，不会把EOT正常/无非法token当作任务正确。Paloma方法和其BPB/汇总具体定义由另一个有限来源任务处理，本文件不预填其结论。
