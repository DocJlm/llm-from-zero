# 第27批：推理、多模态与后训练英文对照

新增3篇英文完整正文，共185932字符，分别为chapter16_What_is_LLM_Reasoning、chapter15_Multimodal_Models、chapter13_Training_Pipeline；对应中文先前已读，译文不是新增独立主题。台账language-batch27a/b/c.jsonl。累计1546唯一ledger路径：900 full_text_read、375 duplicate、270 non_tutorial、1 partial。机械清单另有11个unread，即DIY7英文+4PDF；加base PDF共12项正文/PDF待续。清单外既有配套阅读记录使ledger数与manifest总数不同，不混用分母。

三文文字、公式、内嵌示例代码/JSON、表格、练习和引用入口全部阅读；共约52幅图仅图注/路径已读，未视读图像或外链。代码未执行。固定提交未变。

主要新发现：
- SigLIP两行target构造得到单位矩阵，负样本label=0导致其loss为常数且梯度为0；CLIP exp(temperature)实际logit_scale与文字tau方向相反。
- Qwen2视觉骨干675M被说成比ViT-bigG更大，图像patch/224/2×2/66token单位混乱。Chameleon无视觉encoder、StableDiffusion早期必用VQ、连续扩散零信息损失等说法不可复用。
- 训练管线PPO表格把critic标冻结；又把末token reward误作仅末token advantage非0，后面的逐token完整R公式还会重复奖励。importance weight比喻成相似度及clip硬约束均错误。
- GPT3成绩表、数据质量“1%错标掉2—5%F1”、大模型通常50—200T等无充分出处，不进入新书事实。ChatML/ShareGPT存储与序列化要分开讲。
- 推理篇由有限Pass@k推绝对能力上限、把首token分叉CoT-decoding描述成每步搜索、把压缩率临界点当因果逻辑涌现证据，都需回原论文。

继续顺序：DIY英文RLVR、GPU/并行/规模/推理/LeCun；剩4PDF（assignment1、systems中英、alignment README）；base长PDF；各库媒体与外链范围补齐。没有网站改动、发布或训练费用。
