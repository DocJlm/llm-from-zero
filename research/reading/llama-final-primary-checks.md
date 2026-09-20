# Llama 4 / Herd 两稿制作时的原文与源码回核

日期：2026-09-20。执行者：`/root/olmo_lab_review`。这是沿既有冻结研究写稿时的有界回核，不是新一轮全领域调查，也不是再次通读四报告244页。正文路径限定为 `llama-drafts/models/llama-4.md` 与 `llama-drafts/papers/llama-3.md`。

## 继承与本次实际阅读分开

继承材料：`llama-family-*primary.md`、`llama-family-design.md`、`llama-family-experiment-design.md`、`llama-family-supplement-production.md`及51项来源记录。前期接续阶段已记录这些笔记的实际阅读范围，见 `llama-resume-design.md`、`llama-resume-repair-handoff.md`。上游完整阅读由原研究记录支撑，不把前人的工作记为本代理重新阅读全文。

冻结文件 `llama-family-freeze.json` 此次仍为SHA256 `3f272c497ee12b7f16bdaf47c41c03760e16d16ed3f2a49088b1659b2625a143`。没有改旧freeze、旧逐页笔记或上游快照。

### Herd 固定v3原页

PDF：`.references/llama-family/papers/llama-3-v3/source.pdf`；SHA256 `481f1599468f95a07d05e97fafe55bbe786dc1624c6f881bcb4c7d14c933d083`。页码均为物理页。

本次实际读完以下18个 `page-NNN.txt` 的全部提取文字：6、7、8、10、14、15、16、18、20、32、52、54、55、56、57、58、63、64。实际查看PNG为p8、p32、p54；它们分别用于确认图2/3、图13/14和图27脚注，不把其余文字页写成已看完整原图。其他页沿用既有逐页研究记录，没有重新通读参考文献p75—92。

| 原页 | 本次具体核点与正文落实 |
|---|---|
| p6 | §3.1.2混合50/25/17/8按token描述；§3.1.3半程8B、40B退火、30/70权重。GSM/MATH训练集诊断与正式annealing不混用。12/28B算例明确为按token比例分配权重的条件计算。 |
| p7—8 | 表3三规模层数/宽度/FFN/Q/KV/LR；图2是IsoFLOP曲线，图3才标α=.537、A=.299。公式N是token数。正文小数.53/.29与图较高精度保留区别；不使用舍入常数强求402B/16.55T。 |
| p10 | 表4四维乘积与每DP批量：长配置8×16×16×8，短配置8×1×16×128；全局token均16777216。CP不作为额外数据副本。MFU不等于开机时间。 |
| p14—15 | 长上下文6阶段约800B；最后40M是固定原文，不改成前面数据质量试验的40B。Fig7为SFT/RS/DPO闭环。未采用p14首批252M等可能需要另澄清的数字。 |
| p16 | RM去margin；最大模型SFT 1e-5/8.5—9K；DPO是§4.1.4，β=.1/α=.2；标头及termination mask。chosen NLL完整token聚合未公开，正文不填成Meta精确实现。相同格式token上下文不同，梯度不一定抵消。 |
| p18 | 表7长上下文0.11%样本、均38135.6token、全体846.1；约4.95794%总token。RS通常10—30候选，属于§4.2.2，不是§4.1.4。计数包含上下文与最终回答，不能当作直接监督token份额。 |
| p20 | 执行反馈可修代码或测试；约20%的solutions“initially incorrect but self-corrected”，不是全部错误解的20%修复率。正文直接说明分母差异。8/70教师数据收益与405自身数据可能退化分开。 |
| p32 PNG+文字 | 图13非常规标签组可使405B低于70B；未从柱图虚构精确数字；图14其他扰动不能推成任意标签稳健。练习要求正确答案同步映射。 |
| p52、54 PNG+文字 | FP8多数FFN，注意力权重不量化、首尾层例外；图27“2X”与能装进单节点后的副本条件有关，不等单请求延迟减半。 |
| p55—58 | 视觉组合方案与图28；p57图像编码器继续训练、405B跨注意力约100B；p58语言权重冻结与视觉权重训练、视频只训视频模块。未扩展复现未采用的细粒度数据过滤与训练量。 |
| p63—64 | 语音编码器+适配器将表示直接输入语言模型，与视觉跨注意力路径不同；流式TTS研究用中间表示而不为语音生成微调LM。研究接口不写成正式发布全部权重。 |

### Llama 4 固定博客、卡片与代码

仓库commit统一 `0e0b8c519242d5833d8c11bffc1232b77ad7f301`。

