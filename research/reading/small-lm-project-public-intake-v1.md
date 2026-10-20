# 1707 / Lab121：公开语料链路、退化比较与多卡设计

2026-10-20，父e67ac52fb592c01309b8ed00999b4efa5f2337f9，Goal active。147990/fbc1fa/ee3284核干净树、HEAD和断点；上一轮progress、本轮progress。没有缩小1707或全书范围，没有把分布式失败改写为通过。

## 公开文件与选择

新增public_data_v1.py，固定源锁、整文件长度/SHA、完整行分隔符、原字节偏移和原/规范SHA，规范正文hash与固定salt分桶。source_group只表示文件内观察到的精确正文组，不冒称生成家族。七前置方法用原创格式fixture及本地HTTP检查完整200/206、错误范围/长度/编码/摘要、短长响应、partial保留、来源变更、NFC/行边界、分桶和独立重建；ce9ef4退出0，3b4154读7 tests / 2.888s / OK。

bd0e2a启动真实获取，b7cd3d/ea8355核进度，e291e7确认终止成功：两份原文件共1,943,728,838B、预期LFS SHA均匹配，进程133.618秒。它们和派生故事/流均在.references忽略目录，c99f0b实际check-ignore通过；不提交或再分发上游正文。完整下载不记语义通读。

d59c6c启动转换、准备、独立重建，105ce5/ab676c确认各阶段结束，所有命令退出0。耗时分别451.203/381.626/123.901秒，不能与并行诊断时长直接相加成占用总量。22,000个故事文件按固定原train前20k和原valid前2k选取；独立验证器从原故事重算规范组、正文、u16流和偏移，不导入生产准备器。计数：

| 角色 | 文档 | 规范字节 | 流位置 |
| --- | ---: | ---: | ---: |
| train-retain | 15902 | 14170150 | 14201954 |
| train-dedup | 15902 | 14170150 | 14201954 |
| validation | 4098 | 3639353 | 3647549 |
| test | 2000 | 1585638 | 1589638 |

没有检测到精确组重复或跨角色精确组，未完成近重复/生成提示关联审查。保留22k条选择身份与偏移、原index SHA、准备统计/处理决定、独立结果和清单。prepared-manifest.json是JSON语义复制；prepared-manifest-original.json另存精确原字节，SHA `6dec1b5cfc9f2ae5a070b33c9f502b8a7df487c8fd6b0ef730d8293ad2e3b6bc`。上游正文不在研究记录中。

## 冻结问题确实没有形成两种条件

retain/dedup实际流逐字节相同，移除副本0，study-material.json设effect_comparison_enabled=false，按评分前协议停止本次效果研究。不是“去重无效”，也不是完成六次研究训练；没有公开语料模型分数。未修改20k/2k、salt、来源revision或规范化以追求差异。

62941d实际研究CLI用这份材料拒绝，退出1、目标目录未创建，错误位于profile/材料检查，未初始化CUDA或更新模型。另直接对实际两流运行字节身份门也拒绝。声明布尔字段与实时相同流检查均保留；如果另做人工重复或换材料，必须新问题/新协议，不能接在这次结果下面。

## 单卡与多卡实现和验收边界

新增train_distributed_v1.py及distributed-contract，复用原创decoder/AdamW，等长完整目标下按累积均值和rank均值计算；no_sync包括前向。单/四GPU结构均每更新8192目标，四卡不把模型状态除4；CPU通信结构独立为两rank、1层16维、4更新、每步64。rank0写文件/评分，每rank单独采样与CPU/Python/CUDA状态，保存前核公共模型/优化器摘要，之后同步。same-world/profile/purpose恢复，未实现elastic布局变化。

3725d0首轮真实双进程在init_process_group失败，2027ea确认两进程退出1；8f48ef/edc186原stderr为makeDeviceForHostname(): unsupported gloo device。未创建continuous目录，没有optimizer更新、checkpoint、prefix/resume或DDP通过report，不能按原计划记8步。两worker约67秒是含启动/失败等待的进程计时，不是训练吞吐。

4108a9检查四个相关环境变量均未设；b6c823既有Torch2.9.1+cpu、git5811a8d、Gloo API可用。05c2e3读固定工厂源码，71ac52用独立子进程显式UV/TCP、127.0.0.1设备构造均失败。只改变子进程环境，未安装/修改依赖或全局配置。根因没有被证明已修复，通信验证留待支持的后端，不把它变成必须租卡或修改用户环境的门槛。

随后新增明确用途：默认engineering只收原创fixture，GPU要求显式停在1..4次；research要求冻结公开材料且条件不同。不能把工程模式当作发布效果结果的后门。历史失败时源码/合同在distributed-before-engineering-mode保留；首版五方法通过后，又发现应核实时流而非只信材料旗标，先保存源码/检查在distributed-before-live-arm-check，再加真实等流门及一项检查。

927c3a五方法、3935c7/7983c4最终六方法通过：单进程autograd的rank均值/累积与同批合并对照（含错误倍数反例）、设备通用scorer与原CPU计数/数值一致、摘要改变、全局预算、研究身份/退化门和实时等流拒绝。7553e4读首版5 tests / 6.029s，最终日志另存。它们不建立真实Gloo/NCCL执行或恢复信用。audit_distributed_v1.py已写入，但因首轮设备失败，没有执行成功结果。

固定DDP资料读取范围见small-lm-project-ddp-primary-v1.md；设计笔记自称v1.4，不当成当前全部内部实现，源码no_sync/current doc选段另核。无新论文/Datawhale全文信用。

## 文档与直接继续

主README、PUBLIC-DATA-README和DISTRIBUTED-README更新；2d499c/7d4a9e完整作者复读两说明，讲来源/偏差/退化、工程与研究用途、8192目标推导、状态和资源边界。已有CPU结果保持，网站仍258内容+7导航，本批未放1707占位、未build或开浏览器。

直接下一步为保存完整固定提示的生成入口与真实输出（含UTF-8字节/特殊token边界）、完整项目报告，然后1707八节正文、练习答案、交互、原创读者包与正式站验收。当前公开问题的停止决定是报告内容，不再换数据/重跑旧CPU或22k链路。GPU/NCCL与真实DDP按完整实验设计如实标注验证边界，不默认购买计算资源。

1708—1710、三项目、家族/原文/Datawhale与全书最终公开继续；B完整听核沿用，短窗/词时间/TTS另核，Inter待全站性能审校。所有进程已终止，无待poll。历史12558B、首LF前缀、课程前缀/日志追加与旧1607保持，持续私有同步，Goal active。
