# 实验版本与许可

票夹示例、运行器和练习为本书原创。实验调用 Lean 4.29.1 和 Mistral 的 LeanstralSafeVerify 固定版本。原工具保留在各自仓库，本目录记录复核入口。

| 部件 | 固定来源 | 本实验使用的内容 |
| --- | --- | --- |
| Lean 4 | [v4.29.1 发布物](https://github.com/leanprover/lean4/releases/tag/v4.29.1) | 将源文件编译为 .olean，再运行 Lean 写成的检查器 |
| LeanstralSafeVerify | [源码与原许可](https://github.com/mistralai/LeanstralSafeVerify/tree/fb9c583eb0ea96426d94625f89b7842c9dc1c313) | Apache 2.0；使用 [Main.lean 原始文件](https://raw.githubusercontent.com/mistralai/LeanstralSafeVerify/fb9c583eb0ea96426d94625f89b7842c9dc1c313/Main.lean)，其 SHA-256 为 `9ede32477aacf1b533d14844517ddaa8ea65da45833b79fe70465ed9401b1761` |
| Leanstral 报告 | [固定 PDF](https://github.com/mistralai/LeanstralSafeVerify/blob/fb9c583eb0ea96426d94625f89b7842c9dc1c313/LeanstralReport.pdf) | 第 3–4 页区分单题证明或反驳、项目内补定理以及允许的公理 |
| FLTEval | [固定仓库](https://github.com/mistralai/FLTEval/tree/dceeaa723cf4bb75adbb6bd890acfd15b6e630bc) | 项目级任务还有原始提交、启动补丁、逐题 Lean 版本、测试声明与容器。这里的票夹例子没有复跑该评测 |

下载 Main.lean 时保存原始字节。运行器先核对摘要，防止把网页内容、经过编辑的检查器或不同修订混进同一次比较。
