# systems 第二批交接（2026-09-19）

第二批真实读取20篇独立正文，另读1份R1项目更正说明和9份配套代码/配置；记录共30条，均在 systems-batch02.jsonl。累计47份全文记录，其中35篇完整独立正文、2份上游未完成草稿、10份项目说明/配套文件。已下载2592份文件逐个SHA256复核通过；未读队列2931条。没有执行上游代码，没有进行GPU测量，没有查看图片像素；这些限制仍然保留。

## 本批范围

- unlock-deepseek：MCTS+LLM、MoE简介；Datawhale-R1更正README、普通/Unsloth训练脚本、两份训练YAML、ZeRO3配置、下载脚本、两个启动脚本、依赖清单。
- hello-gpu：第2–13章和环境安装附录A；包括所有正文公式、内嵌代码、表格、练习。独立HIP/Python文件仍单列未读。
- zero-to-sglang：中文part1第1–5章全文。part2尚有请求旅程正文与配套代码说明，其他多个章节为已检查占位。

## 对课程制作最有用的发现

hello-gpu的实验部分明确说明计时边界、输入、参考精度、独立进程范围与未支持的计数器；记录了Softmax/Attention的LDS读者屏障修正、修复前后证据隔离，以及float4、grouped matmul、online attention的负结果。可学习其从手算到源码、再到证据强度的递进，但不可搬用其硬件数值充当本项目实测。

SGLang入门中需重算/限定：多请求attention计算不能把总token数直接平方；20:1不是所有训练必需比例；Roofline是性能上界而非保证达到峰值；GB/GiB混用；输出token数与已经写入cache的token数存在末token未再次前向的差一问题；PCIe80GB A100与完整GA100启用资源口径需核查官方规格。

R1脚本已删除思考长度奖励，但Instruct下载/配置仍与README推荐base冲突；算式验证器字符白名单仍可接受幂和整除等未授权运算，建议原创实验使用受限AST与数值规模限制。普通版本resume忽略显式路径，Unsloth版恢复注释掉；split未显式seed，eval策略未设置；Unsloth建议TRL0.15与依赖0.14不一致。均为静态阅读观察，未声称已运行验证。

## 固定出处及未完成范围

仓库commit和每个文件路径见manifest与JSONL；读者引用应使用`https://github.com/<repository>/blob/<commit>/<path>`。上游网页README的两篇R1教程仍待全文获取：

- https://mp.weixin.qq.com/s/Z7P61IV3n4XYeC0Et_fvwg
- https://mp.weixin.qq.com/s/0Q369GFqA_VguWeiL0MwDg

hello-gpu独立实现、shell、evidence应以当前固定commit `9abf09618682c9c65ad5dfe288ceb9fa06a8e315` 的 `code/part2-kernels/chapter8` 至 `chapter13` 目录逐文件获取/读取；正文有历史commit `ef1722a6743bc0a9d6528d1fa938ad64976f0c05` 时须保持历史身份，不与同步修正混用。已有PDF/Office缺口继续见 systems-inventory.json 与队列，不扩展无关历史仓库。

第三批按父任务安排继续40篇全文，先完成SGLang请求旅程，再RAG与Agents正文；不会把目录/占位/翻译重复当独立文章数。
