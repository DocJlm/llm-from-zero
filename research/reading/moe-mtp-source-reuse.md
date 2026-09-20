# 907/908 资料复用与复核身份

2026-09-20，`/root/read_foundations`。完整通读状态分别在两篇原文的逐页记录，本文只说明本次复用与复核，不能额外增加论文通读计数。

## 已有材料

- `research/curriculum-modern-architectures.md`：本轮实际读 907/908 的教学、验证与来源要求；其余部分只用既定上下文，不新报全文。
- `research/reading/deepseek-v3-primary.md`：回读 MoE/MTP 对应段落（原文件约41–60行），结合本代理此前独立审查记录。256路由/8激活/+1共享、sigmoid门权与偏置只用于选择、序列辅助项、D=1、固定T分母均沿用原证据范围。没有把本次笔记回读当 PDF 重读。
- `research/reading/qwen3-primary.md`：完整回读 root 的协作笔记，理解128专家/8激活/无共享的首发设置；配置与tokenizer曾有本代理固定小文件核查。本轮没有新增Qwen3原文通读。
- `research/reading/mimo-7b-primary.md`：完整回读 root 的协作笔记，结合本代理此前三篇稿独立核查。新增MTP head基于同一base表示的并列结构与逐深度递归不同；HF普通forward没有调用MTP不能用来推断官方训练链路。未声称新读MiMo-v2全文。

## 新资料完整阅读者

Switch v3：本代理实际读40页全正文、附录A–F、参考文献；查看全部图表所在22页。来源hash清单 `moe-mtp-switch-v3.json`，实际ledger `moe-mtp-switch-reading.jsonl`。其中2条代码记录为partial，不能加到全文页数。

MTP v1：协作代理 `/root/read_foundations/review_lab48` 实际读29页全文并查看29页原图，台账 `moe-mtp-mtp-v1-pages.md`。本代理完整阅读其逐页台账与synthesis后，另亲自读取 `.references/modern-architectures/moe-mtp/mtp-v1/page-02.txt`、`page-03.txt`、`page-25.txt`、`page-28.txt` 的全文及4张PNG，核对主结构/损失、顺序反传、相对互信息证明与表S13。未把这4页复核记成本代理独立全读29页。

MTP的JSONL是把协作阅读者已经落盘的29条逐页观察转换成统一字段，保留实际reader，并注明记录整理者；脚本没有通过提取摘要生成阅读结论。公开README/目录两条另记partial。没有读取gated模型实现、训练目标代码或推测cache代码，也没有绕过授权获取镜像。

## 直接复核四页后保留的结论

1. p2公式写求和，原文实际结构为共享trunk、并列transformer层head、共享unembedding。未来head都基于相同前缀；正文的概率分解示意不应另解释成要采样的随机latent模块。
2. p3图2明确 `d=z.detach()`、`d.requires_grad=True`、逐head反传、`z.backward(d.grad)`；共享输出参数需跨head累积。等参数对照削减trunk层，不是任意基线上免费加层。
3. p25相对互信息可为负，定义使用同一联合q的边缘/条件。证明有一处 `qY|y` 按上一行应为 `qX|y`；本书推导采用一致符号并标原文位置，不将其变成整章勘误。
4. p28字节模型明确复制unembedding，与默认结构不同；batch单位为2^20 token，7B 200B实际表值209.7B。表中的“decoupled L2 weight decay”不能回写成Adam中普通L2等价。

## 当前真正运行的内容

`research/moe-mtp-source-probe.py` 只用Python标准库Fraction计算Switch辅助项反例与容量slot计数。两项真实结果已保存在 `moe-mtp-source-probe.json`，没有模型训练、论文代码运行、GPU测量或推理API调用。

本轮未读的模型训练源码和被引论文不会通过“相关工作已看”转成全文完成。Lab49机制检查在设计审批后另建，不能把这份资料研究的完成状态当实验完成。
