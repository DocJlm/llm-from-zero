# 本批采用范围

本批把已有实际阅读与Lab162完整运行接入正式页面，新增论文、Datawhale和上游代码通读信用均为0。原始资料版本与校验值沿用对应manifest，`.references`继续不提交；check-preservation.py重新核632份来源。check-adoption.py把正文的规则、资源及手算数字对回既有产物，结果另存。

| 正文范围 | 采用证据 | 限制与保留 |
| --- | --- | --- |
| 家族页2–5节的版本/披露 | mistral-general-primary-v1/version-matrix.json、text-observations.json；adopted-v1固定卡片与许可 | API、治理和权重状态分开；Large2407配置门禁、Large4空集合不补未知 |
| 家族页6–8节参数/缓存 | adopted-v1/parameter-accounting.json、cpu-checks-v1.json | 几何计数与meta块范围；不写成峰值显存或完整模型实测 |
| 家族页9–10节档位/draft | adopted模板范围及backends-v1/interpretation.md、cpu-checks-v1.json、protocol-checks-v1.json | 完整tokenizer/后端服务/权重均未加载；参数名不保证模板编码 |
| 两页评测段落 | primary原图观察与adopted-v1/figure-observations.json | k chars、pass@1/n=6、缺失权重和刻度问题保留；动态演示不计已看 |
| 带读2–5节专家/MLA | adopted源码记录与教学设计 | 原创128宽网络算例不是Small4训练参数；组top2和共享相加按实际采用路径 |
| 带读6–10节旋转/视觉/EAGLE | backends-v1实际有限函数检查 | Small4 score系数差不推出预训练输出不等价；图像round/floor是局部边界 |
| 实验页A语料与规则 | Lab162完整metrics、reference-check、package-check、controls-check | 32768案例的真实规则行为；不计神经网络成绩，不把独立逻辑当新增子代理审阅 |
| 实验页B/C/D | labs/162-revision-ledger/DESIGN.md | 完整训练设计，入口未实现；无GPU费用、虚构日志和预测速度曲线 |
| 两个教学交互 | 新mistral-general.mjs与tests/mistral-general.test.mjs | 台账三修订小例与完整语料四修订明确区分；资源控件只算逻辑KV |

全局旧hydration原因、性能门、剩余模型分支/17方向/Datawhale逐篇阅读和最终公开验收仍独立存在。本批生产页面检查不能替代整书最终验收。
