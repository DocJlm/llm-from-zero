# SmolLM 模型卡与代码核对

2026-09-19。具体路径、版本与完成范围见smollm-reading.jsonl。新增14份核心模型卡、14份tokenizer配置（重复精确映射）、SmolLM3完整chat template，4个补充检查点README/config。原始报告/博客图已查；模型卡新的banner/iframe不计视觉完成。

## 资源与版本

参数公式和Hub safetensors计数完全对应：135M=134515008；360M=361821120；1.7B=1711376384；3B=3075098624。BF16权重GiB依次.25055/.67394/3.18769/5.72782。16byte/param训练状态GiB2.00443/5.39155/25.50150/45.82254，仅假定BF16权重与梯度、FP32主权重/m/v；如果梯度FP32则为18byte/param，不含激活。batch1、8192token、BF16 KV缓存MiB180/320/1536/576。

卡片错误不照抄：Smol1 135M FP32footprint12624MB；Smol2 135M BF16写360M的723.56MB；135M-Instruct MT-Bench19.8与base1.98；360M JS误加载135M；360M base128H100而Instruct64；Smol3base示例误加载Instruct，某些多语言行多一列。Smol3 LCBv4卡30.0与早期博客30.5，写数值须固定来源。GSM-Plus不是GSM8K。

Smol1v0.1与v0.2后训练有实质配方变化。v0.2采用更短日常对话，不能把v0.1的DPO自动继承。16k分支15k例扩展数据，有HELMET提升和短任务退化；初始theta文字100k与原1.7B config130k冲突，以目标config500k可核。2026专项GSM8K-SFT是窄任务分支，65.8/23.3不是主发布评测，训练代码待读。

## 源码落实

Nanoset normalize以权重总和作除数，不要求YAML恰好加1。需继续看正式TokenizedBytes路径；alignment数据weight则在每个来源len(ds)*weight保留样本，再concat，不是同一种权重。FineWebEdu源码冻结encoder和embedding训练回归头，以macro-F1选checkpoint；512token截断限制了教育性判断覆盖，LLM评分不等于真理。

SmolLM3源码读取v4.53.0行1–602：use_rope来自名为no_rope_layers的0/1数组，1旋转0不旋转；NoPE层依然计算QKV和缓存，不减少层数。通用实现支持sliding不意味着发布config启用了sliding。smollm2工具示例直接按arguments.values位置传参，没有schema/名称/异常校验，不用作读者执行器。

评测源码：SmolLM2候选续写、MCF字母选择不同；SmolLM3 GSMPlus testmini跳过critical thinking例；MixEval用FlowJudge，移除think，用字符近似截断而非准确tokenize，num_truncated未递增、freeform_hard指向multichoice metric。只记录代码事实，不凭此推断所有已发布分数失效。

## 仍未完整读

上游text其余合成数据管线、FineMath完整数据/日志、Nanotron模型/TokenizedBytes等全链路、Transformers分类头、Playbook外链论文、附加bibliography与所有交互状态。下载不计完成。

最终补读：TokenizedBytes第470–716行数据构造/配比/消费游标与完整BlendableDataset再次确认实际调用路径归一化。模型卡专项GSM8K-SFT训练、评测与requirements完整读：99k训练/1k验证、全token SFT、2048上限；评测默认100题、完整参数1319题，贪心512tokens，优先####数字，回退末数字，字符串比较不会把18与18.0视为等价；Base无chat template，提供评测脚本不直接覆盖声称23.3%基线。requirements下界4.40不含SmolLM3原生实现（4.53起），不能照抄当充分版本条件。没有执行该专项训练。