| 原件 | 本次实际范围 | 核查结果 |
|---|---|---|
| `web/llama4-release.txt` | 首100行，包含主要模型、预训练、中间训练、后训练、Behemoth正文及随后部分安全说明；没有观看网页视频 | Scout/Maverick/Behemoth各状态；INT4单卡与单host区别；dense/MoE交错；early fusion；MetaP未完整公开；Scout256K→10M泛化；light SFT→online RL→light DPO；codistillation动态软硬目标未给完整配方。 |
| `models/llama4/MODEL_CARD.md` | 首130行 | 17/109/16/10M/40T与17/400/128/1M/22T；12正式支持语言不含中文；5张图的测试范围；产品服务数据；5M/2.38M H100 GPU-hours；评测采用BF16。 |
| `models/llama3_1/MODEL_CARD.md` | 首115行 | 3.1正式发布8/70/405文本型号，128K、GQA；7月23日发布日期与研究多模态的边界。未把整张模型卡算成本次全文重读。 |
| `models/llama4/moe.py` | 全文215行；制稿后再全文复核类名 | top-k→屏蔽→sigmoid输入门；无归一化；Experts全量批量矩阵与零输入；shared分支；routed输入detach；没有训练完整路由器或执行完整模型。 |
| `models/llama4/ffn.py` | 全文52行 | 三投影SwiGLU和共享分支，避免把实验固定0.25x混称真实共享专家。 |
| `models/llama4/args.py` | 全文109行，分段阅读后核默认字段 | F8192/s.1；是否NoPE/分块/倍率由配置决定；不把默认字段当成gated发布型号配置。 |
| `models/llama4/model.py` | 1—337及381—438相关定义/前向；未将338—380构造与加载片段计为已读全文 | Q/K旋转/归一化、倍率、layer mask选择、cache预分配、Transformer整段mask；单token及已有prefix追加多token边界保留。 |
| `models/llama4/vision/embedding.py` | 全文 | 编码后patch的pixel shuffle，投影与scatter；不是原始图片像素缩放。额外实际执行纯函数36—47行，小CPU输入[1,4,4,2]→[1,2,2,8]，32元素保持。 |

未重新阅读完整 `vision/encoder.py`、Llama4 tokenizer、模型训练配方；没有取得此前gated失败的正式config/权重，也没有把通用args反推为正式型号层宽。视觉编码器宏观机制取固定博客，接入张量路径取实际读过的embedding源码。

博客7张图沿用已完成的 `llama-family-supplement-production.md` 逐图浏览记录；本代理本批没有再次浏览这7张远程图，不能把它们加到自己的新图像阅读数。稿中采用其中已核清的NIH限定、累计 **average** NLL图名、non-thinking/0-shot/T=0协议以及图版后续更新事实。没有采用未读视频或猜测蓝格重复次数。

关键原件SHA256：

| 文件 | SHA256 |
|---|---|
| `llama4-release.txt` | `ad6db17aad487e4283a852ccdd7fb470e41f95b17e865ec01448861ed18c2f52` |
| `llama4-release.html`（仅完整性校验，非全文HTML阅读） | `d0f9d199a0a47fee2ef45fdf82665aba644b9bccca1f053e7f7d96846704b610` |
| `moe.py` | `a0338e75fcb6bfb3dd561da69c0b2dd095efcef33b4165278d3b969a6843d727` |
| `model.py` | `a3b50fac19b702c59e5faa2e6471fbc242d15214c41db0f49f5abd6d96110aaf` |
| `vision/embedding.py` | `c93b7dc8e2dd79bde10873eedf8cd6be90a1805a80e0d8bd96b022aa42eaf079` |

## 编写中发现并修正的具体问题

1. 初稿把路由链接显示名写成了并不存在的 `TokenChoiceTopKRouter.forward`，并把专家名写成 `ConditionalFeedForward.forward`。root只读审查指出后，已对照固定全文改为 `MoE.forward`、`Experts.forward`、`batched_swiglu`。后续检查从AST核对真实符号和范围，记录于validation-v2/v3。
2. 作者回原页修正Herd α所在图为图3、数据混合§3.1.2、DPO§4.1.4、RS§4.2.2。初稿文字结论未变，精确定位已修。
3. 初稿“20%的初始错误解被修正”会错误改变分母；已根据p20改成约20%的全部solutions属于初错后修正组。
4. Llama4 mask公式明确限定位置0开始的整段多token前向。没有称固定推理参考已经通过各类缓存分段一致性检查，正文具体交代单token/追加多token需要另外核查的原因。
5. Llama4博客48张预训练/8张后训练测试与卡片5张测试分别列明，不选择一个数冒充统一保证。不同训练量的家族概述/型号量、公开参数/运行条件也各自保留。

这些修订已进入最终稿。旧validation-v1/v2仍保留作为真实检查历史，不覆盖旧结果。
