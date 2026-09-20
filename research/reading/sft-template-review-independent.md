# 1002：聊天模板与标签独立审读

审读人：`llama2_appendix`，2026-09-20。只读审校；未修改候选正文、root 的 primary/probe 或 Lab52。新增检查脚本和记录均在获授的 `sft-template-review-*` 路径。

结论：核心 shift、loss、直接 logit 梯度、上下文可见性、PAD/EOT、截断与版本化 Qwen 现象准确。发现两处会影响新手理解或实际调用的具体修订点，已发送 root；root 已接受，计划在本次审读冻结后应用。以下结论针对**修订前**稿 SHA `fe6103791c945adf846a09172503f89ac78fd7aff6c2501ea5cd7a70f404ae42`，不把尚未发生的修订计为已核。

## 1. 两项明确的修订建议

### Qwen assistant mask 必须写齐调用条件

当前段落说在 Transformers 4.57.6 请求 `return_assistant_tokens_mask=True` 会警告并返回全0，但紧前可运行示例使用 `tokenize=False`。只在这个调用上增加所述参数，实际会先抛 `ValueError`，并不能得到这组 mask。

固定源码 `tokenization_utils_base.py:1635–1642` 明确要求：`return_dict=True` 不能搭配 `tokenize=False`；返回 assistant mask 又必须 `return_dict=True`。本次新小例实测：

- `tokenize=False, return_assistant_tokens_mask=True`：缺少 dict，报错。
- 再补 `return_dict=True` 却仍保留 `tokenize=False`：因没有可返回的分词结果，报错。
- `tokenize=True, return_dict=True, return_assistant_tokens_mask=True`：成功，input_ids和mask均长26，mask和为0，与root固定probe一致。

建议给出完整的 `encoded=tokenizer.apply_chat_template(...)` 小段，再打印 `encoded['assistant_masks']` 与目标数。正文关于模板没有 generation 区块、不能据全0推断模型没有SFT的解释正确。问题是缺少足以复现该现象的调用条件，不是模型或分词器的事实错误。

### 练习1须明确第二轮也不计分

题干“第一轮只监督乙，不监督EOT”容易被读成只修改第一轮、第二轮保持原规则；这样应有3个目标。当前答案先说全序列只有乙、其他标签全-100，得到1个目标，然后才说明保留第二轮时为3。

建议题干明确“只保留第一轮乙作为目标，第二轮也不计分”，答案即可保留现在的1目标主答案和3目标扩展。两种条件的算术都对，欠缺的是题干的条件。root已接受按此澄清。

## 2. 实际阅读范围

全文读：

| 文件 | 审阅身份与用途 |
| --- | --- |
| `research/reading/sft-drafts/chat-templates-and-labels.md` | SHA见开头；完整正文、7个Python片段、公式、表格、6题 |
| `research/reading/sft-template-primary-reading.md` | `f35c8a0674e90acef8fe7c090620ec26e2aadb5a1bc047c6a9c0b491762e580d`；协作阅读范围和原始发现 |
| `research/sft-template-primary-probe.py` | `e937fd1fb6be60a09d019f0aff7b167b7875bdab5aebf8805607d0682507c21c`；全文静态读，没有重跑它写回旧结果 |
| `research/reading/sft-template-primary-probe.json` | `b86bdd9ed18768681229fcb6e76bc82ba88c405de565e752d39aabbc21e2897f`；逐项核实际tokens、mask、truncation、异常、Qwen渲染与文档编译记录 |
| `research/manifests/sft-template-primary.json` | 全9个来源项目与身份字段；获取清单不计作这些来源均已全文阅读 |

第一批合读输出有截断；后续补读了正文后部和整份primary记录。没有将缺失部分默认为已读。

必要原始资料回核：

