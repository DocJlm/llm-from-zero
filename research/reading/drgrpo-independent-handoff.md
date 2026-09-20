# Dr. GRPO 独立审读交接

2026-09-20。支持 frozen Dr.GRPO 研究的主要推导和原结果；未发现需要重跑训练或数值程序的阻断性问题。进入教程前应补一处条件：原 notes 开场两条都错的回答，需要所在组还含答对回答，才能都得到相同负优势；如果它们就是全部两条，优势均为零。请在后续正文采纳，不修改历史冻结字节。

交付：

- `drgrpo-independent-review.md`：支持/限定意见、开场修正建议、原表疑点、Figure9 和当前 Oat 版本边界。
- `drgrpo-independent-derivation.md`：九个有序对的完整概率表、两种非零行、中间分数、一般 G 推导和表格手算。
- `drgrpo-independent-scope.md`：9 个完整原页另一页一段、4 个完整文本文件/3 个代码范围和元数据字段；不冒认全文论文二读。
- `drgrpo-independent-design.md`：如实说明已发生的阅读/手推，不追补伪事前设计；只为后续身份脚本限定范围。
- `research/drgrpo-independent-freeze.py` 与 `drgrpo-independent-freeze.json`：原 freeze 固定 SHA、71 项原文件身份和本批产品身份。

关键复核：真实梯度 `(1/4,−1/6)`；含自身均值 `(1/8,−1/12)`；LOO 恢复原值；逐回答均值 `(17/192,−19/288)`；随机 batch token 分母 `(13/180,−1/18)`；固定常数归一化 `(1/32,−1/48)`。与原保存结果逐项一致，未重新运行原 17 项程序。Table1/4、Figure2 的 7B 无模板显示值均值仍为 34.2，不能替作者把 38.2 修成某个未知“真实结果”。

冻结核验命令（仓库根目录）：

```powershell
.venv/Scripts/python.exe -B -X utf8 research/drgrpo-independent-freeze.py --verify
```

新脚本不会执行原 checker、上游代码、训练或采样。只核 SHA/大小并输出计数；创建 freeze 时拒绝覆盖。原包 15 产品、56 来源，共 71 项；本批 6 个产品。原文快照继续留在 `.references`，本代理没有操作 Git、docs 或 labs。新 freeze SHA 在最终消息报告，避免自引用。
