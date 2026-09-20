# 901/902与Lab41冻结交接

2026-09-20。作者完成本批制作并冻结；root接管集成/独立审读/图与网站验收。未运行共享build，未写docs、导航或配置，未改旧Lab28等冻结包。全部新增文件SHA见同目录 `architecture-scaling-delivery-sha.json`，不含该清单自身。

## 正文

| 草稿 | 正式目标 | ID/order |
| --- | --- | --- |
| `research/reading/architecture-scaling-drafts/architecture-budgets.md` | `docs/zh-cn/course/09-modern-architectures/architecture-budgets.md` | `course-architecture-budgets` / 901 |
| `research/reading/architecture-scaling-drafts/scaling-laws.md` | `docs/zh-cn/course/09-modern-architectures/scaling-laws.md` | `course-scaling-laws` / 902 |

编名：第九编 · 现代架构与规模规律。901先修606/703/806，902先修901/309/312/803；metadata已逐条检查ID与目标文件对应。每篇6题details完整解答，共12题作者已人工手算审读。正文独立Python块各3个，共6个。

901分开独立参数、矩阵使用量、前向/前反向主要矩阵FLOPs、6ND粗估、紧凑KV与条件权重/Adam大状态数组；非默认head_dim、GQA和绑权不混口径。902有具体函数手算、约束求导、单位/损失底/外推、三论文方法与分母、重复数据及小模型多token/推理生命周期条件。

## 研究完成范围

固定三篇原PDF合计116页全文、附录与全部实质图表真实读完：Kaplan v1 30页、Chinchilla v1 36页、Scaling Data-Constrained v5 50页。`architecture-scaling-reading.jsonl`保留逐范围记录及每篇最终完成记录；`architecture-scaling-*-primary.md`逐页笔记不冒充引用文献/外链也已读。

原PDF位于 `.references/architecture-scaling/{kaplan-v1,chinchilla-v1,data-constrained-v5}/source.pdf`，只做本地不提交快照；文件身份在 `architecture-scaling-source-manifest.json`。下载清单与通读台账分开。Data-Constrained提示附录ground-truth示例也全读，不误称模型生成。

## Lab41与正式输出

路径 `labs/41-architecture-scaling/`：`budgets.py`、`config.json`、`sources.json`、README、固定依赖、22组检查、独立保存校验器和正式运行。

正式输出 `labs/41-architecture-scaling/runs/2026-09-20-cpu-v1/` 内含 `report.json`、`surface.csv`、输入配置和来源说明。默认CLI不保存；可选新目录拒覆盖。CPU float64、小模型仅做实际形状/参数检查；默认工作负载100步是算术设定，没有训练100步。没有GPU/API/权重下载/新训练网格。

重点SHA：

- 901草稿：`054c9591e320c093dc7efba3555d3a3b6ff7d7401dd99f69a976a1b4f373e4f6`
- 902草稿：`dd8ae93c79795a574752a57bc72cf9730d7c9e93d61be17b02b26d33cce51496`
- `budgets.py`：`517e444816f0964ceeed7bcf8d848755464d21e534319030db4dad5c31bedc03`
- `config.json`：`8d7aca5ceb2797abb4c384876c3c6e7534c4e867749f399e3aad1582a8db49db`
- 正式 `report.json`：`8e7a72e2d81e287bc058d84a3ce6c789209d951271fb5b3665a0f54ade63fa36`

参数数684/750/828/768；默认前向主要矩阵26560 FLOPs；100步前反向粗算7968000，与独立参数6ND的6566400明确不同。BF16条件权重1368字节/KV448，不是当前float64进程实测内存。

预设函数 `E=1,A=4,B=8,alpha=beta=.5,x=N/1e6,y=D/1e6,C=6e16` 未事后调整。解析最优N50M/D200M，函数2.131370849898476；601点网格最优N50.119M。图可读取 `surface.csv`，须标明“预设函数”，不能标训练loss曲线。

## 可复验命令

在仓库根目录，以本项目已有Python环境运行：

```powershell
.venv/Scripts/python.exe -X utf8 labs/41-architecture-scaling/check_examples.py
.venv/Scripts/python.exe -X utf8 labs/41-architecture-scaling/verify_saved.py
.venv/Scripts/python.exe -X utf8 research/reading/architecture-scaling-verify-docs.py
node research/reading/architecture-scaling-math-check.mjs
```

以上默认不会覆盖正式输出。`check_examples`内部从外部临时cwd执行默认CLI、新目录保存与拒覆盖；文档验证器也从独立临时cwd执行每个Python块和完整Lab检查/保存校验。独立保存校验器不导入生产程序，重列参数矩阵、核CSV/预算、黄金分割找最优、几何闭式和论文选用算术。

实际结果：22组检查全部通过；4种参数配置与601函数点独立核验通过；6正文块输出符合手算；251项KaTeX解析通过。`architecture-scaling-validation.json`、`architecture-scaling-static-validation.json`、`architecture-scaling-author-review.md`保存范围。第一次正文验证器把代码注释误计一级标题，已修验证器后通过；该情况和数学结论无关。

## 剩余与边界

作者本批没有未决阻塞问题；root尚需独立技术/编辑审读、正式docs整合、移动端公式与表格/图/UI验收。没有自动把这两章算作整编完成。

原论文没有取得的外部源码、训练点和引用论文不在本轮全文范围。真实资源速度/峰值内存/语言能力没有测量；GPU结论只保留明确条件的算术。三论文的原始数据、tokenizer与评价不同，不拟合成一条跨语料统一曲线。README许可说明明确代码和小配置原创，没有复制上游代码/图/完整表。
