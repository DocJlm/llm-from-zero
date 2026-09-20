# 语言与训练资料：第32批检查点

固定上游提交未变，仅编辑分配研究路径。base-llm测试版PDF共600物理页，已实际读完1—90页文字/公式/教学代码，4—90页逐页视觉检查；1—3页为封面目录文字。新增范围5—90页。分段笔记见language-base-pdf-segments.jsonl，累计台账更新language-batch32a.jsonl。

此PDF仍是partial，不计新增独立正文；累计唯一台账路径仍1557：909 full_text_read、377 duplicate、270 non_tutorial、1 partial。

能支撑本书的具体检查：移位输入/目标必须等长（该PDF页67少输入Z）；CrossEntropyLoss接logits；PAD loss mask与循环状态/attention mask各有职责；LSTM cell直通导数不是总梯度；QKV沿位置共享而非跨所有层共享。词向量手工例子与微型训练结果不能证明可靠语义。

图片仍有实际缺口：页5图1-1、页31图2-2在PDF为黑块，页88交叉attention图右侧截断。不能将这些算作原图已读。下一起点为物理页91；91—600未读，全文重复判定尚未做。已渲染到90。未执行上游教学代码、未训练、未修改网站、未发布。
