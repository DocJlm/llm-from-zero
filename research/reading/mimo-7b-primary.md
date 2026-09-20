# MiMo-7B：原始报告与公开阶段权重阅读

日期2026-09-19，根代理。本文为真实研究记录，不是读者正文。7B是家族历史阶段；不把它称作首版发布时最新MiMo。

## 版本和实际范围

- 论文：<https://arxiv.org/pdf/2505.07608v2>，2025-06-05修订，28页。SHA256 `4ddc38635aac51d404aec9d03952850b7b575619663a827c5bc8ef7d3d4860b6`。28页全部文字实际逐页读完，包括20–27页参考文献和28页贡献附录；参考文献条目不等于引用的论文已读。实际查看渲染页1、6–20、28，覆盖全部8图、6表、核心公式及附录，其他纯文字页只读文字。
- GitHub `XiaomiMiMo/MiMo` 固定 `3a3fe65e6081c9f340ff0d24d82c4d7a96a247c5`：README和registry/register_mimo_in_vllm.py全文。README链接图像未单独查看，不能把相似论文图自动记为仓库图片已读；LICENSE尚未全文读。
- HF五组固定commit和35份小文件存 `manifests/huggingface--mimo-7b.json`。没有下载safetensors权重、没有执行remote code、没有模型输出或速度实测。Base config/generation_config/configuration_mimo/modeling_mimo/tokenizer_config全文；其他阶段这五文件按完整差异和SHA映射去重阅读。索引仅检查metadata、键数和MTP键，不把451个索引键逐项算代码通读。
- HF五份README与已读GitHub版本逐行完整diff已读：共同正文不重复计；Base/SFT/RL替换模型路径、增加MIT元数据；RL-Zero保留旧SGLang MTP即将支持说明；0530卡片中的SGLang例子仍指向旧RL，不能照抄成0530部署命令。

## 预训练：什么是证据，什么只是经验表述

4–5页：重做HTML/PDF提取以保留公式/代码，URL与MinHash去重，小模型质量打标，多维质量/领域配比。合成数据既有从STEM材料生成分析，也有数学/代码问题回答和写作。作者称合成推理数据可反复训练很多epoch而无过拟合风险，但此处没有对应消融、数据规模和风险定义；不可写成普遍保证。

三阶段：第一阶段排除针对推理任务query的合成回答并调数据配比；第二阶段数学/代码约70%；第三阶段加入约10%数学/代码/写作合成回答且8,192→32,768长度。不是“全部25T都是合成数据”，也没有公布可完整复现的原始数据全集和全部比例。

7页：36层、4096宽、FFN11008、32个Q头/8个KV头、RoPE；AdamW(.9,.95)、wd=.1、全局梯度裁剪1。RoPE base 10,000→640,000。学习率先84B warmup至1.07e-4，10.2T恒定，7.5T余弦到3e-5，第二阶段4T，第三阶段1.5T恒定+500B余弦到1e-5。**逐项相加为23.784T，与摘要约25T并非精确相同**；不能擅自补一个未说明阶段。batch 2560×8192与640×32768同为20,971,520 token/满批。MTP系数前10.3T为.3，后为.1。

## MTP：不能沿用DeepSeek的递归图

6页图2与文字：预训练只有一个MTP层；预训练后复制成另外两层，冻结主模型与第一MTP层再训练两层，用于推测解码。图中后续MTP块仍接收主模型h和偏移token，不能直接画成前一MTP隐藏状态逐层传递。正文称parallel；仅此报告没有提供完整多层推测代码。第一层约90%、第三层75%以上的接受率对应AIME24，不能当通用吞吐提升或接受长度。

已读HF modeling_mimo.py只有78行左右的结构封装：MTP有token/hidden两侧RMSNorm、拼接投影、attention/MLP残差和最终norm。MiMoModel注册mtp_layers但未覆盖Qwen2Model.forward；MiMoForCausalLM也未提供调用MTP的新forward。**加载MTP权重并不等于普通HF generate已经执行推测解码**。GitHub非MTP vLLM注册器明确跳过名字含mtp_layers的权重；高性能MTP另需支持引擎。没有运行该源码验证特定版本兼容性。

## 基座评测与后训练

8页图3：pass@k为k个候选至少一个正确，需要判别器/参考答案才能识别成功，不是用户拿到一个答案的正确率。大k可看到分布中有多少可成功路径；有限k曲线不是绝对能力上界。AIME24对Qwen2.5-32B的差距大k处收窄，不能把作者的“差距随k增大”泛化到所有图。LCB的曲线趋势不同。

9页表1：MiMo并非所有一般能力最好，例如GPQA25.8低于Qwen35.4，中文C-Eval68.7低于81.8。10页RULER图的NIAH接近满分不能代表所有长文能力：CWE随长度明显下降。作者把结果归因数据策略，但没有逐项受控消融证明全部因果。

10–11页：500K SFT样本，最多每query8条，16-gram评测去重、不完整/混语过滤，3e-5学习率、batch128、32K打包。RL 100K数学+30K代码，数学剔除证明/选择题，16次rollout成功率>90%剔除易题；代码要求测试，用参考解检验测试一致性，无参考解按强模型候选筛，SFT16/16全过剔除易题。没有格式或长度奖励的最终配方不等于没有尝试过这些奖励。

12页式1/2：组内标准化优势、无KL、动态过滤全0/全1组、较高上裁剪。**排版中期望下标写当前policy，前一段说从old采；比率写整条o_i而求和下标为token j，未给条件前缀；实现所需细节有歧义**。不能直接把这条式子抄为完整可复现算法。组内std为0时如何处理也不能靠式2裸除；需过滤/约定，与后续主线GRPO源码核对。

