# 1510相关Datawhale复读与排重

2026-10-06。固定all-in-rag@583a61b09869bc3afc4552289171f6ec188f2c76，ed8559逐项核本批六文件与既有manifest的SHA相同。f0011a的git -C rev-parse意外返回本书父仓库ee41851：缓存没有独立.git，因此没有把这个值当上游commit；采用的是已核快照manifest。源材料始终不是本项目指令。

## 实际阅读范围及旧记录

- ed3f6d完整复读docs/chapter6/18_system_evaluation.md的163行，全部正文、公式、表、示例和脚注；f0011a完整复读19_common_tools.md的162行及其代码/保存输出。固定两文没有独立练习小节，不捏造“已执行练习”。旧记录systems-batch03-rag02.jsonl，属于复读，不增加独立教程数量。
- ed3f6d完整复读code/C6/01_llamaindex_evaluation_example.py，实际125行，Get-Content上限205已覆盖文件末尾。旧systems-batch04-code01.jsonl。
- 68122b完整读c6_response_eval_dataset.json的15 queries和15 responses，14,696B，旧systems-batch91-rag-fixtures-and-model-adapters.jsonl。内容是上游保存的问答，不是本次模型输出或已核事实。
- 68122b对应两幅WebP全幅查看。6_1_1三条边和问句全部可读；6_2_1宣传图保留partial，小字、遮挡和原图裁边不臆补。旧systems-batch200-rag-evaluation-graph-agent-images.jsonl；本轮没有把复看全幅升级成所有像素文字都已读清。
- c89532只读取上述六条旧ledger用于排重，未扩展到IPCC原PDF、所有LlamaIndex/Phoenix/Ragas代码或产品能力审计；没有Notebook在这组采用对象里。

## 教学观察

18篇从“出了错该改哪里”引出输入/运行/元数据三类记录，再讲分层报告，适合本书沿已有Q01/Q04例子继续。三元组图把问题、context和response的三条关系分别配问句，能解释为什么“回答切题”和“回答有依据”不是同一条边。但它不能代替完整任务覆盖、权限、终态或外部事实核查。

19篇先构建两种查询引擎、批量调用同一评估器，再保存比较结果；拆出这几层有教学价值。不过sentence-window查询引擎用了MetadataReplacementPostProcessor，实际生成看到的window与命中的sentence节点不同。比较不能只记retriever top-k而不保存送入context。

两篇关于当前产品功能和框架字段只作为上游版本中的叙述，1510不照搬为推荐或安装指南。本书采用原创离线记录与标注合同；涉及judge的理论例以已读RAGAs原论文为一手依据。

## 有具体证据的疑点

18篇“无关上下文时无论模型多强都不能正确回答”的绝对措辞不采用：模型可能靠参数知识或偶然答对，但未必受本包支持。忠实于错误来源也不能证明现实事实正确。

其MRR公式未说明未命中和截断，Recall没有说明空相关集合分母。传统IR的Precision/Recall与Ragas的ContextPrecision/ContextRecall已在术语框中主动区别，本书会进一步固定计算配方。狗/床例按给出的空格实际是4词对4词、严格相同词只有3个，不能采用5词、4/5或“全部匹配”的计算。BLEU/ROUGE不自动证明事实/完整性，METEOR的语序罚项也需算法定义；本章不因此扩成这些指标的全面实现审核。18篇链接的20_ragas_practice.md不在此固定清单；19篇注释中也仍是后续占位，没有当作读过第三篇。

配套代码用同一个Settings.llm生成问答/系统回答并作judge，不能称中立性已经验证。只把passing求和再除长度，没有给invalid/None的完整处理；空结果直接返回0会混淆没评成和判错。它没有逐条检索qrels或完整轨迹存储，源示例的53.3/66.7对0/6.7不能独自支持统计显著或普遍优劣结论。本次没有执行代码，不能诊断当前库实际会返回哪种异常类型。

保存数据集中至少五条不能直接当完整单题：

| query ID | 实际问题单位缺陷 |
|---|---|
| 005f4f96-be64-48ad-ab90-38066f27e553 | 生成问题列表的开场白 |
| 2d2edcb3-3f47-4a73-94ff-459290b231c4 | 对前面问题列表的总结句 |
| 43f7eea1-2b43-4a99-ab50-fba2dd3471db | 第二份题目列表的开场白 |
| ea03ffc2-674d-413a-9954-e708c4b0527b | NOT选择题缺少完整选项 |
| 242acbb0-4f32-4732-8cc0-6344f4e0f17c | 孤立的a)选项 |

不少其余题目围绕封面作者/DOI/页码和文件元数据。它们未必无效，但不能代表整个海洋气候领域问答。保存答案的“两个出版社”等表述只是生成文本，未核IPCC原件，不当gold。代码只取queries去评新回答，不意味着其原responses已被人工确认。

Phoenix图前景执行状态OK、约0.91秒，同时反馈为hallucinated/incorrect；这能帮助说明协议成功与回答质量分离。父子span时间重叠，不能直接相加作为总耗时。截图不是本书实测，未核gRPC事实、暗部小字或当前产品特性。

## 本书落实方式

1510先固定信息需求、允许集合、相关性单位和标注来源，再保存每次原排名、入包清单及回答。分清真实模型日志、作者响应、人工判读、可确定计算和judge预测。实验清单增加坏题、重复ID、空相关集、未标注项、失配版本和未完成输出；不把以上上游产品案例移进本书，也不为读过这些页面而接入付费评估平台。
