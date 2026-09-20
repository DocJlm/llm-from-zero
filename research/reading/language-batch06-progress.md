# 第六批：模型结构专题

06a—06b首个检查点20份全文记录，其中16份核心正文/源码/Notebook、4份MiniCPM配套JSON配置。累计268条：209全文、22重复、37元数据。Mamba全部3份、MiniCPM全部5份加4配置、Pangu全部5份、ChatGLM3运行入口/配置/量化3份完成。记录唯一键、源路径及笔记字段检查通过。所有仅静态全文阅读，无模型执行或权重下载。

MiniCPM教学实现存在因果mask被padding mask覆盖、cache长度轴错误、return_dict=False访问错误、chat/generate参数丢失；Notebook另有类归属错误和参数手算差错，不能当官方数值等价实现。Mamba极简scan物化大中间张量且生成重算完整前缀，作者CPU114秒不能用于与RWKV比较架构速度。Pangu loss文档称忽略-100但实现忽略pad，且历史HF cache/checkpoint接口需核对；Notebook保存重复和错误回答，不应当作复现成功。ChatGLM3原文架构/采样/多轮尚为占位；量化bf16内核分支与注册名单不一致。

继续GLM完整源码/tokenizer/Notebook，再其余模型专题与负责的其他教程库。内嵌CUDA二进制、外链论文/完整项目与未视觉核对图表均保留缺口，不因为Python全文阅读标成核查完成。

## 第二个 20 份检查点

新增 language-batch06c/d/e.jsonl 共 20 份全文记录。累计 288 条：229 full_text_read、22 duplicate、37 non_tutorial。GLM3/4 文字与对应代码完整读完，GLM3 附件图已查看；GPT-J、OpenELM 全套架构/配置/Notebook 已读，Phi/Phi3/OLMo 配置与Notebook 已读，三份 modeling 源码仍在队列。

重点审校：GLM4 guide 的空字符串 split、未导入 regex/GenerationMixin、旧 Attention context reshape 和遮罩公式与布尔语义不符；OpenELM 因果遮罩扩展未覆盖逐token超出初始容量，配置 flash_attention_2 与实际SDPA路径不匹配；若干演示把流畅续写和无计时的“快”视作质量证据，应改成统一任务和可核验测量。

此批全部是静态阅读，不是训练或GPU实测，不代表关联权重/外链论文已读。继续架构剩余源码与RWKV/Llama3。

## 第三个检查点：RWKV 全线

新增 language-batch06f/g.jsonl 22 条（19 份全文、3 份版本副本去重）。累计 310 条：248 full_text_read、25 duplicate、37 non_tutorial；唯一键、所有源路径、各笔记字段检查通过。RWKV v1—v6 共 22 个文件的文字/源码/Notebook及完整文本输出已读。v5/v6同一架构图以固定提交获取并核对blob后视觉检查。

主要发现：v3 guide声称取消time mixing与自身源码矛盾；v4—v6导出Python带未注释中文下载说明，不能直接运行；numpy采样的.pow分支及top-p=1边界有错；v6动态衰减展开公式乘积上下界错误，门控乘法被解释为拼接。矩阵状态应解释容量与L*(2+S)*C存储，不只类比多头Attention。

所有都是静态全文阅读；没有权重执行、实测或外链论文阅读全文的声明。llms-from-scratch-cn仅剩6份候选（Phi/Phi3/OLMo modeling及Llama3相关），后续继续其他负责资料库。

## llms-from-scratch-cn 收尾检查点

新增06h/i共6条：4全文、1重复、1元数据。累计316条：252全文、26重复、38元数据。该库195个所选文字/Notebook/源码均有记录（155全文、17重复、23元数据）。Llama3全部116 cells及31正文引用图、5输出图已看；Phi/Phi3/OLMo三份完整modeling读齐。唯一键、路径和笔记字段验证通过。

Phi qk_layernorm拆头顺序和checkpoint传参存在静态错误；Phi3滑窗cache局部裁剪未写回、长短RoPE阈值与已有缓存的坐标系需对照；OLMo是无仿射LayerNorm而非RMSNorm。所有只作源码审查，不宣称执行成功。外链论文、外部项目及明确记录的未查看图片仍是后续资料缺口。继续so-large-lm/llm-preview/base-llm。