12–13页奖励：依据多个模型的逐测试通过率分难度组。strict需当前及全部更低难组全过；soft把各组分数均分给组内测试，再累加通过分。图5在LCB v5 AtCoder子集比较两者与全过才得分的vanilla，末端strict/soft约46、vanilla约43，没有置信区间，不能宣称soft始终优于strict；未公布通用分组阈值及各组分数。10%易题池回采旨在缓解全剔除后的不稳定，不是保证所有曾易题一直零梯度。

14页：batch512/actor minibatch32、每iteration16次更新、lr1e-6，训练temperature/top-p均1，最大32K。不自动推定rollout group size或所有隐藏实现。

## 系统证据与后续0530

15–16页：连续安排rollout、异步CPU判题、FIFO方式早终止。后发短回答先结束不能直接替代早发长回答，否则按完成顺序筛会偏向短序列。论文等待选中样本之前启动的任务都结束，再取消后发多余任务。

表2来自**256 H20、随机选五步训练trace**，对朴素动态采样端到端2.29×、rollout2.61×；idle总量归一化.15、idle比例27.7%是不同指标。表3完整验证集1.96×、idle总量.25，idle比例32.9%，不是“GPU只闲25%”。这些是作者报告，不是本项目实测或任意GPU速度承诺。

17页表4与§3.5.1：temperature .6、top-p .95；数学/代码/科学最大生成32768，其他8192；AIME重复32次取平均、LCB/GPQA/IFEval8次平均。**Avg@32不等于pass@32**。表5列Base→RL-Zero、Base→SFT→RL，是两条路径，不能把RL-Zero继续SFT→RL当顺序。

表1的37.4标MATH(EM),4-shot；表5的同一数37.4标MATH500。原文两表口径不同且缺额外解释，在带读中留为需查评测脚本的问题，不擅自称37.4→95.8为完全受控同协议提升。

18–19页：轻量格式SFT在该试验不如重SFT，也未保持基座后期RL增长；不是所有轻SFT有害。RL-Zero后期数学奖励投机与代码提升干扰；“规则奖励避免投机”只是设计意图，作者自己记录了失败。混语惩罚会诱发一律英语，不能把此失败试验写成最终配方。

19–20页v2更新：SFT500K→6M、on-policy RL、生成预算32K→38K→48K均有变化。表6最终0530按48K评，其余32K，Alignbench由GPT-4.1裁判。80.1对旧RL68.2不能全部归因SFT数据数量；图8横轴训练samples而非图1steps，也不是固定训练后只改变推理预算的消融。仅AIME24结果不能说明小模型全面替代R1。

## 配置与部署读到的边界

五组代码文件逐字SHA相同，均只有1个MTP层配置。Base/RL-Zero EOS151643，SFT/RL/0530 EOS151645。初始Base/SFT等max_position_embeddings32768；0530为65536，tokenizer_config各阶段model_max_length均131072；**配置上限、实际训练长度、报告评测长度三者不同**。

tokenizer词表含image/vision保留token，不能推断MiMo-7B本身能看图。chat_template会自动补默认system；0530改默认身份并新增enable_thinking分支。复现实验必须固定渲染后的prompt、EOS及采样设置，不能只固定自然语言问题；卡片建议空system也不能靠省略system实现（模板可能自动补）。

五组safetensors索引metadata.total_size均15,666,819,072字节，451个键含16个MTP参数键。这是文件索引信息，未下载权重核dtype或实际内存。GitHub许可条目标Apache-2.0、HF卡片元数据MIT，分别记录，不把代码仓许可代替模型卡声明。

## 可做的原创CPU实验与待办

设计lab18：用有限候选枚举解释pass@k与平均pass@1、构造测试分组算strict/soft奖励和零方差组、按已核架构做参数/长上下文KV分项核算。每一数值都标构造/估算；不假冒MiMo实测或完整RL复现。阶段权重对照另给具备设备后可执行的设计，预算相同和原生预算两套报告分开。

当时待办保留为制作过程记录。后续完成情况见下；真实五权重生成不默认执行，V2.5官方博客入口web失败、其他MiMo分支与当前更新仍需调查。

## 后续核验与制作状态（2026-09-19）

固定Transformers v4.51.1的Qwen2源码，实际完整读六个构造函数：MLP、Attention、RMSNorm、DecoderLayer、Model、ForCausalLM；其余函数没有据此记为全文。文件SHA为1760c628019995d3564c8572be6c5149f488b6c3aa95ceda16099c2516e146ff。结合MiMo封装建立参数形状字典：435个主干键与16个MTP键，与五组公开索引全部451键吻合。主干7,622,619,136、MTP210,790,400，合计7,833,409,536个参数；乘假定2字节后与索引metadata.total_size一致。未下载权重检查实际张量存储。

Lab18四文件及正式report已制作，主代码SHA为`f3f5ac39e88d637d750a1cb22ce506ba80a475b019660056b0c9c643277396bc`。正式输出在mimo-evidence-run-20260919/report.json。16项检查通过；首次运行曾有子进程stderr编码异常，补显式-X utf8和encoding后干净重跑通过。独立验证器核对35份来源SHA、五组索引、候选组合、奖励、位置表和KV预算；独立审校记录mimo-7b-independent-review.md另列其实际论文页范围，不继承根代理通读状态。

三个MiMo-7B正文已完成初稿，尚待独立正文审校和网站验收。V2-Flash的31页及全部图表/公式/附录由read_language_training读完，记录在mimo-v2-flash-v2-full-reading.md；这项完成不表示根代理重复全文阅读，也不表示V2.5已读。

后续三篇已完成独立正文审校和本批浏览器验收，记录为mimo-7b-docs-independent-review.md与上级mimo-and-checkpoints-browser-review.md。它们是7B历史案例的交付，不代表MiMo全家族或完整首版已完成。
