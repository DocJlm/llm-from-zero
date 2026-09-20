# RAG 综述的两个一手核对

访问日期：2026-09-19。只覆盖以下实际范围，不代表相关论文和配套代码均已读。

1. [Lewis 等，RAG](https://arxiv.org/abs/2005.11401)：阅读摘要与提交历史。首次提交 2020-05-22，NeurIPS 2020 接收；2021 是修订日期，不能写成 RAG 在 2021 年正式提出。摘要区分固定检索片段与逐 token 可变片段两种建模，不能将原论文简单等同于今天的任意提示词拼接。PDF、附录、实验图和代码尚未在这次核查阅读。

2. [Jina，Late Chunking](https://jina.ai/news/late-chunking-in-long-context-embedding-models/)：完整阅读可解析文章正文与数表（网页行 39–129），没有查看图片、Colab、GitHub、Part II 或论文。其 BEIR 表使用 v2-small-en，约 256 token 分块，指标是 nDCG@10，不是准确率。Quora 两种切分持平；NFCorpus 的不切分结果高于 late chunking。原文没有提供“耗时只增 10–20%”的实验。本教程需将前向上下文化与之后分块池化分开解释，不能把有限数据集结果推广成理论保证；分开编码也不意味着文本样本统计独立同分布。
