# 从两张词性考卷读到一次真实参数更新

第十四编的[观察与干预](../../docs/zh-cn/course/14-evaluation-reliability/observing-and-intervening.md)已接入[词性探针带读](../../docs/zh-cn/papers/probe-controls.md#two-probes)。对照作者表 1 的同组条件，线性探针换成一层 MLP，真实词性准确率从 97.2% 升到 97.3%，控制任务从 71.2% 升到 92.8%。两者之差从 26.0 缩到 4.5 个百分点。表 2 的比较固定探针再换表示层。读者另可在 UD English Web Treebank 上运行一张只用训练集建立的查词表，开发集的 25,147 个词位中有 2,088 个词位的词形在训练中没出现过。这个实验使用作者的词形标签生成方法，直接复算查表预测，不训练 ELMo 或论文探针。[原文、作者实现与语料范围](../reading/probe-controls-20261211.md)

第十二编的[数据并行](../../docs/zh-cn/course/12-training-systems/data-parallel-training.md)已接入[432 字节权重的一次更新](../../docs/zh-cn/resources/memory-ledger.md#one-update-storage)。三种执行方式各比较两套掩码、两种优化器。CPU 单进程、CPU 双进程和单 GPU 各次得到的 54 个梯度及更新后的 54 个参数都对回固定全批参考。AdamW 的两份矩合计 864 B，三个步数计数各占 4 B；单 GPU 实跑中前者在显存、后者在主存。两卡 NCCL 保留同输入的运行设计。在本次仅一张可见卡的环境，请求两卡时程序明确退出，没有写出两卡测量。[12 次独立启动与设备边界](update-memory-measured.json) · [每一行数字的解释](update-memory-measured.md)

Datawhale 的固定 Notebook 已另核[四幅张量与存储图](../reading/algo-tensor-ledgers-20261211.md)和[三幅性能与分片图](../reading/algo-profile-ledgers-20261211.md)。这些是原有文字通读记录的图像与代码补充。后者的规模反例显示，1,728 字节如先换算 MiB 并舍入两位，再求占比会触发除零。

当前 537 个目录页包含 180 个课程、98 个模型专题、142 个原文带读、109 个实验、1 份资源指南和 7 个导航页。从课程出发的正文、先修和相关阅读可以到全部 530 篇文章。142 张带读卡及每篇文章所放原文链接均已核对，其中 119 篇有相同地址，23 篇链接同一论文版本的另一个入口。新增 ACL 原文实际取得 HTML 标题；139 个原有原文地址和 394 个模型来源沿用已核响应，再对回本版页面。[阅读路径](probe-storage-routes.json) · [来源证据的复用范围](probe-storage-sources.json) · [新取得的原文响应](probe-storage-new-original.json)

两套构建绑定到相同的教材及实验 Git 对象。618 项测试全部通过，普通站的 554 条查询已对比按需加载和完整索引，五条新查询各自排名第一。267 个页面给出 161 个不同的站内 ZIP，已从本地普通站实际取得，包内 721 条相对文件引用均可定位。Pages 本地预演生成 753,539,832 字节的网页目录及 29 个附件候选，分包保留在本地。两次构建均有大分块提示。[构建](probe-storage-build.json) · [测试](probe-storage-test.json) · [普通站搜索](probe-storage-index.json) · [普通站下载](../reader-archive-audit-v1/production-downloads.json) · [分包目录与散列](probe-storage-stage.json)
