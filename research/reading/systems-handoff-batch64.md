# 第64批：Self-LLM剩余训练正文与配套源码

6条：BGE-M3 README全文28940字符（新增1独立教程），Chat-嬛嬛train.py与InternLM三个脚本全读，utils.py全读后标维护脚本。台账systems-batch64-self-companions.jsonl。

累计1507记录/548独立全文；2854下载SHA全过，剩1589（P2=1091/P3=498）。P3里的README仍可能是完整教程，不能按文件名当导航跳过。

BGE具体问题：温度已缩放8.5/2.1/1.8又除.02，实际CE应约.002888294而非舍入-0.0；低温不保证提高正确项，次大概率从tau1的.294568到tau.5的.325584反而上升，再到.1才降。batch1只有一个候选CE恒0，因此其13GB最低可运行条件不等于有效训练条件。独立stdlib算术见systems-bge-independent-arithmetic.json，不是模型实验。作者明确积累不扩负例池是可取教学点，8×8写256则算错。文中.893与第34批Notebook图.889不一致，T2Retrieval一项不是完整C-MTEB，退化也不是必然。

InternLM索引仅docs[:10]，模型history=[]，UI历史未传入模型，链source_documents只返回未展示；以这些具体数据流讲RAG，比只说完整知识库助手更清楚。LoRA代码截断可无有效labels，无独立评测，BF16与Trainer/并行条件需分开。

按root新任务插入easy-vibe最后正文database-supabase/index.md纯讲解风格通读，只写easy-vibe-final-style-*，不碰原台账、不扩产品审计。完成后续本组P2/P3。
