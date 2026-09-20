# BGE-M3 教学训练循环静态审查

来源：datawhalechina/self-llm@e0fe14a35123f5cab6d32cb9e716b571bf0994cf，models/BGE-M3-finetune-embedding-with-valid/01-train_embedding_with_validation.ipynb，第5、7单元；第9单元为比较，第11单元为图。

已读全部12单元文字/代码/输出，已视觉审查两图。没有执行任何上游代码/训练；systems-bge-loop-audit.py 是自写标准库计数器，输出在同名.json，假定AMP未跳步，只核控制流。

341训练样本、batch80→每epoch批大小[80,80,80,80,21]。积累2只在第2、第4微批step。第5微批残余梯度未清理，下一epoch第2步更新包含上个epoch21样本和当轮两个80样本，三个batch mean各除2，总权重1.5。它不是按181个样本等权mean，也不是常规两微批累积。10轮共20个更新机会，调度器按5×10//2=25设置；最终第5批21样本未用于一次更新。

写training_history发生在追加本轮eval之前，最后磁盘history只有前9轮eval；内存有10轮。checkpoint只存SentenceTransformer，不含optimizer/scheduler/scaler/RNG，不能当继续训练状态恢复。

梯度累积不会自动扩展每次sim矩阵的负例集合：80微批的对比候选数仍80，尾批21。不要把有效优化batch160说成每个query有159个负例。epoch平均也没有按batch样本量加权。

图中baseline特指微调后的final_model，原始模型标签bge_m3；输出负增益定义为原始−微调，不是训练让MBPP退化。相邻02-C-MTEB_retrieval_evaluation.ipynb完整29单元与图已读，T2Retrieval的20个绘制指标则均为微调低于原始。仅表示作者这组保存结果，不证明一般规律；不能把代码检索小验证集改善推广至通用中文检索，也不能从柱高编造未输出的精确微调分数。

02保存日志原始模型无长编码进度而微调有，MTEB复用输出目录是否命中缓存待核；2.12GB/16.13GB峰值不能直接当方法资源比较。后续复现实验需固定模型/数据/MTEB版本、明确缓存策略、统一最大长度并保存新鲜执行标识。
