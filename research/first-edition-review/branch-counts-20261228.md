# 一题、一项声明、一次调用和一条路径

本批逐页复读 943f0d9e7 的四篇带读和一页实验，含 18 个自查题。两份复核程序分别记录修订前的页面散列，检查范围如下。未训练模型、运行竞赛代理或重评官方证明。外部研究材料按下列范围回查，不增加 Datawhale 已读篇数。

## 从编译到题目完成

[票夹实验](../../docs/zh-cn/labs/proof-contract.md)对应[重放程序](ticket-replay-20261228.py)和[退出码与散列](ticket-replay-20261228.json)。从固定提交取发布包，校验清单、39 个成员、实验源码和历史记录。原工具目录第一次运行，十份样例编译阶段结束后，首组核验触发单次 180 秒上限。超时中止，未把它算作核验拒绝。第二次由同一 4.29.1 归档（SHA-256 为 `92634a6a8ee2139daf3778c87d03f3feda319bf6063ffc0e129e55a5d9efa393`）在临时位置展开运行所需文件，核对 lean.exe 相同，以首参数传入该路径。其余条件不变，未归因首次超时。两层临时目录均已退出并检查移除。

十份源码中九份编译成功。十组比较中九组调用核验器，三次接受、六次拒绝。另一次类型错误没有核验器退出码。两次反例检查共用同一个编译产物。新旧 result.json 和 20 份日志各自完全相同。证据限于这批固定样例和[检查器版本](https://github.com/mistralai/LeanstralSafeVerify/blob/fb9c583eb0ea96426d94625f89b7842c9dc1c313/Main.lean)。

[Leanstral](../../docs/zh-cn/papers/leanstral.md)回查[报告第 5–6 页](https://github.com/mistralai/LeanstralSafeVerify/blob/fb9c583eb0ea96426d94625f89b7842c9dc1c313/LeanstralReport.pdf)和两次发布文的原有口径差异。573 与 587 是两个边际计数。枚举相容的两列配对表得到 86 种，净增 14，新增可为 14 至 99。若保留旧成功记录，新增恰为 14。另以[固定样例](https://github.com/mistralai/FLTEval/tree/dceeaa723cf4bb75adbb6bd890acfd15b6e630bc)的题号连接题集、提交、结果。复查评分代码、空组与错误处理。247、2420、124 是按题状态分堆的待修复条目。未成功组四道题内存在重名，去重减少十项。聚合结果不足以报告声明通过率。

## 三个独立复算

[计算程序](branch-counts-20261228.py)和[输入、分支、计数及实验结果](branch-counts-20261228.json)含上面的样例汇总。原始快照保留在本地参考区，程序另核对两个上游包的文件身份。确认文件散列不表示逐文件通读。

- [NuminaMath](../../docs/zh-cn/papers/numina-aimo.md)复读[固定 Notebook](https://github.com/project-numina/aimo-progress-prize/blob/712e1abbcbcf870dccf4c6a3e7837e2967bd7d7f/kaggle-solution.ipynb)中参数、程序反馈尾部、剪枝、票值函数和主循环。运行正文配对计数和已检查的第 18 单元两个纯函数，含八组票例。静态推导 192 个生成轮次和最多 144 次反馈调用，未执行 Notebook 的安装、模型或候选程序。
- [Magistral](../../docs/zh-cn/papers/magistral.md)复查[v1](https://arxiv.org/pdf/2506.10910v1)的损失分母、序列标准化和裁剪段。在校验后的工序卡下载包中执行四条读者命令，十项测试通过，重建 1024 个世界、2048 个提示、24576 个候选、8192 组，八份产物各自逐字节一致。由裁剪项独立重加 15 条贡献，复现完整目标和错误等权结果。小批宽度及比值循环来自教材。
- [MaxProof](../../docs/zh-cn/papers/maxproof.md)回查[v1 表 2、表 3 和 USAMO 第二题候选](https://arxiv.org/pdf/2606.13473v1)。逐步枚举固定五项反例，记录每次选中对的左端位置（从 1 起）和分数概率。八条完整路径四胜，逐步均匀抽签胜率 2/3。区分边际误判率和联合概率，独立是相乘的充分条件。未假定报告实际采用某种随机抽签。

证据只覆盖这些问题。网页检索、折叠、键盘和窄屏显示另验。