- 固定 Qwen revision `c1899de289a04d12100db370d81485cdf75e47ca` 的 `tokenizer_config.json` 全文，包括26个added-token条目、EOS/PAD/BOS设置与完整模板。模板的最后assistant分支及 `add_generation_prompt/enable_thinking` 条件和正文一致；角色名字不是小字表的一枚角色token假设。
- 固定 Transformers `753d61104116eefc8ffc977327b441ee0c8d599f` 的 `tokenization_utils_base.py:1547–1771`：完整读 `apply_chat_template`（1547–1722）与之后 `encode_message_with_chat_template` 的一部分，不计全文件或后者全文。
- 同提交 `utils/chat_template_utils.py:450–565`：读编译 helper 的末尾及完整 `render_jinja_template`（466–565）；确认缺generation标签警告、continue结束tag与裁切流程。未读本轮不需要的tools/schema完整实现，也未把AssistantTracker helper记为全文。
- tokenizer.json由实际分词调用加载，另做SHA校验；未人工通读词表与merges。没有复读三篇上游文档或扩张成其错误清单，root的文档全文不算本审读者全文。LIMA只出现在本稿来源说明，没有本轮新增依赖其具体实验数据的论断；未重读原论文。

## 3. 核心教学与公式

13-token两轮样本的监督目标在完整序列5、6、11、12，对应预测输出4、5、10、11，正确。完整labels交给内部shift模型、已shift targets交给手写decoder的两个接口分清了，没有让模型先读到乙再预测乙。

四个指定正确概率的mean CE为 `0.601986402162968`；移掉最后一个EOT后为 `0.7675283643313485`，六题数值一致。2与8目标的例子，token平均2.6、回答平均2，及微批次2/10、8/10权重准确。截断5/6/7/12/13保留0/1/2/3/4个目标，也符合shift后排除位置0的定义。

`m_j/M * (p-one_hot)` 是目标位置直接logit梯度。正文同时说明用户输入的embedding仍可通过回答的上下文路径有梯度，没有把忽略标签当成detach。给完整答案输入用于teacher forcing与因果可见性分开，打包还要求同文档限制，均正确。

新建的12×10 logits小例用指定正确概率检验该梯度公式，最大绝对差 `2.7755575615628914e-17`；8个忽略位置的logit梯度为0。这里只验证分类层直接梯度，没有实例化模型，也不把它当作整网输入依赖实验。

自然度方面，本稿由具体两轮token表逐格进入shift和分母，例子持续复用，能让新手把位置与数字对起来。没有发现需要因“AI味”整体重写的段落；本次只提出上述可验证的调用与题干修订，不添泛泛修辞建议。

## 4. 本次真正执行了什么

`research/sft-template-review-check.py` → `research/reading/sft-template-review-checks.json`。

- 第1–3个Python片段按原样执行，核ids、labels及四行输出。
- 第4–5个padding片段本来依赖调用者数组，分别提供一份9位置小输入执行。ID相等法删掉真实回答EOT；位置有效性与回答mask联用保留它。没有将这些片段假称独立可运行完整脚本。
- 第6个真实Qwen片段保留代码和revision参数，仅用受控loader将获取位置改为已存在固定本地快照，`local_files_only=True`，不走网络；输出与root probe逐字符一致。
- 第7个生成前缀片段复用上一个tokenizer，空think前缀与原记录一致。
- 额外执行两种不完整参数组合和一组完整assistant-mask调用，得到第1节列出的真实结果。
- 执行上述12×10 CE梯度、六题所涉均值/目标数算术，并验证root probe脚本、manifest及其9个来源SHA。本次不重复root完整probe中的文档Jinja编译或大批既有检查。

`research/sft-template-review-math.mjs` → `research/reading/sft-template-review-math.json`：4个display、20个inline公式KaTeX严格检查通过，额外检查裸quad/qquad；6个题解结构存在。它是语法/结构检查，不是网站或手机渲染验收。

没有下载权重、加载模型、训练、调用外部API、修改参考快照或旧实验。root应用两点后需要对新稿的实际SHA记新审校结果；本记录保持对旧稿的真实范围。
