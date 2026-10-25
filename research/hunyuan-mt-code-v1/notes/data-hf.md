# 数据身份、HF配置与库接口范围

## 数据

两评测JSONL全量结构扫描7344行：单4506/675个md5，多2838/406个md5；合计1081个md5，其中1060跨指令语言重复。(md5,instruction_lang)7344唯一，无复合键重复。七种指令语言实际数不完全相等；不能把所有行当7344个独立源句，也不能仅md5对齐一种语言结果后宣称完整覆盖。

单约束术语1644行，但term_dict仅987行，缺失657行需要走裁判回退或另处理；输入提示仍可能含术语，并非自动判数据无效。train/data有100个user/assistant对；与评测origin_text逐字符串比较无完全重合，仅此检查不能证明语义/来源无泄漏。

人工实际只读单约束第1、2、11行：分别代码asset属性保持、无term_dict但提示内有术语、HTML结构类允许alt/title翻译而要求id/class不变。不能把一个统一属性规则用于所有合同。样例输出文件5行全文，只有md5+response、不含lang；不能把它当七语言实际生成结果。训练示例只读第1行，余99未逐条通读。多约束全量只解析/统计，没有逐条语义阅读信用。

LICENSE-IFMTBench.txt实际只读1–45行，首部明确数据采用CC-BY4.0且仅指数据集；余许可未全文审阅、不作法律适用建议。数据快照仍不提交、不拷贝题目到书内实验，只有原创夹具和统计。

## HF固定身份及读取范围

- 1.8B：9a341cd1b679d3efd23b46e847b01745a71ed792。
- 7B：9b0eb4e8f001def3e5ff6469a0ac96fdb39ec223。
- 30B-A3B：d3ead4dba61c09aac60a261a96ad1df3e705febb。

三config.json、三special_tokens_map.json、三chat_template.jinja和两generation_config.json全文读；三README各1–90行部分。tokenizer_config仅采用tokenizer_class/BOS/EOS/PAD/model_max_length/cleanup与已命名特殊token对应项，added-token数组只程序加载查键，不计818/209项逐条全文。identity JSON仅版本与文件身份。

1.8B/7B均32层、hidden2048/4096、Q16/32、KV4/8、FFN6144/14336、qk_norm true、use_cla false、tied embeddings。MoE48层、hidden2048、Q32/KV4、head_dim128、128专家选8、shared1、首层dense、专家宽768，不能按hidden/Q=64错误覆盖配置head_dim128。词表量120818/128167/120832与名称参数数不同。

三模型max_position_embeddings都262144，主仓库翻译建议max_context8192；前者是配置容量声明，不能当已验证262K翻译质量/服务支持。1.8B/MoE tokenizer_max_length为极大默认占位数，不当实际上下文上限。两个稠密generation_config top_p=.8，而README建议.6；必须在运行时明确采样参数。7B生成EOS是双ID列表，训练mask只按主EOS串，二者用途不同。

1.8B Jinja在训练末尾另加placeholder8、在生成时加助手标记；7B每user通常加BOS且含extra0，不读取add_generation_prompt开关；MoE训练助手带think块与EOS，推理最后assistant可能不带EOS，reasoning_effort默认no_think。不能跨规模复用一个字符串模板。

## 库接口核查

Context7返回的LayoutLMv2材料不回答采用的问题，未采纳。随后读取官方Transformers v5.6.0 tokenization_utils_base.py的2968–3137 apply_chat_template方法：return_dict默认True，tokenize=False则关闭，普通tokenize返回BatchEncoding或显式return_dict=False时input_ids。因此主README的**inputs不能以4.x默认返回Tensor推断为必然错误；没有用本地4.57.3冒充5.6执行。此文件其他方法未读。

loss_utils.py只读1–69：-100忽略、labels向左移一位配logits、有效token总数可改sum/分母。两个函数实际以AST提取执行，与源文件行号/hash绑定；其他检测/分割loss未读。本轮没有新论文全文信用或Datawhale信用。
