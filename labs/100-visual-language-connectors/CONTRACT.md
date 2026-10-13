# Lab100原创连接机制实验合同 v1

本实验检验手工数组上的连接机制、信息可见性、目标位置与梯度，不加载预训练模型，不读取图像，不调用tokenizer、API或GPU。数学梯度、自动微分梯度与模型质量是三类证据。本合同的符号token、均匀注意力、无图输出零和标量双门是原创教学约定，不能冒称作者完整实现。

## 输入、解析和产物

cases.json按case_id绑定fixtures内固定文件。计算只读文档内容，不按case_id取答案。顶层只允许schema_version、route、data三键；版本为整数1，bool不算整数。严格UTF-8 JSON，拒绝重复键、NaN/Infinity、非有限float64、额外/缺少字段。普通数值必须为非bool实数且绝对值≤100；维度1–16，普通序列最多32位置。数值计算float64；参考用标准库Decimal80位，按保存的十进制输入解释。离散索引精确整数，ID非空字符串且对象ID唯一。

每route的字段和额外约束如下。所有错误先decode再validate，成功依次compute→complete。解析错误码JSON_SYNTAX/DUPLICATE_KEY/NONFINITE_JSON；结构错误码KEYS/TYPE/RANGE/SHAPE/VALUE。语义错误使用下文指定码。意外异常status=error而非rejected，不得当成预期拒绝通过。所有JSON产物禁止非有限数。

输出记录完整中间量与所有矩阵，不只比较最终loss。数学参考容差atol=1e-10、rtol=1e-9，整数/bool/null/字符串精确相同；适中输入上的中心有限差分h=1e-20在Decimal80位中计算，梯度相对/绝对容差1e-14。极值不使用统一有限差分证明。参考程序不导入NumPy、待测pipeline或模型；运行器在全部实际计算完成后才解析expectations比较。

## projection与chain

projection data={features,weight,bias}：features为P×D_v，weight为D_v×D_l，bias长D_l；每个矩阵非空、规则，宽度一致，否则SHAPE。行向量合同`Z=features@weight+bias`；保存Z、输入/输出shape、含bias的参数数。矩阵同宽不代表已语义对齐。

chain data={x,w,a,target}：`z=w*x,y=a*z,L=.5*(y-target)^2`。保存z/y/loss及数学导数dx/dw/da，数学导数存在不代表冻结参数在自动微分中具有grad。冻结实验另调用实际自动微分检查，不能由这里手算的da=某值声称冻结参数已更新。

## qformer_mask

data={query_count,mode,values}：mode为itc/itg/itm，values为(Q+T)×D，Q和T至少1且合计≤16。先Q后T。行读取列；ITC只允许QQ、TT两块且块内双向；ITG允许QQ、TQ及文字因果TT；ITM全互读。保存bool mask、每行允许项上的均匀权重、权重乘values的结果以及仅query为true的visual_reader标志。

这是把QK固定为零后的信息图算例，不是Q-Former实际输出；共享self-attention、query专用视觉cross-attention和不同FFW在正文另解释。修改未来文字的对照检验可达性，不直接证明真实模型忠实使用视觉。不存在合法全空self-attention行。

## resampler

data={features,queries,include_latents}：features P×D、queries K×D，P/K≥1，宽度相同。Q/K/V投影单位阵，无位置编码/FFW/归一化，单层单头；`KV=concat(features,queries)`（include_latents=true）或仅features（false，为删去latent的负对照）。`S=Q@KV.T/sqrt(D)`，逐行稳定softmax，attention=A@KV，output=queries+attention。

保存KV、scores、probabilities、attention、output、score_shape。P变化而K不变保持输出长度，不保持运算量。无视觉对象由media_memory处理，不传空features冒充正常重采样。

## gates：两个标量门与冻结下游

data={x,v,theta_cross,theta_ffw,alpha_cross,alpha_ffw,a,target,learning_rate}。learning_rate在(0,1]。`gc=tanh(alpha_cross),gf=tanh(alpha_ffw)`；`u=x+gc*theta_cross*v`；`h=u*(1+gf*theta_ffw)`；冻结下游`y=a*h`；`L=.5*(y-target)^2`。

