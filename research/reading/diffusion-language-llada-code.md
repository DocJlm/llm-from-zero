# LLaDA固定源码与论文的对应范围

root，2026-09-20。此记录接续 `diffusion-language-llada-primary.md` 的全文论文阅读；旧reading-v1身份不回写。

## 实际阅读

固定Git提交 `9182493720ed723ef8031210d85959364e51cbe0`：全文阅读 `README.md`、`GUIDELINES.md`、`EVAL.md` 的文字/代码/表格，以及 `generate.py`、`get_log_likelihood.py`、`eval_llada.py` 全文。README链接的图、GIF、外链以及其他1754个获取文件不计为已读；HF模型主体和tokenizer源码尚未获取/阅读。这是2026固定快照，含iLLaDA和后加批处理功能，不称这些功能在2025首发已经存在。

## 训练目标

GUIDELINES以去掉因果遮盖得到双向Transformer解释网络变化，MASK=126336；去掉mask只是网络可见性变化，原预训练模型的权重不能据此自动成为合格扩散模型。作者不公开原训练框架/数据，提供片段与SMDM入口，不等于完整训练复现。

预训练每个样本一个t，再独立遮盖各位置。实现 `p_mask=(1-eps)*t+eps`，默认eps=.001，实际区间[.001,1)，与论文理想(0,1]存在边界近似。loss先按遮盖概率加权，再除固定B×L，不除这次抽中的mask数。1%随机截短对整个当前batch切同一长度，有截掉数据的代价。

SFT先扰动后还原提示；只在回答被遮盖的位置计分。示意希望用各行回答长度（含EOS补齐）归一化，再批均值，和所有回答token一起作一个总均值不一定相同。正文变量写prompt_lengths却引用prompt_length，answer_lengths却引用answer_length，原样片段不能直接执行；教学需另写一致命名。原示例把单词当token只是可视化，不是tokenizer真实计数。

## 采样步骤

`get_num_transfer_tokens`对每行mask数做整除与余数分配，余数放前几步。7位4步是[2,2,2,1]，与论文算法5的错误remask计数不同。`generate`要求生成长度整除block_length、总steps整除块数；每块分配步骤。每步运行包含未来MASK块的整段输入，选中尚遮盖位置中高置信的指定数量；已确定词保留。random方式给位置随机排序，仍转移固定数量，与论文逐位置Bernoulli再遮盖不是同一个随机过程。

temperature=0时argmax。非零temperature采用float64指数分数/指数噪声形式，排序等价于logit加Gumbel噪声，但显式exp可能溢出，不能保证任意logit数值稳定。置信度来自原logits中所选词概率，词的采样与位置的选择是两件事。`var_generate`只添加当前块，块后解码检查停止字符串；`generate`本身返回固定长结果，没有EOS提前停止。

CFG把原提示（初始化时非MASK的位置）遮盖并将条件/无条件样本拼成两倍batch，再以 `(1+w)*conditional-w*unconditional` 组合logits。这里的分布经过引导，不再是未引导原预测器。当前固定代码有一条可复现边界：cfg>0但attention_mask=None时引用未定义attention_mask_，给显式mask才走通；不把这个固定提交缺陷推广成所有版本。

两个EOS开关的时机不同：`logits_eos_inf`在选词前禁止EOS；`confidence_eos_eot_inf`在argmax后赋值。后者赋值链修改logits_with_noise的EOS及logits的EoT；temperature=0两者是同对象，非零temperature时不是。因此不能照名称称任意温度都对EOS/EoT同样生效。这条是静态源码观察，未运行实际模型验证。另有end_think增强与iLLaDA分支，本次讲LLaDA核心时不混入其后续贡献。

## 条件评分与公开评测

`get_log_likelihood`同一prompt/answer重复成一批；随机起始mask个数后，按等间隔偏移构造该批各行mask数，并各自打乱位置。不是所有行相互独立抽t。CE除所选mask比例、求和后除batch，估计负的条件损失上界，不是显式枚举得到的真实logp。

函数按 `mc_num//batch_size`循环；mc_num小于batch会零次循环后除0，非整除会丢余数。一次MC应明确batch_size=1。harness构造器另assert整除，不能把其校验当单函数自带。harness还把末尾空格移到continuation后再编码，有分词边界约定；rolling likelihood未实现。单进程accelerator=None分支与generate_until末尾无条件wait调用也需要调用条件核对，本轮未运行整个harness。

EVAL明确公开工具复现与原内部结果不是逐项相同：Base长度256的GSM为lm-eval70.0/OpenCompass71.9，Instruct数学原31.9/OpenCompass29.6；保留协议/实现差异，不任选一个冒称原表。2025-10更新HF模型以支持attention_mask，跑批处理需固定匹配模型代码版本。README有1.2T处NaN后降学习率续训说明，是作者运行经历，不是本书测量。

## 实际小规模核对

`research/diffusion-language-llada-check.py`只从已读文件AST提取函数，命名空间显式给torch/F/np，使用CPU dummy logits；没有导入AutoModel/读取权重/remote code。seed91101，仅控制这些机制反例。

- 转移数量[7,5,0]分别核为[2,2,2,1]、[2,1,1,1]、全0。8位两块四调用剩余MASK数8/6/4/2，最终词和提示保留符合定义。
- CFG缺省mask报UnboundLocalError，显式mask使batch翻倍后通过；MC1/batch16报ZeroDivisionError，MC1/batch1返回有限分数。SFT片段两个变量名错误分别实际触发。
- 用Fraction核L=1…7每种非空mask子集系数：积分 `∫t^(l-1)(1-t)^(L-l)dt=(l-1)!(L-l)!/L!` 等于固定mask数抽样的 `1/[l*C(L,l)]`。这是期望关系核算，不证明两种估计器方差普遍排序。
- 人工AA/BB各1/2，全MASK一步独立两位的结果为四种各1/4，与真实联合的总变差为1/2。这反驳将单位置反向边缘直接相乘称作任意有限步真实联合；同时多词更新应说明近似，逐个条件抽词可保联合关系。该表不是模型输出。
- 原文算法5最后s=0的n_un=L若拿去重遮盖会全部变MASK，源码采用不同的高置信转移逻辑，因此课程从清晰定义推导，不照抄错误伪码。

结果和三个实际执行来源SHA在 `diffusion-language-llada-check-v1.json`。这些是机制检查，没有真实LLaDA生成、速度、GPU、训练质量或数据复现结论。
