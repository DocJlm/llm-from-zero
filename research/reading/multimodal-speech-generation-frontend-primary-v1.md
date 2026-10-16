# 1610/D：中文前端、资产身份与不裁剪分块

2026-10-16，接续8c633c3c私有备份。范围为本书已采用Kokoro/Misaki前端，不扩大为完整产品审计。

## 实际获取与阅读

90577d启动文字/元数据下载session90564，26329e收终态成功，不重启。777da0另取spaCy官方仓库HEAD、固定compatibility/model meta和release元数据，均成功。新缓存22文件在.references/multimodal-speech-generation/frontend-primary-v1，不提交。只新增文字词典/源码与JSON，没有前端模型、语音模型、包wheel或设备执行。

5个新文件全文文字：ZHFrontend、MToken、zh_normalization/README、text_normalization.py（1e661f）以及ToneSandhi385行（0a895d的1—110和915268的111—385，先前整段输出截断不单独算完整）。Misaki根LICENSE在85d410复读全文，574bbc确认与既有Kokoro根Apache文件字节相同，作为1份重复映射而非新增唯一全文。

两个英语词典仅核字节/Git blob并解析结构，us_gold90201项（89411字符串/790字典）、us_silver93361字符串项；915268是结构统计，不能标逐词读完。12个官方元数据JSON只读取所需字段/资产列表，不标全文。777da0输出因大段license/模型性能字典发生截断，0a895d补看采用字段；未据截断内容声称完整许可或模型评测阅读。没有新增论文或Datawhale通读。

## 采用观察

- 中文路径是cn2an.transform→标点映射→中英正则→ZHFrontend/en_callable。ZHFrontend词边界为斜线，MToken的时间字段是可选值，不构成真实对齐。外层ZHG2P仍返回音素串及None，不能猜每块文字偏移。
- ToneSandhi的分词合并与轻声/一不/三声规则依赖词上下文。应先得到完整、限定文本段的音素结果，再切既有音素边界，不按任意字数重跑前端。
- zh_normalization的全面数字替换模块没有进入当前所选调用图；存在README能力列表不等实际支持。它导入的其他规范化辅助文件未读，也不因同目录扩读无关路径。
- en.G2P构造会下载缺失spaCy模型，fallback假值会启用BART；计划用已装小模型与显式EspeakFallback，缺项失败。当前只给桥接约束，尚未运行阻网或加载测试。
- spaCy候选3.8.16与模型3.8.0的声明兼容范围相符；模型wheel12806118B/SHA来自固定meta.checksum_whl，release digest为空。espeakng-loader Windows wheel9437292B/SHA来源PyPI。仅资产候选，依赖闭包和包内二进制身份/许可仍待。
- 固定KModel按单码点词表查找/过滤并前后加ID0，KPipeline原始字符串分支拒绝>510，而MToken路径有截断。859a5e定点复核既读源码，不增加全文数。分块完整性不能代替原文/G2P覆盖或听感。

## 原创产物与证据

FRONTEND_PLAN_SPEC_V1.md和frontend-plan-inputs-v1.json在75e95e冻结，actual_results仍null。原创frontend_plan.py108行、probe152行在334e14全文检查/编译；fefde0首次18/18、19个ValueError拒绝通过，Python3.13.7标准库。结果保存全部计划、原件副本与报告。574bbc另核三个CLI保护，没有重跑主材料、改写结果或动A1/A2/B/C。

frontend-assets-v1.json及FRONTEND_ASSETS_V1.md给固定候选资产、真实桥接顺序与未完成项。完整D、实际前端桥接、Qwen训练适配、双工资源、第9节/答案/正式1610集成仍待；不把这一前置检查叫模型实验成功。逐文件范围与SHA见同名JSONL及manifest。