令`g=(y-target)*a`、`k=1+gf*theta_ffw`，四个可训练导数依次为`g*k*gc*v`、`g*u*gf`、`g*k*theta_cross*v*(1-gc²)`、`g*u*theta_ffw*(1-gf²)`。一次无momentum/weight decay的SGD只更新这四项；a/x/v/target不更新。保存gate值、u/h/y/loss、四导数及更新前后值，不把门为0推成所有参数必有非零梯度。FFW这里只是标量乘法，和原论文高维FFW有明确区别。

## media_memory

data={length,images,policy}：length为1–32整数；images为0–8对象，每个仅{id,before,value}，ID唯一，before为0≤before<length整数并严格递增，否则IMAGE_ID/IMAGE_ORDER/IMAGE_POSITION；policy为previous/next。图片出现在before这个文字位置之前。previous选择before≤位置的最后图；next选择before>位置的第一图；无匹配为0，其他图索引从1起。

保存phi、文字因果mask、文字×图cross_mask、direct_values和每位置从0到自身的均匀因果平均history_values。全无图行direct为精确0；这个处理不宣称等于原作者代码。next仅作同一网页整体训练增强的显式候选，推理用previous；没有逐token随机切换。

## decoder_labels

data={tokens,logits}：tokens长T（2–32），每项仅{id,role,token_id}。ID唯一；role为condition/target/visual/padding；visual和padding的token_id必须null，其他是词表范围内整数。logits为T×V，V为1–16。padding只能在末尾（PADDING_ORDER），首位置不得target（FIRST_TARGET），至少1个target（EMPTY_TARGET）。

labels只对target保留token_id，其他−100；valid排除padding，position_ids为valid的0基索引、pad为null。self_mask为valid行/列上的下三角，全pad行输出全false。目标在位置i时，由logits[i−1]预测，且只shift这一次；保存(logit_position,target_position,target_id)、逐目标稳定CE、概率、目标数、平均loss以及全T×V的dL/dlogits（不监督行精确0）。最后logit不凭空增加目标，视觉不作词表标签，EOS须在tokens显式声明才参与。

## seq2seq_labels

data={encoder_tokens,labels,logits,decoder_start_id,pad_id}：encoder_tokens使用相同三字段，仅允许condition/visual/padding（ENCODER_ROLE），至少一个有效位置（EMPTY_ENCODER）；右pad/ID/词表合同同上。labels为1–32项整数或null，null仅为尾pad；至少一个有效目标。logits行数等于labels长，词表宽1–16。start/pad ID为词表内整数。

保存encoder双向有效mask、目标labels（null→−100）、decoder_input_ids=`[start]+labels[:-1]`（其中null→pad），decoder有效下三角mask、逐目标CE/概率/完整logit梯度。logits[i]预测labels[i]，不再做decoder-only式偏移；decoder右移只出现在输入构造处。这是原创encoder-decoder合同，不声称复制T5所有默认mask行为。

## weighted_loss

data={loss_sums,target_counts}：两列表等长1–8，每sum≥0、每count整数0–32，总count>0；count为0时sum必须0（EMPTY_RANK_SUM），全0计数EMPTY_TARGET。保存全局sum/count、逐rank均值（空rank为null）、非空rank均值的平均、用于默认DDP平均的逐rank反传标量`world_size*local_sum/global_count`及它们的平均。

此route只验证归约算术，不调用多进程/GPU通信。DDP式平均应等于global_mean；把局部均值平均是明确的不同分母。后续自动微分/真实并行实验另记录完整环境和全局样本身份。

## 冻结与未来运行器

input-freeze.json记录fixtures、cases、schema、expectations、CONTRACT、来源、独立参考检查、生成脚本的字节数/SHA；不包含自身、README、待测实现或未来结果。先验证独立参考与闭式/梯度，再冻结；不为通过实现检查反改参考。来源记录只作审计，不交给数值处理器。

CLI拟`python run.py --output results/<new-name> [--case ID]`。只接受本Lab/results内尚不存在的输出目录，不覆盖旧产物；子集运行明确full_matrix=false。原输入按项目相对路径复制，保存实际源码、每例trace、全部比较、补充检查、环境与manifest。所有失败保留，退出状态随真正失败变化。数学检查通过仍不表示正式章节、真实模型协议或整书完成。
