# 1603：SigLIP首个公开trainer的采用范围

2026-10-13。官方[`google-research/big_vision`](https://github.com/google-research/big_vision/tree/3b8e5ab6ad4f96e32b32826f9e1b8fd277914f9c)固定提交`3b8e5ab6ad4f96e32b32826f9e1b8fd277914f9c`（2023-11-13）。API路径历史274c8e显示这是siglip.py首次出现的提交；它晚于2023-09-27论文v4，不宣称为论文训练的精确源码版本。

## 实际阅读

| 文件 | 范围 | 读取证据 |
|---|---|---|
| trainers/proj/image_text/siglip.py | 全部1–505行 | 66cd5d（1–275）、03c067（276–505） |
| models/proj/image_text/two_towers.py | 全部1–154行 | 3ef635 |
| models/proj/image_text/text_transformer.py | 全部1–119行 | 3ef635 |
| configs/proj/image_text/siglip_lit_coco.py | 全部1–115行 | 493120 |
| configs/proj/image_text/README.md | 全文 | 493120 |
| LICENSE | Apache2.0全文 | 493120 |

前5项相对big_vision目录，LICENSE在仓库根。采集身份见`research/manifests/multimodal-siglip-code-v1.json`，其中acquired_not_read是采集时状态；此文和ledger才记录随后实际阅读。上游文件不上Git，未安装/导入JAX、Flax、TensorFlow或执行这些源码；未下载权重、tokenizer或数据集。

更早2023-09-28前快照只读过README，其两份代码仅关键词搜索；不要把它们加到全文数。两个时期README内容一致，重复阅读不增加唯一教材通读数。尚未读demo notebook、vit Encoder/MAPHead、预处理/分词实现、utils/optax/sharding依赖的完整调用链。

## 与论文算法交叉核对的结论

trainer270–291用归一化后的`zimg @ ztxt.T`，乘`extras['t']`再加`extras['b']`。标签矩阵`2*eye−1`，`log_sigmoid(label*logit)`后对文本轴求和、对图像轴取均值。因此损失为：

`L = sum_ij softplus(-y_ij * (alpha*cos_ij + beta)) / N`。

这与论文Algorithm1一致。论文第3页显示公式中指数的偏置符号不同；本书采用伪代码与公开trainer共同支持的“logit加beta”，并留源疑点，不暗中把源文件改成正确版。负beta使初始匹配得分低，符合正对少的叙述。

two_towers76–85先对`temperature_init`取log作为参数，再exp返回。故初始化参数10.0对应log(10)的学习参数和10的倍率，不能把配置10直接再指数为exp(10)。bias只有bias_init非None才创建，而这个trainer无条件读extras['b']；默认双塔模块配置不自动成为合法SigLIP训练配置。

两塔norm都写成`x/(norm+1e-8)`，不是`x/max(norm,epsilon)`，也不等于严格单位范数。零向量仍输出零，但无真实方向；原创手算实验可对零范数明确拒绝，必须声明这是本书合同，不把两种方式悄悄混同。

trainer关于“per column”的注释与axis=-1求和的实际行方向措辞不一致；由于随后全体平均且每轴一个正对，总标量仍是sum/N。不要只据注释决定矩阵方向或归一化分母。

## 分块没有在这个入口里实现

第19行TODO写明要用shard_map实现chunked版本。当前loss源级表达是完整相似矩阵+eye+标签；全局JAX数组如何由编译器实际分片/通信尚未运行检查，不能声称所有设备一定各持完整N²，也不能把它说成已经实现论文Fig1的环形分块。

文件其余部分的实际流程已读：batch必须整除设备数、1D data mesh、参数/optimizer sharding、value_and_grad和optax更新、冻结梯度诊断、优先本workdir恢复再resume/model_init/从头、初始/最终评估、日志、checkpoint及收尾。阅读不证明配置可用；依赖调用没有全部审计。eval_loss_fn还是单图分类式调用，而本双塔返回三项，是否被选用取决于外部eval配置，不能将此未跑分支称通过。

对Lab99的分块验证应自行明确：各全局pair恰好一次、正对身份按全局ID而非每块局部对角、共同分母N、尾块处理、与未分块全矩阵的loss/梯度一致。数值分块测试不等于多GPU通信性能验证。

## 教学例子与公开模型架构不要混用

- siglip_lit_coco默认是COCO captions、batch512、5000步、BERT文本塔、冻结预训练图像塔，bias−2.71、temperature_init10；不是论文WebLI两塔从头训练的b−10方案。runlocal仅1步也没有在此运行。
- 文件顶部命令仍指向lit_coco.py而不是当前siglip_lit_coco.py，不直接照搬。数据preprocess列resize/flip/randaug/value_range和bert_tokenize；只是配置表达，未读helper前不声称其所有具体像素/截断合同已核实。
- text_transformer默认pool_type='last'，注释依赖sticky EOS，真正执行的是取最后位置而非EOS的argmin（那行被注释）。它调用vit.Encoder时未传mask；是否以及如何处理padding/双向注意力须再读实际Encoder与tokenizer，不能凭“similar to CLIP”复制CLIP因果mask和argmax-EOS叙述。
- text_transformer生成vocab_logits供out，但训练loss没有使用它；出现词表logits不代表训练了caption生成目标。共享embedding的attend也不能单凭存在就称另有语言建模任务。
- two_towers列出B/16、L/16、So400m/14和i18n的具体权重别名，但权重未下载、未hash验证。So400m/14的384²可能涉及边缘与实际网格，仍应查视觉实现，不从模型卡输入列表猜测。
- README仍以LiT为主，不提供完整SigLIP训练复现证据。Apache2.0许可已读；若后续采用实质代码，保留许可/归属及修改说明，不能以模型名称暗示作者背书。

## 后续

核心损失的偏置方向、正负标签、分母及倍率参数化已交叉核对，可用于原创数学输入设计。完整真实编码器实验协议尚需选择固定公开checkpoint及其processor/模型版本，核视觉/文本pool、mask、tokenizer与像素合同。不存在新模型/GPU实测、独立审阅或1603正式验收。
