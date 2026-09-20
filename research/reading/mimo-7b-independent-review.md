# MiMo-7B / Lab 18 独立审校

日期：2026-09-19。审校者：read_systems_apps。结论：**在本实验声明的构造算术和固定架构范围内，未发现阻塞性的逻辑错误；16项检查通过，451个索引键的独立结构计数吻合。** 正文接入时有三处新手解释建议，见末节。没有把本次工作记为模型训练、推理评测或完整论文通读。

## 实际阅读和执行范围

- 完整阅读 `labs/18-mimo-evidence/architecture.json`、`mimo_evidence.py`、`check_examples.py`、`README.md` 四个文件。主代码 SHA256 `f3f5ac39e88d637d750a1cb22ce506ba80a475b019660056b0c9c643277396bc`；architecture SHA256 `2cca00989e19fbaf0acc98041b30e289ba6e5640e4f59f873cf7a948cbb99769`。
- 完整阅读 `research/manifests/huggingface--mimo-7b.json` 和 `research/reading/mimo-evidence-validation.json`、`mimo-7b-primary.md`。维护笔记中根代理的28页全文范围不继承为本代理已读。
- 本代理实际阅读全文并检查缓存渲染图片：原报告 PDF 第 **6、8、12、13、17、18、19、20页**，包含图2/3/5/7/8、表4/5/6、公式1/2及这些页全部说明和脚注。第6页文本抽取图中文字在组合工具输出中有少量截断，已用完整渲染页补看。其余20页本轮未读。
- 固定原报告 https://arxiv.org/pdf/2505.07608v2；本地 `.references/papers/mimo-7b-v2/source.pdf` SHA256重新计算为 `4ddc38635aac51d404aec9d03952850b7b575619663a827c5bc8ef7d3d4860b6`，一致。
- HF Base 固定 `c72df4586cb8bdeebd65f36929cd3385a6566fbe` 的 `config.json`、`configuration_mimo.py`、`modeling_mimo.py` 全文；Transformers v4.51.1 `modeling_qwen2.py` 仅完整核读六个构造函数：MLP 48–56、Attention 138–150、RMSNorm 212–218、DecoderLayer 232–243、Model 448–462、ForCausalLM 740–747，不声称该上游文件全部已读。
- 通过自写标准库代码核验manifest内35份文件SHA，并解析全部5组索引JSON进行键集合/metadata一致性核对；未逐行人工通读451个索引键，未下载权重张量。未导入或执行上游模型代码。
- 运行 `python -B -X utf8 labs/18-mimo-evidence/check_examples.py`：16 tests / 0.205s / OK。测试包括CLI临时目录成功写出与拒绝覆盖，使用临时目录，没有覆盖正式report。
- 本代理仅新增本审校文件，不修改lab/docs/环境。此前研究阅读台账55批另行保存，与本项独立审校不混计。

## 构造评测：组合统计不是挑答案

`pass_at_k`（主文件21–32行）计算 `1-C(n-c,k)/C(n,k)`，输入是已经打好正确性标签的n个候选，枚举的是其中不放回k子集。16项检查中的小全集枚举覆盖n=1…8、全部correct与k，验证组合计算正确。四题宏平均分别为7/16、7/12、3/4，README与输出一致。

报告p8说明任一k候选正确即计成功；p17的AIME 32次重复求平均、LCB/GPQA/IFEval 8次重复求平均是平均pass@1估计，不能写成pass@32或pass@8。当前lab没有混淆，也没有把构造数值贴成MiMo真实分数。需要判别器只是判断是否存在正确答案，并不意味着运行时已经能可靠挑出该答案。

关于新候选抽样，只有维持相同采样分布/协议并获得合适的独立样本，有限样本量才支持通常的总体pass@k估计解释；原样复制候选不会产生同量新信息。README第1个改动题已指出这一点。

## 奖励与优势

p12–13定义与`grouped_reward`一致：strict每一难度组必须该组和全部较容易组全过；soft按组总分平分到组内每个测试并累计。测试覆盖全部64种六测试真值，严格奖励不大于柔性奖励。A为1/5与7/20，B为0与9/10，均正确。

1/5、3/10、1/2和三组各两测试是作者的教学构造，原论文未给通用阈值/具体权重；文件已明确。图5右侧是LCB v5 AtCoder的Avg@8随训练步，不是输入候选的奖励曲线；soft和strict有交叉，不能从该图推出soft总是更好。当前lab只演示计分，无此推广。

