# 研究组批次13交接

2026-09-19；固定上游 datawhalechina/llm-cookbook commit 92440ede735a6c450228cb924a5ee488a6ae6415。

本批27份记录，保存于 systems-batch13-cookbook01–06.jsonl。完整读完微调课程文字主线、utilities和4份配置源码、依赖表，以及语义检索5份Notebook、utils和目录编辑脚本。介绍/总结/目录单列非教程；配置源码不计独立文章。累计629份路径阅读记录、214篇独立完整正文；2671个下载文件散列全部匹配。尚有2383队列项（含辅助材料/非教程待复核），不是全部独立文章。

## 可直接用于审校的发现

- 微调第4 Notebook：Alpaca样本把中子误写成带正电；结构正确不代表监督数据真实。ChatGPT参数猜测不沿用。
- 微调utilities本地数据分支引用未定义training_config，max_length计算后没有传入第二次tokenizer；但训练示例实际改用HF预分词数据分支，不能说该运行触发本地错误。
- 数据Notebook构造模板列表后重新读原JSONL；顺序运行与保存的中英文输出不一致。
- 训练Notebook只3优化器步，eval/save间隔120没有触发；load_best_model_at_end误当早停。模型存储footprint不等训练峰值。保存模型权重不等完整resume。
- 评测Notebook循环生成predicted_answer但评分用旧generated_answer；n=10/i>n处理12项，随后误称测试集只有12项。保存输出重复/未回答具体API，不能支持“基本答对”。
- eval模式与禁梯度官方定点核查、ARC数据集同名疑点在 systems-finetuning-primary-crosscheck.md。核查范围仅对应段落，不冒充全篇官方文档或论文已读。
- 微调训练cells42/49/50有疑似production.key凭据，记录只保留位置，不复制值或测试；上游快照不发布。config/helpers.py脱敏名单不覆盖该字段。
- 语义检索第2章BM25解释误说TF-IDF不考虑文档频率；代码有未赋值keyword_search_results与全角逗号。
- 语义检索第3章导入umap_plot/umap_plot_big，而同目录utils.py没有这些定义；词/句向量不要等同LLM内部token embedding。
- 语义检索第4章候选数和查询文本变化影响比较；Annoy复杂度不能省略参数。负distance需核对Weaviate metric；中英文模型维度确有不同保存输出。
- 语义检索第5章中文rerank_responses_zh未定义；500候选选10误写10选10。重排相关度不等正确概率，现存最高者不是历史最高者。
- 语义检索第6章英文ask调用中文检索，保存英文默认embedding警告不一致；手工context_zh未进入实际函数。中文top1只介绍项目主题，后面答案的具体内容并不全有依据。

## 检查范围与缺口

所有结论来自静态全文/源码/保存输出核查；未执行上游代码、API、训练、远端写入。Notebook大段文字逐页补齐；HTML表格已读，Colab运行时JS/CSS/SVG壳单独排除。章节图/附件图、PDF、外链与整份原始训练数据另列，不宣称视觉或全部数据完成。安装教程PDF与MD需要后续版面对照。

新增 systems-nbread.py 仅静态读取Notebook并分页、脱敏凭据字段、排除运行外壳，未执行上游单元。systems-finetuning-output-evidence.json存训练cell49 HTML/ANSI可见文本等价散列，无凭据值。

接下来继续llm-cookbook Functions/Tools/Agents、Advanced Prompting、Gradio和W&B课程，然后部署/Agent配套代码及self-llm长队列。队列与盘点由systems-refresh.py刷新，下载/排队不计已读。
