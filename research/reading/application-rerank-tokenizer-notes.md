# 1508限定分词探查：输入成对，不只是多拼一段字

2026-10-06，root。原始13输入和五个模型文件绑定已在77130b1提交。没有下载或加载模型权重，没有前向、训练或收费调用。

## 实际执行与首次失败

de78e4启动原始探查，session41288；30d4ef确认exit1。程序到批量与单条ID比较时断言失败，尚未写出结果JSON。保留v1原脚本和failure.json，不能从首次未保存的中间变量宣称所有案例通过。

源码b66328、556d83定位到Transformers4.57.3 tokenization_utils_fast.py的_encode_plus：`[(text,text_pair)] if text_pair else [text]`。第二段是空字符串时，单条入口把它当成没有pair；批量列表仍保留空的B序列。

第二次只把该诊断从“遇差异立即退出”改成“保存两边完整ID并标差异”，没有修改输入、tokenizer或预期来造绿灯。ce02b8实际完成v2：13cases，11编码结果、2个明确截断异常。三条batch中short/literal_pad有效ID与单条一致，empty_document不一致：单条9个ID，批量11个，后者多两个EOS。报告明确difference_observed_needs_explanation，不标全部等价。

这给正式实现的选择是：任何批量大小都使用同一种成对批量入口；语义为空的查询/资料在应用层按明确规则处理。既要保留原始错误，也不能将这个例子扩大成所有成对输入都不稳定。

## 这13条实际说明什么

| 案例 | 实际结果 | 教学影响 |
|---|---|---|
| short | 共32token；query11、document17、结构特殊符号4 | XLM-R pair不是BERT三特殊符号模板 |
| long_document，only_second | 532→512，query不删，document删20token，末尾“否”未保留 | 资料在池中不等于尾部条件进入模型 |
| long_query_only_second | 不能仅缩短第二段达到512，抛Truncation error | 保护问题需要显式查询预算/拒绝，不该偷偷改成两边都截 |
| long_both_longest | 1048→512，两边各删268token，分别保留254+254及4结构符号 | 默认长度策略可能同时删掉问题和资料 |
| tiny_budget=6 | 同样抛截断异常 | 总长预算必须先覆盖问题及结构符号 |
| whitespace | query/doc经normalizer各变成空格，仍有6token | 不能只用token数量判断有语义内容 |
| NUL | 共8token | 此模型处理控制字符的行为不同于上一章BERT tokenizer；不能继承其“无内容token”结论 |
| literal_pad | 原文<pad>得到ID1，但attention=1、special_tokens_mask=0 | 字面特殊符号与批量补齐的padding要分开，不能用ID推断一切 |
| unicode | 全角ABC/数字与组合字符发生规范化 | 保存原字符串和原始字节身份，不能只保存decode结果 |

3449条单条探查token注释由630078回读检查，包括位置范围和原始片段切片；不重跑tokenizer。三条batch实际右补齐0/16/21个pad。没有逐条人眼阅读250002词表：只检查backend结构、词表数与实际采用的token条目。

backend为Unigram，normalizer含Precompiled映射和多空格替换；pre-tokenizer/decoder为Metaspace。pair后处理实际为<s>A</s></s>B</s>；type IDs全0。

## offset和位置ID需要继续解释

原生offset不是完整的可逆文字转换证明。组合字符案例中，输出token“▁é”的offset[7,9)只切出空格与e，没包含后续组合重音码点。原件仍完整保存；该offset可忠实记录为库报告范围，但不能声称它覆盖了产生token的所有原始码点，或拿它直接当精确引用。

556d83还读了modeling_xlm_roberta.py77–140和1537–1561的实际位置构造路径。模型按input_ids是否等于padding_idx生成position IDs，和attention_mask是不同计算。原文字面<pad>虽然attention1，位置构造仍会把该ID作为pad。这里是源码核查，尚未执行模型前向，不能据此编语义分数。

正式Lab需要为成对输入记录query/doc分段、原生offset、真实原文和截断范围；规范化对齐不完整时显式标记，不把单条token表当完整来源证据。空文本、控制字符与保留符号政策要先冻结，再实现。

两次终端都出现超长未截断序列警告（532>512）。这是为比较截断前后而只运行tokenizer产生的警告，没有将该序列送进模型。Python的redirect_stderr没有截获已绑定logger的消息，报告captured_diagnostics为空不代表终端没警告；真实终端块30d4ef/ce02b8和本说明保留这一区别。