`relative_advantages`明确采用总体标准差，常量奖励（包括0.5）过滤且置0；不是把std=0代入裸除。原论文公式2没有给epsilon/样本或总体std全部实现细节，其动态采样文字只明确passrate为0和1过滤，因此lab把任意常量过滤必须保留“本实验约定”。现有代码和README都已保留。无loss、policy ratio、optimizer和update，不构成GRPO复现。

## 平行MTP与发布权重的区别

图2可清楚看到各MTP分支的hidden输入均接主干h，额外token输入随分支偏移，右图embedding/output head与主模型共享。以零起始s表示，depth=d输入token[s+d]、目标token[s+d+1]，与`parallel_mtp_positions`相符；7个token在d=1/2/3时分别5/4/3条，有12条位置记录。未发现off-by-one。

报告p6说预训练单MTP层，之后复制出另两层，冻结主干及原MTP层再调新层；这与“公开五个索引均只有1个MTP块”并不矛盾，分别是论文方法和当前固定发布物。实验对d=1/2/3展示索引关系，不意味着下载了三分支权重或进行了推测解码。

Base MiMoModel只注册mtp_layers，没有覆盖父forward；MiMoForCausalLM也未新写MTP调度。因此权重包含MTP不能证明普通HF generate调用这些块。当前lab没有该误述。p6的90%和>75%接受率对应AIME24，不能换算成一般吞吐倍数，本lab亦未使用。

## 451个键与资源独立复算

重新按已核六个Qwen2构造函数和MiMo wrapper建立参数形状字典，没有调用lab的`parameter_counts`来做这个独立结果：主干36层×12个键+embedding/head/final norm=435键；MTP包含Attention7键、MLP3键、RMSNorm5键、投影1键=16；合计451。字典与Base索引键集合完全相等，五阶段索引也完全相等。

每层Attention包含Q/K/V三个bias，O无bias；FFN三权重无bias。主干每层两norm，MTP五norm+2h→h投影，embedding与lm_head不共享。得到主干7,622,619,136、MTP210,790,400、合计7,833,409,536。假设2字节/参数后15,666,819,072字节，与索引metadata相等。该一致性不是对真实tensor dtype/存储布局的逐张量核验，当前文字正确称“假定”。

固定全长普通KV，每位置每序列为 `2(K,V)×36×8×128×2字节=147456字节`。独立复算：

| 位置数 | 主干KV字节 | 主干KV GiB | 全部发布权重按2字节+主干KV GiB |
|---|---:|---:|---:|
| 1024 | 150,994,944 | 0.140625 | 14.7314872742 |
| 8192 | 1,207,959,552 | 1.125 | 15.7158622742 |
| 32768 | 4,831,838,208 | 4.5 | 19.0908622742 |
| 49152 | 7,247,757,312 | 6.75 | 21.3408622742 |

GiB按2^30换算正确；batch相同长度成倍、8→32 KV头四倍正确。权重包含1个MTP而缓存未含MTP，所以这是“加载该全部权重、未压缩KV”条件下的分项下界，不是无MTP引擎/量化/offload等任何部署方式的统一下界。临时张量/分配器/激活/训练状态都被明确排除，不构成设备适配保证。49152位置超Base config32768，但README已明确仅预算演示。

## 评测版本与教学衔接建议

p17采样temperature=.6、top-p=.95，推理任务最大32768，其他8192；p18 Base→RL-Zero与Base→SFT→RL是两条路径。p19表6的0530用48K而其他32K，SFT500K→6M、on-policy RL、长度扩展均变化；p20横轴Training Samples，是继续训练预算变化，不是单一固定checkpoint的推理长度消融。根代理笔记对这些限定正确；当前lab没有混用表中成绩。

未发现需阻塞实验合入的修复项。面向零基础正文接入，建议补以下三点（均属解释，不要求添加新训练或基准测试）：

1. README18–23行一次出现pass@k、优势、隐藏表示、MTP、KV、GQA等术语。网站正文应给先修链接，并先用“4张候选答卷任选2张，共6种”解释组合式；本lab不是第一节零基础课。
2. 在MTP说明旁显式加一句：d是分支偏移；1/2/3分支索引是论文图示，architecture.json统计的是发布索引中的**1个**MTP块。这样避免读者看到三组位置输出就把参数数目乘3。
3. 显示`2×层数×KV头数×每头维数×缓存位置×batch×每元素字节`并解释两个2分别来自K/V和元素字节；缓存位置应含已处理的prompt和生成token，不是仅max_new_tokens。最后一个刚采样而尚未做forward的token可能尚未进入缓存。将本文表定位为同长度已缓存位置预算即可。
