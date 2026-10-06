# Lab96输入合同补充v3：完整摘录与worker起始帧

2026-10-06。本文只修正两个已经实际触发的容量不一致。原input-freeze.json及147文件保持原字节；N29的作者时限修订仍单独按input-amendment-v2.json采用。新文件身份由input-amendment-v3.json记录。不是完整应用或独立审阅验收。

## 候选原体按来源区分

原Limits.candidate_bytes=16384继续约束模型生成与作者固定响应重放。模型输出不因为本补充扩大权限、主张数或候选字节预算。

extract完全由程序从已发材料逐字构造，claim.text和citation.quote各保存一次同一段原文。六段600码点CJK材料在B01实际产生21854字节的候选；B02含合法转义控制字符，消息预算只保留五段时，候选仍有35920字节。二者此前均在parse层被body_too_large拒绝；不能靠少摘几段或删掉原文来迎合模型候选的16 KiB上限。

新包内runtime-extension-limits.json将**仅extract的原体上限设为65536 B**。最多六段、每段600码点，JSON字符串每码点最多六个ASCII转义字节；正文与引文重复两次最多43200 B，有限字段、证据ID等仍在64 KiB内。材料12000 B、两消息24576 B、段数/位置、Answer/ModelAnswer区别和原文相等检查均不变。摘录不存在新模型主张，语义状态仍not_applicable。

## 首个父到子帧与子到父帧分开

原两消息最多24576 B，外层固定请求再加模型别名等有限字段后仍小于32768 B。把请求放入body_base64会膨胀约三分之一，因此16 KiB的首帧无法承载合法消息。B03实际两消息21645 B、tokenize请求21845 B，在发出HTTP前被拒绝；不是模型输入超出token窗口。

新上限只将**父进程首个start帧设为65536 B**，包含末尾换行；request body本身仍最多32768 B。子进程grant输入及全部子到父stdout帧继续至多16384 B，worker_frame_bytes仍表达这条普通帧限制。stdout总3 MiB、stderr64 KiB、4096帧、body每片4096 B、实体1 MiB和有界队列全部不变。W08的16385字节stdout仍必须拒绝。

这是现有version=1帧形状的容量补充，没有新增任意路径/文件/命令字段。父子必须来自同一发行包；父进程从已加载包的目录启动-m入口，不能从读者工作目录取同名模块。

## 实现与验证范围

扩展上限存为独立包内数据与Schema，不改旧Limits资源或原Schema。父进程加载时作Schema和精确整数检查；轻量网络子进程用标准库读取同一可信资源并核固定值，避免导入无关运行依赖。发行清单/doctor须覆盖新增资源，缺文件即失败。

tests/run_budget_boundaries.py在每次执行前保存完整作者输入，B01/B02要求完整摘录，B03要求合法大请求经真实loopback/子进程到达协议替身，B04要求工作目录同名模块不被worker导入。初次失败保存在results/boundary-before-v3，不修改旧报告。协议替身token IDs和回答仍是作者值，不能当大输入的真实模型分词/质量结果。
