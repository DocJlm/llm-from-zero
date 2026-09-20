# Lab54 与 1003 根审

2026-09-20。作者 freeze `22ab89d95fb5b7dbab9d83b9a2caa66d9e1abe0cb20c5791e44cb3c0ee82e6e5`，候选正文 `a462167d356a6ab36fce9b3d2576c0ab520127f3d5ff57a1182f448e4127329d`。

root 全文阅读 protocol.py、train.py、reports.py、checks.py、verify_saved.py、README、数据设计、完整 1003 作者稿（含两段 Python 与六题解答）、实施/交接记录及 lineage 修复脚本。先读修复前 reports/verify，再完整读本次最终差异；原始大 inspection.json 只读部分，不标成全读。

`sft-root-saved-audit.py` 不导入作者训练、报告或验证助手，也不重新评分模型。它从原始消息重建 180 条 prompt/参考目标，核对长度上限、停止原因、forward 长度、原始解码、非法标记、字符串与 token 匹配、gold-history 条件。独立聚合内容与 EOT、覆盖度及困惑度；另以 weights_only=True 读取两支 83/84/85/240 的 16 份 checkpoint，用自编递归比较核对全部 8 对模型、Adam、采样器、随机状态、best 和历史，全部相等。记录在 `sft-root-saved-audit.json`。

独立核查 v1/v2 的 180 条生成及所有指标完全相同；三份模型所有 tensor 和非 lineage 字段不变，assistant 的来源标签修正，原 v1 selection 与报告哈希在 v2 历史中保留。实际发生过同固定模型的 v2 重算，没有称作首轮盲测，也没有把元数据修复隐去。root 未为此重复训练或更换模型。

教学审查重点：旧权重开始新 SFT 不等于恢复旧 Adam；扩词表改变完整 softmax 分母；全序列与助手目标预算不同；PAD 输入位置、忽略的 logit 位置和输出 PAD 类别不混淆；验证最优时刻与训练最后一步分开；full 的总 NLL 优势主要来自 EOT，而非答案正文；全部 12 条×两分支坏输出保留；UNK 覆盖上限与 EM 分开；第二轮用参考前文；旧域探针不冒充全能力遗忘评价。

现有作者 13 组协议检查、两个新矩阵行方向差分与 816/4696 目标核查均有实际报告。根审不重复这些已完成运行，不把继承 Lab30 函数式前向称为新独立 Transformer。集成时以 `integrate-small-sft.py` 实核 96 产物与 31 继承文件，再复制作者稿，网站适配只修改正式副本。网站构建与浏览器验收另记，整书目标仍未完成。
