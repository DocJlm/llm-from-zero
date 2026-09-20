# Lab54 实施与真实运行记录

范围：`labs/54-small-sft/**`、1003作者稿和本前缀研究记录。以 root 已审定设计 freeze `627429e95c63271e851a799c1a41c439f9ba529f2d3fd79dcd75ddfacc08b47b` 为合同。没有改变旧Lab、正式docs、原设计，也没有commit/push/部署。

## 读取和复用范围

20项具体来源的SHA、行数、实际读取范围与观察见 `labs/54-small-sft/sources.json`。这些是本代理设计阶段实际阅读的延续，不把其他代理的论文阅读算成本次重新通读。

- 全文：Lab28 decoder271行/README；Lab30 train556行、README、dataREADME、24篇notes、词表和requirements；701/702完整正文与各6题；1002修订候选正文；课程接续表。
- 部分：Lab30 verify_saved_run.py 1—84行，完整包含28—53行manual_forward；旧check_examples.py只读26个测试名与README所述范围；Lab30大报告只查配置/来源/模型与选模/环境/恢复摘要，未逐项读全部大数组。
- 1002旧稿与修订稿去重，旧稿只补读两处差异；独立审校记录与root修订记录全文，未冒称两稿独立重复通读。
- 实施阶段自编protocol/train/reports/checks/verify_saved全部文件实际核对。检查点按可信本地、weights_only=True加载；没有加载外部模型权重、执行trust_remote_code或云训练。

核心算法复用Lab28解码器；Lab30的数据流/evaluation_mode/equal_state按固定SHA导入。独立指标验证从原始消息另构位置、标签与贪心循环，标准库做log-sum-exp/Counter聚合；模型前向取固定Lab30的函数式manual_forward，不冒称从头另推一个Transformer。

## 固定输入和训练

`sft-training-lab-prepare.py`实核10设计产物+20继承源，再逐字节复制40对话与325词表。只在runtime config改schema/status/路径/设计freeze四项元数据；不改任何训练数值。训练data的历史`design_only_not_trained`字段保留并在README解释，执行状态由真实报告负责。

底座SHA `9cfc1e6f51795a71918c2497872f1869aacd9c8bf11d04907860c315b2b7429b`；扩表初始模型tensor hash `f4dbf7d02e778f7a3560fe408677099e1b42c6fe690775ffd2caf57ed02405d7`。CPUfloat64、单线程、Python3.12.10、Torch2.8.0+cpu。初始旧44,608→新47,296参数；42×32×2追加，原行保留，fresh AdamW。

运行固定seed54017/54101/20260954；240步×2支；学习率.001，batch4，40遍，21,040次输入呈现。full目标21,040，assistant目标6,600。没有把它写成监督token预算相同；全部参数训练，无LoRA、GPU或大规模外推。

## 实际命令顺序与机械修补

所有命令均用`.venv/Scripts/python.exe -B -X utf8`，后接所列脚本和参数。输出保留，无重写旧结果。

1. `train.py --branch assistant_only --until-step 2 --output .../outputs/smoke-v1`：成功，step2，未计算新heldout。训练与计划评价计时0.019739899988053367秒，只是机械试跑记录。
2. `checks.py --output research/reading/sft-training-lab-checks-v1.json`：13组里1失败，test06构造预期梯度时bool/long相除得到float32的1/5权重，再乘float64概率，导致严格精度失配。训练loss和其梯度没有错误。原checks完整归档 `sft-training-lab-before-oracle-fix/checks.py`（SHA8404143d…）；只把oracle权重显式转logits.dtype。
3. 同脚本输出checks-v2：13/13通过，零skip。记录18种错状态、直接logit梯度误差2.78e-17、两方向差分误差1.48e-10/2.18e-12。PAD输入梯度零与输出头PAD类梯度非零分别核验。
4. full与assistant各执行一次正式240步，分别保存`outputs/full-v1`和`outputs/assistant-v1`。没有失败重试、换seed、改步数。训练+计划评价计时分别1.2381734999944456、0.9177671000070404秒；不含Python导入、最后文件保存等全进程耗时，正文不作通用速度承诺。
5. `train.py --finalize ... --output .../comparison-v1`：先写三个固定模型文件与selection，再首次算新heldout。选中full100/assistant40，初始0。完整三模型×60答案轮=180生成保存。选择不由test结果决定。
6. 首次运行verify_saved时，刚加入的CPU配置行错误读`config[global_seed]`，真实异常`KeyError: 'global_seed'`发生于任何验证前。修为`config[training][global_seed]`；原验证器归档 `sft-training-lab-before-verifier-fix/verify_saved.py`。没有动trainer/protocol/config/data。
7. `verify_saved.py --output ...verification-v1.json`：新目标816、旧目标4696、生成180条独立重算，最大聚合差4.547473508864641e-13。真正新进程每支从固定起点到83，写盘，另进程83→240；输出与实际启动命令在报告中。83/84/85/240完整状态相等。foreign-cwd、重复恢复不改输入、拒覆盖通过。

