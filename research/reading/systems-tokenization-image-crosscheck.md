# 第 3 章基础图与 BPE 示例核读

2026-09-20。6 图已逐张看，正文引用旁文及 306–410、640–780 实际补读。主图台账在 systems-batch206-language-model-foundation-images.jsonl，不重计旧全文。

表 3.1 的 hug/pug/pun/bun 玩具例本身可成立：6 个基础字符，依指定并列处理选 ug、un、pug、pun，四次合并得到大小 10 的词表。但正文代码另外引入 </w>，初始 7 符号，四次合并出现 ug</w>、un</w> 等，增至 11。两者需明确是不同设定。自己写的 token 列表运算核对在 systems-tokenization-image-counterexamples.json；未执行上游 regex 脚本、未调用 tokenizer 库。

696 行把 BPE 编码讲成长词/前缀词表查找，例 bug→b,ug 恰好成立，不能据此定义算法。构造 abc，先合并 b+c、再学得 a+b，词表里同时有 ab、bc；按合并优先级得到 a,bc，而最长前缀得到 ab,c，说明要保存合并顺序。

[SentencePiece 官方 README](https://github.com/google/sentencepiece) 仅定点核读网页 186–189、233–244；工具可实现 BPE 和 Unigram，空白符号为 ▁（U+2581），不是普通下划线。[官方 normalization 说明](https://github.com/google/sentencepiece/blob/master/doc/normalization.md) 核读 192–215、245–253：分词前有归一化和可配置空白处理，不能保证任意原始字节都可还原。两网页未锁 Git commit，不记作全文或整个实现已验证；也未把本次网页性能表、新功能或示例当资源保证。

MHA 图中的逐头线性投影需与代码 369–379 的先投影再 reshape 对齐。“每头专家”只是帮助理解并行表示，不能保证每头学到互不相同的语法关系或混同 MoE。固定 -1e9 掩码在不同 dtype、全遮蔽行有边界条件，属于静态教学疑点，没有本批运行 PyTorch 断言。
