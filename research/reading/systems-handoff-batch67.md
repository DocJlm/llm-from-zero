# 第67批：图检索正文与Visualized BGE源码

全读Neo4J-Simple-Application/readme.md 13476字符、Visualized_BGE modeling.py 15131字符、eva_clip/loss.py 5862字符。台账systems-batch67-graph-visual-code.jsonl。累计1524记录/556独立全文，2857SHA均过；余1572（P2=1083/P3=489）。无打开未读完正文。

对本书价值：图是实体/关系的表示，不自动让证据准确；图知识抽取和来源保留仍必要。Visualized BGE实际拼[BGE CLS,视觉patch,文本]到文本encoder，而不是平均最终向量；对比损失有单向/双向及多卡负例/梯度路径区别。可作为多模态与训练系统的源码线索，不照搬产品操作选题。

静态限制：图文长度位置表/无truncation、encode调用方需eval/no_grad、checkpoint仅视觉塔打开、save仅模型状态、候选组第一为正例且各rank同shape等条件已逐篇列出。CLIP logits不自带normalize，batch配对accuracy不等于独立检索指标。DDP梯度尺度须连外部trainer核，本次没运行多卡或模型，未把待核点宣称复现失败。

配图像素、权重、remote code以及GraphRAG原论文未在本轮扩大读取。继续visual_bge配套实现与其余正文归类。