## 推理来源标签修补：保留已发生的重算

作者与root独立发现`reports.py`把三份推理文件的`lineage`都写成full身份；assistant权重本身、selected step和报告source_identities正确，但该推理文件的分支标签错误。

原reports/verify完整存 `sft-training-lab-before-lineage-fix/`，v1所有输出保持原字节。修复后assistant文件用assistant真实identity。实际已经通过finalize产生comparison-v2，因而在已知v1结果后**重算了一次同样固定模型的指标与生成**；不能写成没有重算或新盲测，也没有重新训练/改设置/按新测试选模型。

`sft-training-lab-lineage-repair.py`实核v1/v2报告数值字段完全相同，三份推理文件除lineage外所有字段/张量相同，且只有assistant lineage不同。随后原样归档初始v2三个元数据文件，在v2追加`evaluation_history`指回v1首次测前selection、报告与原reports源码SHA。v2报告只有selection_file_sha256与新历史字段变化；详细身份见`lineage-repair.json`。

当前`verify_saved.py`默认v2，核v1原始测前记录、源码归档、v2正确分支及全部固定数字/180生成，结果保存verification-v2。该次复核复用已有83+157磁盘包，`new_process_commands_executed_now`为空；没有假称第二次重新跑完整恢复。它仍检查保存状态、重复恢复下一步和拒覆盖。

此后不再做模型新测试评分。作者正文检查只执行两段正文代码（第二段为独立的一次机械训练更新，不是第三支正式试验），合成并列/step0选模、参数/分母/正文-EOT分项算术与链接存在性；没有把合成检查称为模型质量实验。

## 结果与边界

共同助手验证NLL选中full step100=4.459259111147079、assistant step40=4.5285734805099125。新test NLL为5.740967569250416（起点）、3.364395114385977（full）、3.6653017003409256（assistant）。三份原文和UNK规范化EM均0/12；训练后两份EOT12/12。full出现5/12协议异常，assistant0/12，但都没答对。

full的测试正文NLL4.482589476146256略差于assistant4.419603888211431；full的EOT NLL0.28936061954521114显著低于assistant1.5909706836970345。总NLL排序不能当作内容理解排序。本版本没有因为结果差而加词、删错答案或换seed。

原24篇Lab30仅是原训练域留存探针，按旧283编码/UNK/EOS/窗口核，三原分区名称保留，不叫新test。扩表模型仍用325类softmax；原→扩表和扩表→SFT分别列。它不支持通用遗忘百分比。

完整恢复比较的是解码后所有逻辑状态和tensor逐位相等，部分torch.save文件SHA不同（对象序列化布局可能不同）；没有把语义状态相等冒称全部序列化字节相同。每份文件各自SHA均保存。来源校验是固定实验身份约束，不是对同时重写文件和hash的伪造提供签名认证。

没有旧Lab完整测试重跑，没有通用chat/工具/多模态质量声明，没有GPU、峰值内存测量或硬件成本外推。四个float64参数大小数组1,513,472字节是算术值。静态39公式/6详解/2正文代码通过；正式站点构建、网页/移动端检查和private备份交root执行。
