# 第九批阅读检查点

累计399条：322份全文/完整Notebook教学文本，31份已映射重复，46份非教程。第九批已处理20份（14全文、5重复、1元数据），不是总任务结束。

本批完成Llama2缓存与MoE配套源码、MoE/生成/ICL正文、新闻分类FFN与LSTM两组全文及Notebook所有文字代码输出。生成章18图、ICL12图、MoE13图及分类内嵌图尚有视觉核验缺口，原始引用未随教程自动算已读。

重点问题：MoE top1对选中logit单项softmax使router任务梯度为0；分类滑窗丢尾块、test用作调参、块级指标与文档级预测不一致；正文Tokenizer转义错误但Notebook正确；LSTM正文和Notebook历史结果不一致，hparams显示dropout0但实际创建0.3。必须以独立验证集、多种子和分开消融改写，不能沿用强因果结论。未运行上游代码或下载模型。

下一批：BERT分类→序列标注/翻译等应用主线及源码，随后继续剩余基础附录。完整待读队列见language-remaining-queue.json。

## 第二个20份检查点

累计419条：342全文、31重复、46非教程。新增BERT分类全文/完整Notebook、NER概要/数据/构建训练三篇正文与15份完整教学源码，均分段无截断。逐条记录language-batch09d.jsonl，字段/路径/唯一性检查通过。

BERT整篇特殊符后切块造成后续块缺CLS，且与前模型不同分词的块级指标不可直接对比；NER单标签覆盖嵌套实体让训练gold偏离原始span；源码resume遗漏RNG和早停状态，None开发集/输出目录选项有崩溃路径。图像缺口逐条记载。下一步读NER评测正文和配套loss/早停/入口，随后剩余附录。

## 第三个20份检查点

累计439条：353全文、31重复、55非教程。09e新增NER优化/推理全文与5份完整源码、8份空包标记、Extra投稿说明以及MiniMax API正文/4份源码；未发API请求、未运行上游代码。NerLoss默认padding均值、hard-negative k变float、早停持平重置、logger丢标量loss已逐条登记。MiniMax M3/512K等声明仅上游教程资料，未在本批据官方核实，不得作为已证实模型信息。下一批：API测试脚本与第11章PEFT/LoRA主线及配套Notebook。
