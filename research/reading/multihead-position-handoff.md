# 603/604与Lab27冻结交接

2026-09-19。本批先完成有界一手资料阅读，再完成两章原创正文与实际CPU算术。只写获分配的multihead-position研究/草稿/manifest/缓存及Lab27；未改601/602冻结内容、docs、共享环境或构建，未发布。当前冻结，交根代理全文审校与集成。

## 交付文件

| 草稿 | 实际ID/order | 目标路径 |
|---|---|---|
| research/reading/multihead-position-drafts/multi-head.md | course-multi-head-attention /603 | docs/zh-cn/course/06-transformer/multi-head.md |
| research/reading/multihead-position-drafts/positional-information.md | course-positional-information /604 | docs/zh-cn/course/06-transformer/positional-information.md |

正文分别6622、8157字符，每章6题、各6个details详解。603解释独立QKV投影、每头归一化、Concat/W_O、融合QKV与B/T/H/D形状、参数/分数表条件。604从置换条件进入位置表，补单位圆/弧度基础，再讲正弦公式、偏移关系、交叉项、原创相对bias与RoPE入口。复杂加角/点积展开已按行排公式，不假设读者先会RoPE或复数。

Lab27：`labs/27-multihead-position/{multihead_position.py,check_examples.py,README.md}`及实际报告`validation/default/report.json`。Python3.12.10、仅标准库、无上游代码执行/权重/训练/API。自包含，不导入Lab25文件。主程序固定手设数据、参数，所有正文定量例子出自该报告及对应独立闭式计算。

## 原文版本差异已处理

详细记录在 `research/reading/multihead-position-primary.md`；机器记录 `multihead-position-source-records.jsonl` 共12条，全部源文件整体保持partial状态：

- Attention **v7**：真实读取第3—6、8—9页文字及页图；其余未读，不把上批v1全文读过冒充v7全文。v7第5页明确Concat(heads)W^O及矩阵形状；第9页base d_ff2048与正文统一，解决v1表格1024冲突。固定文件SHA `bdfaa68d8984f0dc02beaca527b76f207d99b666d31d1da728ee0728182df697`。
- RoFormer **v1**：第1—5页文字+图1；§3.1/3.2已完整读，§3.3只开头。后续实验与附录未读，因此604只给旋转Q/K、相对角差入口，不引用性能或衰减保证。固定SHA `2987844c31e154ee10c2e59b64b0ba2f793447bc0c6eeeb2bf435141ed0b69db`。
- nanoGPT固定提交`3adf61e154c3fe3fca428ad6bc3818b27a3b8291`：第29—204行缓存原文已读。29—90为上批重复复核；新覆盖MLP4C/GELU、pre-norm block、wpe、forward与crop。SHA与原缓存一致。

留在研究记录、不放大到正文的疑点：v7表2En-Fr41.8但同页正文仍41.0；RoFormer v1有??/xxx占位和式16右端转置/下标问题。当前章节不依赖这些内容。头数与学习/正弦位置对照仅引用明确的En-De newstest2013开发集条件，不能当长上下文证据。

## 实际验证

26项CPU检查通过。包括头0/1独立闭式权重、输出投影和差公式、真实轴标记、融合与逐头不同稠密QKV的等价、交换头配套交换W_O行块、所有头因果性、条件置换、查表边界、正弦范数/加角/点积、交叉项反例、原创相对bias归一化。

两段正文Python代码独立运行，输出在`multihead-position-snippet-validation.json`。149处数学经过KaTeX与Vue编译，frontmatter、先修ID、相关ID、内部链接及无循环依赖检查通过；3份缓存SHA与报告的程序SHA匹配。记录在`multihead-position-validation.json`。

主要实际数值：

| 计算 | 结果 |
|---|---|
| 头0末行权重 | [0.4011120927,0.1977758146,0.4011120927] |
| 头1末行权重 | [0.1400292450,0.5759753452,0.2839954097] |
| 拼接再投影末输出 | [1.0822826754,1.6337219148,0.5221656953,-1.2381702855] |
| 无mask整体重排等变误差 | 0 |
| 因果整体重排等变反例最大差 | 0.4418528891（末行仍不变） |
| 固定学习位置槽、交换内容的末行首项 | 1.2800584901→1.4833947681 |
| sin/cos位置1偏移7与直接位置8差 | 1.1102230246251565e−16 |
| 纯位置点积共同平移 | 均1.5402523063 |
| 内容加位置点积共同平移 | 5.4017229578→1.9107555029 |
| 原创相对bias末权重/值 | [1/7,2/7,4/7]；170/7=24.2857142857 |

本子任务未执行全站build、搜索、浏览器/手机验收；请根代理集成后检查。数学局部编译通过不冒称手机排版已通过。

## 复验与冻结SHA

```bash
python -X utf8 labs/27-multihead-position/check_examples.py
python -X utf8 labs/27-multihead-position/multihead_position.py --out labs/27-multihead-position/runs/recheck
python -X utf8 research/reading/multihead-position-check-snippets.py
node research/reading/multihead-position-validate.mjs
```

后两条当前读取草稿路径；移动后需由根代理相应调整。验证器只读共享catalog入口，不写共享索引或构建产物。完整冻结清单为 `research/reading/multihead-position-freeze.json`。

- 603：`6511a4593e6ffb64539f3a60b45ad7f5334e4bcfd9ae529a2ca4bded61722c1a`
- 604：`4a3d1940fb35adfafbf32bb6bcb8e290389941ddb13205c49f39afbaa83e0d06`
- Lab27主程序：`6693f68aa9f699768585d9f5d6f6488924f861e6b995cf13bb34656255f485bb`
- Lab27检查：`bb28b569f17bec174cd3ad51300b13c3fbdd61dbf6d5d7cf5ecbd74c9e43c79f`

旧Datawhale未完成范围仍保留，不在此有界任务中冒记完成。整书goal状态由根代理维护。
