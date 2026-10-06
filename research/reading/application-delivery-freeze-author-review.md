# Lab96输入v1冻结前作者复核

2026-10-06，root。起始857ce88已在c79f18核HEAD/origin且工作区干净；上一Goal轮为有提交的实际进展。本文是作者检查，不是独立复核或应用验收。

## 本轮补齐的设计

NETWORK定义一次连接/一次POST、父持久化意图后grant_send、受控Popen身份、有限stdout/stderr/帧、总期限与不确定结果；CLI列正常新问题/导入/配置/保存/历史接口；PACKAGE给sdist→wheel、包内资源、脱离源码安装及两视口真实交互要求；MODEL-DESIGN及JSON给CPU/单GPU/多GPU完整副本实验和判读。

六组输入最终为core29、network38、worker12、state12、frontend21、product8，共120项。网络回包的token IDs、usage、created=0和文本均为作者协议替身值，不是分词或模型测量。N35保留真实1MiB+1字节的原始构造体与SHA，并要求按合同保留1MiB前缀；其.bin按二进制展示，不改字节来绕过检查。

模型设计有四profile×八问题=32个计划组合，其中24次计划生成、8个无资料/范围控制；实际执行0。CPU HF环境与vLLM环境分开；不从同名模型、目录、wheel名称或缺失Requires-Dist推导已能加载。实际setup、权重复核、模型质量/速度和硬件均未执行。

## 作者发现并闭合的边界

- 原AttemptView缺少原体入口且事件可能无界：新增有限原件元数据、按artifact_id选一个原件、128事件分页；撤权时原件/内容一起遮盖。C29核artifact所属attempt，不能拼另一尝试的原件。
- 取消/重算URL和body可带重复ID：要求相等，F21固定冲突输入。取消回执只表示请求已接受，实际停止与远端状态另看。
- GET不能被笼统的POST JSON/CL规则误拒；80端口Host/Origin规范化明确，重复头、TE、body限额和未读body后的关闭有独立输入。
- 不承诺跨平台创建“私密连接文件”：令牌只在本次本地启动说明/内存中，报告遮盖，不存URL/日志/资料/模型输入；重启换令牌。
- 原体meta保留头列表/完整性、未知类型可null；不把重复头折叠掉，不为doctor缺manifest编造hash。头上限与worker帧上限对齐。
- config model为可信CLI操作，完整配置历史按hash保存；status给配置CAS身份，app_port默认值与实际frontend_binding分别说明。
- state案例补了实际步骤名、stub profile配置和恢复查询。坏历史原件/包在指定attempt读取时报告完整性错误，不假称启动必须扫描整个数据库。
- 固定响应重放、普通新问题、模型生成不混模式。默认extract/不装模型服务；case语义答案不传给模型。准备脚本不能在input-freeze存在后覆盖输入。

## 采用来源和查询限制

f05552全文读取新Python3.13 http.client正文582行；8faca8读取本地3.13.7源码四个完整方法，尤其read1提前EOF不一定抛IncompleteRead，应用要独立核CL。不是全部HTTP实现审计。[原文](https://docs.python.org/3.13/library/http.client.html)。

23747c只核官方cu128索引两个torch2.9.1 wheel链接/SHA，没有下载/安装；previous-versions网页find没有取得有效2.9.1段落，不算阅读证据。b7875f全文回读已有进程/启动器笔记，9bf51b限定核旧vLLM元数据和startup段落；旧探针不重跑。fef09e一般化元数据遍历遇None path，已定点读取纠正，不把截断输出算全文。范围/身份在system-source-ledger.json。

## 实际验证

最终ab2166的core-input-validation-v4：60定义、36带kind根分支、8包内数据、84步请求形状（含2个故意不合法）、26动态引用通过。6fc0e7的system-input-validation-v4：六组120文件索引/原件一致性、67实体blob、worker/状态/前台输入和32模型组合检查通过；status/doctor/分页的作者形状控制通过。

前面的core/system检查报告保留，反映当时输入版本；最后新增C29/F21等后只复查受变化影响的输入。所有报告仍明确：cases_executed=0、sockets=0、worker/SQLite/model/browser/build=0。静态通过不能支持“模型接通”“保存恢复正确”或“网页可用”。

## 冻结允许做什么

input-freeze.json锁定规范文档、Schema、资料、全部案例原件/期望、模型设计与输入来源。README、SOURCES及后续IMPLEMENTATION等进展/实际来源说明可继续维护；新增运行模块、前端、打包文件、测试和结果不受输入锁限制。输入问题需另建v2并说明原因，保留v1，禁止按输出回填预期。

这次是作者/静态检查后的**输入身份冻结**。独立复核继续待办，没有被本记录替代；可在已授权范围进入实现，正式章/实验及整书的最终验收仍需相应复核和实际证据。此决定不缩小完整助手/17方向/模型专题/带读/逐篇阅读/公开站点目标。

下一步直接实现独立安装包与真实运行层，先走新问题检索、摘录、保存/重开，再接有界网络/受限网页并执行冻结案例；不再把准备材料当交付终点。网站224+7尚无1514正文，本批不构建/部署。
