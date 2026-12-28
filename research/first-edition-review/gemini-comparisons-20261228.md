# 三个运行结果里取谁的最大值

对照私有作者 `cc81915714554cfa33ad6fa3379e92afe20afe3e` 复读 1 篇带读、6 道自查题。上游仅复核以下段落、图表或代码，不增加外部通读记录。保留原始来源与许可，不上传快照。

[Gemini 3 带读](../../docs/zh-cn/papers/gemini-3.md)保留历史核对范围。回看[3.8 评测说明第 3 页](https://storage.googleapis.com/deepmind-media/gemini/gemini_3-8_flash_model_evaluation.pdf#page=3)，分别记录 OSWorld 2.0 的尝试数、部分分和 HLE-Verified 题数。另核 [HLE-Verified 原文](https://arxiv.org/html/2602.13964)的原样保留、修订、仍有疑问题数和 [3.7 报告第 37 页](https://storage.googleapis.com/deepmind-media/gemini/gemini_3-7_flash_fsf_report.pdf#page=37)对 74 项任务的 27% 与条件上界 47% 的表述。未执行报告中的风险任务。对本书构造的四题成绩，先按任务取最大再平均为 5/8，先按轮次算均值再取最大为 3/8。另对 689 道排除题穷举 690 种原来答对数，得到文中教学区间。

用[按需取包工具](lab_archive_20261228.py)核完整归档，只展开 Lab42 的 8 个成员。原包 22 项测试通过。执行实验后，与 reference-v3.json 对照，Python 版本为 3.13.7 与 3.12.10，原始文件散列不同。仅去掉 python 字段再比，输入校验、构造答案与成绩等其他字段相同。临时目录已释放。paper-links 与 search-markdown 共 8 项通过。

[检查程序](gemini-aggregate-20261228.py)与[复核值](gemini-aggregate-20261228.json)记录输入和原页散列。原文按 PDF 文件从首页计页。[正文与搜索检查](paper-render-lines-20261228.mjs)传入 `gemini-comparisons-20261228`，核对[新增小节](gemini-comparisons-20261228-probes.json)在两种渲染中都能定位，原有标题顺序不变，[页面记录](gemini-comparisons-20261228-render.json)保存两套散列。小规模算例不证明模型质量，未运行上游模型或公开部署。
