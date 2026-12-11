# 问答作业里的两个 null 能不能拿来评分

Datawhale 的《李宏毅机器学习》HW7 用 BERT 从段落中取出答案。已有[Notebook 阅读记录](foundations-006.jsonl)和[作业讲义阅读记录](foundations-007.jsonl)。本次重看 Notebook 的数据读取、字符转 token、窗口答案解码及保存 CSV 代码，对同一次提交的三份配套数据逐条做程序检查。三个文件均为数据，全文阅读计数增量为零。[固定作业目录](https://github.com/datawhalechina/leedl-tutorial/tree/42006a081f7bd9b977bd830cc6baa9c83b1dfa07/Homework/HW7_Bert) · [行级检查程序](leedl-qa-labels-20261210.py) · [结果与文件摘要](leedl-qa-labels-20261210.json)

| 拿到的东西 | 检查什么 | 能得出什么 |
| --- | --- | --- |
| 训练集 31,690 题、10,524 段 | 按题目的段落号取出原文，分别用 `p[start:end]` 和 `p[start:end + 1]` 比对标注答案。 | 包含终点时 31,690 题全部相符，排除终点时零题相符。其中 488 题只取一个字符。这里的偏移以 Python 字符串为单位，不能直接拿去切 UTF-8 字节或 token 序列。 |
| 测试集 4,957 题、1,586 段 | 核对题号、段落号，还有答案文本、起点、终点三个字段。 | 题号 0–3492 的三个字段全为 JSON `null`。题号 3493–4956 的三个字段全为字符串 `"null"`。测试题有原文，4,957 题都缺可评分的参考答案。 |
| 提交样例 4,957 行 | 将 CSV 的 ID 作为整数，核唯一性与两侧题号集合，再在每题对应的原段里查找其预测。 | 178 个预测为空。4,711 个非空预测原样出现在对应段落，68 个非空预测没有原样出现。找到一个子串只说明这串字出现过，无法证明它回答了那道题。 |

只判断 `answer_text is not None` 会把 1,464 个占位字符串算作“有答案”。反过来，把任何任务中的单词 `null` 一律删除也会误伤有效文本。本次判断依靠同一固定文件中**三个字段同时占位**，起点、终点都无法定位原文。Notebook 还会读取 `hw7_dev.json`。固定仓库这一路径下列有训练集与测试集，缺少该验证文件。本次没有计算验证集分数或运行模型。

Notebook 用 `char_to_token` 分别映射首尾字符，解码 token 时切到 `end_index + 1`。提交代码还会删除英文逗号。原训练答案中有 91 个含英文逗号，说明直接删标点可能改变答案。现有 CSV 中没有英文逗号，不能仅凭这个现象还原每一条预测的原始解码。52 个提交文本含 `[UNK]`，3 个含 `[SEP]`；这些是字符串检查，无法据此确定每次产生它们的原因。[固定 Notebook](https://github.com/datawhalechina/leedl-tutorial/blob/42006a081f7bd9b977bd830cc6baa9c83b1dfa07/Homework/HW7_Bert/HW07-Bert.ipynb)

上游仓库 LICENSE 写明 CC BY-NC-SA 4.0。此处只记录固定来源、聚合计数和原创检查程序；数据正文、模型权重与上游 Notebook 均未打包。本次没有另行认定数据原始权利人的授权范围。[该版本的许可文件](https://github.com/datawhalechina/leedl-tutorial/blob/42006a081f7bd9b977bd830cc6baa9c83b1dfa07/LICENSE) · [三份文件的检查范围](leedl-qa-labels-20261210.jsonl)

2026-12-12 从课程原件补回了有标注的验证集，包内训练与测试文件均对上上述固定版本。已逐题核验证据窗口及正确端点的解码结果。[原件、覆盖与解码](leedl-hw7-windows-20261212.md)
