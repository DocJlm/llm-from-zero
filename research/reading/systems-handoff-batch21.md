# 第21批交接：Agent主循环、工具、最终复测

2026-09-19，hello-gpu `9abf09618682c9c65ad5dfe288ceb9fa06a8e315`。20份完整支持源码/配置保存`systems-batch21-gpu01–05.jsonl`。累计790条记录、251篇独立正文、2734份下载SHA均通过。无API、GPU、安装或上游执行。

已完整读Agent 571行、tools 703、intake 229、measure 280，六运行脚本、依赖/激活文件，最终验收runner 356、可视化427及四配套tests，补完matmul两个runner。

关键结论：

- 逐次evaluation目录冻结task/reference/candidate/incumbent副本并保存request/result，解决best更新覆盖旧比较依据的问题。batch pending源码与轨迹状态有程序约束；max_steps只是模型轮数，不是工具/成本预算，task maxRounds/patience未实际强制。
- `tools.py`的run_code称沙箱，但实际普通subprocess继承环境和用户权限，仅120s timeout；batch隐藏并拒绝，交互可用。read_reference也无路径containment。均静态界限，未测试攻击。
- `measure.py`的sm_saturation_pct是achieved/roofline，不是SM计数器；无视task dtype优先FP16峰值；AI/ridge不能证明DRAM实际瓶颈。其profile.py依赖在固定Git树缺失，因此当前所谓优先rocprof分支不可达。
- intake实际构造兼容v2，没有dimensions/preflightEvidence，且自检前就写selfCheckPassedtrue；失败留下改过的文件。不能把评测器支持的新冻结功能当成此调用链已启用。新active task若带baselineSHA，compile候选可能被correctness-only当baseline核对而误拒，尚未动态复现。
- `chapter14/run_cases.sh`所需旧task和三fixture、`chapter16/run_experiment.sh`的cli.ts/report.ts都不在固定树，属于旧入口残留。
- 新`run_part3_test.py`明确要求空工作区、force重测微基准、最终原baseline对best五次独立配对，收窄了单独CLI覆盖旧目录与缓存的问题。pytest失败仍继续昂贵运行，最终退出码只是过程成功不保证加速显著。
- 图表保留缺失值、拒绝样本、跨轮上升，不取历史最小伪造单调，也不反推baseline；可借鉴图表语义。mock测试明确不是GPU实测，尚无本次渲染/像素验收。

GPU正文与Notebook主线已读，辅助基础源码/图表/一份大型Agent测试仍留队列。下一批回到self-llm等剩余部署应用正文，避免让非教程辅助文件挤占主线阅读。
