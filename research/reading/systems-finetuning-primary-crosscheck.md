# 微调教程定点核查

日期：2026-09-19。仅核查下列具体问题，不计作整篇官方文档/论文全文精读。

## eval 与禁用梯度

来源：[PyTorch Autograd mechanics, Evaluation Mode](https://docs.pytorch.org/docs/2.14/notes/autograd.html#evaluation-mode-nn-module-eval)，工具行543–549已实际阅读。官方说明 eval 控制模块训练/评估行为，与 no-grad、inference mode独立。因此 llm-cookbook 固定commit92440ede735a6c450228cb924a5ee488a6ae6415 的 Finetuning 第7 Notebook cell13“eval不再计算梯度”不成立。是否由 generate 自身禁梯度应核对Transformers4.32.1实现，本次没有核查该实现，也没有执行模型。

## ARC 同名数据集

[AllenAI 官方 AI2 ARC 数据卡](https://huggingface.co/datasets/allenai/ai2_arc)，查看文本选择题样例、字段、拆分和正式引文；AI2 Reasoning Challenge有ARC-Easy/ARC-Challenge。教程第7 Notebook cell2展开为Abstraction and Reasoning Corpus，两者应明确区分。教程引用图尚未视觉阅读，故当前只标为常见排行榜语境的混淆疑点，不能假装已确认图中的具体ARC指哪个。

## 保存的Notebook输出

第7 Notebook cell22实际用generated_answer而非本轮predicted_answer评分，n=10的结束判断i>n产生12项；cell25将已打印数量当成test全体大小，没有代码依据。第24/27输出可见重复及未回答关键事实，第28称“基本都答对了”没有足够证据。均来自静态全文审查，不是本次复现实测。

## 凭据与公开开关

第6 Notebook cells42、49、50 的production.key有疑似凭据字面量。只记录位置，不复制值、不校验有效性。config/helpers.py的PROTECTED_KEYS也未覆盖该键名。服务训练示例is_public=True必须在新教材中明确行为，不把它当通用默认值。上游快照不修改、不提交。
