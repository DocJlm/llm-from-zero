# DAPT / TAPT 一手研究交接

2026-09-20，`/root/olmo_lab_review` 完成。供 1001 的训练阶段区分、1010 的领域适配与保留能力内容使用。**研究完成，不代表课程正文、实验或全书已验收。** 未改 docs、labs、旧来源/冻结包，未提交或部署。

## 完成范围

- 选定 ACL 2020 正式论文《Don't Stop Pretraining: Adapt Language Models to Domains and Tasks》，全文 19 页，含全部附录与参考文献。逐页 TXT 实际阅读，13 页整页 PNG 复核所有 3 图、21 表；书目列出的其他论文不计为本次已读。
- 主官方仓库 `266269faca8645482eef2e710d916607ea2c71d2` 选定 22 文件；TPU 官方仓库 `10e8f262b9a28d3bef51a103ce6f7003e8bc19a9` 选定 6 文件，合计 4,109 行完整阅读。只读所选文件，不称两个仓库及依赖全部通读。
- 原创标准库算术与玩具例 21 项断言通过。内容是表格差值/比例、名义预算、MLM 同位置标签/NLL、余弦归一化/共享邻居/Jaccard 分母、可选抽样边界；没有训练、实际模型质量、速度、显存或费用测量。
- PDF、每页 TXT/PNG、所选源码与两个 tree 身份均验证 SHA；源码另核 Git blob SHA1。

## 文件入口

- `research/reading/domain-adaptation-primary-notes.md`：供写作使用的核心技术解释、数字/页面证据、1001/1010 设计边界。
- `research/reading/domain-adaptation-primary-ledger.md`：19 页逐页观察。
- `research/reading/domain-adaptation-primary-source-ledger.md`：28 文件实际行范围、SHA、具体观察。
- `research/reading/domain-adaptation-primary-source-reading.md`：GPU/TPU、MLM、分类指标、选择流程的固定源码解释与复用边界。
- `research/reading/domain-adaptation-primary-arithmetic.json` 及 `research/domain-adaptation-primary-arithmetic.py`：真实算术结果与可重跑脚本。
- `research/manifests/domain-adaptation-primary-reading.json`：实际阅读状态；三个 acquisition 清单保留获取时历史状态。
- `research/reading/domain-adaptation-primary-freeze.json`：本批最终产物及上游身份；可用 `research/domain-adaptation-primary-freeze.py --verify` 再验。

## 请作者优先采纳的边界

1. 历史实证是 RoBERTa **MLM 编码器 + 末端监督分类**。TAPT 只用目标 train 去标签文本；现代 causal LM/对话 SFT 的效果与配置不能由本篇代证。
2. 组合 DAPT→TAPT 并非每项最好；Hyperpartisan 均值低于仅 TAPT，AGNews 单独 DAPT 与基线相同。5 seeds 的 SD 不是显著性检验，Hyperpartisan 原作者还舍弃重采退化 seeds。
3. RCT-500 的“95%”是 `83.4/87.8` 的 F1 比值，约 .3% 只指标签份额，仍有大无标签池与已有底座。
4. 表 9 `47 GB / 80 KB = 587500`（十进制），不是正文所写 5.8M；62.5 是四舍五入步数之比，本次没有独立测速。DAPT/TAPT 的 doc、sentence、sequence、token 不可混用；表 9 的 DAPT+TAPT 12.6K 与单项相加 12.7K 差异保留未知。
5. 表 12 提供固定域样本间的 MLM loss 取舍：四个 DAPT 的 PT 代理 loss 都升，但没有测聊天、工具或现代通用能力。TAPT→DAPT 可能遗忘是作者推测，未实际比较此顺序。
6. 数据选择找的是**下一轮继续训练的文本**，不是运行时 RAG；去重后的唯一数据量不等于 queries×k；相同 epochs 下扩大池也增加更新，不能称完全匹配预算。

## 版本与资源身份

论文官方入口 <https://aclanthology.org/2020.acl-main.740/>，DOI `10.18653/v1/2020.acl-main.740`。固定 PDF SHA256：

`0b6eefb84456ba7ee0b5280ca8bf11be431dd6dc40329bb95fb419a153da214d`

arXiv `2004.10964v3` 的 PDF 首次 HTTP 406 后转 ACL 正式版，不宣称字节或内容与 v3 相同。论文表 13 的 `allenai/tpu_pretrain` 下划线地址可达，附录脚注连字符地址不可达，已记录。未下载权重或训练语料；内部 S2ORC 全集不能因代码公开而当作完整可公开复现数据。

## 检查命令与实际结果

在工作区运行：

```powershell
.venv/Scripts/python.exe -B -X utf8 research/domain-adaptation-primary-arithmetic.py
.venv/Scripts/python.exe -B -X utf8 research/domain-adaptation-primary-record.py
.venv/Scripts/python.exe -B -X utf8 research/domain-adaptation-primary-freeze.py --verify
```

算术首次创建报告，21 项断言通过；再跑须报告 `verified_existing_identical`，不覆盖不同内容。reading 脚本核验 PDF/页面和 28 文本身份与行数，产出 19 文本页/13 视觉页/4,109 源码行记录。freeze 构建后立即实际执行 `--verify` 检查研究产物和所有保存来源身份；SHA 在最终交接消息另报，避免清单自引用。

当前不需要再抓取或重读全仓库。没有原作者完整训练日志/命令、原始数据逐行 hash、全部许可清单或现代 causal 适配效果；这些未知已写入笔记。未来 Lab54 如设计 CPU SFT，须另立目标/配置/检查，本批没有开始该实验。
