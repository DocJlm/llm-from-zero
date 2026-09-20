# Lab54 设计交接：待 root 审定后实施

2026-09-20，`/root/olmo_lab_review`。本批只有设计；没有创建 `labs/54-*`，没有写1003正文，没有模型前向、梯度、优化器、训练、heldout评分或生成。

入口：

- `sft-training-design-protocol.md`：完整协议、训练/评估/恢复合同、16类针对性验收与1003详纲/六题。
- `sft-training-design-data.json`：40条具体原创对话、20个知识组及固定24/8/8划分。
- `sft-training-design-config.json`：具体CPU float64、325词表、240步两支、种子/学习率/目标/生成/恢复设置。
- `sft-training-design-vocabulary.json`：原283行不动，USER/ASSISTANT/EOT三行，再加39个仅train新字符。
- `sft-training-design-inspection.json`：实际读取旧可信checkpoint的键/配置/形状与语料完整IDs、目标mask/数量。
- `sft-training-design-protocol-audit.json`：每一答案的prompt长度/cap/覆盖度，以及20个已读或部分检查文件的真实范围/SHA。
- `sft-training-design-freeze.json`：本批设计冻结，不表示已获实施验收。

## 实际完成的读取与计算

全文读 Lab28 decoder/README，Lab30 train.py 全556行、README/数据说明/24条旧笔记/词表/requirements，旧701/702全文和12道练习；1002修订稿全文364行，旧稿按共同正文去重并完整核两处差异，连同其root修订/独立审读记录。Lab30 verify只读1–84行，check_examples只看26个测试方法名及README介绍，没有重新跑这套旧测试。

`sft-training-design-data.py` 用 `torch.load(weights_only=True)` 检查本地固定step60权重（SHA `9cfc1e6f51795a71918c2497872f1869aacd9c8bf11d04907860c315b2b7429b`），确认44,608参数、283词表、无optimizer/sampler；只算新数据数组和目标数量，没有调用decoder。首次长度审核拒绝元组34token的候选，在任何SFT前改成准确的短表述；另外去除与train range边界同义的切片验证候选。当前具体数据落盘后不再改。

`sft-training-design-protocol-audit.py` 只做字符覆盖、prompt长度、预算与来源身份记录。所有参考回答+EOT都能放进各自窗口；不是实测回答质量。

## 建议 root 审定的具体选择

1. 固定复用 Lab30 step60，**新阶段fresh AdamW**；原位置表32行保持，新增词表42行得到47,296参数，旧logits/新softmax分母单独验证。
2. 两支 `full_sequence` / `assistant_only` 同起点、同24训练对话、同顺序、每支240步40遍。LR .001，batch4，single-thread CPU float64。每支有效输入曝光21,040，监督目标分别21,040/6,600，不能声称监督预算相同。
3. 两轮所有assistant内容及其EOT都评分；一次外部shift、仅右PAD、无packing；full长度>33整体报错，无自动截断、位置扩展或crop生成。
4. 公共assistant验证NLL在0/20/…/240选各自最早最低快照。两支都完结并冻结selected hash后，才对扩表step0和两份selected做一次新heldout对照。原Lab30所有旧文本仅为原训练域留存探针。
5. 测试45个助手目标含7个UNK，答案正文字符覆盖26/33；只有6/12答案可完整编码，所以原字符串EM词表上限50%。验证对应7/12、58.33%。原字符串EM、UNK规范化token EM、目标NLL、内容覆盖率、EOT/格式失败分别报告；不能把UNK替代算知识正确。
6. 每条prompt新增上限`min(12,33-P)`，所有参考answer+EOT都适配。第二轮评分使用gold previous assistant，明确不能推断自由双轮对话成功率。
7. 每支实际83步磁盘保存/新进程恢复157步，对照84和85（跨轮）以及240全状态；完整新checkpoint与best-only权重分开。只对两个新行方向做必要有限差分，不做全参数大量重复检查。

目前建议数据/配置已具体可审；其余正文中的训练曲线、best step、原文EM、生成质量和wall-clock全待实施。root若修改设计，应保留本v1冻结，再记录新的设计版本；不能改此文件后让旧SHA继续代表它。

## 复核命令

```powershell
.venv/Scripts/python.exe -B -X utf8 research/sft-training-design-data.py
.venv/Scripts/python.exe -B -X utf8 research/sft-training-design-protocol-audit.py
.venv/Scripts/python.exe -B -X utf8 research/sft-training-design-freeze.py --verify
```

前两个只重复设计阶段的数组/元数据检查，并拒绝覆盖不同现有设计产物。冻结脚本核研究产物与20个继承来源身份；若以后root更新1002等来源，旧设计身份仍保留，需按新的版本显式更新继承设计，而不是静默接受。
