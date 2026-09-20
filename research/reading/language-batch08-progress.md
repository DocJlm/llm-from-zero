# 语言与训练资料第八批检查点

已保存 language-batch08a/b：base-llm 新增20条（17份全文/教学源码，3份首页侧栏元数据）。此前第七批末尾 llm-preview 的3份Notebook已在07d保存。

当前累计359条：289 full_text_read、26 duplicate、44 non_tutorial；逐条路径、字段与唯一性检查通过，剩余队列已刷新。全文状态仅覆盖记录中的文字、公式、代码和文本输出，不将未查看图像或外链论文计作已读。

本批读完 base-llm 第1—3章、术语约定，以及第4章Seq2Seq/Attention和配套代码。新增技术审校点：Word2Vec矩阵方向和SVD主题概率解释；LSTM直接细胞路径并非总梯度；Seq2Seq右移示例漏一个目标词；随机目标首位不保证SOS；attention无padding mask；双向RNN需正确处理填充长度。

下一步：第4章Transformer正文与全部模块源码，再依知识顺序推进预训练、应用、训练与现代架构章节。其他未读仓库仍在 language-remaining-queue.json。未执行上游脚本、训练或外部API，未修改站点。

## 第二个20条检查点

08c/d/e再新增20条（19全文/源码、1空包元数据），累计379条=308全文+26重复+45元数据。第4章Transformer1006行及7份组件/入口/自注意力源码、第5章BERT/GPT/T5/HF四节及完整代码/13单元Notebook、第6章Llama2正文和入口已读。

新增审校：残差I+J不保证梯度下界1；Pre/Post-LN不等价；BPE推理按merge rank而非最长匹配；T5 norm还省略去均值；GQA只减KV投影/cache不同比减QK/AV；HF两个Trainer.train会继续训练同一权重并重建优化器。Notebook文本警告、HTML训练输出全部读取，数值均为上游历史。图像及外链原论文未计已读。路径/字段/唯一性检查通过，下一步读Llama2全模块与MoE。
